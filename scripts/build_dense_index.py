#!/usr/bin/env python3
"""Build (or resume) the dense embedding shards and the persistent vector index.

    python scripts/build_dense_index.py --all
    python scripts/build_dense_index.py --model bge_m3 --batch-size 64
    python scripts/build_dense_index.py --model bge_m3 --verify-only
    python scripts/build_dense_index.py --model bge_m3 --limit 5000   # smoke run

The run is resumable at shard granularity: interrupting it and running the same
command again only embeds the shards that are missing or fail their hash check.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402


def verify_embeddings(key: str, config: str, deep: bool = True) -> dict:
    """Independent integrity check of a completed embedding set + index."""
    target = denselib.emb_dir(key)
    mpath = os.path.join(target, "manifest.json")
    checks, failures = {}, []

    def check(name, ok, detail=None):
        checks[name] = {"ok": bool(ok), "detail": detail}
        if not ok:
            failures.append(name)

    check("manifest_exists", os.path.isfile(mpath))
    if not os.path.isfile(mpath):
        return {"model_key": key, "ok": False, "checks": checks, "failures": failures}
    with open(mpath, "r", encoding="utf-8") as fh:
        em = json.load(fh)

    stats = denselib.chunk_stats(config)
    check("dataset_id_matches", em["dataset_id"] == dsrlib.dataset_id(), em["dataset_id"])
    check("chunk_stream_matches", em["chunk_stream_sha256"] == stats["chunk_stream_sha256"],
          em["chunk_stream_sha256"][:16])
    check("chunk_file_matches", em["chunk_file_sha256"] == stats["file_sha256"])

    dim = int(em["dim"])
    n_expected = int(stats["total_chunks"]) if not em.get("partial") else int(em["chunks"])
    shard_files_ok = all(
        os.path.isfile(os.path.join(target, f"shard_{i:05d}.npy"))
        and os.path.isfile(os.path.join(target, f"shard_{i:05d}.json"))
        for i in range(em["shards"])
    )
    check("all_shards_present", shard_files_ok, f"{em['shards']} shards")
    check("chunk_count_matches_stats", em["chunks"] == n_expected,
          f"{em['chunks']} vs {n_expected}")

    # rebuild the expected chunk-id sequence and compare hashes shard by shard
    ids = [r["chunk_id"] for r in denselib.iter_chunks(config)]
    check("chunk_id_count", len(ids) == em["chunks"], f"{len(ids)} vs {em['chunks']}")

    if deep and shard_files_ok and len(ids) == em["chunks"]:
        mat = denselib.load_shards(key, em)
        check("matrix_shape", mat.shape == (em["chunks"], dim), str(mat.shape))
        check("matrix_dtype", mat.dtype == np.float16, str(mat.dtype))

        # NaN / Inf over the whole matrix, in slices so peak RAM stays low
        bad = 0
        norms_min, norms_max = 1.0, 1.0
        for i in range(0, mat.shape[0], 20000):
            blk = mat[i:i + 20000].astype(np.float32)
            bad += int((~np.isfinite(blk)).sum())
            n = np.linalg.norm(blk, axis=1)
            if em.get("normalize", True):
                norms_min = min(norms_min, float(n.min()))
                norms_max = max(norms_max, float(n.max()))
        check("finite_values", bad == 0, f"{bad} non-finite entries")
        if em.get("normalize", True):
            check("unit_norms", abs(norms_min - 1) < 5e-3 and abs(norms_max - 1) < 5e-3,
                  f"[{norms_min:.6f}, {norms_max:.6f}]")

        # shard boundary alignment: shard i must start at chunk index i*shard_size
        ok_bounds = True
        pos = 0
        for i in range(em["shards"]):
            with open(os.path.join(target, f"shard_{i:05d}.json"), "r", encoding="utf-8") as fh:
                sm = json.load(fh)
            if sm["first_chunk_id"] != ids[pos] or sm["last_chunk_id"] != ids[pos + sm["n"] - 1]:
                ok_bounds = False
            pos += sm["n"]
        check("shard_order_matches_chunk_stream", ok_bounds and pos == em["chunks"], f"covered {pos}")

    npy, metap = denselib.index_paths(key)
    index_exists = os.path.isfile(npy) and os.path.isfile(metap)
    check("index_exists", index_exists)
    if index_exists:
        with open(metap, "r", encoding="utf-8") as fh:
            im = json.load(fh)
        check("index_rows_match", im["n_docs"] == em["chunks"], f"{im['n_docs']} vs {em['chunks']}")
        check("index_dim_matches", im["dim"] == dim)
        check("index_revision_matches", im["revision"] == em["revision"], im["revision"][:12])
        check("index_dataset_id_matches", im["dataset_id"] == dsrlib.dataset_id())
        check("index_chunk_ids_match", im["chunk_ids_sha256"] == em["chunk_ids_sha256"] if "chunk_ids_sha256" in em else True)
        if deep:
            check("index_sha256", denselib._sha256_file(npy) == im["npy_sha256"], im["npy_sha256"][:16])

    return {
        "model_key": key,
        "ok": not failures,
        "checks": checks,
        "failures": failures,
        "chunks": em["chunks"],
        "dim": dim,
        "truncation": em["truncation"],
        "verified_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", action="append", default=None,
                    help="model key (repeatable); omit with --all")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--config", default=denselib.DEFAULT_CHUNK_CONFIG)
    ap.add_argument("--shard-size", type=int, default=5000)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--device", default=None)
    ap.add_argument("--dtype", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--index-only", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()

    dsrlib.load_frozen()
    exp = denselib.experiments()
    keys = denselib.model_keys(include_variants=True) if args.all else (args.model or [])
    if not keys:
        ap.error("pass --model <key> (repeatable) or --all")

    dsrlib.ensure_dir(denselib.EMB_DIR)
    dsrlib.ensure_dir(denselib.INDEX_DIR)
    report = {"created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "chunk_config": args.config, "limit": args.limit,
              "device": denselib.describe_device(),
              "models": {}}

    for key in keys:
        print(f"\n=== {key} ===", flush=True)
        t0 = time.time()
        if args.verify_only:
            v = verify_embeddings(key, args.config)
            report["models"][key] = {"verify": v}
            print(f"  verify: {'PASS' if v['ok'] else 'FAIL ' + ','.join(v['failures'])}")
            continue

        if not args.index_only:
            em = denselib.embed_corpus(
                key, config=args.config, shard_size=args.shard_size,
                batch_size=args.batch_size, device=args.device, dtype=args.dtype,
                limit=args.limit, resume=not args.no_resume,
            )
        else:
            with open(os.path.join(denselib.emb_dir(key), "manifest.json"), "r",
                      encoding="utf-8") as fh:
                em = json.load(fh)

        im = denselib.build_index(key, config=args.config)
        v = verify_embeddings(key, args.config)
        report["models"][key] = {
            "embedding_manifest": {k: em[k] for k in
                                   ("chunks", "dim", "shards", "n_tokens", "truncation",
                                    "timing", "gpu_peak", "ram", "revision", "hf_id",
                                    "max_length", "pooling", "chunk_stream_sha256")},
            "index_meta": {k: im[k] for k in
                           ("n_docs", "dim", "npy_bytes", "npy_sha256", "build",
                            "revision", "index_type", "metric", "chunk_ids_sha256")},
            "verify": v,
            "wall_seconds": round(time.time() - t0, 1),
        }
        print(f"  verify: {'PASS' if v['ok'] else 'FAIL ' + ','.join(v['failures'])}")
        if v["failures"]:
            print(json.dumps(v["checks"], indent=2, ensure_ascii=False)[:2000])

    dsrlib.write_json(os.path.join(denselib.RESULTS_DIR, "dense_build_report.json"), report)
    print(f"\nwrote {os.path.join(denselib.RESULTS_DIR, 'dense_build_report.json')}")
    return 0 if all(v.get("verify", {}).get("ok", True) for v in report["models"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
