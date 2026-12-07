#!/usr/bin/env python3
"""Collect every Phase 2 artifact with its SHA-256 and environment versions.

    python scripts/collect_artifacts.py
    -> results/PHASE2_ARTIFACTS.json
"""

from __future__ import annotations

import json
import os
import platform
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

GROUPS = {
    "dataset": [
        "datasets/FROZEN_DATASET_MANIFEST.json",
        "data/processed/tier_a_corpus.jsonl",
        "data/processed/tier_a_manifest.jsonl",
        "data/holdout/excluded_corpus.jsonl",
    ],
    "eval": [
        "data/eval/candidates.jsonl",
        "data/eval/eval_dev.jsonl",
        "data/eval/eval_test.jsonl",
        "data/eval/EVAL_DATASET_MANIFEST.json",
    ],
    "chunks": [
        "data/chunks/fixed_w256_o64.jsonl.gz",
        "data/chunks/fixed_w512_o64.jsonl.gz",
        "data/chunks/md_cap512.jsonl.gz",
        "data/chunks/md_cap1024.jsonl.gz",
        "data/chunks/CHUNKS_SUMMARY.json",
    ],
    "results": [
        "results/sweep_dev.json",
        "results/sweep_bm25_dev.json",
        "results/bm25_test_results.json",
        "results/bm25_test_per_query.jsonl",
        "results/error_analysis_test.json",
    ],
}


def main() -> int:
    frozen = dsrlib.load_frozen()
    out = {
        "dataset_id": frozen["dataset_id"],
        "dataset_records": frozen["processed_corpus"]["records"],
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "artifacts": {},
    }
    for name, mod in (("numpy", "numpy"), ("tiktoken", "tiktoken"), ("scipy", "scipy")):
        try:
            m = __import__(mod)
            out["environment"][name] = getattr(m, "__version__", "unknown")
        except Exception:
            out["environment"][name] = "missing"

    for group, paths in GROUPS.items():
        out["artifacts"][group] = []
        for rel in paths:
            full = os.path.join(dsrlib.ROOT, rel.replace("/", os.sep))
            if not os.path.isfile(full):
                out["artifacts"][group].append({"path": rel, "exists": False})
                continue
            out["artifacts"][group].append({
                "path": rel,
                "exists": True,
                "bytes": os.path.getsize(full),
                "sha256": dsrlib.sha256_file(full),
            })

    # chunk-stream hashes come from the diagnostics files
    for cfg in ("fixed_w256_o64", "fixed_w512_o64", "md_cap512", "md_cap1024"):
        p = os.path.join(dsrlib.CHUNKS, f"{cfg}.stats.json")
        if os.path.isfile(p):
            with open(p, "r", encoding="utf-8") as fh:
                st = json.load(fh)
            out.setdefault("chunk_configs", {})[cfg] = {
                "total_chunks": st["total_chunks"],
                "chunk_stream_sha256": st["chunk_stream_sha256"],
                "strategy": st["strategy"],
                "params": st["params"],
                "tokenizer": st["tokenizer"],
            }

    dsrlib.write_json(os.path.join(dsrlib.RESULTS, "PHASE2_ARTIFACTS.json"), out)

    total = sum(1 for g in out["artifacts"].values() for a in g if a.get("exists"))
    print(f"collected {total} artifacts across {len(GROUPS)} groups")
    for group, items in out["artifacts"].items():
        for a in items:
            if a.get("exists"):
                print(f"  {a['sha256'][:12]}  {a['bytes']:>12,}  {a['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
