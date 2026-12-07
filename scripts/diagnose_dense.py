#!/usr/bin/env python3
"""Why does dense lose to BM25 here? Decompose the failure.

The repo-level aggregate hides two very different situations:

1. the right chunk was never retrieved (an embedding problem), or
2. the right chunk *was* retrieved but the repository ranking buried it
   (an aggregation problem).

This script separates them, then checks the aggregation choice and the
generic-chunk ("hub") hypothesis on the dev split.

    python scripts/diagnose_dense.py --model bge_m3
    python scripts/diagnose_dense.py --model bge_m3 --top-k 1000 --agg max top3mean sum
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dense_metrics as dm  # noqa: E402
import dsrlib  # noqa: E402
from evaluate_retrieval import load_chunk_meta  # noqa: E402

DEV = os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_dev.jsonl")


def agg_variants(chunk_idx, chunk_scores, repo_of_chunk, repo_names, chunk_ids):
    """Several repository aggregators over the same chunk ranking."""
    order = np.asarray(chunk_idx)
    scores = np.asarray(chunk_scores)
    repos = repo_of_chunk[order]
    buckets: dict[int, list[tuple[float, int]]] = {}
    for rid, sc, ci in zip(repos.tolist(), scores.tolist(), order.tolist()):
        buckets.setdefault(rid, []).append((sc, ci))

    def rank(fn):
        rows = []
        for rid, hits in buckets.items():
            rows.append((fn(hits), repo_names[rid], chunk_ids[hits[0][1]]))
        rows.sort(key=lambda r: (-r[0], r[1]))
        return [r[1] for r in rows], [r[0] for r in rows]

    out = {}
    out["max"] = rank(lambda h: h[0][0])
    out["top3mean"] = rank(lambda h: sum(s for s, _ in h[:3]) / len(h[:3]))
    out["max2mean"] = rank(lambda h: sum(s for s, _ in h[:2]) / len(h[:2]))
    out["sum_top3"] = rank(lambda h: sum(s for s, _ in h[:3]))
    # max, but require at least two supporting chunks to trust a repo
    out["max_x_sqrt_count"] = rank(lambda h: h[0][0] * (len(h) ** 0.5))
    out["max_plus_second"] = rank(
        lambda h: h[0][0] + (h[1][0] if len(h) > 1 else h[0][0] - 0.5))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--top-k", type=int, default=1000)
    ap.add_argument("--agg", nargs="*", default=["max", "top3mean", "sum_top3",
                                                 "max_x_sqrt_count", "max_plus_second"])
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    dsrlib.load_frozen()
    queries = list(dsrlib.read_jsonl(DEV))
    idx = denselib.DenseIndex.load(args.model)
    enc = denselib.load_encoder(args.model, device="cuda", require_cuda=True)
    print(f"{args.model}: {idx.n_docs:,} chunks, dim {idx.dim}; {len(queries)} dev queries")

    qvecs = enc.encode_queries([q["query"] for q in queries], batch_size=32)
    order, scores = idx.search_batch(qvecs, top_k=args.top_k)

    repo_of = idx.repo_of_chunk
    names = idx.repo_names
    cids = idx.chunk_ids

    # ---- chunk-level sanity
    levels = (10, 50, 100, 300, 1000)
    gold_repo_hit = {k: 0 for k in levels}
    n_distinct = []
    best_rank_of_seed = []
    seed_in_top = {k: 0 for k in levels}
    for qi, q in enumerate(queries):
        o = order[qi]
        gold = set(q["relevant_repos"])
        seed = set(q.get("seed_repos") or [])
        for k in levels:
            if k > args.top_k:
                continue
            repo_set = set(names[r] for r in repo_of[o[:k]].tolist())
            if repo_set & gold:
                gold_repo_hit[k] += 1
            if repo_set & seed:
                seed_in_top[k] += 1
        n_distinct.append(len(set(repo_of[o[:300]].tolist())))
        ranked, _ = agg_variants(o, scores[qi], repo_of, names, cids)["max"]
        r = next((i for i, x in enumerate(ranked, 1) if x in gold), None)
        best_rank_of_seed.append(r)

    n = len(queries)
    print("\n-- chunk-level: is a gold-repo chunk in the top-K chunks at all? --")
    for k in levels:
        if k > args.top_k:
            continue
        print(f"  gold repo present in chunk top-{k:<5} {gold_repo_hit[k]/n:.3f}   "
              f"(seed repo {seed_in_top[k]/n:.3f})")
    print(f"  distinct repos inside the top-300 chunks: mean {np.mean(n_distinct):.1f}, "
          f"min {min(n_distinct)}, max {max(n_distinct)}")
    found = [r for r in best_rank_of_seed if r]
    print(f"  best gold-repo rank via max aggregation: found {len(found)}/{n}, "
          f"median rank {np.median(found) if found else None}, "
          f"top-10 {sum(1 for r in found if r <= 10)/n:.3f}")

    # ---- aggregation sweep
    print("\n-- repository aggregation sweep (top-300 chunks) --")
    sweep = {}
    for name in args.agg:
        rows = []
        for qi, q in enumerate(queries):
            o, s = order[qi][:300], scores[qi][:300]
            variants = agg_variants(o, s, repo_of, names, cids)
            ranked = variants[name][0]
            sets = dm.label_sets(q)
            rows.append(dm.repo_metrics(ranked, sets))
        summary = dm.summarize(rows)
        sweep[name] = summary
        print(f"  {name:<18} R@1={summary['recall@1']:.3f} R@10={summary['recall@10']:.3f} "
              f"MRR={summary['mrr']:.3f} nDCG@10={summary['ndcg@10']:.3f}")

    # ---- hub analysis: are retrieved chunks generic?
    print("\n-- generic-chunk (hub) check --")
    probe_n = min(200, len(qvecs))
    sel = np.linspace(0, len(qvecs) - 1, probe_n).astype(int)
    P = qvecs[sel]
    sims = P @ idx.mat.T                      # (200, N)
    mean_sim = sims.mean(axis=0)
    hub_idx = np.argsort(-mean_sim)[: max(1, idx.n_docs // 100)]
    hub_set = set(hub_idx.tolist())
    hits, total = 0, 0
    for qi in range(len(queries)):
        o = order[qi][:300]
        hits += sum(1 for c in o.tolist() if c in hub_set)
        total += len(o)
    top1_hub = sum(1 for qi in range(len(queries)) if order[qi][0] in hub_set)
    print(f"  mean inter-query similarity: max {mean_sim.max():.3f}, "
          f"p99 {np.percentile(mean_sim, 99):.3f}, median {np.median(mean_sim):.3f}")
    print(f"  share of retrieved top-300 chunks that are top-1% hubs: {hits/total:.3f}")
    print(f"  queries whose rank-1 chunk is a hub: {top1_hub}/{len(queries)}")

    # ---- seed-repo self-check: can the model rank the evidence chunk first?
    print("\n-- within-repo evidence ranking --")
    needed = set()
    for qi in range(len(queries)):
        for c in order[qi][:50].tolist():
            needed.add(cids[c])
    meta = load_chunk_meta(os.path.join(dsrlib.CHUNKS, "md_cap512.jsonl.gz"), needed)
    cov_top1 = 0
    cov_any = 0
    ev_queries = 0
    for qi, q in enumerate(queries):
        evs = q.get("evidence") or []
        if not evs:
            continue
        ev_queries += 1
        top = order[qi][:50].tolist()
        got1 = any((meta.get(cids[c]) and dm.chunk_covers_span(
            meta[cids[c]]["text"], meta[cids[c]]["heading_path"], ev))
            for ev in evs for c in top[:1])
        got = any((meta.get(cids[c]) and dm.chunk_covers_span(
            meta[cids[c]]["text"], meta[cids[c]]["heading_path"], ev))
            for ev in evs for c in top)
        cov_top1 += int(bool(got1))
        cov_any += int(bool(got))
    print(f"  evidence span covered by rank-1 chunk: {cov_top1/ev_queries:.3f}")
    print(f"  evidence span covered by a top-50 chunk: {cov_any/ev_queries:.3f}")

    payload = {
        "model": args.model,
        "top_k": args.top_k,
        "chunk_level_gold_repo_presence": {k: v / n for k, v in gold_repo_hit.items()
                                           if k <= args.top_k},
        "distinct_repos_in_top300": {"mean": float(np.mean(n_distinct)),
                                    "min": int(min(n_distinct)), "max": int(max(n_distinct))},
        "aggregation_sweep": sweep,
        "hub": {"share_retrieved_top300_in_top1pct_hubs": hits / total,
                "queries_rank1_is_hub": top1_hub,
                "mean_sim_max": float(mean_sim.max()),
                "mean_sim_p99": float(np.percentile(mean_sim, 99)),
                "mean_sim_median": float(np.median(mean_sim))},
        "evidence_rank": {"n_queries": ev_queries,
                          "covered_by_rank1": cov_top1 / ev_queries,
                          "covered_by_top50": cov_any / ev_queries},
    }
    out = args.out or os.path.join(denselib.RESULTS_DIR, f"diagnose_{args.model}.json")
    dsrlib.write_json(out, payload)
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
