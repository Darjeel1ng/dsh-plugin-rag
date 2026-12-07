#!/usr/bin/env python3
"""Collect every Phase 3A artifact with a hash into one delivery manifest.

    python scripts/make_phase3a_manifest.py
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402

SCRIPT_GLOBS = [
    "scripts/denselib.py",
    "scripts/dense_metrics.py",
    "scripts/build_dense_index.py",
    "scripts/benchmark_dense.py",
    "scripts/evaluate_dense.py",
    "scripts/compare_systems.py",
    "scripts/enrich_queries.py",
    "scripts/smoke_test_phase3a.py",
    "scripts/make_phase3a_manifest.py",
]

CONFIG_FILES = [
    "configs/dense_models.json",
    "configs/dense_experiments.json",
]

INPUT_ARTIFACTS = [
    "datasets/FROZEN_DATASET_MANIFEST.json",
    "data/processed/tier_a_corpus.jsonl",
    "data/eval_reviewed/v2/EVAL_MANIFEST_V2.json",
    "data/eval_reviewed/v2/eval_dev.jsonl",
    "data/eval_reviewed/v2/V2_CHANGES.md",
    "data/chunks/md_cap512.jsonl.gz",
    "data/chunks/md_cap512.stats.json",
    "data/work/index/md_cap512.npz",
    "data/work/index/md_cap512.meta.json",
]


def sha_or_none(path: str) -> dict:
    abs_path = os.path.join(dsrlib.ROOT, path)
    if not os.path.isfile(abs_path):
        return {"path": path, "exists": False}
    return {
        "path": path,
        "exists": True,
        "bytes": os.path.getsize(abs_path),
        "sha256": dsrlib.sha256_file(abs_path),
    }


def glob_results(pattern_dirs: list[str]) -> list[dict]:
    out = []
    for d in pattern_dirs:
        abs_dir = os.path.join(dsrlib.ROOT, d)
        if not os.path.isdir(abs_dir):
            continue
        for name in sorted(os.listdir(abs_dir)):
            p = os.path.join(abs_dir, name)
            if os.path.isfile(p):
                rel = os.path.relpath(p, dsrlib.ROOT).replace("\\", "/")
                out.append({"path": rel, "bytes": os.path.getsize(p),
                            "sha256": dsrlib.sha256_file(p)})
    return out


def main() -> int:
    frozen = dsrlib.load_frozen()
    with open(os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "EVAL_MANIFEST_V2.json"),
              "r", encoding="utf-8") as fh:
        eval_man = json.load(fh)

    torch = denselib.torch_backend()
    manifest = {
        "manifest_version": "phase3a-artifacts/v1",
        "phase": "Phase 3A - dense retrieval implementation and benchmark",
        "generated_at": __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
        "contracts": {
            "dataset_id": frozen["dataset_id"],
            "dataset_records": frozen["processed_corpus"]["records"],
            "eval_version": eval_man["eval_version"],
            "qrels_dev_sha256": eval_man["files"]["dev"]["sha256"],
            "qrels_test_sha256": eval_man["files"]["test"]["sha256"],
            "chunk_config": denselib.DEFAULT_CHUNK_CONFIG,
            "chunk_stream_sha256": denselib.chunk_stats()["chunk_stream_sha256"],
            "note": "test split was never retrieved in Phase 3A; only dev was used for "
                    "model selection, per configs/dense_experiments.json",
        },
        "environment": {
            "python": sys.version.split()[0],
            "numpy": __import__("numpy").__version__,
            "torch": torch.__version__,
            "torch_cuda": torch.version.cuda,
            "transformers": __import__("transformers").__version__,
            "device": denselib.describe_device(torch),
            "torch_build_note": "workspace-local CUDA build at .deps/torch_cu130; the "
                                "ambient interpreter ships torch+cpu",
        },
        "scripts": [sha_or_none(p) for p in SCRIPT_GLOBS],
        "configs": [sha_or_none(p) for p in CONFIG_FILES],
        "inputs": [sha_or_none(p) for p in INPUT_ARTIFACTS],
        "models": {},
        "results": glob_results(["results/phase3a", "data/dense"]),
        "reports": glob_results(["reports"]),
    }

    for key in denselib.model_keys(include_variants=True):
        spec = denselib.model_spec(key)
        entry = {
            "hf_id": spec["hf_id"],
            "revision": spec["revision"],
            "params_m": spec["params_m"],
            "embedding_dim": spec["embedding_dim"],
            "max_seq_length": spec["max_seq_length"],
            "native_max_seq_length": spec["native_max_seq_length"],
            "pooling": spec["pooling"],
            "normalize": spec["normalize"],
            "dtype": spec["dtype"],
            "query_prefix": spec.get("query_prefix", ""),
            "doc_prefix": spec.get("doc_prefix", ""),
            "license": spec["license"],
        }
        mpath = os.path.join(denselib.emb_dir(key), "manifest.json")
        if os.path.isfile(mpath):
            with open(mpath, "r", encoding="utf-8") as fh:
                em = json.load(fh)
            entry["embeddings"] = {
                "dir": f"data/dense/embeddings/{key}",
                "chunks": em["chunks"],
                "shards": em["shards"],
                "shard_size": em["shard_size"],
                "n_tokens": em["n_tokens"],
                "truncation": em["truncation"],
                "embedding_bytes_fp16": em["chunks"] * em["dim"] * 2,
                "timing": em["timing"],
                "gpu_peak": em["gpu_peak"],
                "chunk_stream_sha256": em["chunk_stream_sha256"],
            }
        npy, metap = denselib.index_paths(key)
        if os.path.isfile(npy) and os.path.isfile(metap):
            with open(metap, "r", encoding="utf-8") as fh:
                im = json.load(fh)
            entry["index"] = {
                "npy": os.path.relpath(npy, dsrlib.ROOT).replace("\\", "/"),
                "meta": os.path.relpath(metap, dsrlib.ROOT).replace("\\", "/"),
                "bytes": im["npy_bytes"],
                "sha256": im["npy_sha256"],
                "n_docs": im["n_docs"],
                "dim": im["dim"],
                "dtype": im["dtype"],
                "metric": im["metric"],
                "index_type": im["index_type"],
                "chunk_ids_sha256": im["chunk_ids_sha256"],
                "build_seconds": im["build"]["total_seconds"],
            }
        manifest["models"][key] = entry

    out = os.path.join(denselib.RESULTS_DIR, "PHASE3A_ARTIFACTS.json")
    dsrlib.write_json(out, manifest)
    print(f"wrote {out}")
    print(f"  models: {len(manifest['models'])}")
    print(f"  result files hashed: {len(manifest['results'])}")
    print(f"  reports hashed: {len(manifest['reports'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
