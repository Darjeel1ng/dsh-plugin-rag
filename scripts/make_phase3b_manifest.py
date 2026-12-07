#!/usr/bin/env python3
"""Collect every Phase 3B artifact with a hash into one delivery manifest.

    python scripts/make_phase3b_manifest.py
    python scripts/make_phase3b_manifest.py --verify
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402

SCRIPTS = [
    "scripts/judgments.py",
    "scripts/hybridlib.py",
    "scripts/hybrid_eval.py",
    "scripts/freeze_hybrid_config.py",
    "scripts/sweep_hybrid.py",
    "scripts/evaluate_hybrid.py",
    "scripts/query_hybrid.py",
    "scripts/bench_hybrid_latency.py",
    "scripts/build_phase3c_pool.py",
    "scripts/analyze_judgment_fix.py",
    "scripts/make_phase3b_tables.py",
    "scripts/smoke_test_phase3b.py",
    "scripts/make_phase3b_manifest.py",
]
CONFIGS = ["configs/hybrid_experiments.json"]
INPUTS = [
    "data/eval_reviewed/v2/eval_dev.jsonl",
    "data/eval_reviewed/v2/review_changeset_5ba0b5f58683.json",
    "data/chunks/md_cap512.jsonl.gz",
    "data/work/index/md_cap512.npz",
    "data/dense/index/qwen3_emb_06b_hctx.npy",
    "data/dense/index/qwen3_emb_06b_hctx.meta.json",
]
EXPAND_DIR = "data/eval/work/expand"


def sha_or_missing(path: str) -> dict:
    abs_path = os.path.join(dsrlib.ROOT, path)
    if not os.path.isfile(abs_path):
        return {"path": path, "exists": False}
    return {"path": path, "exists": True, "bytes": os.path.getsize(abs_path),
            "sha256": dsrlib.sha256_file(abs_path)}


def dir_files(rel_dir: str, pattern: str = "") -> list[dict]:
    abs_dir = os.path.join(dsrlib.ROOT, rel_dir)
    if not os.path.isdir(abs_dir):
        return []
    out = []
    for name in sorted(os.listdir(abs_dir)):
        if pattern and not name.startswith(pattern):
            continue
        p = os.path.join(abs_dir, name)
        if os.path.isfile(p):
            out.append({"path": os.path.relpath(p, dsrlib.ROOT).replace("\\", "/"),
                        "bytes": os.path.getsize(p), "sha256": dsrlib.sha256_file(p)})
    return out


def build() -> dict:
    cfg = hybridlib.load_config()
    merged = __import__("judgments").build_judged("dev")
    sel_path = hybridlib.SELECTION_PATH
    sel = None
    if os.path.isfile(sel_path):
        with open(sel_path, "r", encoding="utf-8") as fh:
            sel = json.load(fh)
    dev = denselib.describe_device(denselib.torch_backend())

    return {
        "manifest_version": "phase3b-artifacts/v1",
        "phase": "Phase 3B - hybrid retrieval, frozen RRF configuration, Phase 3C pool",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "contracts": {
            "dataset_id": dsrlib.dataset_id(),
            "chunk_config": cfg["inputs"]["chunk_config"],
            "chunk_stream_sha256": cfg["inputs"]["chunk_stream_sha256"],
            "qrels_version": cfg["protocol"]["qrels_version"],
            "qrels_dev_sha256": cfg["protocol"]["qrels_dev_sha256"],
            "bm25_index_sha256": cfg["inputs"]["bm25"]["index_sha256"],
            "dense_index_sha256": cfg["inputs"]["dense"]["index_sha256"],
            "dense_revision": cfg["inputs"]["dense"]["revision"],
            "judged_pairs_dev": merged["judged_pairs"],
            "test_policy": "test split never retrieved in Phase 3B",
        },
        "hybrid": {
            "config_path": "configs/hybrid_experiments.json",
            "config_sha256": hybridlib.config_sha256(),
            "selection": sel,
            "fusion": cfg["fusion"]["method"],
            "candidate_depth": cfg["retrieval"]["candidate_depth"],
            "final_depth": cfg["retrieval"]["final_depth"],
            "evidence_budget_chunks_per_repo": cfg["evidence"]["budget_chunks_per_repo"],
        },
        "environment": {
            "python": sys.version.split()[0],
            "numpy": __import__("numpy").__version__,
            "torch": dev.get("torch"),
            "torch_cuda": dev.get("torch_cuda_build"),
            "device": dev,
            "cpu_cores": os.cpu_count(),
        },
        "scripts": [sha_or_missing(p) for p in SCRIPTS],
        "configs": [sha_or_missing(p) for p in CONFIGS],
        "inputs": [sha_or_missing(p) for p in INPUTS],
        "historical_judgments": dir_files(EXPAND_DIR, "verdicts_"),
        "results": dir_files("results/phase3b"),
        "derived_data": dir_files("data/hybrid"),
        "reports": dir_files("reports", "PHASE3B") + dir_files("reports", "DENSE"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    out = os.path.join(hybridlib.RESULTS_DIR, "PHASE3B_ARTIFACTS.json")
    payload = build()

    if args.verify:
        if not os.path.isfile(out):
            print(f"no manifest at {out}")
            return 2
        with open(out, "r", encoding="utf-8") as fh:
            old = json.load(fh)
        same_cfg = old["hybrid"]["config_sha256"] == payload["hybrid"]["config_sha256"]
        same_sel = (old["hybrid"]["selection"] or {}).get("rrf_k") == \
                   (payload["hybrid"]["selection"] or {}).get("rrf_k")
        print(f"config sha unchanged: {same_cfg}")
        print(f"selection unchanged : {same_sel}")
        return 0 if (same_cfg and same_sel) else 1

    # the manifest cannot hash itself while writing it; record results first
    prior_manifest = os.path.join(hybridlib.RESULTS_DIR, "PHASE3B_ARTIFACTS.json")
    payload["results"] = [r for r in payload["results"]
                          if not r["path"].endswith("PHASE3B_ARTIFACTS.json")]
    dsrlib.write_json(out, payload)
    print(f"wrote {out}")
    print(f"  scripts hashed        : {len(payload['scripts'])}")
    print(f"  result files hashed   : {len(payload['results'])}")
    print(f"  historical verdicts   : {len(payload['historical_judgments'])}")
    print(f"  config sha256         : {payload['hybrid']['config_sha256']}")
    if payload["hybrid"]["selection"]:
        s = payload["hybrid"]["selection"]
        print(f"  frozen hybrid         : {s['label']} rrf_k={s['rrf_k']} {s['weights']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
