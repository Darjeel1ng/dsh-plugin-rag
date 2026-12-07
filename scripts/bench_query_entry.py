#!/usr/bin/env python3
"""Warm latency of the normal query entry point: question -> citable evidence text.

This measures the user-visible path used by ``scripts/query_hybrid.py``, not the
offline evaluation path:

    question -> BM25 search -> dense encode+search -> repo aggregation
             -> RRF fusion -> evidence selection -> chunk text resolved

The last step resolves the cited ``chunk_id`` through the shared content store, so
the number reported here is "time until a quotable paragraph is on screen".

Three numbers are reported because they answer different questions:

* ``search_and_fuse_ms`` — pure retrieval and fusion, no document text;
* ``evidence_text_ms``   — resolving the cited chunk ids to text;
* ``to_citable_ms``      — the whole path, question to quotable passage.

    python scripts/bench_query_entry.py --passes 3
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
import hybridlib  # noqa: E402
import query_hybrid as qh  # noqa: E402

PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))


def stats(vals):
    if not vals:
        return {}
    a = np.asarray(vals, dtype=np.float64)
    return {"n": int(a.size), "mean_ms": round(float(a.mean()), 3),
            "p50_ms": round(float(np.percentile(a, 50)), 3),
            "p90_ms": round(float(np.percentile(a, 90)), 3),
            "p95_ms": round(float(np.percentile(a, 95)), 3),
            "p99_ms": round(float(np.percentile(a, 99)), 3),
            "max_ms": round(float(a.max()), 3)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--out", default=os.path.join(PHASE3C, "query_entry_latency.json"))
    args = ap.parse_args()
    dsrlib.load_frozen()

    queries = [q["query"] for q in dsrlib.read_jsonl(hybridlib.DEV_PATH)]
    t0 = time.perf_counter()
    searcher = hybridlib.HybridSearcher()
    prepare_s = time.perf_counter() - t0

    # true cold start: the very first query this process ever runs
    t_cold = time.perf_counter()
    cold_top, cold_timings = searcher.search(queries[0], return_timings=True)
    qh._chunk_meta(cold_top)
    cold_first = {
        "to_citable_ms": round((time.perf_counter() - t_cold) * 1000, 3),
        "search_and_fuse_ms": round(cold_timings["total_ms"], 3),
        "query_encode_ms": cold_timings.get("dense", {}).get("encode_ms"),
        "note": "first query in the process; includes CUDA kernel warm-up",
    }

    # warm-up
    for q in queries[:15]:
        top, _ = searcher.search(q, return_timings=True)
        qh._chunk_meta(top)

    rows = []
    for p in range(args.passes):
        for q in queries:
            t = time.perf_counter()
            top, timings = searcher.search(q, return_timings=True)
            t_ret = (time.perf_counter() - t) * 1000
            meta = qh._chunk_meta(top)
            t_all = (time.perf_counter() - t) * 1000
            rows.append({
                "search_and_fuse_ms": round(t_ret, 3),
                "evidence_text_ms": round(t_all - t_ret, 3),
                "to_citable_ms": round(t_all, 3),
                "evidence_chunks": sum(len(e.get("evidence") or []) for e in top),
                "chunks_resolved": len(meta),
                "query_encode_ms": timings.get("dense", {}).get("encode_ms"),
                "bm25_search_ms": timings.get("bm25", {}).get("search_ms"),
                "dense_search_ms": timings.get("dense", {}).get("search_ms"),
                "fusion_ms": timings.get("fusion_ms"),
                "evidence_select_ms": timings.get("evidence_ms"),
            })

    payload = {
        "bench_version": "phase3c-query-entry/v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "entry_point": "scripts/query_hybrid.py (HybridSearcher + content_store lookup)",
        "hybrid_selection": searcher.selection,
        "hardware": denselib.describe_device(denselib.torch_backend()),
        "cpu_cores": os.cpu_count(),
        "prepare_seconds_cold": round(prepare_s, 3),
        "cold_first_query": cold_first,
        "passes": args.passes,
        "queries_per_pass": len(queries),
        "search_and_fuse": stats([r["search_and_fuse_ms"] for r in rows]),
        "evidence_text": stats([r["evidence_text_ms"] for r in rows]),
        "to_citable": stats([r["to_citable_ms"] for r in rows]),
        "stages_p50": {
            "query_encode": round(float(np.percentile(
                [r["query_encode_ms"] for r in rows if r["query_encode_ms"]], 50)), 3),
            "bm25_search": round(float(np.percentile(
                [r["bm25_search_ms"] for r in rows if r["bm25_search_ms"]], 50)), 3),
            "dense_search": round(float(np.percentile(
                [r["dense_search_ms"] for r in rows if r["dense_search_ms"]], 50)), 3),
            "rrf_fusion": round(float(np.percentile(
                [r["fusion_ms"] for r in rows if r["fusion_ms"] is not None], 50)), 3),
            "evidence_selection": round(float(np.percentile(
                [r["evidence_select_ms"] for r in rows if r["evidence_select_ms"] is not None], 50)), 3),
        },
        "mean_evidence_chunks": round(float(np.mean([r["evidence_chunks"] for r in rows])), 1),
        "note": "all timings are warm except cold_first_query; indexes and model are loaded once",
    }
    dsrlib.ensure_dir(PHASE3C)
    dsrlib.write_json(args.out, payload)

    print(f"cold prepare {prepare_s:.2f}s; cold first query "
          f"{cold_first['to_citable_ms']:.0f} ms")
    for key, label in (("search_and_fuse", "search+fusion (no doc text)"),
                       ("evidence_text", "evidence text lookup"),
                       ("to_citable", "question -> citable evidence")):
        s = payload[key]
        print(f"  {label:<32} P50={s['p50_ms']:>7.2f} ms  P95={s['p95_ms']:>7.2f} ms  "
              f"P99={s['p99_ms']:>7.2f} ms  (n={s['n']})")
    print(f"  stage P50: {json.dumps(payload['stages_p50'])}")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
