#!/usr/bin/env python3
"""Build Stage C inputs: for each accepted discovery query, gather other
candidate repos from BM25 and ask independent verifiers to judge them.

Input : data/eval/work/accepted.jsonl  (queries that passed Stage B)
Output: data/eval/work/expand/judge_<nn>.jsonl  (+ index json)

Each line is one query with up to --top-n candidate repos (excluding the seed),
each carrying the chunk that BM25 matched, a 700-char excerpt, the heading path
and the repo's README URL. Verifiers answer relevant / not_relevant / ambiguous.

    python scripts/prepare_expansion.py --config fixed_w512_o64 --top-n 8 --per-batch 8
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm25  # noqa: E402
import dsrlib  # noqa: E402

EXCERPT = 700


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--queries", default=os.path.join(dsrlib.EVAL_WORK, "accepted.jsonl"))
    ap.add_argument("--top-n", type=int, default=8)
    ap.add_argument("--per-batch", type=int, default=8)
    ap.add_argument("--out-dir", default=os.path.join(dsrlib.EVAL_WORK, "expand"))
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()
    index_path = os.path.join(dsrlib.WORK, "index", f"{args.config}.npz")
    idx = bm25.BM25.load(index_path)

    queries = [q for q in dsrlib.read_jsonl(args.queries)
               if q["task_type"] == "plugin_discovery"]
    os.makedirs(args.out_dir, exist_ok=True)
    print(f"{len(queries)} discovery queries; config={args.config} top_n={args.top_n}")

    # gather chunk ids we will need, then read their text once
    picks = []
    needed: set[str] = set()
    for q in queries:
        chunk_idx, chunk_scores = idx.search_chunks(q["query"], top_k=200)
        ranked = idx.aggregate_repos(chunk_idx, chunk_scores, agg="max")
        seed = q["seed_repo"]
        cands = [r for r in ranked if r["repo"] != seed][: args.top_n]
        picks.append((q, cands))
        for c in cands:
            needed.add(c["top_chunk_id"])

    meta: dict[str, dict] = {}
    chunk_path = os.path.join(dsrlib.CHUNKS, f"{args.config}.jsonl.gz")
    with gzip.open(chunk_path, "rt", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if row["chunk_id"] in needed:
                meta[row["chunk_id"]] = {
                    "heading_path": row["heading_path"],
                    "text": row["text"][:EXCERPT],
                    "repo_url": row["repo_url"],
                    "readme_url": row["readme_url"],
                }
    print(f"read {len(meta):,}/{len(needed):,} candidate chunks")

    rows = []
    for q, cands in picks:
        cand_rows = []
        for c in cands:
            m = meta.get(c["top_chunk_id"], {})
            cand_rows.append({
                "repo": c["repo"],
                "bm25_score": c["score"],
                "heading_path": m.get("heading_path"),
                "excerpt": m.get("text"),
                "repo_url": m.get("repo_url"),
                "readme_url": m.get("readme_url"),
            })
        rows.append({
            "query_id": q["query_id"],
            "query": q["query"],
            "subtype": q.get("subtype"),
            "seed_repo": q["seed_repo"],
            "seed_evidence": (q.get("evidence") or [{}])[0].get("evidence_text", "")[:300],
            "candidates": cand_rows,
        })

    batches = [rows[i:i + args.per_batch] for i in range(0, len(rows), args.per_batch)]
    manifest = {"dataset_id": frozen["dataset_id"], "config": args.config,
                "queries": len(rows), "batches": []}
    for i, batch in enumerate(batches, 1):
        path = os.path.join(args.out_dir, f"judge_{i:02d}.jsonl")
        n = dsrlib.write_jsonl(path, batch)
        manifest["batches"].append({"batch": i, "path": os.path.relpath(path, dsrlib.ROOT),
                                    "n": n, "sha256": dsrlib.sha256_file(path)})
        print(f"judge_{i:02d}: {n} queries")
    dsrlib.write_json(os.path.join(args.out_dir, "JUDGE_MANIFEST.json"), manifest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
