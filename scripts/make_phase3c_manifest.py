#!/usr/bin/env python3
"""Collect every Phase 3C artifact with a hash into one delivery manifest.

    python scripts/make_phase3c_manifest.py
    python scripts/make_phase3c_manifest.py --verify
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402

PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
OUT = os.path.join(PHASE3C, "PHASE3C_ARTIFACTS.json")

SCRIPTS = [
    "scripts/dense_metrics.py", "scripts/evidence_eval.py", "scripts/content_store.py",
    "scripts/phase3c_judging.py", "scripts/phase3c_recheck.py", "scripts/phase3c_build_v3.py",
    "scripts/phase3c_evaluate.py", "scripts/phase3c_analyze.py",
    "scripts/bench_query_entry.py", "scripts/make_phase3c_tables.py",
    "scripts/smoke_test_phase3c.py", "scripts/make_phase3c_manifest.py",
    "scripts/judgments.py", "scripts/hybridlib.py", "scripts/query_hybrid.py",
]
CONFIGS = ["configs/phase3c_judging.json", "configs/phase3c_judge_prompt.md",
           "configs/hybrid_experiments.json"]
INPUTS = [
    "data/eval_reviewed/v2/eval_dev.jsonl",
    "data/chunks/md_cap512.jsonl.gz",
    "data/work/index/md_cap512.npz",
    "data/dense/index/qwen3_emb_06b_hctx.npy",
    "results/phase3b/phase3c_pool_dev_v1.jsonl",
    "results/phase3b/HYBRID_SELECTION.json",
]


def sha(path: str) -> dict:
    p = os.path.join(dsrlib.ROOT, path)
    if not os.path.isfile(p):
        return {"path": path, "exists": False}
    return {"path": path, "exists": True, "bytes": os.path.getsize(p),
            "sha256": dsrlib.sha256_file(p)}


def files(pattern: str) -> list[dict]:
    out = []
    for p in sorted(glob.glob(pattern)):
        if os.path.isfile(p):
            out.append({"path": os.path.relpath(p, dsrlib.ROOT).replace("\\", "/"),
                        "bytes": os.path.getsize(p), "sha256": dsrlib.sha256_file(p)})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()

    v3man = os.path.join(V3_DIR, "EVAL_MANIFEST_V3.json")
    v3 = {}
    if os.path.isfile(v3man):
        with open(v3man, "r", encoding="utf-8") as fh:
            v3 = json.load(fh)

    payload = {
        "manifest_version": "phase3c-artifacts/v1",
        "phase": "Phase 3C - dev blind judging, v3-dev qrels, re-evaluation",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "contracts": {
            "dataset_id": dsrlib.dataset_id(),
            "split": "dev",
            "queries": 171,
            "parent_qrels": "dsh-readme-eval/v2 (unchanged)",
            "new_qrels": "dsh-readme-eval/v3",
            "v3_dev_sha256": (v3.get("files", {}).get("eval_dev.jsonl", {}) or {}).get("sha256"),
            "hybrid_selection": "results/phase3b/HYBRID_SELECTION.json (rrf_k=10, w_bm25=1.5)",
            "test_policy": "test split never retrieved in Phase 3C",
        },
        "counts": {
            "pool_pairs": 2493,
            "new_pairs_judged": 1789,
            "new_labels_final": v3.get("counts", {}).get("new_judgments_by_label"),
            "v3_strict_relevant_pairs": v3.get("counts", {}).get("strict_relevant_pairs"),
            "v3_judged_pairs": v3.get("counts", {}).get("judged_pairs_total"),
            "v3_evidence_spans": v3.get("counts", {}).get("evidence_spans_total"),
            "double_judged": 179,
            "adjudicated": 37,
            "evidence_backfilled": 95,
        },
        "judge": {
            "provider": "deepseek-official",
            "model": "deepseek-flash",
            "batches": 75,
            "cards_per_batch": 24,
            "prompt": "configs/phase3c_judge_prompt.md",
            "rubric": "configs/phase3c_judging.json",
            "human_review": "none — all judgments are machine judgments",
        },
        "scripts": [sha(p) for p in SCRIPTS],
        "configs": [sha(p) for p in CONFIGS],
        "inputs": [sha(p) for p in INPUTS],
        "v3_qrels": files(os.path.join(V3_DIR, "*")),
        "blind_cards": files(os.path.join(PHASE3C, "blind_cards_dev_v1.jsonl")),
        "judgments": files(os.path.join(dsrlib.DATA, "phase3c", "out", "*.jsonl"))[:3]
        + [sha("results/phase3c/judgments_new.jsonl"),
           sha("results/phase3c/recheck.jsonl"),
           sha("results/phase3c/adjudication.jsonl"),
           sha("results/phase3c/evidence_backfill.jsonl"),
           sha("results/phase3c/judge_agreement.json")],
        "results": files(os.path.join(PHASE3C, "*")),
        "reports": files(os.path.join(dsrlib.ROOT, "reports", "PHASE3C_REPORT.md")),
    }
    payload["results"] = [r for r in payload["results"]
                          if not r["path"].endswith("PHASE3C_ARTIFACTS.json")]

    if args.verify:
        if not os.path.isfile(OUT):
            print(f"no manifest at {OUT}")
            return 2
        with open(OUT, "r", encoding="utf-8") as fh:
            old = json.load(fh)
        same = old["contracts"]["v3_dev_sha256"] == payload["contracts"]["v3_dev_sha256"]
        print(f"v3 dev sha unchanged: {same}")
        return 0 if same else 1

    dsrlib.write_json(OUT, payload)
    print(f"wrote {OUT}")
    print(f"  scripts {len(payload['scripts'])}, configs {len(payload['configs'])}, "
          f"inputs {len(payload['inputs'])}, v3 files {len(payload['v3_qrels'])}, "
          f"results {len(payload['results'])}")
    print(f"  new pairs judged {payload['counts']['new_pairs_judged']}, "
          f"v3 strict relevant {payload['counts']['v3_strict_relevant_pairs']}, "
          f"v3 judged pairs {payload['counts']['v3_judged_pairs']}")
    print(f"  v3 dev sha256 {payload['contracts']['v3_dev_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
