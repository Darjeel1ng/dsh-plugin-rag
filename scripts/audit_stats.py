#!/usr/bin/env python3
"""Automated audit statistics over the frozen Phase 2 evaluation set.

Read-only: reads the eval files, the corpus index, the chunk files and the
existing BM25 indexes; writes only into data/audit/ and results/.

Produces
  results/audit_stats.json          per-query signals + global aggregates
  data/audit/pooling_simulation.json  how much the BM25 top-k pool depends on
                                      which BM25 configuration built it

The pooling simulation uses only the four BM25 indexes that Phase 2 already
built; it is an analysis of existing artifacts, not a new retrieval experiment.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm25  # noqa: E402
import dsrlib  # noqa: E402

CONFIGS = ["fixed_w256_o64", "fixed_w512_o64", "md_cap512", "md_cap1024"]
CJK_RE = re.compile(r"[\u3400-\u9fff]")
IDENT_RE = re.compile(r"`[^`]+`|--[a-z0-9-]+|@[a-z0-9_-]+/")

# constraint / environment vocabulary used to surface multi-constraint queries
CONSTRAINT_PATTERNS = {
    "windows": r"\bwindows\b|\bwin32\b|\bwin10\b|\bwin11\b",
    "macos": r"\bmacos\b|\bmac os\b|\bapple silicon\b",
    "linux": r"\blinux\b|\bubuntu\b|\bdebian\b",
    "web_profile": r"\bweb profile\b|\bweb ui\b|\bbrowser\b",
    "desktop": r"\bdesktop\b|\belectron\b|\btray\b",
    "local_only": r"\blocal[- ]only\b|\boffline\b|\bair[- ]gapped\b|\bno external (api|service)\b",
    "privacy": r"\bprivacy\b|\bprivate\b|\bredact\b|\bno telemetry\b",
    "no_network": r"\bwithout (a )?network\b|\bno network\b|\bno internet\b",
    "cli": r"\bcli\b|\bcommand[- ]line\b|\bshell\b",
    "config_flags": r"--[a-z0-9-]+|\b[a-z]+[A-Z][a-zA-Z]+\b",
    "credentials": r"\bapi key\b|\bcredential\b|\btoken\b",
    "proxy": r"\bproxy\b|\bhttp_proxy\b",
    "docker": r"\bdocker\b|\bcontainer\b",
    "ci": r"\bci\b|\bpipeline\b|\bgithub actions\b",
    "multi_user": r"\bteam\b|\bmulti[- ]user\b|\btenant\b",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool-depth", type=int, default=10)
    ap.add_argument("--out-stats", default=os.path.join(dsrlib.RESULTS, "audit_stats.json"))
    ap.add_argument("--out-pooling", default=os.path.join(dsrlib.DATA, "audit", "pooling_simulation.json"))
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()
    dev = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl")))
    test = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))
    queries = dev + test

    offsets = json.load(open(os.path.join(dsrlib.WORK, "corpus_index.json"),
                             encoding="utf-8"))["offsets"]

    # ---------------------------------------------------------------- corpus language baseline
    cjk_cache: dict[str, float] = {}

    def cjk_ratio(name: str) -> float:
        if name in cjk_cache:
            return cjk_cache[name]
        off = offsets.get(name)
        if off is None:
            cjk_cache[name] = 0.0
            return 0.0
        with open(dsrlib.CORPUS, "rb") as fh:
            fh.seek(off)
            text = json.loads(fh.readline())["readme"]
        r = len(CJK_RE.findall(text)) / max(1, len(text))
        cjk_cache[name] = r
        return r

    # ---------------------------------------------------------------- per-query signals
    rows = []
    dup_pairs = []
    for q in queries:
        text = q["query"]
        low = text.lower()
        constraints = [name for name, pat in CONSTRAINT_PATTERNS.items()
                       if re.search(pat, low)]
        ident = IDENT_RE.findall(text)
        ev = q.get("evidence") or []
        rel = q["relevant_repos"]
        amb = q.get("ambiguous_repos") or []
        ev_repos = {e.get("repo") for e in ev}
        seed_cjk = cjk_ratio(q["seed_repos"][0])

        row = {
            "query_id": q["query_id"],
            "split": q.get("split"),
            "task_type": q["task_type"],
            "subtype": q["subtype"],
            "n_relevant": len(rel),
            "n_ambiguous": len(amb),
            "n_non_seed_relevant": len([r for r in rel if r not in q["seed_repos"]]),
            "n_evidence": len(ev),
            "evidence_covers_all_relevant": set(rel) <= ev_repos,
            "evidence_on_seed_only": bool(ev_repos) and ev_repos <= set(q["seed_repos"]),
            "constraints": constraints,
            "n_constraints": len(constraints),
            "n_identifiers": len(ident),
            "words": len(text.split()),
            "seed_cjk_ratio": round(seed_cjk, 4),
            "seed_is_english_dominant": seed_cjk <= 0.10,
            "leakage_flag": q.get("leakage_check"),
            "generation_role": q.get("generation_role"),
        }
        rows.append(row)

    # near-duplicate intent scan (token Jaccard, below the Phase 2 0.85 cutoff)
    toks = [(r["query_id"], {t for t in dsrlib.tokenize(q["query"]) if len(t) > 2})
            for r, q in zip(rows, queries)]
    for i in range(len(toks)):
        for j in range(i + 1, len(toks)):
            a, b = toks[i][1], toks[j][1]
            inter = len(a & b)
            union = len(a | b) or 1
            jac = inter / union
            if jac >= 0.50:
                dup_pairs.append({"a": toks[i][0], "b": toks[j][0], "jaccard": round(jac, 3)})
    dup_pairs.sort(key=lambda x: -x["jaccard"])

    # ---------------------------------------------------------------- pooling simulation
    pooling = {
        "configs": CONFIGS,
        "depth": args.pool_depth,
        "queries": len(queries),
        "per_config": {},
        "union": {},
        "missed_by_other_configs": {},
    }
    repo_hits: dict[str, dict[str, list[str]]] = defaultdict(dict)
    for cfg in CONFIGS:
        index_path = os.path.join(dsrlib.WORK, "index", f"{cfg}.npz")
        idx = bm25.BM25.load(index_path)
        print(f"simulating pool: {cfg} ...", flush=True)
        sizes = []
        for q in queries:
            ci, cs = idx.search_chunks(q["query"], top_k=200)
            ranked = idx.aggregate_repos(ci, cs, agg="max")[: args.pool_depth]
            repos = [r["repo"] for r in ranked]
            repo_hits[q["query_id"]][cfg] = repos
            sizes.append(len(repos))
        pooling["per_config"][cfg] = {
            "mean_repos_per_query": round(sum(sizes) / len(sizes), 2),
            "min": min(sizes), "max": max(sizes),
        }
        del idx

    union_sizes = []
    multi_system_gain = []
    for q in queries:
        qid = q["query_id"]
        sets = [set(repo_hits[qid][c]) for c in CONFIGS]
        union = set().union(*sets)
        union_sizes.append(len(union))
        # how many repos a single config misses that at least one other config found
        for c in CONFIGS:
            others = set().union(*[s for i, s in enumerate(sets) if CONFIGS[i] != c])
            multi_system_gain.append(len(others - set(repo_hits[qid][c])))
    pooling["union"] = {
        "mean_union_repos_per_query": round(sum(union_sizes) / len(union_sizes), 2),
        "min": min(union_sizes), "max": max(union_sizes),
        "mean_extra_from_multi_config": round(
            sum(union_sizes) / len(union_sizes)
            - sum(v["mean_repos_per_query"] for v in pooling["per_config"].values()) / len(CONFIGS), 2),
    }

    # how many *currently relevant* repos would each single BM25 config miss?
    missed = {}
    for cfg in CONFIGS:
        miss = 0
        total = 0
        for q in queries:
            pool = set(repo_hits[q["query_id"]][cfg])
            for r in q["relevant_repos"]:
                total += 1
                if r not in pool:
                    miss += 1
        missed[cfg] = {"gold_repos_outside_pool": miss, "gold_total": total,
                       "rate": round(miss / max(1, total), 4)}
    pooling["missed_by_other_configs"] = missed

    # Phase 2 judged ONLY non-seed candidates (the seed is relevant by
    # construction and never went through expansion judging). Recompute the
    # label counts from the verdict files so the two are never conflated.
    verdict_dir = os.path.join(dsrlib.EVAL_WORK, "expand")
    label_counts: Counter = Counter()
    if os.path.isdir(verdict_dir):
        for name in sorted(os.listdir(verdict_dir)):
            if name.startswith("verdicts_") and name.endswith(".jsonl"):
                for v in dsrlib.read_jsonl(os.path.join(verdict_dir, name)):
                    label_counts[v.get("label")] += 1
    seed_labels = sum(len(q["seed_repos"]) for q in queries)
    non_seed_judged = sum(label_counts.values())
    pooling["phase2_labels"] = {
        "seed_relevant": seed_labels,
        "non_seed_judged": non_seed_judged,
        "non_seed_relevant": label_counts.get("relevant", 0),
        "non_seed_ambiguous": label_counts.get("ambiguous", 0),
        "non_seed_not_relevant": label_counts.get("not_relevant", 0),
        "relevant_total": seed_labels + label_counts.get("relevant", 0),
        "ambiguous_total": label_counts.get("ambiguous", 0),
    }
    pooling["judged_pairs_phase2"] = non_seed_judged
    pooling["estimated_new_pairs_per_system"] = round(
        pooling["union"]["mean_union_repos_per_query"] * len(queries), 1)

    dsrlib.write_json(args.out_pooling, pooling)

    # ---------------------------------------------------------------- aggregates
    def dist(key):
        return dict(Counter(r[key] for r in rows))

    stats = {
        "dataset_id": frozen["dataset_id"],
        "queries": len(queries),
        "splits": dict(Counter(r["split"] for r in rows)),
        "task_type": dist("task_type"),
        "subtype": dist("subtype"),
        "difficulty": dict(Counter(q.get("difficulty") for q in queries)),
        "specificity": dict(Counter(q.get("specificity") for q in queries)),
        "generation_role": dist("generation_role"),
        "multi_relevant": sum(1 for r in rows if r["n_relevant"] > 1),
        "with_ambiguous": sum(1 for r in rows if r["n_ambiguous"] > 0),
        "constraint_counts": {
            "with_any_constraint": sum(1 for r in rows if r["n_constraints"]),
            "ge2": sum(1 for r in rows if r["n_constraints"] >= 2),
            "ge3": sum(1 for r in rows if r["n_constraints"] >= 3),
            "by_constraint": dict(Counter(c for r in rows for c in r["constraints"]).most_common()),
        },
        "evidence": {
            "queries_with_evidence": sum(1 for r in rows if r["n_evidence"]),
            "evidence_only_on_seed": sum(1 for r in rows if r["evidence_on_seed_only"]),
            "evidence_covers_all_relevant": sum(1 for r in rows if r["evidence_covers_all_relevant"]),
            "queries_without_evidence_for_extra_relevant": sum(
                1 for r in rows if r["n_non_seed_relevant"] and not r["evidence_covers_all_relevant"]),
        },
        "language": {
            "seed_english_dominant": sum(1 for r in rows if r["seed_is_english_dominant"]),
            "seed_mixed_or_cjk": sum(1 for r in rows if not r["seed_is_english_dominant"]),
        },
        "duplicate_intent_pairs_ge_0.50": len(dup_pairs),
        "duplicate_intent_top": dup_pairs[:20],
        "leakage_flagged": sum(1 for r in rows if r["leakage_flag"] not in (None, "passed")),
        "per_query": rows,
    }
    dsrlib.write_json(args.out_stats, stats)

    print(f"queries              : {len(queries)}  {stats['splits']}")
    print(f"multi-relevant       : {stats['multi_relevant']}")
    print(f"with ambiguous       : {stats['with_ambiguous']}")
    print(f"queries with >=2 constraints: {stats['constraint_counts']['ge2']}")
    print(f"evidence covers all relevant: {stats['evidence']['evidence_covers_all_relevant']}")
    print(f"dup-intent pairs >=0.50: {len(dup_pairs)}")
    print(f"pool union/query      : {pooling['union']['mean_union_repos_per_query']}")
    print(f"gold outside single-config pool: {missed}")
    print(f"wrote {args.out_stats}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
