#!/usr/bin/env python3
"""Manifest for the audit deliverables (hashes + provenance + versions).

    python scripts/make_audit_manifest.py
    -> data/audit/AUDIT_MANIFEST.json
"""

from __future__ import annotations

import json
import os
import platform
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

DELIVERABLES = [
    "reports/EVAL_FULL_REVIEW.md",
    "data/audit/EVAL_FULL_REVIEW.jsonl",
    "reports/EVAL_AUDIT_REPORT.md",
    "reports/PHASE3_EVALUATION_PROTOCOL.md",
    "data/audit/EVAL_REVIEW_DECISIONS_TEMPLATE.csv",
    "reports/EVAL_DECISION_LIST.md",
    "data/audit/EVAL_DECISION_LIST.csv",
]

SUPPORTING = [
    "data/audit/EXPORT_INDEX.json",
    "data/audit/EXPORT_VERIFICATION.json",
    "data/audit/EVAL_REVIEW_DECISIONS_VALUES.json",
    "data/audit/EVAL_DECISION_LIST.json",
    "data/audit/quote_input/MANIFEST.json",
    "data/audit/quote_out/batch_01.jsonl",
    "data/audit/quote_out/batch_02.jsonl",
    "data/audit/quote_out/batch_03.jsonl",
    "results/audit_stats.json",
    "results/audit_findings.json",
    "data/audit/pooling_simulation.json",
    "data/audit/input/MANIFEST.json",
]

SCRIPTS = [
    "scripts/audit_stats.py",
    "scripts/build_audit_inputs.py",
    "scripts/merge_audit.py",
    "scripts/export_eval_review.py",
    "scripts/make_review_template.py",
    "scripts/apply_review_decisions.py",
    "scripts/build_decision_list.py",
    "scripts/build_quote_candidates.py",
    "scripts/make_audit_report.py",
    "scripts/make_audit_manifest.py",
    "scripts/verify_audit_exports.py",
]


def entry(rel: str) -> dict:
    full = os.path.join(dsrlib.ROOT, rel.replace("/", os.sep))
    if not os.path.isfile(full):
        return {"path": rel, "exists": False}
    return {"path": rel, "exists": True, "bytes": os.path.getsize(full),
            "sha256": dsrlib.sha256_file(full)}


def main() -> int:
    frozen = dsrlib.load_frozen()
    eval_manifest = json.load(open(os.path.join(dsrlib.EVAL, "EVAL_DATASET_MANIFEST.json"),
                                   encoding="utf-8"))
    index = json.load(open(os.path.join(dsrlib.DATA, "audit", "EXPORT_INDEX.json"),
                           encoding="utf-8"))
    verification = json.load(open(os.path.join(dsrlib.DATA, "audit", "EXPORT_VERIFICATION.json"),
                                  encoding="utf-8"))

    out = {
        "manifest_version": "dsh-readme-audit/v1",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": {
            "dataset_id": frozen["dataset_id"],
            "corpus_records": frozen["processed_corpus"]["records"],
            "corpus_sha256": frozen["processed_corpus"]["sha256"],
            "frozen_manifest_sha256": dsrlib.sha256_file(dsrlib.FROZEN_MANIFEST),
            "eval_version": eval_manifest.get("eval_version"),
            "eval_manifest": "data/eval/EVAL_DATASET_MANIFEST.json",
            "eval_manifest_sha256": dsrlib.sha256_file(
                os.path.join(dsrlib.EVAL, "EVAL_DATASET_MANIFEST.json")),
            "eval_dev_sha256": eval_manifest["files"]["dev"]["sha256"],
            "eval_test_sha256": eval_manifest["protocol"]["test_sha256"],
        },
        "counts": {
            "queries": index["queries"],
            "dev": index["splits"].get("dev"),
            "test": index["splits"].get("test"),
            "flagged_queries": index["flagged_queries"],
            "needs_human": index["needs_human"],
            "multi_relevant": index["multi_relevant_queries"],
            "with_ambiguous": index["queries_with_ambiguous"],
        },
        "verification": {
            "checks_passed": verification["checks_passed"],
            "checks_total": verification["checks_total"],
            "failed": verification["failed"],
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": __import__("numpy").__version__,
        },
        "deliverables": [entry(p) for p in DELIVERABLES],
        "supporting": [entry(p) for p in SUPPORTING],
        "scripts": [entry(p) for p in SCRIPTS],
        "note": ("Audit is read-only over the frozen Phase 2 evaluation set. No qrel, query, "
                 "split, corpus, chunk or BM25 artifact was modified. All flags are "
                 "recommendations pending human confirmation."),
    }
    dsrlib.write_json(os.path.join(dsrlib.DATA, "audit", "AUDIT_MANIFEST.json"), out)

    print(f"dataset_id : {out['source']['dataset_id']}")
    print(f"queries    : {out['counts']['queries']} (dev {out['counts']['dev']} / "
          f"test {out['counts']['test']})")
    print(f"verification: {out['verification']['checks_passed']}/"
          f"{out['verification']['checks_total']}")
    for group in ("deliverables", "supporting"):
        for e in out[group]:
            if e.get("exists"):
                print(f"  {e['sha256'][:12]}  {e['bytes']:>10,}  {e['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
