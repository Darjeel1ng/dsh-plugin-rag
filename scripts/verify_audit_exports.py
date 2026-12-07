#!/usr/bin/env python3
"""Independent verification of the audit deliverables.

Re-derives everything from the frozen eval files instead of trusting the export
script's own bookkeeping:

  * EVAL_FULL_REVIEW.jsonl  -> 335 unique ids, labels/text verbatim
  * EVAL_FULL_REVIEW.md     -> every query appears exactly once as a heading
  * decisions template CSV  -> 335 query rows, 502 relevant rows, 151 ambiguous rows
  * original eval files     -> sha256 unchanged vs EVAL_DATASET_MANIFEST
  * frozen corpus           -> sha256 unchanged vs FROZEN_DATASET_MANIFEST

    python scripts/verify_audit_exports.py
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

HEADING_RE = re.compile(r"^### \d+\. `(q-[^`]+)`", re.MULTILINE)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jsonl", default=os.path.join(dsrlib.DATA, "audit", "EVAL_FULL_REVIEW.jsonl"))
    ap.add_argument("--md", default=os.path.join(dsrlib.REPORTS, "EVAL_FULL_REVIEW.md"))
    ap.add_argument("--csv", default=os.path.join(dsrlib.DATA, "audit",
                                                  "EVAL_REVIEW_DECISIONS_TEMPLATE.csv"))
    ap.add_argument("--out", default=os.path.join(dsrlib.DATA, "audit", "EXPORT_VERIFICATION.json"))
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()  # also verifies corpus hash + record count
    eval_manifest = json.load(open(os.path.join(dsrlib.EVAL, "EVAL_DATASET_MANIFEST.json"),
                                   encoding="utf-8"))

    dev = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl")))
    test = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))
    original = {q["query_id"]: q for q in dev + test}

    checks: dict[str, bool] = {}
    details: dict[str, object] = {}

    # ---------------------------------------------------------------- jsonl
    rows = list(dsrlib.read_jsonl(args.jsonl))
    ids = [r["query_id"] for r in rows]
    checks["jsonl_count_335"] = len(rows) == 335
    checks["jsonl_ids_unique"] = len(ids) == len(set(ids))
    checks["jsonl_ids_match_original"] = set(ids) == set(original)
    checks["jsonl_dev_171"] = sum(1 for r in rows if r["split"] == "dev") == 171
    checks["jsonl_test_164"] = sum(1 for r in rows if r["split"] == "test") == 164

    mismatched = []
    for r in rows:
        o = original.get(r["query_id"])
        if o is None:
            mismatched.append((r["query_id"], "missing in original"))
            continue
        for field in ("query", "split", "task_type", "subtype", "difficulty", "specificity",
                      "generation_role", "seed_repos", "relevant_repos", "ambiguous_repos",
                      "evidence", "validation_status"):
            if r.get(field) != o.get(field):
                mismatched.append((r["query_id"], field))
    checks["jsonl_labels_and_text_verbatim"] = not mismatched
    details["jsonl_mismatches"] = mismatched[:10]
    details["jsonl_sha256"] = dsrlib.sha256_file(args.jsonl)

    # ---------------------------------------------------------------- markdown
    with open(args.md, "r", encoding="utf-8") as fh:
        md = fh.read()
    headings = HEADING_RE.findall(md)
    checks["md_has_335_headings"] = len(headings) == 335
    checks["md_ids_unique"] = len(headings) == len(set(headings))
    checks["md_ids_match_original"] = set(headings) == set(original)
    details["md_heading_count"] = len(headings)
    details["md_sha256"] = dsrlib.sha256_file(args.md)
    details["md_bytes"] = os.path.getsize(args.md)

    # ---------------------------------------------------------------- csv
    with open(args.csv, "r", encoding="utf-8") as fh:
        csv_rows = list(csv.DictReader(fh))
    q_rows = [r for r in csv_rows if r["row_type"] == "query"]
    rel_rows = [r for r in csv_rows if r["row_type"] == "relevant_repo"]
    amb_rows = [r for r in csv_rows if r["row_type"] == "ambiguous_repo"]
    checks["csv_query_rows_335"] = len(q_rows) == 335
    checks["csv_relevant_rows_502"] = len(rel_rows) == 502
    checks["csv_ambiguous_rows_151"] = len(amb_rows) == 151
    checks["csv_query_ids_valid"] = all(r["query_id"] in original for r in q_rows)
    checks["csv_repo_rows_valid"] = all(
        r["repo_id"] in original[r["query_id"]]["relevant_repos"] for r in rel_rows)
    checks["csv_review_ids_unique"] = len({r["review_id"] for r in csv_rows}) == len(csv_rows)
    details["csv_rows"] = len(csv_rows)
    details["csv_sha256"] = dsrlib.sha256_file(args.csv)

    # ---------------------------------------------------------------- originals untouched
    recorded_test = eval_manifest["protocol"]["test_sha256"]
    recorded_dev = eval_manifest["files"]["dev"]["sha256"]
    checks["original_dev_unchanged"] = dsrlib.sha256_file(
        os.path.join(dsrlib.EVAL, "eval_dev.jsonl")) == recorded_dev
    checks["original_test_unchanged"] = dsrlib.sha256_file(
        os.path.join(dsrlib.EVAL, "eval_test.jsonl")) == recorded_test
    checks["frozen_corpus_unchanged"] = (
        dsrlib.sha256_file(dsrlib.CORPUS) == frozen["processed_corpus"]["sha256"])
    checks["dataset_id_matches"] = frozen["dataset_id"] == eval_manifest["dataset_id"]

    failed = [k for k, v in checks.items() if not v]
    out = {
        "checks": checks,
        "checks_passed": len(checks) - len(failed),
        "checks_total": len(checks),
        "failed": failed,
        "details": details,
        "dataset_id": frozen["dataset_id"],
        "eval_version": eval_manifest.get("eval_version"),
    }
    dsrlib.write_json(args.out, out)

    for k, v in checks.items():
        print(f"[{'PASS' if v else 'FAIL'}] {k}")
    print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")
    if failed:
        print(f"FAILED: {failed}", file=sys.stderr)
        return 2
    print("RESULT: OK — exports match the frozen evaluation set")
    return 0


if __name__ == "__main__":
    sys.exit(main())
