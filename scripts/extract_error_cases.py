#!/usr/bin/env python3
"""Pull concrete, quotable failure cases for the error-analysis report.

Each case is a full record (query, gold, both systems' rankings, the returned
chunks) so a reader can verify the interpretation rather than trust it.

    python scripts/extract_error_cases.py --dense dense_qwen3_emb_06b_dev_v2
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402

BASELINE = "bm25_md_cap512_dev_v2"


def load(run_id: str) -> dict[str, dict]:
    path = os.path.join(denselib.RESULTS_DIR, f"{run_id}_per_query.jsonl")
    return {r["query_id"]: r for r in dsrlib.read_jsonl(path)}


def gold_in_top(row: dict, k: int = 10) -> bool:
    return bool(set(row["ranked_repos"][:k]) & set(row["relevant_repos"]))


def slim(row: dict, k: int = 10) -> dict:
    gold = set(row["relevant_repos"])
    out = {
        "top_repos": row["ranked_repos"][:k],
        "gold_rank": next((i for i, r in enumerate(row["ranked_repos"], 1) if r in gold), None),
        "recall@10": row["metrics"]["recall@10"],
        "mrr": row["metrics"]["mrr"],
        "ndcg@10": row["metrics"]["ndcg@10"],
        "evidence_hit@10": row.get("evidence_hit@10"),
        "span_recall@10": row.get("span_recall@10"),
    }
    # annotate the top-5 with the returned chunk so the failure mode is visible
    tops = []
    for t in (row.get("top_repos") or [])[:5]:
        tops.append({
            "rank": t["rank"], "repo": t["repo"], "is_gold": t["repo"] in gold,
            "heading_path": t["heading_path"],
            "chunk_preview": (t["chunk_preview"] or "")[:260],
        })
    out["top5_detail"] = tops
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dense", default="dense_qwen3_emb_06b_dev_v2")
    ap.add_argument("--out", default=os.path.join(denselib.RESULTS_DIR, "error_cases.json"))
    ap.add_argument("--per-bucket", type=int, default=6)
    args = ap.parse_args()

    dsrlib.load_frozen()
    queries = {q["query_id"]: q for q in dsrlib.read_jsonl(
        os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_dev.jsonl"))}
    bm = load(BASELINE)
    dn = load(args.dense)

    buckets = {"dense_only": [], "bm25_only": [], "both_miss": [],
               "repo_hit_evidence_miss": [], "both_hit_but_dense_ranked_worse": []}
    for qid, q in queries.items():
        b, d = bm[qid], dn[qid]
        bh, dh = gold_in_top(b), gold_in_top(d)
        base = {
            "query_id": qid,
            "query": q["query"],
            "task_type": q["task_type"],
            "subtype": q["subtype"],
            "difficulty": q["difficulty"],
            "specificity": q["specificity"],
            "gold": sorted(q["relevant_repos"]),
            "partial": sorted(q.get("partially_relevant_repos") or []),
            "evidence": [{"repo": e.get("repo"), "section": e.get("readme_section"),
                          "text": (e.get("evidence_text") or "")[:300]}
                         for e in (q.get("evidence") or [])],
        }
        if dh and not bh:
            buckets["dense_only"].append({**base, "bm25": slim(b), "dense": slim(d)})
        elif bh and not dh:
            buckets["bm25_only"].append({**base, "bm25": slim(b), "dense": slim(d)})
        elif not bh and not dh:
            buckets["both_miss"].append({**base, "bm25": slim(b), "dense": slim(d)})
        if bh and not (b.get("evidence_hit@10") or 0):
            buckets["repo_hit_evidence_miss"].append({**base, "bm25": slim(b), "dense": slim(d)})
        if bh and dh:
            gain_b = b["metrics"]["ndcg@10"]
            gain_d = d["metrics"]["ndcg@10"]
            if gain_d + 0.15 < gain_b:
                buckets["both_hit_but_dense_ranked_worse"].append(
                    {**base, "bm25": slim(b), "dense": slim(d)})

    # rank within each bucket by how stark the contrast is
    buckets["dense_only"].sort(key=lambda c: -(c["dense"]["ndcg@10"] -
                                               c["bm25"]["ndcg@10"]))
    buckets["bm25_only"].sort(key=lambda c: (c["dense"]["mrr"] - c["bm25"]["mrr"]))
    buckets["repo_hit_evidence_miss"].sort(
        key=lambda c: -(c["bm25"]["recall@10"] - (c["bm25"]["evidence_hit@10"] or 0)))

    out = {
        "version": "phase3a-error-cases/v1",
        "baseline": BASELINE,
        "dense_system": args.dense,
        "qrels_version": "dsh-readme-eval/v2",
        "split": "dev",
        "counts": {k: len(v) for k, v in buckets.items()},
        "cases": {k: v[:args.per_bucket] for k, v in buckets.items()},
    }
    dsrlib.write_json(args.out, out)

    print(f"dense={args.dense} vs {BASELINE}")
    for k, v in buckets.items():
        print(f"  {k:<34} {len(v)}")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
