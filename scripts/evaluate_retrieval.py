#!/usr/bin/env python3
"""Repo-level retrieval evaluation harness for BM25 chunk retrieval.

Pipeline: query -> BM25 chunk ranking -> repo aggregation -> ranked repos.

Reports, separately for overall / plugin_discovery / documentation_qa (and for
each subtype):

    Recall@1, Recall@5, Recall@10, MRR, nDCG@5, nDCG@10

plus an evidence-level diagnostic (Evidence Hit@K): whether the chunk that
retrieval actually returned contains the recorded evidence text.

    python scripts/evaluate_retrieval.py --config fixed_w512_o64 --split dev
    python scripts/evaluate_retrieval.py --config fixed_w512_o64 --split test \
        --k1 1.2 --b 0.75 --agg max --out results/bm25_test_results.json
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm25  # noqa: E402
import dsrlib  # noqa: E402

K_LIST = (1, 5, 10)
REPORT_DEPTH = 100
WS_RE = re.compile(r"\s+")


def norm_text(s: str) -> str:
    return WS_RE.sub(" ", s or "").strip().lower()


def dcg(rels: list[int], k: int) -> float:
    return sum(r / math.log2(i + 2) for i, r in enumerate(rels[:k]) if r)


def ndcg(ranked: list[str], relevant: set[str], k: int) -> float:
    rels = [1 if r in relevant else 0 for r in ranked[:k]]
    ideal = [1] * min(len(relevant), k)
    idcg = dcg(ideal, k)
    return (dcg(rels, k) / idcg) if idcg else 0.0


def metrics_for(ranked: list[str], relevant: set[str]) -> dict:
    out = {}
    for k in K_LIST:
        topk = set(ranked[:k])
        out[f"recall@{k}"] = len(topk & relevant) / len(relevant) if relevant else 0.0
    mrr = 0.0
    for i, repo in enumerate(ranked, 1):
        if repo in relevant:
            mrr = 1.0 / i
            break
    out["mrr"] = mrr
    for k in (5, 10):
        out[f"ndcg@{k}"] = ndcg(ranked, relevant, k)
    return out


def mean_metrics(rows: list[dict]) -> dict:
    if not rows:
        return {}
    keys = [k for k in rows[0] if k.startswith(("recall@", "ndcg@"))] + ["mrr"]
    return {k: round(sum(r[k] for r in rows) / len(rows), 4) for k in keys}


def load_chunk_meta(chunk_path: str, needed: set[str]) -> dict[str, dict]:
    """Second pass over the chunk file, keeping only the chunks we will report."""
    out: dict[str, dict] = {}
    with gzip.open(chunk_path, "rt", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            cid = row["chunk_id"]
            if cid in needed:
                out[cid] = {
                    "chunk_id": cid,
                    "full_name": row["full_name"],
                    "heading_path": row["heading_path"],
                    "repo_url": row["repo_url"],
                    "readme_url": row["readme_url"],
                    "token_count": row["token_count"],
                    "text": row["text"],
                }
    return out


def evidence_hit(evidence: list[dict], chunk_meta: dict[str, dict],
                 repo_ranked: list[str], repo_top_chunks: dict[str, list[str]],
                 k_repos: int) -> int:
    """1 if any top-k repo's returned chunk contains the evidence text."""
    top_repos = set(repo_ranked[:k_repos])
    for ev in evidence or []:
        repo = ev.get("repo")
        if repo not in top_repos:
            continue
        needle = norm_text(ev.get("evidence_text") or "")[:160]
        section = norm_text(ev.get("readme_section") or "")
        for cid in repo_top_chunks.get(repo, []):
            cm = chunk_meta.get(cid)
            if not cm:
                continue
            if needle and needle in norm_text(cm["text"]):
                return 1
            if section and section in norm_text(cm["heading_path"]):
                return 1
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--queries", required=True, help="eval JSONL (dev or test)")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--k1", type=float, default=1.2)
    ap.add_argument("--b", type=float, default=0.75)
    ap.add_argument("--agg", default="max", choices=["max", "top3mean", "sum"])
    ap.add_argument("--agg-topn", type=int, default=3)
    ap.add_argument("--chunk-topk", type=int, default=300)
    ap.add_argument("--out", required=True)
    ap.add_argument("--per-query-out", default=None)
    ap.add_argument("--eval-id", default=None)
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()
    index_path = os.path.join(dsrlib.WORK, "index", f"{args.config}.npz")
    if not os.path.isfile(index_path):
        print(f"missing index: {index_path} (run build_bm25.py)", file=sys.stderr)
        return 2
    chunks_path = os.path.join(dsrlib.CHUNKS, f"{args.config}.jsonl.gz")

    queries = list(dsrlib.read_jsonl(args.queries))
    queries_sha = dsrlib.sha256_file(args.queries)

    # The test split is locked: refuse to evaluate a test file whose hash does not
    # match the one recorded when the eval set was frozen.
    eval_manifest_path = os.path.join(dsrlib.EVAL, "EVAL_DATASET_MANIFEST.json")
    if os.path.isfile(eval_manifest_path):
        with open(eval_manifest_path, "r", encoding="utf-8") as fh:
            em = json.load(fh)
        locked = (em.get("protocol") or {}).get("test_sha256")
        if args.split == "test" and locked and queries_sha != locked:
            raise SystemExit(
                f"refusing to run: {args.queries} sha256 {queries_sha[:12]} does not match "
                f"the locked test hash {locked[:12]}"
            )
        dev_locked = (em.get("files") or {}).get("dev", {}).get("sha256")
        if args.split == "dev" and dev_locked and queries_sha != dev_locked:
            print(f"warning: dev file hash {queries_sha[:12]} != manifest {dev_locked[:12]}")

    print(f"loaded {len(queries)} {args.split} queries; config={args.config} "
          f"agg={args.agg} k1={args.k1} b={args.b}")

    idx = bm25.BM25.load(index_path)
    per_query = []
    needed_chunks: set[str] = set()
    for q in queries:
        chunk_idx, chunk_scores = idx.search_chunks(q["query"], top_k=args.chunk_topk,
                                                   k1=args.k1, b=args.b)
        ranked = idx.aggregate_repos(chunk_idx, chunk_scores, agg=args.agg, topn=args.agg_topn)
        ranked = ranked[:REPORT_DEPTH]
        repo_ranked = [r["repo"] for r in ranked]
        relevant = set(q.get("relevant_repos") or [])
        m = metrics_for(repo_ranked, relevant)
        repo_top_chunks: dict[str, list[str]] = {}
        for r in ranked:
            cid = r["top_chunk_id"]
            repo_top_chunks.setdefault(r["repo"], []).append(cid)
            needed_chunks.add(cid)
        per_query.append({
            "query_id": q["query_id"],
            "query": q["query"],
            "task_type": q.get("task_type"),
            "subtype": q.get("subtype"),
            "difficulty": q.get("difficulty"),
            "split": q.get("split", args.split),
            "n_relevant": len(relevant),
            "relevant_repos": sorted(relevant),
            "ranked_repos": repo_ranked[:50],
            "repo_top_chunks": {k: v[:3] for k, v in repo_top_chunks.items()},
            "metrics": m,
            "_ranked_full": ranked[:20],
        })

    chunk_meta = load_chunk_meta(chunks_path, needed_chunks)
    print(f"resolved metadata for {len(chunk_meta):,} of {len(needed_chunks):,} needed chunks")

    for pq, q in zip(per_query, queries):
        pq["evidence_hit@10"] = evidence_hit(q.get("evidence") or [], chunk_meta,
                                             pq["ranked_repos"], pq["repo_top_chunks"], 10)
        pq["evidence_hit@20"] = evidence_hit(q.get("evidence") or [], chunk_meta,
                                             pq["ranked_repos"], pq["repo_top_chunks"], 20)

    def rows_for(pred) -> list[dict]:
        return [pq["metrics"] for pq in per_query if pred(pq)]

    overall = mean_metrics(rows_for(lambda pq: True))
    by_task = {
        t: {"n": len(rows_for(lambda pq, t=t: pq["task_type"] == t)),
            "metrics": mean_metrics(rows_for(lambda pq, t=t: pq["task_type"] == t))}
        for t in sorted({pq["task_type"] for pq in per_query})
    }
    by_subtype = {}
    for t in sorted({pq["task_type"] for pq in per_query}):
        subs = sorted({pq["subtype"] for pq in per_query if pq["task_type"] == t})
        for s in subs:
            key = f"{t}:{s}"
            sel = rows_for(lambda pq, t=t, s=s: pq["task_type"] == t and pq["subtype"] == s)
            by_subtype[key] = {"n": len(sel), "metrics": mean_metrics(sel)}

    ev10 = sum(pq["evidence_hit@10"] for pq in per_query) / len(per_query)
    ev20 = sum(pq["evidence_hit@20"] for pq in per_query) / len(per_query)

    result = {
        "eval_id": args.eval_id or os.path.basename(args.queries).replace(".jsonl", ""),
        "split": args.split,
        "dataset_id": frozen["dataset_id"],
        "config": {
            "chunking": args.config,
            "aggregation": args.agg,
            "agg_topn": args.agg_topn,
            "k1": args.k1,
            "b": args.b,
            "chunk_topk": args.chunk_topk,
            "bm25": "Okapi BM25, idf=ln(1+(N-df+0.5)/(df+0.5))",
            "tokenizer": "dsrlib.tokenize (identifier-preserving, lowercased)",
            "index_sha256": idx.index_sha256,
        },
        "queries": len(per_query),
        "metrics": {"overall": overall, "by_task_type": by_task, "by_subtype": by_subtype},
        "evidence": {"evidence_hit@10": round(ev10, 4), "evidence_hit@20": round(ev20, 4)},
        "eval_queries_sha256": dsrlib.sha256_file(args.queries),
    }

    dsrlib.write_json(args.out, result)

    if args.per_query_out:
        slim = []
        for pq in per_query:
            row = {k: v for k, v in pq.items() if k != "_ranked_full"}
            row["top_repos"] = [
                {
                    "rank": i + 1,
                    "repo": r["repo"],
                    "score": r["score"],
                    "top_chunk_id": r["top_chunk_id"],
                    "top_chunk_score": r["top_chunk_score"],
                    "n_hit_chunks": r["n_hit_chunks"],
                    "heading_path": chunk_meta.get(r["top_chunk_id"], {}).get("heading_path"),
                    "chunk_preview": (chunk_meta.get(r["top_chunk_id"], {}).get("text") or "")[:240],
                    "readme_url": chunk_meta.get(r["top_chunk_id"], {}).get("readme_url"),
                }
                for i, r in enumerate(pq["_ranked_full"])
            ]
            slim.append(row)
        dsrlib.write_jsonl(args.per_query_out, slim)

    def fmt(m: dict) -> str:
        return (f"R@1={m.get('recall@1', 0):.3f} R@5={m.get('recall@5', 0):.3f} "
                f"R@10={m.get('recall@10', 0):.3f} MRR={m.get('mrr', 0):.3f} "
                f"nDCG@5={m.get('ndcg@5', 0):.3f} nDCG@10={m.get('ndcg@10', 0):.3f}")

    print("\n== overall ==")
    print(fmt(overall))
    for t, v in by_task.items():
        print(f"{t:<20} n={v['n']:<4} {fmt(v['metrics'])}")
    print(f"\nevidence hit@10={ev10:.3f}  hit@20={ev20:.3f}")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
