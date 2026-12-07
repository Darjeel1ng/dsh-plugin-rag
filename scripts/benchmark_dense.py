#!/usr/bin/env python3
"""Small-sample GPU benchmark for the dense embedding candidates.

Answers the question the full run depends on: on this RTX 5070, how fast is each
candidate, how much VRAM does it need, and how long would the full 239,037-chunk
corpus take?

    python scripts/benchmark_dense.py --sample 2048
    python scripts/benchmark_dense.py --models bge_small_en_v15 --batch 32 64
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


def sample_chunks(config: str, n: int, seed: int = 20261204) -> list[dict]:
    """Deterministic stratified sample: even stride through the chunk stream."""
    total = int(denselib.chunk_stats(config)["total_chunks"])
    step = max(1, total // n)
    want = set(range(0, total, step))
    out = []
    for i, row in enumerate(denselib.iter_chunks(config)):
        if i in want:
            out.append(row)
            if len(out) >= n:
                break
    if not out:
        raise RuntimeError("empty sample")
    return out


def bench_one(key: str, texts: list[str], batch_size: int, dtype: str | None,
              repeats: int = 2) -> dict:
    torch = denselib.torch_backend(require_cuda=True)
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    t_load0 = time.time()
    enc = denselib.load_encoder(key, device="cuda", dtype=dtype, require_cuda=True)
    load_s = time.time() - t_load0
    after_load_mb = torch.cuda.memory_allocated() / 1e6

    # warm-up: cuBLAS handles, kernel autotune, allocator growth
    warm, _ = enc.encode_docs(texts[: min(len(texts), batch_size * 2)], batch_size=batch_size)
    torch.cuda.synchronize()
    peak_warm_mb = torch.cuda.max_memory_allocated() / 1e6

    times, n_tok = [], 0
    for _ in range(repeats):
        t0 = time.time()
        vecs, st = enc.encode_docs(texts, batch_size=batch_size)
        torch.cuda.synchronize()
        times.append(time.time() - t0)
        n_tok = st["n_tokens"]
    best = min(times)
    peak_mb = torch.cuda.max_memory_allocated() / 1e6
    stats = denselib.ram_mb()

    out = {
        "model_key": key,
        "hf_id": enc.spec["hf_id"],
        "revision": enc.spec["revision"],
        "batch_size": batch_size,
        "compute_dtype": str(enc.dtype).replace("torch.", ""),
        "max_length": enc.max_length,
        "sample_chunks": len(texts),
        "sample_tokens": int(n_tok),
        "seconds": round(best, 3),
        "chunks_per_second": round(len(texts) / best, 1),
        "tokens_per_second": round(n_tok / best, 0),
        "mean_model_tokens_per_chunk": round(n_tok / len(texts), 1),
        "model_load_seconds_cold": round(load_s, 2),
        "gpu_mem_after_load_mb": round(after_load_mb, 1),
        "gpu_mem_peak_after_warmup_mb": round(peak_warm_mb, 1),
        "gpu_mem_peak_mb": round(peak_mb, 1),
        "process_ram_peak_mb": stats["peak_mb"] if stats else None,
        "vectors_shape": list(vecs.shape),
    }
    del enc, vecs
    torch.cuda.empty_cache()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=None)
    ap.add_argument("--batch", nargs="*", type=int, default=None)
    ap.add_argument("--sample", type=int, default=2048)
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--out", default=os.path.join(denselib.RESULTS_DIR, "dense_benchmark.json"))
    ap.add_argument("--config", default=denselib.DEFAULT_CHUNK_CONFIG)
    args = ap.parse_args()

    exp = denselib.experiments()
    models = args.models or denselib.model_keys()
    batches = args.batch or exp["embedding"]["batch_size_grid"]
    total_chunks = int(denselib.chunk_stats(args.config)["total_chunks"])

    docs = sample_chunks(args.config, args.sample)
    texts = [d["text"] for d in docs]
    print(f"sample: {len(texts)} chunks from {args.config} "
          f"(total {total_chunks:,})  mean chars {int(np.mean([len(t) for t in texts]))}")
    print(f"device: {json.dumps(denselib.describe_device(), ensure_ascii=False)}")

    results = {
        "benchmark_version": "phase3a-dense-benchmark/v1",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "device": denselib.describe_device(),
        "sample": {
            "chunks": len(texts),
            "mean_chars": int(np.mean([len(t) for t in texts])),
            "total_corpus_chunks": total_chunks,
            "config": args.config,
            "selection": "even stride through the chunk stream (deterministic)",
        },
        "results": [],
        "projection": {},
    }

    for key in models:
        print(f"\n== {key} ==")
        for bs in batches:
            try:
                row = bench_one(key, texts, bs, None, repeats=args.repeats)
            except RuntimeError as exc:  # e.g. OOM at a large batch
                print(f"  bs={bs:<4} FAILED: {exc}")
                results["results"].append({"model_key": key, "batch_size": bs,
                                           "error": str(exc)})
                denselib.torch_backend().cuda.empty_cache()
                continue
            print(f"  bs={bs:<4} {row['chunks_per_second']:>8.1f} chunks/s  "
                  f"{row['tokens_per_second']/1e3:>7.1f}k tok/s  "
                  f"gpu_peak={row['gpu_mem_peak_mb']:>7.1f} MB")
            results["results"].append(row)

    # Pick the fastest batch size per model, then project the full corpus run.
    for key in models:
        rows = [r for r in results["results"] if r["model_key"] == key and "error" not in r]
        if not rows:
            results["projection"][key] = {"error": "no successful configuration"}
            continue
        best = max(rows, key=lambda r: r["chunks_per_second"])
        dim = denselib.model_spec(key)["embedding_dim"]
        rate = best["chunks_per_second"]
        results["projection"][key] = {
            "best_batch_size": best["batch_size"],
            "chunks_per_second": rate,
            "tokens_per_second": best["tokens_per_second"],
            "projected_full_embedding_seconds": round(total_chunks / rate, 1),
            "projected_full_embedding_minutes": round(total_chunks / rate / 60, 1),
            "projected_peak_gpu_mb": best["gpu_mem_peak_mb"],
            "index_bytes_fp16": int(total_chunks * dim * 2),
            "index_bytes_fp32_memory": int(total_chunks * dim * 4),
            "embedding_bytes_fp16": int(total_chunks * dim * 2),
        }
        p = results["projection"][key]
        print(f"  -> best bs={p['best_batch_size']}  {rate:.1f} chunks/s  "
              f"full run ≈ {p['projected_full_embedding_minutes']:.1f} min  "
              f"index {p['index_bytes_fp16']/1e6:.0f} MB (fp16)")

    dsrlib.write_json(args.out, results)
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
