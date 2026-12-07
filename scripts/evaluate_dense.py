#!/usr/bin/env python3
"""Unified dev evaluation for BM25 and dense retrieval.

One evaluator, one metric implementation, one output schema, so the only thing
that differs between systems is the chunk-ranking function.

    # Phase 2 frozen baseline, re-scored on the v2 qrels
    python scripts/evaluate_dense.py --retriever bm25 --split dev \
        --run-id bm25_md_cap512_dev_v2

    # one dense model
    python scripts/evaluate_dense.py --retriever dense --model bge_m3 --split dev

Two timing regimes are recorded separately:

* **cold**  - process start -> index load -> model load -> first query.
* **warm**  - the steady-state per-query cost, measured over R full passes and
  reported as P50/P95, split into query encoding / vector search / aggregation.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm25 as bm25mod  # noqa: E402
import denselib  # noqa: E402
import dense_metrics as dm  # noqa: E402
import dsrlib  # noqa: E402
from evaluate_retrieval import load_chunk_meta  # noqa: E402

REPORT_DEPTH = 100
PER_QUERY_REPO_DEPTH = 50
PER_QUERY_CHUNK_DEPTH = 50


# ------------------------------------------------------------- retrievers

class BM25Retriever:
    kind = "bm25"

    def __init__(self, config: str, k1: float, b: float):
        self.config = config
        self.k1 = k1
        self.b = b
        self.name = f"bm25:{config}:k1={k1}:b={b}"
        self.min_score = 0.0
        self.load_seconds = 0.0

    def prepare(self) -> None:
        t0 = time.time()
        path = os.path.join(dsrlib.WORK, "index", f"{self.config}.npz")
        self.index = bm25mod.BM25.load(path)
        self.chunk_ids = self.index.chunk_ids
        self.repo_names = self.index.repo_names
        self.repo_of_chunk = self.index.repo_of_chunk
        self.index_sha256 = self.index.index_sha256
        self.load_seconds = time.time() - t0

    def retrieve(self, query: str, top_k: int) -> tuple[np.ndarray, np.ndarray, dict]:
        t0 = time.time()
        idx, scores = self.index.search_chunks(query, top_k=top_k, k1=self.k1, b=self.b)
        return idx, scores, {"encode_ms": 0.0, "search_ms": (time.time() - t0) * 1000}

    def describe(self) -> dict:
        return {
            "kind": "bm25", "config": self.config, "k1": self.k1, "b": self.b,
            "min_score": self.min_score, "index_sha256": self.index_sha256,
            "index_path": f"data/work/index/{self.config}.npz",
            "index_load_seconds": round(self.load_seconds, 3),
            "tokenizer": "dsrlib.tokenize (identifier-preserving, lowercased)",
        }


class DenseRetriever:
    kind = "dense"

    def __init__(self, key: str):
        self.model_key = key
        self.spec = denselib.model_spec(key)
        self.name = f"dense:{key}"
        self.min_score = None  # cosine may legitimately be negative

    def prepare(self) -> None:
        t0 = time.time()
        self.index = denselib.DenseIndex.load(self.model_key)
        self.index_load_seconds = self.index.load_seconds
        self.chunk_ids = self.index.chunk_ids
        self.repo_names = self.index.repo_names
        self.repo_of_chunk = self.index.repo_of_chunk
        self.index_sha256 = self.index.index_sha256
        self.encoder = denselib.load_encoder(self.model_key, device="cuda", require_cuda=True)
        self.model_load_seconds = time.time() - t0 - self.index.load_seconds
        self.load_seconds = time.time() - t0

    def retrieve(self, query: str, top_k: int) -> tuple[np.ndarray, np.ndarray, dict]:
        t0 = time.time()
        qv = self.encoder.encode_queries([query], batch_size=1)
        t1 = time.time()
        idx, scores = self.index.search(qv[0], top_k=top_k)
        t2 = time.time()
        return idx, scores, {"encode_ms": (t1 - t0) * 1000, "search_ms": (t2 - t1) * 1000}

    def describe(self) -> dict:
        em = self.index.meta
        return {
            "kind": "dense", "model_key": self.model_key,
            "hf_id": self.spec["hf_id"], "revision": self.spec["revision"],
            "embedding_dim": self.spec["embedding_dim"],
            "max_length": self.spec["max_seq_length"],
            "pooling": self.spec["pooling"], "normalize": self.spec["normalize"],
            "query_prefix": self.spec.get("query_prefix", ""),
            "doc_prefix": self.spec.get("doc_prefix", ""),
            "min_score": None,
            "index_sha256": self.index_sha256,
            "index_path": f"data/dense/index/{self.model_key}.npy",
            "index_type": em["index_type"], "metric": em["metric"],
            "index_load_seconds": round(self.index_load_seconds, 3),
            "model_load_seconds": round(self.model_load_seconds, 3),
            "truncation": em["truncation"],
        }


# ------------------------------------------------------------------- main

def run_eval(retriever, queries: list[dict], split: str, chunk_topk: int,
             agg: str, agg_topn: int, config: str, warm_repeats: int,
             chunks_path: str) -> dict:
    t_start = time.time()
    retriever.prepare()
    prepare_done = time.time()

    # cold-start: one query, before any warm-up
    t_cold0 = time.time()
    retriever.retrieve(queries[0]["query"], chunk_topk)
    cold_first_query_ms = (time.time() - t_cold0) * 1000

    # warm-up so the timed pass is steady state
    for q in queries[: min(20, len(queries))]:
        retriever.retrieve(q["query"], chunk_topk)

    per_query = []
    needed_chunks: set[str] = set()
    timings = {"encode_ms": [], "search_ms": [], "agg_ms": [], "total_ms": []}

    for rep in range(warm_repeats):
        for qi, q in enumerate(queries):
            t0 = time.time()
            chunk_idx, chunk_scores, tm = retriever.retrieve(q["query"], chunk_topk)
            t1 = time.time()
            ranked = denselib.aggregate_repos(
                retriever.repo_of_chunk, retriever.repo_names, retriever.chunk_ids,
                chunk_idx, chunk_scores, agg=agg, topn=agg_topn,
                min_score=retriever.min_score,
            )
            t2 = time.time()
            timings["encode_ms"].append(tm["encode_ms"])
            timings["search_ms"].append(tm["search_ms"])
            timings["agg_ms"].append((t2 - t1) * 1000)
            timings["total_ms"].append((t2 - t0) * 1000)
            if rep:
                continue  # only the first pass contributes to the result set

            ranked = ranked[:REPORT_DEPTH]
            repo_ranked = [r["repo"] for r in ranked]
            sets = dm.label_sets(q)

            # per-repo top chunks, in chunk-score order
            repo_chunks: dict[str, list[str]] = {}
            best_chunk_of_repo: dict[str, str] = {}
            for r in ranked:
                best_chunk_of_repo.setdefault(r["repo"], r["top_chunk_id"])
            for ci in np.asarray(chunk_idx).tolist():
                repo = retriever.repo_names[int(retriever.repo_of_chunk[ci])]
                lst = repo_chunks.setdefault(repo, [])
                if len(lst) < 3:
                    lst.append(retriever.chunk_ids[ci])

            metrics = dm.repo_metrics(repo_ranked, sets)
            metrics["unjudged@10"] = dm.unjudged_rate(repo_ranked, sets["judged"], 10)
            metrics["unjudged@100"] = dm.unjudged_rate(repo_ranked, sets["judged"], 100)

            for r in ranked:
                needed_chunks.add(r["top_chunk_id"])
            # only the chunks the evidence metrics can actually look at
            for repo in repo_ranked[:20]:
                needed_chunks.update(repo_chunks.get(repo) or [])

            per_query.append({
                "query_id": q["query_id"],
                "query": q["query"],
                "task_type": q.get("task_type"),
                "subtype": q.get("subtype"),
                "difficulty": q.get("difficulty"),
                "specificity": q.get("specificity"),
                "generation_role": q.get("generation_role"),
                "split": q.get("split", split),
                "n_relevant": len(sets["strict"]),
                "n_partial": len(sets["partial"]),
                "n_ambiguous": len(sets["ambiguous"]),
                "relevant_repos": sorted(sets["strict"]),
                "partially_relevant_repos": sorted(sets["partial"]),
                "ambiguous_repos": sorted(sets["ambiguous"]),
                "pending_repos": sorted(sets["pending"]),
                "ranked_repos": repo_ranked[:PER_QUERY_REPO_DEPTH],
                "repo_ranked_full": ranked,
                "repo_chunks": {k: v for k, v in repo_chunks.items() if k in set(repo_ranked[:20])},
                "repo_best_chunk": {k: best_chunk_of_repo.get(k) for k in repo_ranked[:20]},
                "chunk_ranking": [
                    {"chunk_id": retriever.chunk_ids[int(ci)],
                     "repo": retriever.repo_names[int(retriever.repo_of_chunk[int(ci)])],
                     "score": round(float(sc), 6)}
                    for ci, sc in zip(np.asarray(chunk_idx).tolist()[:PER_QUERY_CHUNK_DEPTH],
                                      np.asarray(chunk_scores).tolist()[:PER_QUERY_CHUNK_DEPTH])
                ],
                "metrics": metrics,
                "_evidence": q.get("evidence") or [],
            })

    resolve_done = time.time()
    chunk_meta = load_chunk_meta(chunks_path, needed_chunks)

    for pq in per_query:
        ev = pq.pop("_evidence")
        pq["evidence_stats"] = dm.evidence_metrics(
            ev, pq["ranked_repos"], pq["repo_chunks"], chunk_meta,
            k_values=(1, 5, 10, 20),
        )
        # Phase-2-compatible diagnostic, using only each repo's single best chunk
        for k in (10, 20):
            pq[f"evidence_hit_phase2@{k}"] = dm.phase2_evidence_hit(
                ev, chunk_meta, pq["ranked_repos"], pq["repo_best_chunk"], k)
        ev_keys = [k for k in pq["evidence_stats"] if k.startswith(("evidence_hit@", "span_recall@",
                                                                     "full_evidence@"))]
        for k in ev_keys:
            pq[k] = pq["evidence_stats"][k]

    # aggregated evidence metrics (only meaningful for queries with annotations)
    def mean_key(rows, key):
        vals = [r[key] for r in rows if r.get(key) is not None and key in r]
        return round(sum(vals) / len(vals), 4) if vals else None

    def rows_for(pred):
        return [pq for pq in per_query if pred(pq)]

    def summarize(rows):
        s = dm.summarize([{**r["metrics"], **{k: r.get(k) for k in
                                              (f"evidence_hit@{j}" for j in (5, 10, 20))},
                           **{k: r.get(k) for k in (f"span_recall@{j}" for j in (5, 10, 20))},
                           **{k: r.get(k) for k in (f"full_evidence@{j}" for j in (5, 10, 20))}}
                          for r in rows])
        s["n"] = len(rows)
        s["evidence_hit_phase2@10"] = mean_key(rows, "evidence_hit_phase2@10")
        s["evidence_hit_phase2@20"] = mean_key(rows, "evidence_hit_phase2@20")
        return s

    all_rows = summarize(per_query)
    by_task = {}
    for t in sorted({r["task_type"] for r in per_query}):
        sel = rows_for(lambda r, t=t: r["task_type"] == t)
        by_task[t] = summarize(sel)
        for st in sorted({r["subtype"] for r in sel}):
            by_task[f"{t}:{st}"] = summarize(rows_for(lambda r, t=t, st=st:
                                                      r["task_type"] == t and r["subtype"] == st))
    by_difficulty = {d: summarize(rows_for(lambda r, d=d: r["difficulty"] == d))
                     for d in sorted({r["difficulty"] for r in per_query})}
    by_specificity = {s: summarize(rows_for(lambda r, s=s: r["specificity"] == s))
                      for s in sorted({str(r["specificity"]) for r in per_query})}
    by_multi = {
        "single_relevant": summarize(rows_for(lambda r: r["n_relevant"] <= 1)),
        "multi_relevant": summarize(rows_for(lambda r: r["n_relevant"] > 1)),
    }

    # annotate evidence coverage so nobody reads the evidence metrics as complete
    ev_cov = {
        "queries_with_evidence": sum(1 for r in per_query if r["evidence_stats"]["n_spans"]),
        "queries_total": len(per_query),
        "spans_total": sum(r["evidence_stats"]["n_spans"] for r in per_query),
        "relevant_repo_pairs": sum(r["n_relevant"] for r in per_query),
        "relevant_repos_with_evidence": sum(r["evidence_stats"]["n_span_repos"] for r in per_query),
        "queries_with_all_relevant_repos_annotated": sum(
            1 for r in per_query
            if r["n_relevant"] > 0 and r["evidence_stats"]["n_span_repos"] >= r["n_relevant"]),
        "note": "v2 annotates evidence only for the seed repository of each query; "
                "expansion-added relevant repositories carry no evidence span, so "
                "span_recall/full_evidence are computed over annotated spans only and "
                "must not be read as complete evidence coverage.",
    }

    # Constraint coverage. v2 carries no explicit per-constraint annotation, so
    # this is operationalised as span recall over queries whose answer needs more
    # than one annotated span (multi-support), plus the multi-constraint subset
    # (subtype=constrained, or a repo demoted to partially_relevant).
    for r in per_query:
        r["multi_constraint"] = (r.get("subtype") == "constrained" or r["n_partial"] > 0)

    def cc_block(pred, label: str) -> dict:
        sel = [r for r in per_query if pred(r)]
        out = {"n": len(sel), "definition": label}
        for k in (5, 10, 20):
            vals = [r.get(f"span_recall@{k}") for r in sel if r.get(f"span_recall@{k}") is not None]
            out[f"constraint_coverage@{k}"] = round(sum(vals) / len(vals), 4) if vals else None
            fv = [r.get(f"full_evidence@{k}") for r in sel if r.get(f"full_evidence@{k}") is not None]
            out[f"all_constraints_met@{k}"] = round(sum(fv) / len(fv), 4) if fv else None
        return out

    constraint_cov = {
        "multi_span_support": cc_block(lambda r: r["evidence_stats"]["n_spans"] >= 2,
                                       "queries needing >=2 annotated evidence spans"),
        "multi_constraint": cc_block(lambda r: r["multi_constraint"],
                                     "constrained subtype or a partially_relevant gold repo"),
        "limitation": "v2 has no per-constraint `supports` annotation, so constraint coverage "
                      "is measured as coverage of annotated evidence spans, not as an "
                      "independent constraint checklist.",
    }

    warm = {k: denselib.latency_summary(v) for k, v in timings.items()}
    end_to_end = [timings["total_ms"][i] for i in range(len(timings["total_ms"]))]

    result = {
        "run_id": None,
        "retriever": retriever.describe(),
        "split": split,
        "qrels_version": "dsh-readme-eval/v2",
        "dataset_id": dsrlib.dataset_id(),
        "queries": len(per_query),
        "eval_queries_path": None,
        "eval_queries_sha256": None,
        "config": {
            "chunk_config": config,
            "chunk_topk": chunk_topk,
            "report_depth": REPORT_DEPTH,
            "aggregation": agg,
            "agg_topn": agg_topn,
        },
        "metrics": {
            "overall": all_rows,
            "by_task_type_and_subtype": by_task,
            "by_difficulty": by_difficulty,
            "by_specificity": by_specificity,
            "by_multi_relevant": by_multi,
        },
        "evidence_coverage": ev_cov,
        "constraint_coverage": constraint_cov,
        "latency": {
            "warm": warm,
            "cold": {
                "prepare_seconds": round(prepare_done - t_start, 3),
                "first_query_ms": round(cold_first_query_ms, 2),
                "note": "prepare = index load + model load; first_query includes CUDA "
                        "context/kernel warm-up, so it is the honest cold-start cost.",
            },
            "warm_repeats": warm_repeats,
        },
        "wall_seconds": round(resolve_done - t_start, 2),
        "resolve_seconds": round(time.time() - resolve_done, 2),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ram": denselib.ram_mb(),
    }
    if retriever.kind == "dense":
        torch = denselib.torch_backend()
        result["gpu"] = denselib.gpu_mem_mb(torch)
    return result, per_query, chunk_meta


def slim_row(pq: dict, chunk_meta: dict) -> dict:
    """Per-query output row: a superset of the Phase 2 schema."""
    row = {k: v for k, v in pq.items() if k not in ("repo_ranked_full",)}
    # Phase 2 emitted repo -> [chunk_id] built from the aggregated ranking. We
    # keep the same key, and fill it with this run's per-repo chunk list (up to 3)
    # so a Phase-2 consumer keeps working unchanged.
    row["repo_top_chunks"] = {k: list(v) for k, v in (pq.get("repo_chunks") or {}).items()}
    top = []
    for i, r in enumerate(pq["repo_ranked_full"]):
        cm = chunk_meta.get(r["top_chunk_id"], {})
        top.append({
            "rank": i + 1, "repo": r["repo"], "score": r["score"],
            "top_chunk_id": r["top_chunk_id"], "top_chunk_score": r["top_chunk_score"],
            "n_hit_chunks": r["n_hit_chunks"],
            "heading_path": cm.get("heading_path"),
            "chunk_preview": (cm.get("text") or "")[:240],
            "readme_url": cm.get("readme_url"),
        })
    row["top_repos"] = top
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--retriever", choices=["bm25", "dense"], required=True)
    ap.add_argument("--model", default=None, help="dense model key")
    ap.add_argument("--config", default=denselib.DEFAULT_CHUNK_CONFIG)
    ap.add_argument("--queries", default=os.path.join(dsrlib.ROOT, "data", "eval_reviewed", "v2",
                                                      "eval_dev.jsonl"))
    ap.add_argument("--split", default="dev")
    ap.add_argument("--chunk-topk", type=int, default=300)
    ap.add_argument("--agg", default="max")
    ap.add_argument("--agg-topn", type=int, default=3)
    ap.add_argument("--k1", type=float, default=2.0)
    ap.add_argument("--b", type=float, default=0.75)
    ap.add_argument("--warm-repeats", type=int, default=3)
    ap.add_argument("--max-queries", type=int, default=0,
                    help="debug: evaluate only the first N queries (never for reported runs)")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--per-query-out", default=None)
    args = ap.parse_args()

    if args.split != "dev":
        raise SystemExit("Phase 3A evaluates the dev split only; test retrieval is out of scope.")
    if args.split == "dev" and "eval_reviewed/v2" not in args.queries.replace("\\", "/"):
        raise SystemExit(f"expected the v2 dev qrels, got {args.queries}")

    dsrlib.load_frozen()
    queries = list(dsrlib.read_jsonl(args.queries))
    if args.max_queries:
        queries = queries[: args.max_queries]
        print(f"[debug] limited to {len(queries)} queries; numbers are NOT reportable")
    run_id = args.run_id or (
        f"bm25_{args.config}_k1{args.k1}_b{args.b}_{args.split}_v2" if args.retriever == "bm25"
        else f"dense_{args.model}_{args.split}_v2")

    if args.retriever == "bm25":
        retriever = BM25Retriever(args.config, args.k1, args.b)
    else:
        if not args.model:
            ap.error("--model is required for --retriever dense")
        retriever = DenseRetriever(args.model)

    chunks_path = os.path.join(dsrlib.CHUNKS, f"{args.config}.jsonl.gz")
    print(f"run_id={run_id}  retriever={retriever.name}  queries={len(queries)}")
    result, per_query, chunk_meta = run_eval(
        retriever, queries, args.split, args.chunk_topk, args.agg, args.agg_topn,
        args.config, args.warm_repeats, chunks_path,
    )
    result["run_id"] = run_id
    result["eval_queries_path"] = os.path.relpath(args.queries, dsrlib.ROOT).replace("\\", "/")
    result["eval_queries_sha256"] = dsrlib.sha256_file(args.queries)

    out = args.out or os.path.join(denselib.RESULTS_DIR, f"{run_id}.json")
    pq_out = args.per_query_out or os.path.join(denselib.RESULTS_DIR, f"{run_id}_per_query.jsonl")
    dsrlib.write_json(out, result)
    dsrlib.write_jsonl(pq_out, [slim_row(pq, chunk_meta) for pq in per_query])

    o = result["metrics"]["overall"]
    print("\n== overall (dev, qrels v2) ==")
    print(f"  strict   R@1={o['recall@1']:.3f} R@5={o['recall@5']:.3f} R@10={o['recall@10']:.3f} "
          f"MRR={o['mrr']:.3f} nDCG@5={o['ndcg@5']:.3f} nDCG@10={o['ndcg@10']:.3f}")
    print(f"  lenient  R@10={o['lenient_recall@10']:.3f} MRR={o['lenient_mrr']:.3f} "
          f"nDCG@10={o['lenient_ndcg@10']:.3f}")
    print(f"  graded   nDCG@5={o['graded_ndcg@5']:.3f} nDCG@10={o['graded_ndcg@10']:.3f}")
    print(f"  evidence hit@10={o.get('evidence_hit@10')} spanR@10={o.get('span_recall@10')} "
          f"full@10={o.get('full_evidence@10')}  (phase2 probe hit@10="
          f"{o.get('evidence_hit_phase2@10')})")
    print(f"  unjudged@10={o['unjudged@10']:.3f}")
    for t in ("plugin_discovery", "documentation_qa"):
        m = result["metrics"]["by_task_type_and_subtype"].get(t)
        if m:
            print(f"  {t:<20} n={m['n']:<4} R@10={m['recall@10']:.3f} MRR={m['mrr']:.3f} "
                  f"nDCG@10={m['ndcg@10']:.3f}")
    lat = result["latency"]["warm"]["total_ms"]
    print(f"\n  warm end-to-end P50={lat['p50_ms']:.2f}ms P95={lat['p95_ms']:.2f}ms  "
          f"cold prepare={result['latency']['cold']['prepare_seconds']}s")
    print(f"\nwrote {out}\n      {pq_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
