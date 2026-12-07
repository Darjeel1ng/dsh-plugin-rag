#!/usr/bin/env python3
"""Explain the v2 → v3 score movement: who found the newly judged positives.

Three questions, answered from the frozen rankings only:

1. Of the pairs newly judged ``relevant`` / ``partially_relevant``, how many does
   each system surface in its emitted top-10, and which are unique to one system?
2. Which queries move most between v2(corrected) and v3, and why?
3. Does the added evidence change the span denominator, and by how much?

    python scripts/phase3c_analyze.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402

V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
OUT = os.path.join(PHASE3C, "analysis.json")
SYSTEMS = ("bm25", "dense", "hybrid")


def load_per_query(bundle: str, system: str) -> dict[str, dict]:
    path = os.path.join(PHASE3C, f"per_query_{bundle}_{system}.jsonl")
    return {r["query_id"]: r for r in dsrlib.read_jsonl(path)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()
    dsrlib.load_frozen()

    v3_queries = {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V3_DIR, "eval_dev.jsonl"))}
    judged = list(dsrlib.read_jsonl(os.path.join(V3_DIR, "judged_pairs_v3.jsonl")))
    new_pairs = [r for r in judged if r["source"] in ("phase3c_blind_judgment", "adjudication")]
    new_pos = [r for r in new_pairs if r["label"] in ("relevant", "partially_relevant")]
    new_rel = [r for r in new_pairs if r["label"] == "relevant"]

    v2 = {s: load_per_query("v2_corrected", s) for s in SYSTEMS}
    v3 = {s: load_per_query("v3", s) for s in SYSTEMS}

    # ---- 1. who surfaced the new positives ------------------------------
    def attribution(pairs: list[dict]) -> dict:
        found = Counter()
        rows = []
        for p in pairs:
            qid, repo = p["query_id"], p["repo"]
            hit = {s: repo in set(v3[s][qid]["ranked_repos"][:10]) for s in SYSTEMS}
            key = tuple(s for s in SYSTEMS if hit[s])
            found["+".join(key) if key else "none"] += 1
            rows.append({"pair_id": f"{qid}__{repo}", "query_id": qid, "repo": repo,
                         "label": p["label"], "found_by_any": key,
                         "bm25_rank": next((i for i, r in enumerate(v3["bm25"][qid]["ranked_repos"][:10], 1) if r == repo), None),
                         "dense_rank": next((i for i, r in enumerate(v3["dense"][qid]["ranked_repos"][:10], 1) if r == repo), None),
                         "hybrid_rank": next((i for i, r in enumerate(v3["hybrid"][qid]["ranked_repos"][:10], 1) if r == repo), None)})
        return {"counts": dict(found), "rows": rows}

    attr_rel = attribution(new_rel)
    attr_pos = attribution(new_pos)

    def system_coverage(attr: dict) -> dict:
        total = len(attr["rows"])
        out = {}
        for s in SYSTEMS:
            n = sum(1 for r in attr["rows"] if s in r["found_by_any"])
            out[s] = {"found": n, "total": total,
                      "rate": round(n / total, 4) if total else None}
        out["found_by_none"] = sum(1 for r in attr["rows"] if not r["found_by_any"])
        out["unique_to_system"] = {
            s: sum(1 for r in attr["rows"] if r["found_by_any"] == (s,)) for s in SYSTEMS}
        return out

    # ---- 2. per-query movement ------------------------------------------
    movement = []
    for qid in v3_queries:
        b2, b3 = v2["bm25"][qid]["metrics"], v3["bm25"][qid]["metrics"]
        h2, h3 = v2["hybrid"][qid]["metrics"], v3["hybrid"][qid]["metrics"]
        movement.append({
            "query_id": qid,
            "task_type": v3_queries[qid].get("task_type"),
            "subtype": v3_queries[qid].get("subtype"),
            "n_relevant_v2": v2["hybrid"][qid]["n_relevant"],
            "n_relevant_v3": v3["hybrid"][qid]["n_relevant"],
            "bm25_ndcg_v2": b2["ndcg@10"], "bm25_ndcg_v3": b3["ndcg@10"],
            "hybrid_ndcg_v2": h2["ndcg@10"], "hybrid_ndcg_v3": h3["ndcg@10"],
            "hybrid_recall_v2": h2["recall@10"], "hybrid_recall_v3": h3["recall@10"],
            "delta_hybrid_ndcg": round(h3["ndcg@10"] - h2["ndcg@10"], 4),
            "delta_bm25_ndcg": round(b3["ndcg@10"] - b2["ndcg@10"], 4),
            "unjudged_v2": h2["unjudged@10"], "unjudged_v3": h3["unjudged@10"],
        })
    movement.sort(key=lambda r: r["delta_hybrid_ndcg"])

    # ---- 3. evidence denominator ----------------------------------------
    ev_v2 = Counter()
    ev_v3 = Counter()
    for qid, q in v3_queries.items():
        ev_v3[qid] = len(q.get("evidence") or [])
    for q in dsrlib.read_jsonl(os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_dev.jsonl")):
        ev_v2[q["query_id"]] = len(q.get("evidence") or [])
    span_stats = {
        "spans_v2": sum(ev_v2.values()),
        "spans_v3": sum(ev_v3.values()),
        "spans_added": sum(ev_v3.values()) - sum(ev_v2.values()),
        "queries_with_spans_v2": sum(1 for v in ev_v2.values() if v),
        "queries_with_spans_v3": sum(1 for v in ev_v3.values() if v),
        "queries_without_spans_v3": sum(1 for v in ev_v3.values() if not v),
    }

    # ---- 4. per-task new-positive attribution ---------------------------
    by_task = defaultdict(lambda: defaultdict(int))
    qmap = v3_queries
    for p in new_pos:
        t = qmap[p["query_id"]].get("task_type")
        found = tuple(s for s in SYSTEMS
                      if p["repo"] in set(v3[s][p["query_id"]]["ranked_repos"][:10]))
        by_task[t]["+".join(found) if found else "none"] += 1

    payload = {
        "analysis_version": "phase3c-analysis/v1",
        "new_pairs": len(new_pairs),
        "new_relevant": len(new_rel),
        "new_positive": len(new_pos),
        "new_label_counts": dict(Counter(r["label"] for r in new_pairs)),
        "attribution_relevant": dict(system_coverage(attr_rel), counts=attr_rel["counts"]),
        "attribution_positive": dict(system_coverage(attr_pos), counts=attr_pos["counts"]),
        "attribution_positive_by_task": {k: dict(v) for k, v in by_task.items()},
        "attribution_relevant_rows": attr_rel["rows"],
        "movement": movement,
        "biggest_hybrid_drops": movement[:8],
        "biggest_hybrid_gains": list(reversed(movement[-8:])),
        "evidence_denominator": span_stats,
        "note": "found_by_any reports which systems put the pair in their emitted top-10 "
                "under v3; it is not a retrieval-independent judgment.",
    }
    dsrlib.write_json(args.out, payload)

    print(f"new pairs {len(new_pairs)}: {payload['new_label_counts']}")
    print(f"\nnewly judged RELEVANT ({len(new_rel)}) surfaced in top-10:")
    for s in SYSTEMS:
        c = payload["attribution_relevant"][s]
        print(f"  {s:<7} {c['found']:>4}/{c['total']} ({c['rate']})  "
              f"unique {payload['attribution_relevant']['unique_to_system'][s]}")
    print(f"  none   {payload['attribution_relevant']['found_by_none']}")
    print(f"  combinations: {attr_rel['counts']}")
    print(f"\nnewly judged POSITIVE ({len(new_pos)}) surfaced in top-10:")
    for s in SYSTEMS:
        c = payload["attribution_positive"][s]
        print(f"  {s:<7} {c['found']:>4}/{c['total']} ({c['rate']})  "
              f"unique {payload['attribution_positive']['unique_to_system'][s]}")
    print(f"  none   {payload['attribution_positive']['found_by_none']}")
    print(f"  combinations: {attr_pos['counts']}")
    print(f"\nevidence spans: {span_stats['spans_v2']} -> {span_stats['spans_v3']} "
          f"(+{span_stats['spans_added']})")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
