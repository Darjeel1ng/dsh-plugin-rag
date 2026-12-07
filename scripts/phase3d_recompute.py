#!/usr/bin/env python3
"""Phase 3D — independent recomputation of the main table from disk.

This script deliberately does not import the evaluation pipeline. It reads the
persisted per-query rankings and the v4-test qrels, implements strict nDCG,
recall and MRR again, and recomputes the paired bootstrap with the frozen seed.
It then compares every headline number with `phase3d_evaluation.json` and checks
the sample counts, denominators, pool depth and confidence intervals.

    python scripts/phase3d_recompute.py
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

V4 = os.path.join(dsrlib.DATA, "eval_reviewed", "v4_test")
RANK_DIR = os.path.join(dsrlib.RESULTS, "phase3d_test", "rankings")
EVAL = os.path.join(dsrlib.RESULTS, "phase3d_test", "phase3d_evaluation.json")
OUT = os.path.join(dsrlib.RESULTS, "phase3d_test", "RECOMPUTE_CHECK.json")
SYS = ("bm25", "dense", "hybrid")
DEPTH = {"plugin_discovery": 10, "documentation_qa": 5}
BOOT, SEED = 10000, 20261205


def dcg(gains: list[int]) -> float:
    return sum(g / math.log2(i + 2) for i, g in enumerate(gains) if g)


def ndcg_binary(ranked: list[str], relevant: set[str], k: int) -> float:
    gains = [1 if r in relevant else 0 for r in ranked[:k]]
    ideal = [1] * min(len(relevant), k)
    idcg = dcg(ideal)
    return dcg(gains) / idcg if idcg else 0.0


def recall_at(ranked: list[str], relevant: set[str], k: int) -> float:
    return len(set(ranked[:k]) & relevant) / len(relevant) if relevant else 0.0


def mrr(ranked: list[str], relevant: set[str]) -> float:
    for i, r in enumerate(ranked, 1):
        if r in relevant:
            return 1.0 / i
    return 0.0


def bootstrap(a: list[float], b: list[float]) -> dict:
    d = np.asarray(a) - np.asarray(b)
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(d), size=(BOOT, len(d)))
    means = d[idx].mean(axis=1)
    return {"delta": round(float(d.mean()), 4),
            "ci95_low": round(float(np.percentile(means, 2.5)), 4),
            "ci95_high": round(float(np.percentile(means, 97.5)), 4),
            "n_queries": int(len(d))}


def main() -> int:
    queries = {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V4, "eval_test.jsonl"))}
    per = {qid: {"strict": set(q.get("relevant_repos") or [])} for qid, q in queries.items()}
    judged = {}
    for r in dsrlib.read_jsonl(os.path.join(V4, "judged_pairs_v4_test.jsonl")):
        judged[r["pair_id"]] = r["label"]
    runs = {s: {r["query_id"]: r for r in dsrlib.read_jsonl(
        os.path.join(RANK_DIR, f"{s}_test_per_query.jsonl"))} for s in SYS}
    ev = json.load(open(EVAL, encoding="utf-8"))

    rows = {s: [] for s in SYS}
    for qid, q in queries.items():
        depth = DEPTH[q["task_type"]]
        rel = per[qid]["strict"]
        for s in SYS:
            ranked = runs[s][qid]["ranked_repos"][:depth]
            rows[s].append({"query_id": qid, "task_type": q["task_type"], "depth": depth,
                            "ndcg": ndcg_binary(ranked, rel, depth),
                            "recall": recall_at(ranked, rel, depth),
                            "mrr": mrr(ranked, rel)})
    summary = {s: {k: round(sum(r[k] for r in rows[s]) / len(rows[s]), 4)
                   for k in ("ndcg", "recall", "mrr")} for s in SYS}

    boot = {}
    for s in SYS:
        if s == "bm25":
            continue
        boot[s] = {k: bootstrap([r[k] for r in rows[s]], [r[k] for r in rows["bm25"]])
                   for k in ("ndcg", "recall", "mrr")}

    checks = []
    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    check("queries_164", len(queries) == 164, str(len(queries)))
    check("depth_split_93_71",
          sum(1 for q in queries.values() if q["task_type"] == "plugin_discovery") == 93
          and sum(1 for q in queries.values() if q["task_type"] == "documentation_qa") == 71)
    check("all_runs_164", all(len(runs[s]) == 164 for s in SYS))
    check("rankings_depth_respected",
          all(len(runs[s][qid]["ranked_repos"][:DEPTH[q["task_type"]]]) == DEPTH[q["task_type"]]
              for s in SYS for qid, q in queries.items()))
    for s in SYS:
        stored = ev["pool_depth"][s]["overall"]
        check(f"{s}:ndcg_matches", abs(summary[s]["ndcg"] - stored["strict_ndcg_at_depth"]) <= 1e-4,
              f"recomputed {summary[s]['ndcg']} vs stored {stored['strict_ndcg_at_depth']}")
        check(f"{s}:recall_matches",
              abs(summary[s]["recall"] - stored["strict_recall_at_depth"]) <= 1e-4,
              f"recomputed {summary[s]['recall']} vs stored {stored['strict_recall_at_depth']}")
        check(f"{s}:mrr_matches", abs(summary[s]["mrr"] - stored["mrr"]) <= 1e-4,
              f"recomputed {summary[s]['mrr']} vs stored {stored['mrr']}")
    stored_boot = ev["bootstrap"]["hybrid_minus_bm25:pool"]["strict_ndcg_at_depth"]
    rb = boot["hybrid"]["ndcg"]
    check("bootstrap_n", stored_boot["n_queries"] == 164 == rb["n_queries"],
          f"{rb['n_queries']}")
    check("bootstrap_delta_matches", abs(rb["delta"] - stored_boot["delta"]) <= 1e-4,
          f"{rb['delta']} vs {stored_boot['delta']}")
    check("bootstrap_ci_low_matches", abs(rb["ci95_low"] - stored_boot["ci95_low"]) <= 1e-4,
          f"{rb['ci95_low']} vs {stored_boot['ci95_low']}")
    check("bootstrap_ci_high_matches", abs(rb["ci95_high"] - stored_boot["ci95_high"]) <= 1e-4,
          f"{rb['ci95_high']} vs {stored_boot['ci95_high']}")
    # denominator: strict positives counted from the qrels lists must equal the
    # judged table's relevant labels for every query
    denom_bad = []
    for qid, q in queries.items():
        n_list = len(q.get("relevant_repos") or [])
        n_judged = sum(1 for pid, lab in judged.items()
                       if pid.startswith(qid + "__") and lab == "relevant")
        if n_list != n_judged:
            denom_bad.append(qid)
    check("strict_denominators_match_judged_table", not denom_bad, str(denom_bad[:3]))
    report = {
        "recompute_version": "phase3d-recompute/v1",
        "queries": len(queries),
        "depth_rules": DEPTH,
        "recomputed": summary,
        "recomputed_bootstrap_hybrid_minus_bm25": boot["hybrid"],
        "checks": checks,
        "all_ok": all(c["ok"] for c in checks),
        "source": {"qrels": os.path.join(V4, "eval_test.jsonl"),
                   "judged": os.path.join(V4, "judged_pairs_v4_test.jsonl"),
                   "rankings": RANK_DIR},
    }
    dsrlib.write_json(OUT, report)
    for c in checks:
        if not c["ok"]:
            print(f"[FAIL] {c['check']} {c['detail']}")
    print(f"{sum(1 for c in checks if c['ok'])}/{len(checks)} recompute checks passed")
    print(json.dumps(summary, indent=2))
    return 0 if report["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
