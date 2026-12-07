#!/usr/bin/env python3
"""Phase 3D — collect every artifact and hash into one manifest.

Run this last, after the report is final: the report hash is part of the
manifest. `scripts/verify_manifest.py` can re-check every entry afterwards.

    python scripts/make_phase3d_manifest.py
"""

from __future__ import annotations

import glob
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

OUT = os.path.join(dsrlib.RESULTS, "phase3d_test", "PHASE3D_ARTIFACTS.json")

SCRIPTS = [
    "scripts/phase3d_freeze.py", "scripts/phase3d_object_scope.py",
    "scripts/phase3d_calibrate.py", "scripts/phase3d_retrieve.py",
    "scripts/phase3d_inherit.py", "scripts/phase3d_pool.py",
    "scripts/phase3d_batches.py", "scripts/phase3d_tasks.py",
    "scripts/phase3d_ingest.py", "scripts/phase3d_recheck.py",
    "scripts/phase3d_backfill.py", "scripts/phase3d_build_qrels.py",
    "scripts/phase3d_evaluate.py", "scripts/phase3d_tables.py",
    "scripts/phase3d_recompute.py", "scripts/make_phase3d_manifest.py",
    "scripts/smoke_test_phase3d.py", "scripts/verify_manifest.py",
    "scripts/content_store.py",
    "scripts/phase3c_judging.py", "scripts/dense_metrics.py",
    "scripts/hybridlib.py", "scripts/hybrid_eval.py",
]
CONFIGS = ["configs/phase3d_test.json", "configs/phase3d_judge_prompt.md",
           "configs/hybrid_experiments.json", "results/phase3b/HYBRID_SELECTION.json"]


def entry(path: str) -> dict:
    p = os.path.join(dsrlib.ROOT, path)
    if not os.path.isfile(p):
        return {"path": path, "exists": False}
    return {"path": path, "exists": True, "bytes": os.path.getsize(p),
            "sha256": dsrlib.sha256_file(p)}


def glob_entries(pattern: str, limit: int | None = None) -> list[dict]:
    rows = []
    for p in sorted(glob.glob(os.path.join(dsrlib.ROOT, pattern))):
        if os.path.isfile(p):
            rows.append(entry(os.path.relpath(p, dsrlib.ROOT).replace("\\", "/")))
    return rows[:limit] if limit else rows


def main() -> int:
    dsrlib.load_frozen()
    eval_path = os.path.join(dsrlib.RESULTS, "phase3d_test", "phase3d_evaluation.json")
    ev = json.load(open(eval_path, encoding="utf-8"))
    man4 = json.load(open(os.path.join(dsrlib.DATA, "eval_reviewed", "v4_test",
                                       "EVAL_MANIFEST_V4_TEST.json"), encoding="utf-8"))
    freeze = json.load(open(os.path.join(dsrlib.RESULTS, "phase3d_test",
                                         "PROTOCOL_FREEZE.json"), encoding="utf-8"))
    pool = json.load(open(os.path.join(dsrlib.RESULTS, "phase3d_test", "pool",
                                       "phase3d_pool_manifest.json"), encoding="utf-8"))
    agreement_path = os.path.join(dsrlib.RESULTS, "phase3d_test", "recheck", "AGREEMENT.json")
    agreement = json.load(open(agreement_path, encoding="utf-8")) if os.path.isfile(
        agreement_path) else None

    payload = {
        "manifest_version": "phase3d-artifacts/v1",
        "phase": "Phase 3D - final test protocol, 164-query blind judging, unified re-evaluation",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "contracts": {
            "dataset_id": dsrlib.dataset_id(),
            "split": "test", "queries": 164,
            "qrels_version": man4["eval_version"],
            "qrels_sha256": man4["files"]["eval_test.jsonl"]["sha256"],
            "systems": "BM25 md_cap512 k1=2.0 b=0.75 max; dense qwen3_emb_06b_hctx; "
                       "hybrid RRF k=10 w_bm25=1.5 w_dense=1.0",
            "depth_rule": "discovery @10, docQA @5; overall = macro strict nDCG at task depth",
            "bootstrap": "10000 paired resamples, seed 20261205, 95% percentile CI",
            "prior_test_use": ev.get("note") or ("Phase 2 reported BM25 on the same test split "
                                                 "before Phase 3D"),
        },
        "freeze": {
            "frozen_at": freeze["frozen_at"],
            "protocol": freeze["artifacts"][0],
            "config": freeze["artifacts"][1],
            "all_checks_pass": freeze["all_checks_pass"],
        },
        "counts": {
            "queries": 164,
            "pooled_pairs": pool["totals"]["pooled_pairs"],
            "inherited_pairs": man4["counts"]["inherited_pairs"],
            "new_pairs": man4["counts"]["new_pairs"],
            "judged_pairs": man4["counts"]["judged_pairs"],
            "labels": man4["counts"]["labels"],
            "evidence_spans": man4["counts"]["evidence_spans"],
            "recheck_pairs": (agreement or {}).get("n"),
            "recheck_kappa": (agreement or {}).get("cohen_kappa"),
            "qrels_checks": man4["acceptance_checks"],
        },
        "protocol": [entry("reports/PHASE3D_PROTOCOL.md"), entry("configs/phase3d_test.json"),
                     entry("configs/phase3d_judge_prompt.md"),
                     entry("results/phase3d_test/PROTOCOL_DEVIATIONS.md")],
        "object_scope": glob_entries("data/phase3d_test/object_scope/*"),
        "calibration": [entry("data/phase3d_test/calibration/batch.json"),
                        entry("data/phase3d_test/calibration/out.jsonl"),
                        entry("results/phase3d_test/CALIBRATION.json")],
        "rankings": glob_entries("results/phase3d_test/rankings/*"),
        "pool": glob_entries("results/phase3d_test/pool/*"),
        "inheritance": glob_entries("data/phase3d_test/inheritance/*"),
        "batches": glob_entries("data/phase3d_test/batches/*", limit=200),
        "judgments": glob_entries("data/phase3d_test/judgments/*"),
        "recheck": glob_entries("data/phase3d_test/recheck/*") +
                   glob_entries("results/phase3d_test/recheck/*"),
        "adjudication": glob_entries("data/phase3d_test/adjudication/*"),
        "backfill": glob_entries("data/phase3d_test/backfill/*"),
        "qrels": glob_entries("data/eval_reviewed/v4_test/*"),
        "results": [e for e in glob_entries("results/phase3d_test/*.json*") if
                    not e["path"].endswith(("PHASE3D_ARTIFACTS.json",
                                            "PHASE3D_MANIFEST_VERIFICATION.json"))]
                   + glob_entries("results/phase3d_test/per_query_*.jsonl"),
        "scripts": [entry(p) for p in SCRIPTS],
        "configs": [entry(p) for p in CONFIGS],
        "reports": [entry("reports/PHASE3D_TEST_REPORT.md"), entry("README.md")],
    }
    dsrlib.write_json(OUT, payload)
    print(f"wrote {OUT}")
    print(f"  qrels {payload['contracts']['qrels_sha256']}")
    print(f"  judged pairs {payload['counts']['judged_pairs']}, "
          f"pool {payload['counts']['pooled_pairs']}, kappa {payload['counts']['recheck_kappa']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
