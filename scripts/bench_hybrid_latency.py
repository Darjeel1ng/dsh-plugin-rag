#!/usr/bin/env python3
"""End-to-end latency of the frozen Phase 3B hybrid, measured through the real path.

Two regimes, as required:

* **cold** - process start -> BM25 index load -> dense index load -> model load ->
  first query (CUDA context and kernel warm-up included).
* **warm**  - steady state, three full passes over the 171 dev queries, reported as
  P50 / P95 / P99 with a per-stage breakdown.

The timed path is exactly what ``scripts/query_hybrid.py`` executes: query
encoding, BM25 chunk search, dense chunk search, repo aggregation, RRF fusion and
evidence selection. Rankings are **not** read from the sweep cache here, because
the cache would hide the retrieval cost.

Two execution modes are measured, and the report says which one the headline
numbers come from:

* ``serial``   - BM25 then dense, in one thread (the default deployment shape).
* ``parallel`` - the two retrievals issued concurrently on a 2-thread pool.

    python scripts/bench_hybrid_latency.py
    python scripts/bench_hybrid_latency.py --passes 5 --out results/phase3b/latency.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402


def pct(vals, p):
    return round(float(np.percentile(np.asarray(vals, dtype=np.float64), p)), 3) if vals else None


def summarize(vals: list[float]) -> dict:
    if not vals:
        return {}
    arr = np.asarray(vals, dtype=np.float64)
    return {"n": int(arr.size), "mean_ms": round(float(arr.mean()), 3),
            "p50_ms": pct(vals, 50), "p90_ms": pct(vals, 90), "p95_ms": pct(vals, 95),
            "p99_ms": pct(vals, 99), "max_ms": round(float(arr.max()), 3),
            "min_ms": round(float(arr.min()), 3)}


class SerialHybrid:
    """The production shape: two retrievals, then fuse, then select evidence."""

    def __init__(self, searcher: hybridlib.HybridSearcher):
        self.s = searcher

    def search(self, query: str) -> dict:
        t0 = time.perf_counter()
        per = {}
        stages = {}
        for name in hybridlib.RETRIEVER_NAMES:
            ret = self.s.retrievers[name]
            t = time.perf_counter()
            chunk_idx, chunk_scores, tm = ret.retrieve(query, self.s.chunk_topk)
            stages[f"{name}_retrieve_ms"] = (time.perf_counter() - t) * 1000
            stages[f"{name}_encode_ms"] = tm["encode_ms"]
            stages[f"{name}_search_ms"] = tm["search_ms"]
            t = time.perf_counter()
            ranked = denselib.aggregate_repos(
                ret.repo_of_chunk, ret.repo_names, ret.chunk_ids, chunk_idx, chunk_scores,
                agg=self.s.cfg["retrieval"]["aggregation"],
                topn=self.s.cfg["inputs"][name]["agg_topn"], min_score=ret.min_score)
            stages[f"{name}_aggregate_ms"] = (time.perf_counter() - t) * 1000
            per[name] = {"repos": [r["repo"] for r in ranked[:self.s.candidate_depth]],
                         "chunks": [{"chunk_id": ret.chunk_ids[int(ci)],
                                     "repo": ret.repo_names[int(ret.repo_of_chunk[int(ci)])],
                                     "score": float(sc), "rank": k + 1}
                                    for k, (ci, sc) in enumerate(
                                        zip(chunk_idx.tolist(), chunk_scores.tolist()))]}
        t = time.perf_counter()
        top, _ = hybridlib.rrf_fuse({n: per[n]["repos"] for n in per}, self.s.weights,
                                    self.s.rrf_k, self.s.candidate_depth, self.s.final_depth)
        stages["fusion_ms"] = (time.perf_counter() - t) * 1000
        t = time.perf_counter()
        chunk_rankings = {n: per[n]["chunks"] for n in per}
        for ent in top:
            ent["evidence"] = hybridlib.select_evidence(ent["repo"], chunk_rankings,
                                                        budget=self.s.evidence_budget)
        stages["evidence_ms"] = (time.perf_counter() - t) * 1000
        stages["total_ms"] = (time.perf_counter() - t0) * 1000
        return stages


class ParallelHybrid(SerialHybrid):
    """Same work, but the two retrievals are issued on a 2-thread pool."""

    def __init__(self, searcher):
        super().__init__(searcher)
        self.pool = ThreadPoolExecutor(max_workers=2)

    def search(self, query: str) -> dict:
        t0 = time.perf_counter()
        futures = {}
        for name in hybridlib.RETRIEVER_NAMES:
            ret = self.s.retrievers[name]
            futures[name] = self.pool.submit(ret.retrieve, query, self.s.chunk_topk)
        per = {}
        stages = {"retrieval_wall_ms": None}
        for name in hybridlib.RETRIEVER_NAMES:
            ret = self.s.retrievers[name]
            chunk_idx, chunk_scores, tm = futures[name].result()
            stages[f"{name}_encode_ms"] = tm["encode_ms"]
            stages[f"{name}_search_ms"] = tm["search_ms"]
            ranked = denselib.aggregate_repos(
                ret.repo_of_chunk, ret.repo_names, ret.chunk_ids, chunk_idx, chunk_scores,
                agg=self.s.cfg["retrieval"]["aggregation"],
                topn=self.s.cfg["inputs"][name]["agg_topn"], min_score=ret.min_score)
            per[name] = {"repos": [r["repo"] for r in ranked[:self.s.candidate_depth]],
                         "chunks": [{"chunk_id": ret.chunk_ids[int(ci)],
                                     "repo": ret.repo_names[int(ret.repo_of_chunk[int(ci)])],
                                     "score": float(sc), "rank": k + 1}
                                    for k, (ci, sc) in enumerate(
                                        zip(chunk_idx.tolist(), chunk_scores.tolist()))]}
        stages["retrieval_wall_ms"] = (time.perf_counter() - t0) * 1000
        t = time.perf_counter()
        top, _ = hybridlib.rrf_fuse({n: per[n]["repos"] for n in per}, self.s.weights,
                                    self.s.rrf_k, self.s.candidate_depth, self.s.final_depth)
        stages["fusion_ms"] = (time.perf_counter() - t) * 1000
        t = time.perf_counter()
        chunk_rankings = {n: per[n]["chunks"] for n in per}
        for ent in top:
            ent["evidence"] = hybridlib.select_evidence(ent["repo"], chunk_rankings,
                                                        budget=self.s.evidence_budget)
        stages["evidence_ms"] = (time.perf_counter() - t) * 1000
        stages["total_ms"] = (time.perf_counter() - t0) * 1000
        return stages


def bench(mode: str, passes: int, queries: list[dict]) -> dict:
    t_load0 = time.perf_counter()
    searcher = hybridlib.HybridSearcher()
    load_s = time.perf_counter() - t_load0
    engine = SerialHybrid(searcher) if mode == "serial" else ParallelHybrid(searcher)

    t_cold = time.perf_counter()
    engine.search(queries[0]["query"])
    cold_ms = (time.perf_counter() - t_cold) * 1000

    for q in queries[:20]:  # warm-up, not measured
        engine.search(q["query"])

    stage_vals: dict[str, list[float]] = {}
    totals: list[float] = []
    for _ in range(passes):
        for q in queries:
            st = engine.search(q["query"])
            totals.append(st["total_ms"])
            for k, v in st.items():
                if v is not None:
                    stage_vals.setdefault(k, []).append(v)

    if isinstance(engine, ParallelHybrid):
        engine.pool.shutdown(wait=False)

    ram = denselib.ram_mb()
    return {
        "mode": mode,
        "passes": passes,
        "queries_per_pass": len(queries),
        "cold": {"prepare_seconds": round(load_s, 3), "first_query_ms": round(cold_ms, 2),
                 "note": "prepare = BM25 index + dense index + model load; first query "
                         "includes CUDA context and kernel warm-up"},
        "warm_total": summarize(totals),
        "warm_stages": {k: summarize(v) for k, v in sorted(stage_vals.items())},
        "peak_ram_mb": (ram or {}).get("peak_mb"),
        "gpu": denselib.gpu_mem_mb(denselib.torch_backend()),
        "selection": searcher.selection,
        "weights": searcher.weights,
        "rrf_k": searcher.rrf_k,
    }


def cached_fusion_cost(queries: list[dict], config: dict) -> dict:
    """Fusion + evidence selection alone, reading the precomputed rankings."""
    cache = hybridlib.load_rankings_cache()
    times = []
    for q in queries:
        row = cache[q["query_id"]]
        t0 = time.perf_counter()
        hybridlib.fused_with_evidence(row, {"bm25": 1.5, "dense": 1.0}, 10, config)
        times.append((time.perf_counter() - t0) * 1000)
    return {"what": "RRF fusion + evidence selection only (rankings already cached)",
            "n": len(times), **summarize(times)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--mode", choices=["serial", "parallel"], default="serial",
                    help="one mode per process: cold-start numbers are only valid for the "
                         "first model load in a process")
    ap.add_argument("--merge", action="store_true",
                    help="merge the per-mode files into hybrid_latency.json")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    dsrlib.load_frozen()
    cfg = hybridlib.load_config()

    if args.merge:
        return merge_outputs()

    queries = list(dsrlib.read_jsonl(hybridlib.DEV_PATH))
    device = denselib.describe_device()
    print(f"device: {device.get('device_name')} sm {device.get('capability')} "
          f"{device.get('total_memory_gb')} GB, torch {device.get('torch')}  mode={args.mode}")

    payload = {
        "bench_version": "phase3b-hybrid-latency/v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hardware": device,
        "cpu_cores": os.cpu_count(),
        "config_sha256": hybridlib.config_sha256(),
        "timing_source": "time.perf_counter, per-query wall clock",
        "process_isolated": True,
        "mode": args.mode,
        "result": None,
        "cached_fusion": None,
    }
    print(f"\n== mode: {args.mode} (isolated process) ==")
    res = bench(args.mode, args.passes, queries)
    payload["result"] = res
    payload["cached_fusion"] = cached_fusion_cost(queries, cfg)
    c = res["cold"]
    w = res["warm_total"]
    print(f"  cold prepare {c['prepare_seconds']:.2f}s, first query {c['first_query_ms']:.1f} ms")
    print(f"  warm total  P50={w['p50_ms']:.2f} ms  P95={w['p95_ms']:.2f} ms  "
          f"P99={w['p99_ms']:.2f} ms  (n={w['n']})")
    for k in ("bm25_encode_ms", "bm25_search_ms", "bm25_aggregate_ms",
              "dense_encode_ms", "dense_search_ms", "dense_aggregate_ms",
              "retrieval_wall_ms", "fusion_ms", "evidence_ms"):
        if k in res["warm_stages"]:
            print(f"    {k:<24} P50={res['warm_stages'][k]['p50_ms']:.3f} ms")

    cf = payload["cached_fusion"]
    print(f"\ncached-ranking fusion+evidence only: P50={cf['p50_ms']:.3f} ms "
          f"P95={cf['p95_ms']:.3f} ms")
    out = args.out or os.path.join(hybridlib.RESULTS_DIR, f"hybrid_latency_{args.mode}.json")
    dsrlib.write_json(out, payload)
    print(f"\nwrote {out}")
    return 0


def merge_outputs() -> int:
    """Combine the per-mode measurements into the single deliverable artifact."""
    merged = {
        "bench_version": "phase3b-hybrid-latency/v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "process_isolated": True,
        "note": "each mode was measured in its own process, so the cold numbers are real "
                "cold starts and not a warm-thread artefact",
        "modes": {},
        "cached_fusion": None,
        "hardware": None,
        "headline_mode": "serial",
    }
    for mode in ("serial", "parallel"):
        path = os.path.join(hybridlib.RESULTS_DIR, f"hybrid_latency_{mode}.json")
        if not os.path.isfile(path):
            print(f"missing {path}")
            return 2
        with open(path, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        merged["modes"][mode] = d["result"]
        merged["cached_fusion"] = d["cached_fusion"]
        merged["hardware"] = d["hardware"]
        merged["cpu_cores"] = d.get("cpu_cores")
        merged["config_sha256"] = d["config_sha256"]
    out = os.path.join(hybridlib.RESULTS_DIR, "hybrid_latency.json")
    dsrlib.write_json(out, merged)
    for mode, r in merged["modes"].items():
        w = r["warm_total"]
        print(f"{mode:<9} P50={w['p50_ms']:.2f} ms  P95={w['p95_ms']:.2f} ms  "
              f"cold prepare={r['cold']['prepare_seconds']:.2f}s  "
              f"first query={r['cold']['first_query_ms']:.1f} ms")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
