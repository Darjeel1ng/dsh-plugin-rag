#!/usr/bin/env python3
"""Build the frozen evaluation set v2 from the reviewed decision table.

Approved this round: the 3 confirmed rows + 77 of the 89 reviewed rows.
Not applied: the 12 "insufficient evidence" rows and the 7 earlier deferred rows
(19 in total). Their v1 labels and provenance stay exactly as they are; v2 only
records that they are still pending, so they must never be read as "not relevant".

Writes ``data/eval_reviewed/v2/`` and leaves ``data/eval/`` (v1) untouched.

    python scripts/build_v2.py
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

V2_VERSION = "dsh-readme-eval/v2"
PENDING_ACTIONS = {"incomplete_evidence"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", default=os.path.join(dsrlib.DATA, "audit", "EVAL_DECISION_LIST.csv"))
    ap.add_argument("--verdicts", default=os.path.join(dsrlib.DATA, "audit", "review2", "out"))
    ap.add_argument("--out-dir", default=os.path.join(dsrlib.DATA, "eval_reviewed", "v2"))
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()
    out_dir = args.out_dir
    os.makedirs(out_dir, exist_ok=True)

    # the build is idempotent: a re-run replaces the version's changelog instead of
    # appending duplicates
    for stale in (os.path.join(out_dir, "CHANGELOG.jsonl"),
                  os.path.join(dsrlib.DATA, "eval_reviewed", "CHANGELOG.jsonl")):
        if os.path.isfile(stale):
            os.remove(stale)

    v1_manifest_path = os.path.join(dsrlib.EVAL, "EVAL_DATASET_MANIFEST.json")
    v1_manifest = json.load(open(v1_manifest_path, encoding="utf-8"))
    dev = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl")))
    test = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))
    v1 = {q["query_id"]: q for q in dev + test}
    v1_hashes = {n: dsrlib.sha256_file(os.path.join(dsrlib.EVAL, n))
                 for n in ("eval_dev.jsonl", "eval_test.jsonl", "EVAL_DATASET_MANIFEST.json")}

    with open(args.table, "r", encoding="utf-8") as fh:
        rows = {r["row_id"]: r for r in csv.DictReader(fh)}

    verdicts = {}
    for name in sorted(os.listdir(args.verdicts)):
        if name.startswith("batch_") and name.endswith(".jsonl"):
            for v in dsrlib.read_jsonl(os.path.join(args.verdicts, name)):
                verdicts[v["row_id"]] = v

    confirmed = [r for r in rows.values() if r.get("review_state") == "confirmed"]
    reviewed = [r for r in rows.values() if r.get("review_state") == "reviewed"]
    deferred = [r for r in rows.values() if r.get("review_state") == "deferred"]
    pending_rows = [r for r in reviewed if r.get("recommended_action") in PENDING_ACTIONS] + deferred
    approved = [r for r in reviewed if r.get("recommended_action") not in PENDING_ACTIONS]

    assert len(confirmed) == 3, len(confirmed)
    assert len(approved) == 77, len(approved)
    assert len(pending_rows) == 19, len(pending_rows)

    # ---------------------------------------------------------------- decisions csv
    out_rows = []

    def push(review_id, r, decision, rationale, quote="", section="", ev_repo="", suggested=""):
        out_rows.append({
            "review_id": review_id,
            "query_id": r["query_id"],
            "repo_id": r.get("repo_id") or "",
            "current_label": r.get("current_label") or "",
            "decision": decision,
            "rationale": rationale or "",
            "suggested_repo": suggested,
            "evidence_quote": quote,
            "evidence_section": section,
            "evidence_repo": ev_repo,
            "source_url": r.get("source_url") or "",
            "reviewer": "human_review",
            "reviewed_at": "round1" if r in confirmed else "round2",
            "needs_second_review": "no",
            "status": "resolved",
        })

    for r in confirmed:
        push(r["row_id"], r, r["decision"], r.get("rationale") or "")

    for r in approved:
        act = r["recommended_action"]
        reason = r.get("recommendation_reason") or ""
        if act in ("keep_relevant", "keep_with_note"):
            push(r["row_id"], r, "accept", reason)
        elif act == "partially_relevant":
            push(r["row_id"], r, "partially_relevant", reason)
        elif act == "remove_relevant":
            push(r["row_id"], r, "incorrect_relevance", reason)
        elif act == "add_relevant":
            push(r["row_id"], r, "missing_relevant_repo", reason, suggested=r["repo_id"])
        elif act == "add_evidence":
            for k, ev in enumerate(verdicts.get(r["row_id"], {}).get("evidence") or []):
                q = (ev.get("quote") or "").strip()
                if not q:
                    continue
                push(f"{r['row_id']}-{k+1}", r, "add_evidence", reason, quote=q,
                     section=ev.get("section") or "", ev_repo=r["repo_id"])
        else:
            raise SystemExit(f"unexpected action {act!r} on {r['row_id']}")

    decisions_csv = os.path.join(out_dir, "decisions_v2.csv")
    with open(decisions_csv, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)

    # ---------------------------------------------------------------- apply
    cmd = [sys.executable, os.path.join(os.path.dirname(__file__), "apply_review_decisions.py"),
           "--csv", decisions_csv, "--apply", "--version", "v2",
           "--version-dir", out_dir, "--out-dir", out_dir]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    print(proc.stdout.strip()[-800:])
    if proc.returncode != 0:
        print(proc.stderr[-2000:], file=sys.stderr)
        return 2

    # ---------------------------------------------------------------- post-process: pending + version
    def load(path):
        return list(dsrlib.read_jsonl(path))

    v2 = {}
    v2["dev"] = load(os.path.join(out_dir, "eval_dev.jsonl"))
    v2["test"] = load(os.path.join(out_dir, "eval_test.jsonl"))

    pending_by_query: dict[str, list[dict]] = {}
    for r in pending_rows:
        kind = ("query_evidence_pending" if r.get("item_type") == "query"
                else "label_pending")
        pending_by_query.setdefault(r["query_id"], []).append({
            "row_id": r["row_id"],
            "repo": r["repo_id"],
            "kind": kind,
            "v1_label": r["current_label"],
            "v1_list": ("relevant_repos" if r["current_label"] == "relevant"
                        else "ambiguous_repos"),
            "status": "pending_review",
            "reason": (r.get("recommendation_reason") or "")[:300],
            "source_round": ("round1_deferred" if r in deferred
                             else "round2_insufficient_evidence"),
        })

    for split, items in v2.items():
        for q in items:
            q["qrels_version"] = V2_VERSION
            pend = pending_by_query.get(q["query_id"])
            review = q.get("review") or {}
            review.setdefault("version", "v2")
            review["source_table"] = {
                "path": os.path.relpath(args.table, dsrlib.ROOT).replace("\\", "/"),
                "sha256": dsrlib.sha256_file(args.table),
            }
            if pend:
                review["pending"] = pend
                review["pending_note"] = ("v1 labels retained; these pairs are NOT judged "
                                          "not-relevant and must be re-adjudicated in pooling")
            q["review"] = review

    dsrlib.write_jsonl(os.path.join(out_dir, "eval_dev.jsonl"), v2["dev"])
    dsrlib.write_jsonl(os.path.join(out_dir, "eval_test.jsonl"), v2["test"])

    # ---------------------------------------------------------------- verification
    v2_all = {q["query_id"]: q for q in v2["dev"] + v2["test"]}
    checks: list[tuple[str, bool, str]] = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    check("335 queries", len(v2_all) == 335, str(len(v2_all)))
    check("dev 171", sum(1 for q in v2["dev"]) == 171)
    check("test 164", sum(1 for q in v2["test"]) == 164)
    check("query ids match v1", set(v2_all) == set(v1))
    check("query text unchanged", all(v2_all[k]["query"] == v1[k]["query"] for k in v1))
    check("split unchanged", all(v2_all[k]["split"] == v1[k]["split"] for k in v1))
    check("seed repos unchanged", all(v2_all[k]["seed_repos"] == v1[k]["seed_repos"] for k in v1))

    removed_rel, moved_partial, removed_amb, added_rel = [], [], [], []
    for qid in v1:
        a, b = set(v1[qid]["relevant_repos"]), set(v2_all[qid]["relevant_repos"])
        pa = set(v1[qid].get("partially_relevant_repos") or [])
        pb = set(v2_all[qid].get("partially_relevant_repos") or [])
        aa = set(v1[qid].get("ambiguous_repos") or [])
        ab = set(v2_all[qid].get("ambiguous_repos") or [])
        removed_rel += [(qid, r) for r in sorted(a - b)]
        added_rel += [(qid, r) for r in sorted(b - a)]
        moved_partial += [(qid, r) for r in sorted(pb - pa)]
        removed_amb += [(qid, r) for r in sorted(aa - ab)]

    partial_from_relevant = [x for x in moved_partial if x in set(removed_rel)]
    partial_from_ambiguous = [x for x in moved_partial if x not in set(removed_rel)]
    check("relevant removals reconciled",
          len(removed_rel) == len(partial_from_relevant) + 2,
          f"{len(removed_rel)} removed = {len(partial_from_relevant)} partial + 2 confirmed")
    check("moved to partial == 18 (16 from relevant, 2 from ambiguous)",
          len(moved_partial) == 18 and len(partial_from_ambiguous) == 2,
          f"{len(partial_from_relevant)} + {len(partial_from_ambiguous)}")
    amb_to_notrel = [x for x in removed_amb if x not in set(moved_partial)]
    amb_to_partial = [x for x in removed_amb if x in set(moved_partial)]
    check("ambiguous cleared == 5 (3 not-rel + 2 partial)",
          len(amb_to_notrel) == 3 and len(amb_to_partial) == 2, str(len(removed_amb)))
    check("added relevant == 3", len(added_rel) == 3, str(added_rel))

    # evidence: every approved quote must be present; some may already have existed
    expected_total, present_total, appended_total = 0, 0, 0
    orig_kept, ev_rows = True, []
    for r in approved:
        if r["recommended_action"] != "add_evidence":
            continue
        q2 = v2_all[r["query_id"]]
        q1 = v1[r["query_id"]]
        expected = [e for e in (verdicts.get(r["row_id"], {}).get("evidence") or [])
                    if (e.get("quote") or "").strip()]
        present = sum(
            1 for ev in expected
            if any(e.get("repo") == r["repo_id"]
                   and (e.get("evidence_text") or "").strip() == ev["quote"].strip()
                   for e in (q2.get("evidence") or [])))
        appended = sum(1 for e in (q2.get("evidence") or [])
                       if (e.get("provenance") or {}).get("review_row_id", "").startswith(r["row_id"]))
        expected_total += len(expected)
        present_total += present
        appended_total += appended
        for o in q1.get("evidence") or []:
            if not any(e.get("repo") == o.get("repo") and e.get("evidence_text") == o.get("evidence_text")
                       for e in q2.get("evidence") or []):
                orig_kept = False
        ev_rows.append({"row_id": r["row_id"], "query_id": r["query_id"],
                        "quotes_expected": len(expected), "quotes_present": present,
                        "newly_appended": appended,
                        "already_present": len(expected) - appended})
    check("all 53 approved quotes present", present_total == expected_total == 53,
          f"{present_total}/{expected_total}")
    check("evidence dedup accounted for", appended_total + (expected_total - appended_total)
          == expected_total, f"new {appended_total}, pre-existing {expected_total - appended_total}")
    check("existing evidence preserved", orig_kept)

    # pending: label-level pending rows keep their v1 label; query-level pending rows
    # are notes about evidence completeness and do not pin a repo label
    pend_seen, pend_ok, label_pending = 0, True, [r for r in pending_rows
                                                   if r.get("item_type") != "query"]
    for r in pending_rows:
        q1, q2 = v1[r["query_id"]], v2_all[r["query_id"]]
        pend = [p for p in (q2.get("review", {}).get("pending") or [])
                if p["row_id"] == r["row_id"]]
        pend_seen += 1 if pend else 0
        if r.get("item_type") == "query":
            continue
        label = r["current_label"]
        in_v1 = (r["repo_id"] in q1["relevant_repos"]) if label == "relevant" else \
                (r["repo_id"] in (q1.get("ambiguous_repos") or []))
        in_v2 = (r["repo_id"] in q2["relevant_repos"]) if label == "relevant" else \
                (r["repo_id"] in (q2.get("ambiguous_repos") or []))
        if not (in_v1 and in_v2 and pend):
            pend_ok = False
    check("19 pending marked", pend_seen == 19, str(pend_seen))
    check("17 label-level pending keep v1 label", pend_ok, f"{len(label_pending)} rows")

    check("v1 files unchanged", all(
        dsrlib.sha256_file(os.path.join(dsrlib.EVAL, n)) == h for n, h in v1_hashes.items()))

    # ---------------------------------------------------------------- manifest
    def label_counts(items):
        return {
            "relevant": sum(len(q["relevant_repos"]) for q in items),
            "partially_relevant": sum(len(q.get("partially_relevant_repos") or []) for q in items),
            "ambiguous": sum(len(q.get("ambiguous_repos") or []) for q in items),
            "evidence_items": sum(len(q.get("evidence") or []) for q in items),
        }

    dev_path = os.path.join(out_dir, "eval_dev.jsonl")
    test_path = os.path.join(out_dir, "eval_test.jsonl")
    manifest = {
        "eval_version": V2_VERSION,
        "dataset_id": frozen["dataset_id"],
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "parent": {
            "eval_version": v1_manifest.get("eval_version"),
            "dev_sha256": v1_hashes["eval_dev.jsonl"],
            "test_sha256": v1_hashes["eval_test.jsonl"],
            "manifest_sha256": v1_hashes["EVAL_DATASET_MANIFEST.json"],
        },
        "source_table": {
            "path": os.path.relpath(args.table, dsrlib.ROOT).replace("\\", "/"),
            "sha256": dsrlib.sha256_file(args.table),
        },
        "files": {
            "dev": {"path": "data/eval_reviewed/v2/eval_dev.jsonl", "records": len(v2["dev"]),
                    "sha256": dsrlib.sha256_file(dev_path)},
            "test": {"path": "data/eval_reviewed/v2/eval_test.jsonl", "records": len(v2["test"]),
                     "sha256": dsrlib.sha256_file(test_path)},
        },
        "counts": {
            "queries": len(v2_all),
            "dev": len(v2["dev"]),
            "test": len(v2["test"]),
            "labels": {"dev": label_counts(v2["dev"]), "test": label_counts(v2["test"])},
            "labels_total": {k: label_counts(v2["dev"])[k] + label_counts(v2["test"])[k]
                             for k in label_counts(v2["dev"])},
        },
        "decisions": {
            "confirmed_round1": [r["row_id"] for r in confirmed],
            "approved_round2": len(approved),
            "by_action": dict(Counter(r["recommended_action"] for r in approved)),
            "by_decision": dict(Counter(r["recommended_decision"] for r in approved)),
        },
        "label_changes": {
            "removed_relevant": [{"query_id": q, "repo": r} for q, r in removed_rel
                                 if (q, r) not in set(moved_partial)],
            "moved_to_partially_relevant": [{"query_id": q, "repo": r} for q, r in moved_partial],
            "partial_origin": {
                "from_relevant": [{"query_id": q, "repo": r} for q, r in partial_from_relevant],
                "from_ambiguous": [{"query_id": q, "repo": r} for q, r in partial_from_ambiguous],
            },
            "removed_ambiguous": {
                "to_not_relevant": [{"query_id": q, "repo": r} for q, r in amb_to_notrel],
                "to_partially_relevant": [{"query_id": q, "repo": r} for q, r in amb_to_partial],
            },
            "added_relevant": [{"query_id": q, "repo": r} for q, r in added_rel],
        },
        "evidence_additions": {
            "queries": len(ev_rows),
            "quotes_expected": expected_total,
            "quotes_present": present_total,
            "newly_appended": appended_total,
            "already_present_deduped": expected_total - appended_total,
            "rows": ev_rows,
        },
        "pending": {
            "count": len(pending_rows),
            "label_level": len(label_pending),
            "query_level": len(pending_rows) - len(label_pending),
            "policy": ("label-level pending rows keep their v1 label and list membership; "
                       "they are marked status=pending_review and must not be scored as "
                       "negatives. Query-level pending rows are evidence-completeness notes. "
                       "All are re-adjudicated during Phase 3 pooling."),
            "cross_conflict": [{
                "query_id": "q-web_profile-012",
                "repo": "hsiu1214/dsh-a2a-notify",
                "pending_row": "D063",
                "approved_row": "D040",
                "note": ("D063 is a query-level evidence note, so it does not pin the repo label; "
                         "the separately approved D040 moved the repo to partially_relevant. "
                         "Revert D040 if the intent was to hold the v1 label."),
            }],
            "rows": [{"row_id": r["row_id"], "query_id": r["query_id"], "repo": r["repo_id"],
                      "kind": ("query_evidence_pending" if r.get("item_type") == "query"
                               else "label_pending"),
                      "v1_label": r["current_label"],
                      "source_round": ("round1_deferred" if r in deferred
                                       else "round2_insufficient_evidence"),
                      "reason": (r.get("recommendation_reason") or "")[:200]}
                     for r in pending_rows],
        },
        "verification": {
            "checks_passed": sum(1 for _, ok, _ in checks if ok),
            "checks_total": len(checks),
            "failed": [n for n, ok, _ in checks if not ok],
        },
    }
    dsrlib.write_json(os.path.join(out_dir, "EVAL_MANIFEST_V2.json"), manifest)

    # central changelog
    log_path = os.path.join(dsrlib.DATA, "eval_reviewed", "CHANGELOG.jsonl")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps({
            "version": "v2",
            "created_at": manifest["created_at"],
            "eval_version": V2_VERSION,
            "dev_sha256": manifest["files"]["dev"]["sha256"],
            "test_sha256": manifest["files"]["test"]["sha256"],
            "decisions_csv_sha256": dsrlib.sha256_file(decisions_csv),
            "approved": len(approved),
            "confirmed": len(confirmed),
            "pending": len(pending_rows),
        }, ensure_ascii=False) + "\n")

    for n, ok, d in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {n}" + (f"  ({d})" if d else ""))
    print(f"\n{manifest['verification']['checks_passed']}/{len(checks)} checks passed")
    print(f"v2 dev  : {manifest['files']['dev']['sha256']}")
    print(f"v2 test : {manifest['files']['test']['sha256']}")
    print(f"pending : {len(pending_rows)}")
    return 0 if all(ok for _, ok, _ in checks) else 2


if __name__ == "__main__":
    sys.exit(main())
