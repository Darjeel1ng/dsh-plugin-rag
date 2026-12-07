#!/usr/bin/env python3
"""Near-duplicate plugin confusability analysis.

The corpus contains many plugins that implement the *same* feature
(`dsh-token-usage` exists in a dozen variants). For a semantic embedding those
are nearly the same point in vector space; for BM25 the distinctive rare token in
the repository name is decisive. This script measures that directly:

* how many "sibling" repositories (sharing at least one distinctive name token
  with a gold repository) a query has, and
* how often each retriever puts a non-gold sibling into its top-10.

    python scripts/analyze_siblings.py --runs bm25_md_cap512_dev_v2 dense_bge_m3_dev_v2
    python scripts/analyze_siblings.py --all
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402

STOP_NAME_TOKENS = {"dsh", "plugin", "plugins", "the", "for", "and", "cli", "mcp", "deepseek"}


def name_tokens(full_name: str) -> set[str]:
    base = full_name.split("/")[-1].lower()
    return {t for t in re.split(r"[-_.]", base)
            if len(t) >= 3 and t not in STOP_NAME_TOKENS}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="*", default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", default=os.path.join(denselib.RESULTS_DIR, "sibling_analysis.json"))
    args = ap.parse_args()

    dsrlib.load_frozen()
    names = [rec["full_name"] for rec in dsrlib.read_jsonl(dsrlib.CORPUS_MANIFEST)]
    repo_tokens = [name_tokens(n) for n in names]
    inverted: dict[str, set[int]] = collections.defaultdict(set)
    for i, toks in enumerate(repo_tokens):
        for t in toks:
            inverted[t].add(i)
    index_of = {n: i for i, n in enumerate(names)}

    def siblings(gold: set[str]) -> set[str]:
        out: set[int] = set()
        for g in gold:
            i = index_of.get(g)
            if i is None:
                continue
            for t in repo_tokens[i]:
                out |= inverted[t]
            out.discard(i)
        return {names[i] for i in out} - gold

    queries = {q["query_id"]: q for q in dsrlib.read_jsonl(
        os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_dev.jsonl"))}

    per_query = []
    for q in queries.values():
        gold = set(q["relevant_repos"])
        per_query.append(len(siblings(gold)) if gold else 0)
    per_query_arr = np.asarray(per_query)

    run_ids = args.runs or []
    if args.all:
        run_ids = sorted(
            f[:-5] for f in os.listdir(denselib.RESULTS_DIR)
            if f.endswith(".json") and f[:6] in ("bm25_m", "dense_")
            and os.path.isfile(os.path.join(denselib.RESULTS_DIR, f[:-5] + "_per_query.jsonl")))
    if not run_ids:
        raise SystemExit("pass --runs <run_id> ... or --all")

    systems = {}
    for rid in run_ids:
        rows = list(dsrlib.read_jsonl(os.path.join(denselib.RESULTS_DIR,
                                                   f"{rid}_per_query.jsonl")))
        sib_slots = 0
        slots = 0
        rank1_sib = 0
        hit_at = {1: 0, 5: 0, 10: 0}
        for r in rows:
            gold = set(r["relevant_repos"])
            sib = siblings(gold)
            top = r["ranked_repos"][:10]
            slots += len(top)
            sib_slots += sum(1 for x in top if x in sib and x not in gold)
            if top and top[0] in sib and top[0] not in gold:
                rank1_sib += 1
            for k in hit_at:
                if set(top[:k]) & sib:
                    hit_at[k] += 1
        systems[rid] = {
            "sibling_share_of_top10": round(sib_slots / slots, 4) if slots else None,
            "rank1_is_non_gold_sibling_rate": round(rank1_sib / len(rows), 4),
            "queries_with_sibling_in_topk": {f"@{k}": round(v / len(rows), 4)
                                             for k, v in hit_at.items()},
            "n_queries": len(rows),
        }

    payload = {
        "analysis": "near_duplicate_plugin_confusability",
        "corpus_repos": len(names),
        "sibling_definition": "shares at least one distinctive repository-name token "
                              "(lower-case, >=3 chars, minus generic tokens) with a gold "
                              "repository for the same query",
        "siblings_per_query": {
            "mean": round(float(per_query_arr.mean()), 2),
            "median": float(np.median(per_query_arr)),
            "p90": float(np.percentile(per_query_arr, 90)),
            "max": int(per_query_arr.max()),
            "queries_ge_10": int((per_query_arr >= 10).sum()),
            "queries_ge_50": int((per_query_arr >= 50).sum()),
            "n_queries": int(per_query_arr.size),
        },
        "systems": systems,
    }
    dsrlib.write_json(args.out, payload)

    print(f"corpus {len(names):,} repos; siblings per query "
          f"mean {payload['siblings_per_query']['mean']}, "
          f"median {payload['siblings_per_query']['median']:.0f}, "
          f"p90 {payload['siblings_per_query']['p90']:.0f}")
    print(f"\n{'system':<44}{'sib in top10':>14}{'rank1 sib':>11}")
    for rid, s in systems.items():
        print(f"{rid:<44}{s['sibling_share_of_top10']:>14.3f}"
              f"{s['rank1_is_non_gold_sibling_rate']:>11.3f}")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
