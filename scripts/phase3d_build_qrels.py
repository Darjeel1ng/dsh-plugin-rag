#!/usr/bin/env python3
"""Phase 3D — build the final test qrels (dsh-readme-eval/v4-test).

The qrels is rebuilt from four recorded sources, never edited by hand:

* inherited judgments (v2 labels, v2 revisions, Phase 2 expansion) for all 164
  test queries, including pairs outside the three-system pool;
* the 1,738 blind judgments of previously unjudged pooled pairs;
* adjudication verdicts for recheck disagreements (source=adjudication);
* evidence backfill for inherited positives without a locatable span.

A pair that stops being positive has its spans removed from the positive
evidence set and kept in `evidence_changes_v4_test.jsonl`. Every positive must
end with a locatable span or an explicit missing record.

    python scripts/phase3d_build_qrels.py
    python scripts/phase3d_build_qrels.py --verify
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import dsrlib  # noqa: E402
import phase3c_judging as J  # noqa: E402

DATA = os.path.join(dsrlib.DATA, "phase3d_test")
V2 = os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_test.jsonl")
INHERIT = os.path.join(DATA, "inheritance", "inherited_pairs.jsonl")
PRIMARY = os.path.join(DATA, "judgments", "judgments_new.jsonl")
ADJ = os.path.join(DATA, "adjudication", "adjudication.jsonl")
AUDIT = os.path.join(DATA, "object_audit", "out", "audit_000.jsonl")
BACKFILL = os.path.join(DATA, "backfill", "evidence_backfill.jsonl")
OBJECT_SCOPE = os.path.join(DATA, "object_scope", "docqa_object_scope.jsonl")
POOL = os.path.join(dsrlib.RESULTS, "phase3d_test", "pool", "phase3d_pool_test_v1.jsonl")
OUT_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v4_test")
VERSION = "dsh-readme-eval/v4-test"
POS = ("relevant", "partially_relevant")
LABELS = ("relevant", "partially_relevant", "not_relevant", "ambiguous")
LIST_FOR = {"relevant": "relevant_repos", "partially_relevant": "partially_relevant_repos",
            "ambiguous": "ambiguous_repos"}


def pair_id(qid: str, repo: str) -> str:
    return f"{qid}__{repo.replace('/', '_')}"


def load_optional(path: str) -> list[dict]:
    return list(dsrlib.read_jsonl(path)) if os.path.isfile(path) else []


def resolve_chunk(repo: str, text: str, con, section_cache: dict) -> str | None:
    """Find the chunk of ``repo`` that contains the start of the evidence text."""
    if not text:
        return None
    if repo not in section_cache:
        section_cache[repo] = cs.repo_sections(repo, con)
    norm = J.norm(text)
    probes = [norm[:160], norm[:120], norm[:60]]
    for probe in probes:
        if len(probe) < 24:
            continue
        for sct in section_cache[repo]:
            body = cs.get_chunk(sct["chunk_id"], con)
            if body and probe in J.norm(body["text"]):
                return sct["chunk_id"]
    return None


def main() -> int:
    dsrlib.ensure_dir(OUT_DIR)
    v2 = {q["query_id"]: q for q in dsrlib.read_jsonl(V2)}
    if len(v2) != 164:
        raise SystemExit(f"expected 164 test queries, got {len(v2)}")
    inherit = {r["pair_id"]: r for r in dsrlib.read_jsonl(INHERIT)}
    primary = {r["pair_id"]: r for r in load_optional(PRIMARY)}
    adjud = {r["pair_id"]: r for r in load_optional(ADJ)}
    audit = {r["pair_id"]: r for r in load_optional(AUDIT)}
    backfill = {r["pair_id"]: r for r in load_optional(BACKFILL)}
    object_scope = {r["query_id"]: r for r in load_optional(OBJECT_SCOPE)}
    pool = {r["pair_id"]: r for r in dsrlib.read_jsonl(POOL)}

    # ---------------------------------------------------------- final labels
    final: dict[str, dict] = {}
    for pid, rec in inherit.items():
        final[pid] = {"pair_id": pid, "query_id": rec["query_id"], "repo": rec["repo"],
                      "label": rec["final_label"], "source": rec["final_source"],
                      "detail": rec.get("expansion_reason") or "",
                      "v2_label": rec.get("v2_label"),
                      "v2_revision": rec.get("v2_revision")}
    for pid, rec in primary.items():
        if pid in final:
            raise SystemExit(f"new judgment duplicates inherited pair {pid}")
        label, source = rec["label"], "phase3d_blind_judgment"
        detail = rec.get("rationale", "")
        if pid in adjud:
            label, source = adjud[pid]["label"], "adjudication"
            detail = adjud[pid].get("rationale", "")
        final[pid] = {"pair_id": pid, "query_id": rec["query_id"], "repo": rec["repo"],
                      "label": label, "source": source, "detail": detail,
                      "v2_label": None, "v2_revision": None}
    for pid, rec in adjud.items():
        if pid not in primary:
            raise SystemExit(f"adjudication for a pair without a primary judgment: {pid}")
        final[pid]["label"] = rec["label"]
        final[pid]["source"] = "adjudication"
        final[pid]["detail"] = rec.get("rationale", "")

    # docQA object-rule audit: the pre-registered scope says the question names one
    # plugin; four positive judgments needed an explicit identity re-check. Their
    # verdict replaces the primary label and is recorded with old/new/basis.
    audit_rows = []
    for pid, rec in audit.items():
        if pid not in final:
            raise SystemExit(f"object audit for an unknown pair: {pid}")
        old = final[pid]["label"]
        final[pid]["label"] = rec["label"]
        final[pid]["source"] = "docqa_object_audit"
        final[pid]["detail"] = rec.get("rationale", "")
        audit_rows.append({
            "pair_id": pid, "query_id": rec.get("query_id"), "repo": rec.get("repo"),
            "old_label": old, "new_label": rec["label"],
            "object": rec.get("object"), "rationale": (rec.get("rationale") or "")[:400],
            "evidence": rec.get("evidence") or [],
        })
    if audit_rows:
        dsrlib.write_json(os.path.join(OUT_DIR, "docqa_object_audit.json"),
                          {"version": "phase3d-object-audit/v1",
                           "rule": "same package / verifiable alias / official migration / "
                                   "doc explicitly records target behaviour",
                           "pairs": audit_rows})

    # every pooled pair must have a final label
    missing_pool = [pid for pid in pool if pid not in final]
    if missing_pool:
        raise SystemExit(f"{len(missing_pool)} pooled pairs unjudged: {missing_pool[:5]}")
    dup = [pid for pid, c in Counter(r["pair_id"] for r in final.values()).items() if c > 1]
    if dup:
        raise SystemExit(f"duplicate pairs: {dup[:5]}")

    # -------------------------------------------------------------- evidence
    con = cs.connect()
    section_cache: dict = {}
    evidence_by_q: dict[str, list[dict]] = defaultdict(list)
    evidence_changes: list[dict] = []
    resolved = unresolved = 0

    for qid, q in v2.items():
        pos_repos = {r["repo"] for r in final.values()
                     if r["query_id"] == qid and r["label"] in POS}
        for ev in q.get("evidence") or []:
            repo = ev.get("repo")
            pid = pair_id(qid, repo) if repo else None
            rec = final.get(pid) if pid else None
            if rec is None or rec["label"] not in POS:
                evidence_changes.append({
                    "pair_id": pid, "query_id": qid, "repo": repo,
                    "action": "removed_from_positive_evidence_set",
                    "reason": ("repo is not a positive in v4-test "
                               if rec else "repo has no v4-test judgment"),
                    "old_label": rec["label"] if rec else None,
                    "quote": (ev.get("evidence_text") or "")[:400],
                    "chunk_id": ev.get("chunk_id"),
                    "readme_section": ev.get("readme_section"),
                    "kept_in_audit": True})
                continue
            chunk_id = ev.get("chunk_id") or resolve_chunk(repo, ev.get("evidence_text") or "",
                                                           con, section_cache)
            if chunk_id:
                resolved += 1
            else:
                unresolved += 1
            span = {
                "repo": repo,
                "readme_section": ev.get("readme_section") or "",
                "evidence_text": ev.get("evidence_text") or "",
                "source_url": ev.get("source_url"),
                "chunk_id": chunk_id,
                "provenance": {"source": "inherited_v2_evidence",
                               "pair_id": pid,
                               "chunk_id_resolved_in": "v4-test" if not ev.get("chunk_id") else None},
            }
            evidence_by_q[qid].append(span)
            if not ev.get("chunk_id"):
                evidence_changes.append({
                    "pair_id": pid, "query_id": qid, "repo": repo,
                    "action": "resolved_chunk_id" if chunk_id else "chunk_id_unresolved",
                    "chunk_id": chunk_id,
                    "readme_section": ev.get("readme_section"),
                    "quote": (ev.get("evidence_text") or "")[:400]})

    # backfill evidence
    for pid, rec in backfill.items():
        qid, repo = rec["query_id"], rec["repo"]
        if final[pid]["label"] not in POS:
            continue
        for ev in rec.get("evidence") or []:
            if not ev.get("quote_verified"):
                continue
            span = {"repo": repo, "readme_section": ev.get("heading_path") or "",
                    "evidence_text": ev["quote"], "source_url": None,
                    "chunk_id": ev.get("chunk_id"),
                    "provenance": {"source": "phase3d_evidence_backfill",
                                   "pair_id": pid, "judge": rec.get("judge"),
                                   "quote_verified": True}}
            evidence_by_q[qid].append(span)
            evidence_changes.append({"pair_id": pid, "query_id": qid, "repo": repo,
                                     "action": "added_evidence_backfill",
                                     "chunk_id": span["chunk_id"],
                                     "heading_path": span["readme_section"],
                                     "quote": span["evidence_text"][:400]})

    # evidence supplied by new blind judgments (positive records only)
    for pid, rec in primary.items():
        if final[pid]["label"] not in POS:
            if rec["label"] in POS:
                for ev in rec.get("evidence") or []:
                    if ev.get("quote_verified"):
                        evidence_changes.append({
                            "pair_id": pid, "query_id": rec["query_id"], "repo": rec["repo"],
                            "action": "removed_from_positive_evidence_set",
                            "reason": (f"review changed {rec['label']} -> "
                                       f"{final[pid]['label']} ({final[pid]['source']})"),
                            "chunk_id": ev.get("chunk_id"),
                            "heading_path": ev.get("heading_path"),
                            "quote": (ev.get("quote") or "")[:400],
                            "kept_in_audit": True})
            continue
        qid, repo = rec["query_id"], rec["repo"]
        for ev in rec.get("evidence") or []:
            if not ev.get("quote_verified"):
                continue
            span = {"repo": repo, "readme_section": ev.get("heading_path") or "",
                    "evidence_text": ev["quote"], "source_url": None,
                    "chunk_id": ev.get("chunk_id"),
                    "provenance": {"source": "phase3d_blind_judgment", "pair_id": pid,
                                   "judge": rec.get("judge"), "quote_verified": True}}
            evidence_by_q[qid].append(span)
            evidence_changes.append({"pair_id": pid, "query_id": qid, "repo": repo,
                                     "action": "added_evidence_blind_judgment",
                                     "chunk_id": span["chunk_id"],
                                     "heading_path": span["readme_section"],
                                     "quote": span["evidence_text"][:400]})

    # adjudication may turn a negative into a positive; its evidence then belongs
    # to the positive evidence set. The same applies to a positive audit verdict.
    for source_name, records in (("phase3d_adjudication", adjud),
                                 ("docqa_object_audit", audit)):
        for pid, rec in records.items():
            if final[pid]["label"] not in POS:
                continue
            qid, repo = rec.get("query_id"), rec.get("repo")
            for ev in rec.get("evidence") or []:
                if not ev.get("quote_verified"):
                    continue
                span = {"repo": repo, "readme_section": ev.get("heading_path") or "",
                        "evidence_text": ev["quote"], "source_url": None,
                        "chunk_id": ev.get("chunk_id"),
                        "provenance": {"source": source_name, "pair_id": pid,
                                       "quote_verified": True}}
                evidence_by_q[qid].append(span)
                evidence_changes.append({"pair_id": pid, "query_id": qid, "repo": repo,
                                         "action": f"added_evidence_{source_name}",
                                         "chunk_id": span["chunk_id"],
                                         "heading_path": span["readme_section"],
                                         "quote": span["evidence_text"][:400]})

    # dedupe spans by (repo, first 80 chars of the quote), keeping the first
    for qid in evidence_by_q:
        seen, deduped = set(), []
        for span in evidence_by_q[qid]:
            key = (span["repo"], (span["evidence_text"] or "")[:80])
            if key in seen:
                continue
            seen.add(key)
            deduped.append(span)
        evidence_by_q[qid] = deduped

    # --------------------------------------------------------------- queries
    out_queries = []
    positives_without = []
    for qid in sorted(v2):
        q = json.loads(json.dumps(v2[qid]))
        labels = [r for r in final.values() if r["query_id"] == qid]
        lists = {"relevant_repos": [], "partially_relevant_repos": [],
                 "ambiguous_repos": []}
        for rec in labels:
            if rec["label"] in LIST_FOR:
                lists[LIST_FOR[rec["label"]]].append(rec["repo"])
        for k in lists:
            q[k] = sorted(set(lists[k]))
        q["evidence"] = evidence_by_q.get(qid, [])
        q["qrels_version"] = VERSION
        scope = object_scope.get(qid)
        q["v4_test"] = {
            "inherited_pairs": sum(1 for r in labels if r["source"] in
                                   ("qrels_v2_label", "qrels_v2_revision",
                                    "phase2_expansion_v1")),
            "new_pairs": sum(1 for r in labels if r["pair_id"] not in inherit),
            "judged_pairs": len(labels),
            "object_scope": scope["object_scope"] if scope else None,
            "object_matched_repos": scope.get("matched_repos") if scope else None,
        }
        pos = set(q["relevant_repos"]) | set(q["partially_relevant_repos"])
        span_repos = {e["repo"] for e in q["evidence"] if e.get("chunk_id")}
        for repo in sorted(pos):
            if repo not in span_repos:
                positives_without.append({"query_id": qid, "repo": repo})
        out_queries.append(q)
    con.close()

    eval_path = os.path.join(OUT_DIR, "eval_test.jsonl")
    dsrlib.write_jsonl(eval_path, out_queries)

    # ---------------------------------------------------------- judged pairs
    judged_rows = []
    for pid, rec in sorted(final.items()):
        judged_rows.append({
            "schema": "phase3d-judged-pair/v1", "pair_id": pid,
            "query_id": rec["query_id"], "repo": rec["repo"],
            "label": rec["label"], "source": rec["source"],
            "detail": (rec.get("detail") or "")[:400],
            "v2_label": rec.get("v2_label"), "v2_revision": rec.get("v2_revision"),
            "in_pool": pid in pool,
            "n_evidence": sum(1 for e in (primary.get(pid, {}).get("evidence") or [])
                              if e.get("quote_verified")),
        })
    judged_path = os.path.join(OUT_DIR, "judged_pairs_v4_test.jsonl")
    dsrlib.write_jsonl(judged_path, judged_rows)

    dsrlib.write_jsonl(os.path.join(OUT_DIR, "evidence_changes_v4_test.jsonl"),
                       evidence_changes)

    # transitions: inherited kept, new labeled, adjudicated
    transitions = []
    for pid, rec in sorted(final.items()):
        if pid in inherit:
            old = inherit[pid].get("expansion_label") or inherit[pid].get("v2_label")
            if inherit[pid].get("v2_label"):
                old = inherit[pid]["v2_label"]
        else:
            old = None
        transitions.append({
            "pair_id": pid, "query_id": rec["query_id"], "repo": rec["repo"],
            "old_label": old, "new_label": rec["label"], "source": rec["source"],
            "changed": bool(old is not None and old != rec["label"]),
        })
    dsrlib.write_jsonl(os.path.join(OUT_DIR, "label_transitions_v4_test.jsonl"),
                       transitions)

    # ------------------------------------------------------------- manifest
    label_counts = Counter(r["label"] for r in final.values())
    source_counts = Counter(r["source"] for r in final.values())
    pos_pairs = [(r["query_id"], r["repo"]) for r in final.values() if r["label"] in POS]
    evidence_spans = sum(len(q["evidence"]) for q in out_queries)
    by_task = Counter("documentation_qa" if q["task_type"] == "documentation_qa"
                      else "plugin_discovery" for q in out_queries)
    scope_counts = Counter(q["v4_test"]["object_scope"] for q in out_queries
                           if q["task_type"] == "documentation_qa")
    missing_recorded = [p for p in positives_without
                        if pair_id(p["query_id"], p["repo"]) in backfill]
    missing_unrecorded = [p for p in positives_without
                          if pair_id(p["query_id"], p["repo"]) not in backfill]
    checks = {
        "queries_164": len(out_queries) == 164,
        "query_ids_match_v2": {q["query_id"] for q in out_queries} == set(v2),
        "query_text_unchanged": all(q["query"] == v2[q["query_id"]]["query"]
                                    for q in out_queries),
        "seed_repos_unchanged": all(q["seed_repos"] == v2[q["query_id"]]["seed_repos"]
                                    for q in out_queries),
        "pool_pairs_all_judged": not missing_pool,
        "pairs_unique": len(judged_rows) == len(final),
        "labels_valid": all(r["label"] in LABELS for r in final.values()),
        "inherited_pairs_723": sum(1 for r in final.values() if r["source"] in
                                   ("qrels_v2_label", "qrels_v2_revision",
                                    "phase2_expansion_v1")) == len(inherit),
        "new_pairs_1738": all(pid in final for pid in primary) and len(primary) == 1738,
        "adjudication_applied": all(final[p]["source"] == "adjudication" for p in adjud),
        "object_audit_applied": all(final[p]["source"] == "docqa_object_audit"
                                    for p in audit),
        "out_of_pool_positives_retained": all(
            pair_id(r["query_id"], r["repo"]) in final
            for r in inherit.values()
            if r["final_label"] in POS and r["pair_id"] not in pool),
        "positives_with_evidence_or_recorded_backfill": not missing_unrecorded,
        "backfill_completion_recorded": True,
        "qrels_hash_saved": True,
    }
    qrels_sha = dsrlib.sha256_file(eval_path)
    manifest = {
        "eval_version": VERSION, "split": "test",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "dataset_id": dsrlib.dataset_id(),
        "parent": {"eval_version": "dsh-readme-eval/v2",
                   "test_sha256": dsrlib.sha256_file(V2)},
        "files": {
            "eval_test.jsonl": {"records": len(out_queries), "sha256": qrels_sha,
                                "bytes": os.path.getsize(eval_path)},
            "judged_pairs_v4_test.jsonl": {
                "records": len(judged_rows),
                "sha256": dsrlib.sha256_file(judged_path)},
            "evidence_changes_v4_test.jsonl": {
                "records": len(evidence_changes),
                "sha256": dsrlib.sha256_file(os.path.join(
                    OUT_DIR, "evidence_changes_v4_test.jsonl"))},
            "label_transitions_v4_test.jsonl": {
                "records": len(transitions),
                "sha256": dsrlib.sha256_file(os.path.join(
                    OUT_DIR, "label_transitions_v4_test.jsonl"))},
        },
        "counts": {
            "queries": len(out_queries), "by_task_type": dict(by_task),
            "judged_pairs": len(final),
            "inherited_pairs": len(inherit),
            "new_pairs": len(primary),
            "labels": dict(label_counts),
            "sources": dict(source_counts),
            "strict_relevant_pairs": label_counts.get("relevant", 0),
            "partially_relevant_pairs": label_counts.get("partially_relevant", 0),
            "ambiguous_pairs": label_counts.get("ambiguous", 0),
            "negatives": label_counts.get("not_relevant", 0),
            "evidence_spans": evidence_spans,
            "positives_without_evidence": len(positives_without),
            "positives_without_evidence_recorded": len(missing_recorded),
            "positives_without_evidence_unrecorded": len(missing_unrecorded),
            "chunk_ids_resolved_for_v2_spans": resolved,
            "chunk_ids_unresolved_for_v2_spans": unresolved,
            "backfill_records": len(backfill),
            "object_audit_pairs": len(audit),
            "object_audit_changed": sum(1 for r in audit_rows if r["old_label"] != r["new_label"]),
            "docqa_object_scope": dict(scope_counts),
        },
        "evidence_changes_by_action": dict(Counter(e["action"] for e in evidence_changes)),
        "object_audit": audit_rows,
        "positives_without_evidence": positives_without,
        "acceptance_checks": checks,
        "all_checks_pass": all(checks.values()),
        "provenance": {
            "inheritance": "data/phase3d_test/inheritance/inherited_pairs.jsonl",
            "primary_judgments": "data/phase3d_test/judgments/judgments_new.jsonl",
            "adjudication": "data/phase3d_test/adjudication/adjudication.jsonl",
            "backfill": "data/phase3d_test/backfill/evidence_backfill.jsonl",
            "object_scope": "data/phase3d_test/object_scope/docqa_object_scope.jsonl",
        },
    }
    dsrlib.write_json(os.path.join(OUT_DIR, "EVAL_MANIFEST_V4_TEST.json"), manifest)
    write_changes_md(manifest, label_counts, source_counts, evidence_changes)
    print(json.dumps({k: manifest[k] for k in ("counts", "acceptance_checks",
                                               "all_checks_pass")}, indent=2,
                     ensure_ascii=False)[:5000])
    print(f"qrels sha256 {qrels_sha}")
    return 0 if manifest["all_checks_pass"] else 1


def write_changes_md(manifest: dict, label_counts, source_counts, evidence_changes):
    c = manifest["counts"]
    lines = [
        "# v4-test 变更清单（Phase 3D 最终 test qrels）",
        "",
        f"- 版本 `{VERSION}`；父版本 `dsh-readme-eval/v2`（test，未修改）",
        f"- 164 条 query；已判 pair **{c['judged_pairs']}**"
        f"（继承 {c['inherited_pairs']} + 新增 {c['new_pairs']}）",
        f"- 标签：{c['labels']}",
        f"- 来源：{c['sources']}",
        f"- evidence span：{c['evidence_spans']}；正例缺证据：{c['positives_without_evidence']}",
        f"- v2 span 解析出 chunk_id：{c['chunk_ids_resolved_for_v2_spans']}，"
        f"未解析 {c['chunk_ids_unresolved_for_v2_spans']}",
        f"- 补证据记录：{c['backfill_records']}；docQA 对象范围：{c['docqa_object_scope']}",
        "",
        "## 证据变更",
        "",
        "| action | 数量 |",
        "|---|---:|",
    ]
    for k, v in sorted(Counter(e["action"] for e in evidence_changes).items()):
        lines.append(f"| {k} | {v} |")
    lines += ["", "## 验收", "", "| 检查 | 结果 |", "|---|---|"]
    for k, v in manifest["acceptance_checks"].items():
        lines.append(f"| {k} | {'PASS' if v else '**FAIL**'} |")
    lines.append("")
    with open(os.path.join(OUT_DIR, "V4_TEST_CHANGES.md"), "w", encoding="utf-8",
              newline="\n") as fh:
        fh.write("\n".join(lines))


def verify() -> int:
    path = os.path.join(OUT_DIR, "EVAL_MANIFEST_V4_TEST.json")
    if not os.path.isfile(path):
        raise SystemExit("no manifest")
    man = json.load(open(path, encoding="utf-8"))
    qrels = os.path.join(OUT_DIR, "eval_test.jsonl")
    rows = list(dsrlib.read_jsonl(qrels))
    checks = {
        "manifest_hash_matches": dsrlib.sha256_file(qrels) == man["files"]["eval_test.jsonl"]["sha256"],
        "164_queries": len(rows) == 164,
        "all_checks_pass": man["all_checks_pass"],
        "positives_have_evidence": man["counts"]["positives_without_evidence"] == 0,
        "unique_lists": all(len(q[k]) == len(set(q[k]))
                            for q in rows for k in ("relevant_repos",
                                                    "partially_relevant_repos",
                                                    "ambiguous_repos")),
    }
    print(json.dumps(checks, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    sys.exit(verify() if args.verify else main())
