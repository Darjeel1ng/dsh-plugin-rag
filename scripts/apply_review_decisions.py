#!/usr/bin/env python3
"""Import human review decisions and produce a change set — never an in-place edit.

Default is a dry run: it validates the filled-in CSV, compares it with the frozen
qrels, and writes a reviewable change set plus a change log entry. With
``--apply`` it writes NEW evaluation files into ``data/eval_reviewed/v<N>/``;
the Phase 2 files are never touched.

    python scripts/apply_review_decisions.py --csv data/audit/EVAL_REVIEW_DECISIONS_TEMPLATE.csv
    python scripts/apply_review_decisions.py --csv .../filled.csv --apply --version v2

Decision -> qrel effect
    accept                      no change
    incorrect_relevance         remove the repo from relevant_repos
    missing_relevant_repo       add suggested_repo to relevant_repos
    incomplete_evidence         flag evidence as insufficient (qrel unchanged)
    query_formulation_problem   flag the query; qrel unchanged until rewritten
    ambiguous                   move the repo to ambiguous_repos
    suggested_correction        record the suggestion; no automatic change
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

VALID_DECISIONS = {
    "accept", "incorrect_relevance", "partially_relevant", "missing_relevant_repo",
    "incomplete_evidence", "query_formulation_problem", "ambiguous", "suggested_correction",
    "add_evidence",
}

WS = re.compile(r"\s+")


def norm(s: str) -> str:
    return WS.sub(" ", s or "").strip().lower()


def apply_one(q: dict, p: dict) -> dict:
    """Return a new query record with the proposed changes applied.

    Labels live in three mutually exclusive lists:
      relevant_repos / partially_relevant_repos / ambiguous_repos
    A repo can be removed from either the relevant list or the ambiguous list
    (removing an ambiguous repo is how "uncertain -> not relevant" is recorded).
    Evidence additions are appended, never replacing existing evidence.
    """
    q2 = json.loads(json.dumps(q))
    removed = set(p["remove_relevant"]) | set(p.get("remove_ambiguous") or [])
    rel = [r for r in q2["relevant_repos"] if r not in removed]
    rel += [r for r in p["add_relevant"] if r not in rel]

    # partial is applied before the final relevant filter, otherwise a repo that is
    # still in relevant_repos would be skipped by the "not in rel" guard
    partial = list(q2.get("partially_relevant_repos") or [])
    for r in p["to_partial"]:
        if r not in partial:
            partial.append(r)
    rel = [r for r in rel if r not in partial]
    partial = [r for r in partial if r not in rel]  # a repo cannot be both

    amb = [r for r in (q2.get("ambiguous_repos") or [])
           if r not in rel and r not in partial and r not in removed]
    amb += [r for r in p["to_ambiguous"]
            if r not in rel and r not in partial and r not in amb]
    q2["relevant_repos"] = sorted(set(rel))
    q2["partially_relevant_repos"] = sorted(set(partial))
    q2["ambiguous_repos"] = sorted(set(amb))

    # evidence: append only, dedupe on (repo, text), keep everything already there
    evidence = list(q2.get("evidence") or [])
    existing = {(e.get("repo"), norm(e.get("evidence_text"))) for e in evidence}
    for add in p.get("evidence_additions") or []:
        key = (add["repo"], norm(add["text"]))
        if key in existing:
            continue
        evidence.append({
            "repo": add["repo"],
            "readme_section": add.get("section") or "",
            "evidence_text": add["text"],
            "source_url": add.get("source_url") or "",
            "provenance": {
                "added_by": "review_round_2",
                "review_row_id": add.get("row_id"),
                "query_id": q.get("query_id"),
            },
        })
        existing.add(key)
    q2["evidence"] = evidence
    return q2


def self_test() -> int:
    """Exercise the label + evidence transformations without touching any file."""
    fake = {
        "query_id": "q-selftest", "split": "dev", "task_type": "plugin_discovery",
        "subtype": "constrained", "query": "x",
        "seed_repos": ["a/seed"], "relevant_repos": ["a/seed", "b/full", "c/partial"],
        "ambiguous_repos": ["d/amb"],
        "evidence": [{"repo": "a/seed", "readme_section": "S", "evidence_text": "old quote",
                      "source_url": "u"}],
    }
    p = {"remove_relevant": [], "remove_ambiguous": [], "add_relevant": ["e/new"],
         "to_partial": ["c/partial"], "to_ambiguous": ["d/amb"],
         "evidence_additions": [{"repo": "a/seed", "section": "Install", "text": "new quote",
                                 "source_url": "u2", "row_id": "DXXX"}],
         "evidence_flags": [], "query_flags": [], "no_change": []}
    out = apply_one(fake, p)

    # a repo sitting in ambiguous_repos must leave that list when judged irrelevant
    p2 = {"remove_relevant": [], "remove_ambiguous": ["d/amb"], "add_relevant": [],
          "to_partial": [], "to_ambiguous": [], "evidence_additions": [],
          "evidence_flags": [], "query_flags": [], "no_change": []}
    out2 = apply_one(fake, p2)

    checks = {
        "removed_from_relevant": "c/partial" not in out["relevant_repos"],
        "stored_as_partial": out.get("partially_relevant_repos") == ["c/partial"],
        "added_repo_present": "e/new" in out["relevant_repos"],
        "ambiguous_kept": out["ambiguous_repos"] == ["d/amb"],
        "seed_untouched": "a/seed" in out["relevant_repos"],
        "original_not_mutated": fake["relevant_repos"] == ["a/seed", "b/full", "c/partial"],
        "evidence_appended": [e["evidence_text"] for e in out["evidence"]] == ["old quote", "new quote"],
        "evidence_provenance": out["evidence"][1].get("provenance", {}).get("review_row_id") == "DXXX",
        "ambiguous_removable": out2["ambiguous_repos"] == [],
        "ambiguous_removal_keeps_relevant": out2["relevant_repos"] == fake["relevant_repos"],
    }
    for k, v in checks.items():
        print(f"[{'PASS' if v else 'FAIL'}] {k}")
    n = sum(1 for v in checks.values() if v)
    print(f"\n{n}/{len(checks)} checks passed")
    return 0 if n == len(checks) else 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=None)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--version", default="v2")
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--version-dir", default=None,
                    help="write the new eval files here instead of data/eval_reviewed/<version>")
    ap.add_argument("--self-test", action="store_true",
                    help="exercise the partially_relevant label path in memory; writes nothing")
    args = ap.parse_args()

    if args.self_test:
        return self_test()
    if not args.csv:
        ap.error("--csv is required unless --self-test is used")

    dev = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl")))
    test = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))
    by_id = {q["query_id"]: q for q in dev + test}
    offsets = json.load(open(os.path.join(dsrlib.WORK, "corpus_index.json"),
                             encoding="utf-8"))["offsets"]

    rows = list(csv.DictReader(open(args.csv, encoding="utf-8")))
    errors: list[str] = []
    changes: list[dict] = []
    seen_review_ids: set[str] = set()

    for i, row in enumerate(rows, 2):
        rid = (row.get("review_id") or "").strip()
        decision = (row.get("decision") or "").strip()
        qid = (row.get("query_id") or "").strip()
        repo = (row.get("repo_id") or "").strip()
        if not decision:
            continue  # untouched row
        if rid in seen_review_ids:
            errors.append(f"row {i}: duplicate review_id {rid}")
        seen_review_ids.add(rid)
        if decision not in VALID_DECISIONS:
            errors.append(f"row {i}: invalid decision {decision!r}")
            continue
        if qid not in by_id:
            errors.append(f"row {i}: unknown query_id {qid!r}")
            continue
        if decision != "accept" and not (row.get("rationale") or "").strip():
            errors.append(f"row {i}: rationale required for {decision}")
        if decision == "missing_relevant_repo":
            target = (row.get("suggested_repo") or "").strip()
            if not target:
                errors.append(f"row {i}: suggested_repo required for missing_relevant_repo")
            elif target not in offsets:
                errors.append(f"row {i}: suggested_repo not in frozen corpus: {target}")
        if decision == "add_evidence":
            if not (row.get("evidence_quote") or "").strip():
                errors.append(f"row {i}: evidence_quote required for add_evidence")
            target = (row.get("evidence_repo") or repo or "").strip()
            if not target and not repo:
                errors.append(f"row {i}: evidence_repo / repo_id required for add_evidence")
        q = by_id[qid]
        changes.append({
            "review_id": rid,
            "query_id": qid,
            "split": q["split"],
            "row_type": row.get("row_type"),
            "repo": repo or None,
            "current_label": row.get("current_label") or None,
            "decision": decision,
            "suggested_action": row.get("suggested_action") or None,
            "suggested_repo": (row.get("suggested_repo") or "").strip() or None,
            "suggested_query_text": (row.get("suggested_query_text") or "").strip() or None,
            "evidence_quote": (row.get("evidence_quote") or "").strip() or None,
            "evidence_section": (row.get("evidence_section") or "").strip() or None,
            "evidence_repo": (row.get("evidence_repo") or "").strip() or repo or None,
            "source_url": (row.get("source_url") or "").strip() or None,
            "rationale": (row.get("rationale") or "").strip(),
            "reviewer": (row.get("reviewer") or "").strip(),
            "needs_second_review": (row.get("needs_second_review") or "").strip().lower() == "yes",
        })

    # ---------------------------------------------------------------- proposed diff
    proposed: dict[str, dict] = {}
    for ch in changes:
        qid = ch["query_id"]
        q = by_id[qid]
        p = proposed.setdefault(qid, {
            "query_id": qid,
            "split": q["split"],
            "remove_relevant": [],
            "remove_ambiguous": [],
            "add_relevant": [],
            "to_partial": [],
            "to_ambiguous": [],
            "evidence_additions": [],
            "evidence_flags": [],
            "query_flags": [],
            "no_change": [],
        })
        if ch["decision"] == "incorrect_relevance" and ch["repo"]:
            # a repo can currently sit in relevant_repos or in ambiguous_repos;
            # "not relevant" must clear it from whichever list holds it
            p["remove_relevant"].append(ch["repo"])
            p["remove_ambiguous"].append(ch["repo"])
        elif ch["decision"] == "partially_relevant" and ch["repo"]:
            p["to_partial"].append(ch["repo"])
        elif ch["decision"] == "add_evidence" and ch.get("evidence_quote"):
            p["evidence_additions"].append({
                "repo": ch.get("evidence_repo") or ch["repo"],
                "section": ch.get("evidence_section"),
                "text": ch["evidence_quote"],
                "source_url": ch.get("source_url"),
                "row_id": ch.get("review_id"),
            })
        elif ch["decision"] == "missing_relevant_repo" and ch["suggested_repo"]:
            p["add_relevant"].append(ch["suggested_repo"])
        elif ch["decision"] == "ambiguous" and ch["repo"]:
            p["to_ambiguous"].append(ch["repo"])
        elif ch["decision"] == "incomplete_evidence":
            p["evidence_flags"].append(ch["repo"])
        elif ch["decision"] == "query_formulation_problem":
            p["query_flags"].append(ch["rationale"])
        else:
            p["no_change"].append(ch["repo"] or "query")

    summary = {
        "csv": os.path.abspath(args.csv),
        "rows": len(rows),
        "filled_rows": len(changes),
        "decisions": dict(Counter(c["decision"] for c in changes)),
        "queries_touched": len(proposed),
        "errors": errors,
        "dry_run": not args.apply,
    }

    stamp = dsrlib.sha256_file(args.csv)[:12]
    out_dir = args.out_dir or os.path.join(dsrlib.DATA, "audit")
    change_set_path = os.path.join(out_dir, f"review_changeset_{stamp}.json")
    dsrlib.write_json(change_set_path, {"summary": summary, "changes": changes,
                                        "proposed": list(proposed.values())})
    summary["changeset"] = change_set_path

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} errors); change set written for inspection")
        for e in errors[:10]:
            print("  " + e)
        return 2

    if not args.apply:
        print(f"dry run: {len(changes)} decisions over {len(proposed)} queries")
        print(f"  remove_relevant : {sum(len(p['remove_relevant']) for p in proposed.values())}")
        print(f"  remove_ambiguous: {sum(len(p['remove_ambiguous']) for p in proposed.values())}")
        print(f"  to_partial      : {sum(len(p['to_partial']) for p in proposed.values())}")
        print(f"  add_relevant    : {sum(len(p['add_relevant']) for p in proposed.values())}")
        print(f"  to_ambiguous    : {sum(len(p['to_ambiguous']) for p in proposed.values())}")
        print(f"  add_evidence    : {sum(len(p['evidence_additions']) for p in proposed.values())}")
        print(f"  change set      : {change_set_path}")
        print("re-run with --apply to materialise data/eval_reviewed/<version>/")
        return 0

    # ---------------------------------------------------------------- apply (new version only)
    version_dir = args.version_dir or os.path.join(dsrlib.DATA, "eval_reviewed", args.version)
    os.makedirs(version_dir, exist_ok=True)
    new_dev, new_test = [], []
    for q in dev + test:
        p = proposed.get(q["query_id"])
        if not p:
            (new_dev if q["split"] == "dev" else new_test).append(q)
            continue
        q2 = apply_one(q, p)
        q2["review"] = {
            "version": args.version,
            "source_csv": os.path.basename(args.csv),
            "changes": [c for c in changes if c["query_id"] == q["query_id"]],
            "evidence_flagged": p["evidence_flags"],
            "evidence_added": [a["text"][:80] for a in p["evidence_additions"]],
            "removed_from_ambiguous": [r for r in p["remove_ambiguous"]
                                       if r in (q.get("ambiguous_repos") or [])],
            "query_flagged": p["query_flags"],
            "original_relevant_repos": q["relevant_repos"],
            "original_partially_relevant_repos": q.get("partially_relevant_repos") or [],
            "original_ambiguous_repos": q.get("ambiguous_repos") or [],
            "original_evidence_count": len(q.get("evidence") or []),
        }
        (new_dev if q["split"] == "dev" else new_test).append(q2)

    dev_path = os.path.join(version_dir, "eval_dev.jsonl")
    test_path = os.path.join(version_dir, "eval_test.jsonl")
    dsrlib.write_jsonl(dev_path, new_dev)
    dsrlib.write_jsonl(test_path, new_test)

    log_path = (os.path.join(version_dir, "CHANGELOG.jsonl") if args.version_dir
                else os.path.join(dsrlib.DATA, "eval_reviewed", "CHANGELOG.jsonl"))
    entry = {
        "version": args.version,
        "created_at": __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ",
                                                  __import__("time").gmtime()),
        "source_csv": os.path.abspath(args.csv),
        "source_csv_sha256": dsrlib.sha256_file(args.csv),
        "base_dataset_id": dsrlib.dataset_id(),
        "dev": {"path": dev_path, "sha256": dsrlib.sha256_file(dev_path)},
        "test": {"path": test_path, "sha256": dsrlib.sha256_file(test_path)},
        "summary": summary,
    }
    with open(log_path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    print(f"applied {len(changes)} decisions -> {version_dir}")
    print(f"  dev  : {len(new_dev)} queries  {entry['dev']['sha256'][:12]}")
    print(f"  test : {len(new_test)} queries  {entry['test']['sha256'][:12]}")
    print(f"  log  : {log_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
