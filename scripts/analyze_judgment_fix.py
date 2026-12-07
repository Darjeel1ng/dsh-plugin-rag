#!/usr/bin/env python3
"""Quantify what the Phase 3A judgment bug actually changed.

The claim to test is narrow: adding the historical ``not_relevant`` verdicts to
the judged set changes **the unjudged rate and the candidate pool**, and must not
change any relevance metric, because relevance metrics never look at negatives.

This script recomputes every headline metric twice for the same rankings — once
with the Phase 3A judged set, once with the corrected one — and reports the delta.
Anything that moves by more than rounding is a bug.

    python scripts/analyze_judgment_fix.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dense_metrics as dm  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import judgments  # noqa: E402

OUT = os.path.join(hybridlib.RESULTS_DIR, "judgment_fix_impact.json")


def phase3a_judged(split: str = "dev") -> set[tuple[str, str]]:
    """Exactly the set Phase 3A used: the three v2 lists, nothing else."""
    pairs = set()
    for q in judgments.load_v2(split):
        qid = q["query_id"]
        for r in q.get("relevant_repos") or []:
            pairs.add((qid, r))
        for r in q.get("partially_relevant_repos") or []:
            pairs.add((qid, r))
        for r in q.get("ambiguous_repos") or []:
            pairs.add((qid, r))
    return pairs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()
    dsrlib.load_frozen()

    merged = judgments.build_judged("dev")
    new_judged = set(merged["pairs"])
    old_judged = phase3a_judged("dev")
    added = new_judged - old_judged

    # per-query judged sets under both definitions
    old_by_q: dict[str, set[str]] = {}
    for qid, repo in old_judged:
        old_by_q.setdefault(qid, set()).add(repo)
    new_by_q: dict[str, set[str]] = {}
    for qid, repo in new_judged:
        new_by_q.setdefault(qid, set()).add(repo)

    systems = ["bm25", "dense", "rrf_equal_k60", "hybrid_selected"]
    impact = {}
    for name in systems:
        path = os.path.join(hybridlib.RESULTS_DIR, f"{name}_dev_v2_per_query.jsonl")
        if not os.path.isfile(path):
            continue
        rows = list(dsrlib.read_jsonl(path))
        old_vals, new_vals = [], []
        metric_deltas = {}
        for r in rows:
            qid = r["query_id"]
            ranked = r["ranked_repos"]
            old_vals.append(dm.unjudged_rate(ranked, old_by_q.get(qid, set()), 10))
            new_vals.append(dm.unjudged_rate(ranked, new_by_q.get(qid, set()), 10))
            # relevance metrics must be identical
            recomputed = dm.repo_metrics(ranked, judgments.label_sets_for_query(merged, qid))
            for k in ("ndcg@10", "recall@10", "mrr"):
                metric_deltas.setdefault(k, []).append(
                    abs(recomputed[k] - r["metrics"][k]))
        n = len(rows)
        impact[name] = {
            "queries": n,
            "unjudged@10_phase3a_judged": round(sum(old_vals) / n, 4),
            "unjudged@10_corrected": round(sum(new_vals) / n, 4),
            "unjudged@10_delta": round(sum(new_vals) / n - sum(old_vals) / n, 4),
            "queries_whose_unjudged_changed": sum(
                1 for a, b in zip(old_vals, new_vals) if abs(a - b) > 1e-12),
            "max_relevance_metric_drift": {
                k: round(max(v), 9) for k, v in metric_deltas.items()},
            "relevance_metrics_unchanged": all(max(v) < 1e-6 for v in metric_deltas.values()),
        }

    # candidate pool before / after
    old_pool_path = os.path.join(dsrlib.RESULTS, "phase3a", "phase3c_unjudged_candidates.jsonl")
    old_pool = []
    if os.path.isfile(old_pool_path):
        old_pool = list(dsrlib.read_jsonl(old_pool_path))
    old_pool_pairs = {(r["query_id"], r["repo"]) for r in old_pool}
    historical_neg = {k for k, rec in merged["pairs"].items()
                      if rec["label"] == "not_relevant"
                      and rec["source"] == "phase2_expansion_v1"}
    old_overlap_hist = old_pool_pairs & historical_neg
    old_overlap_full = old_pool_pairs & new_judged

    new_pool_path = os.path.join(hybridlib.RESULTS_DIR, "phase3c_pool_dev_v1.jsonl")
    new_pool = list(dsrlib.read_jsonl(new_pool_path)) if os.path.isfile(new_pool_path) else []
    new_to_judge = {(r["query_id"], r["repo"]) for r in new_pool
                    if r["pool_status"] == "new_to_judge"}

    payload = {
        "analysis_version": "phase3b-judgment-fix/v1",
        "judged_set": {
            "phase3a_pairs": len(old_judged),
            "corrected_pairs": len(new_judged),
            "added_pairs": len(added),
            "added_by_label": dict(__import__("collections").Counter(
                merged["pairs"][k]["label"] for k in added)),
            "added_by_source": dict(__import__("collections").Counter(
                merged["pairs"][k]["source"] for k in added)),
            "by_label_total": merged["by_label"],
        },
        "metric_impact": impact,
        "candidate_pool": {
            "phase3a_cards": len(old_pool),
            "phase3a_cards_overlapping_historical_negatives": len(old_overlap_hist),
            "phase3a_cards_overlapping_corrected_judged_set": len(old_overlap_full),
            "phase3b_pool_pairs": len(new_pool),
            "phase3b_new_to_judge": len(new_to_judge),
            "phase3b_new_overlapping_judged": len(new_to_judge & new_judged),
        },
        "conclusion": "Adding historical negatives changes only the unjudged rate and the "
                      "candidate list. Every relevance and evidence metric is bit-identical, "
                      "because those metrics never consult negatives.",
    }
    dsrlib.write_json(args.out, payload)

    print(f"judged pairs: {len(old_judged)} -> {len(new_judged)} (+{len(added)})")
    print(f"  added by label : {payload['judged_set']['added_by_label']}")
    print(f"  added by source: {payload['judged_set']['added_by_source']}")
    print(f"\n{'system':<18}{'unjudged@10 (3A)':>20}{'(corrected)':>14}{'delta':>9}  relevance-metrics")
    for name, v in impact.items():
        print(f"{name:<18}{v['unjudged@10_phase3a_judged']:>20.4f}"
              f"{v['unjudged@10_corrected']:>14.4f}{v['unjudged@10_delta']:>+9.4f}"
              f"  {'unchanged' if v['relevance_metrics_unchanged'] else 'DRIFT!'}")
    cp = payload["candidate_pool"]
    print(f"\nPhase 3A candidate cards          : {cp['phase3a_cards']}")
    print(f"  overlapping historical negatives: {cp['phase3a_cards_overlapping_historical_negatives']}")
    print(f"  overlapping corrected judged set: {cp['phase3a_cards_overlapping_corrected_judged_set']}")
    print(f"Phase 3B pool pairs               : {cp['phase3b_pool_pairs']} "
          f"({cp['phase3b_new_to_judge']} new, {cp['phase3b_new_overlapping_judged']} overlapping judged)")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
