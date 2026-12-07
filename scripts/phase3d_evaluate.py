#!/usr/bin/env python3
"""Phase 3D — score the three frozen systems on the final v4-test qrels.

Depth rules, fixed before retrieval:

* discovery: @10 is both the pool depth and the primary depth;
* docQA: @5 is the pool depth and the primary depth (ranks 6-10 are not pooled);
* overall primary: macro-average over all 164 queries of strict nDCG at each
  query's task depth;
* the unified @10 table is auxiliary and reports docQA ranks 6-10 coverage.

    python scripts/phase3d_evaluate.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter, defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dense_metrics as dm  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import phase3c_evaluate as P3  # noqa: E402

V4 = os.path.join(dsrlib.DATA, "eval_reviewed", "v4_test")
RANK_DIR = os.path.join(dsrlib.RESULTS, "phase3d_test", "rankings")
OUT_DIR = os.path.join(dsrlib.RESULTS, "phase3d_test")
OUT = os.path.join(OUT_DIR, "phase3d_evaluation.json")
SYS = ("bm25", "dense", "hybrid")
DEPTH = {"plugin_discovery": 10, "documentation_qa": 5}
BOOT = 10000
SEED = 20261205


def depth_of(q: dict) -> int:
    return DEPTH.get(q.get("task_type"), 10)


def load_qrels() -> tuple[dict, dict]:
    queries = {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V4, "eval_test.jsonl"))}
    per = {qid: {"strict": set(q.get("relevant_repos") or []),
                 "partial": set(q.get("partially_relevant_repos") or []),
                 "ambiguous": set(q.get("ambiguous_repos") or []),
                 "negative": set()}
           for qid, q in queries.items()}
    for r in dsrlib.read_jsonl(os.path.join(V4, "judged_pairs_v4_test.jsonl")):
        qid = r["query_id"]
        if qid not in per:
            continue
        lab = r["label"]
        if lab == "relevant":
            per[qid]["strict"].add(r["repo"])
        elif lab == "partially_relevant":
            per[qid]["partial"].add(r["repo"])
        elif lab == "ambiguous":
            per[qid]["ambiguous"].add(r["repo"])
        else:
            per[qid]["negative"].add(r["repo"])
    for qid, s in per.items():
        s["strict"] -= s["partial"] | s["ambiguous"]
        s["partial"] -= s["ambiguous"]
        s["lenient"] = s["strict"] | s["partial"]
        s["judged"] = s["strict"] | s["partial"] | s["ambiguous"] | s["negative"]
    return queries, per


def load_runs() -> dict:
    return {s: {r["query_id"]: r for r in dsrlib.read_jsonl(
        os.path.join(RANK_DIR, f"{s}_test_per_query.jsonl"))} for s in SYS}


def score(runs: dict, queries: dict, per: dict, meta: dict, depth_mode: str) -> dict:
    out = {}
    for s in SYS:
        rows = []
        for qid in sorted(queries):
            q = queries[qid]
            labels = per[qid]
            depth = depth_of(q) if depth_mode == "pool" else 10
            row = runs[s][qid]
            ranked = row["ranked_repos"][:depth]
            m = dm.repo_metrics(ranked, labels)
            m["unjudged@10"] = dm.unjudged_rate(ranked, labels["judged"], len(ranked))
            m["hit@10"] = 1.0 if (set(ranked) & labels["strict"]) else 0.0
            ev = dm.evidence_metrics(q.get("evidence") or [], ranked,
                                     row.get("repo_top_chunks") or {}, meta,
                                     k_values=(5, 10), max_chunks_per_repo=3,
                                     require_repo_match=True, allow_section=False)
            rows.append({
                "query_id": qid, "task_type": q.get("task_type"),
                "subtype": q.get("subtype"), "difficulty": q.get("difficulty"),
                "depth": depth,
                "n_relevant": len(labels["strict"]),
                "n_partial": len(labels["partial"]),
                "n_ambiguous": len(labels["ambiguous"]),
                "n_negative": len(labels["negative"]),
                "ranked_repos": ranked,
                "metrics": m,
                "evidence": {k: ev.get(k) for k in
                             ("n_spans", "n_span_repos", "evidence_hit@5",
                              "evidence_hit@10", "span_recall@5",
                              "span_recall@10", "full_evidence@5", "full_evidence@10")},
            })
        out[s] = rows
    return out


def primary_metric(row: dict) -> float:
    """strict nDCG at the query's own task depth."""
    return row["metrics"]["ndcg@10"] if row["depth"] == 10 else row["metrics"]["ndcg@5"]


def primary_recall(row: dict) -> float:
    return row["metrics"]["recall@10"] if row["depth"] == 10 else row["metrics"]["recall@5"]


def primary_graded(row: dict) -> float:
    return row["metrics"]["graded_ndcg@10"] if row["depth"] == 10 else row["metrics"]["graded_ndcg@5"]


def primary_evidence_hit(row: dict) -> float | None:
    return row["evidence"]["evidence_hit@10"] if row["depth"] == 10 else row["evidence"]["evidence_hit@5"]


def primary_span_recall(row: dict) -> float | None:
    return row["evidence"]["span_recall@10"] if row["depth"] == 10 else row["evidence"]["span_recall@5"]


def summarize(rows: list[dict]) -> dict:
    def mean(vals):
        vals = [v for v in vals if v is not None]
        return round(sum(vals) / len(vals), 4) if vals else None

    return {
        "n": len(rows),
        "strict_ndcg_at_depth": mean([primary_metric(r) for r in rows]),
        "strict_recall_at_depth": mean([primary_recall(r) for r in rows]),
        "mrr": mean([r["metrics"]["mrr"] for r in rows]),
        "strict_ndcg@5": mean([r["metrics"]["ndcg@5"] for r in rows]),
        "strict_ndcg@10": mean([r["metrics"]["ndcg@10"] for r in rows]),
        "graded_ndcg_at_depth": mean([primary_graded(r) for r in rows]),
        "graded_ndcg@10": mean([r["metrics"]["graded_ndcg@10"] for r in rows]),
        "lenient_ndcg@10": mean([r["metrics"]["lenient_ndcg@10"] for r in rows]),
        "lenient_recall@10": mean([r["metrics"]["lenient_recall@10"] for r in rows]),
        "recall@1": mean([r["metrics"]["recall@1"] for r in rows]),
        "recall@5": mean([r["metrics"]["recall@5"] for r in rows]),
        "recall@10": mean([r["metrics"]["recall@10"] for r in rows]),
        "evidence_hit_at_depth": mean([primary_evidence_hit(r) for r in rows]),
        "span_recall_at_depth": mean([primary_span_recall(r) for r in rows]),
        "evidence_hit@10": mean([r["evidence"]["evidence_hit@10"] for r in rows]),
        "span_recall@10": mean([r["evidence"]["span_recall@10"] for r in rows]),
        "full_evidence@10": mean([r["evidence"]["full_evidence@10"] for r in rows]),
        "unjudged_at_depth": mean([r["metrics"]["unjudged@10"] for r in rows]),
        "queries_with_spans": sum(1 for r in rows if (r["evidence"].get("n_spans") or 0) > 0),
        "spans_total": sum(r["evidence"].get("n_spans") or 0 for r in rows),
    }


def grouped(rows: list[dict], queries: dict) -> dict:
    def sel(pred):
        return [r for r in rows if pred(r)]

    out = {"overall": summarize(rows)}
    out["plugin_discovery"] = summarize(sel(lambda r: r["task_type"] == "plugin_discovery"))
    out["documentation_qa"] = summarize(sel(lambda r: r["task_type"] == "documentation_qa"))
    out["semantic_discovery"] = summarize(
        sel(lambda r: r["task_type"] == "plugin_discovery" and r["subtype"] == "semantic"))
    out["docqa_object_identified"] = summarize(
        sel(lambda r: r["task_type"] == "documentation_qa"
            and queries[r["query_id"]]["v4_test"].get("object_scope") == "identified"))
    out["docqa_object_ambiguous"] = summarize(
        sel(lambda r: r["task_type"] == "documentation_qa"
            and queries[r["query_id"]]["v4_test"].get("object_scope") == "ambiguous"))
    out["multi_relevant"] = summarize(sel(lambda r: r["n_relevant"] > 1))
    return out


def bootstrap(a_rows: list[dict], b_rows: list[dict], key) -> dict:
    by_b = {r["query_id"]: r for r in b_rows}
    ids = [r["query_id"] for r in a_rows if r["query_id"] in by_b]
    a = [key(next(r for r in a_rows if r["query_id"] == q)) for q in ids]
    b = [key(by_b[q]) for q in ids]
    return P3.paired_bootstrap(a, b, n=BOOT, seed=SEED)


def docqa_coverage(rows: list[dict], per: dict) -> dict:
    doc = [r for r in rows if r["task_type"] == "documentation_qa"]
    slots = judged = 0
    for r in doc:
        labels = per[r["query_id"]]
        # ranks 6-10 of the original emitted top-10 are not in ranked_repos at
        # depth 5; read them from the @10 run instead (passed separately)
        pass
    return {"n": len(doc), "note": "computed from the @10 run"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()
    dsrlib.load_frozen()
    queries, per = load_qrels()
    runs = load_runs()
    needed: set[str] = set()
    for s in SYS:
        for r in runs[s].values():
            for cids in (r.get("repo_top_chunks") or {}).values():
                needed.update(cids)
    meta = P3.load_chunk_meta(needed)
    print(f"chunk metadata: {len(meta):,}")

    payload = {
        "eval_version": "phase3d-eval/v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "split": "test", "queries": len(queries),
        "qrels": {"version": "dsh-readme-eval/v4-test",
                  "eval_test_sha256": dsrlib.sha256_file(os.path.join(V4, "eval_test.jsonl")),
                  "judged_pairs_sha256": dsrlib.sha256_file(
                      os.path.join(V4, "judged_pairs_v4_test.jsonl"))},
        "systems": {"bm25": "BM25 md_cap512 k1=2.0 b=0.75 max",
                    "dense": "Qwen3-Embedding-0.6B + heading",
                    "hybrid": "frozen RRF k=10 w_bm25=1.5 w_dense=1.0"},
        "depth_rules": {"discovery": 10, "docQA": 5,
                        "overall_primary": "macro-average of strict nDCG at each query's task depth",
                        "aux_at10": "every query on its emitted top-10 (Phase 2/3A/3B/3C continuity)"},
        "label_totals": {
            "strict_relevant_pairs": sum(len(v["strict"]) for v in per.values()),
            "partially_relevant_pairs": sum(len(v["partial"]) for v in per.values()),
            "ambiguous_pairs": sum(len(v["ambiguous"]) for v in per.values()),
            "judged_pairs": sum(len(v["judged"]) for v in per.values()),
        },
        "bootstrap": {},
        "docqa_6_10_coverage": {},
    }

    scored = {"pool": score(runs, queries, per, meta, "pool"),
              "at10": score(runs, queries, per, meta, "at10")}
    for mode in ("pool", "at10"):
        payload[f"{mode}_depth"] = {s: grouped(scored[mode][s], queries) for s in SYS}

    # primary bootstrap (hybrid - bm25) on the pool-depth ruler
    keys = {
        "strict_ndcg_at_depth": primary_metric,
        "strict_recall_at_depth": primary_recall,
        "mrr": lambda r: r["metrics"]["mrr"],
        "strict_ndcg@10": lambda r: r["metrics"]["ndcg@10"],
        "strict_recall@10": lambda r: r["metrics"]["recall@10"],
        "evidence_hit_at_depth": primary_evidence_hit,
        "span_recall_at_depth": primary_span_recall,
    }
    for mode in ("pool", "at10"):
        payload["bootstrap"][f"hybrid_minus_bm25:{mode}"] = {
            k: bootstrap(scored[mode]["hybrid"], scored[mode]["bm25"], f)
            for k, f in keys.items()}
    # per-task primary: discovery nDCG@10, docQA nDCG@5
    for task, metric in (("plugin_discovery", "ndcg@10"),
                         ("documentation_qa", "ndcg@5")):
        h = [r for r in scored["pool"]["hybrid"] if r["task_type"] == task]
        b = [r for r in scored["pool"]["bm25"] if r["task_type"] == task]
        payload["bootstrap"][f"hybrid_minus_bm25:{task}"] = {
            metric: bootstrap(h, b, lambda r, m=metric: r["metrics"][m])}
    # semantic discovery: dense - hybrid on nDCG@10
    sem = lambda rows: [r for r in rows if r["task_type"] == "plugin_discovery"
                        and r["subtype"] == "semantic"]
    payload["bootstrap"]["dense_minus_hybrid:semantic_discovery"] = {
        "strict_ndcg@10": bootstrap(sem(scored["at10"]["dense"]),
                                    sem(scored["at10"]["hybrid"]),
                                    lambda r: r["metrics"]["ndcg@10"])}

    # docQA 6-10 judgment coverage, using the full ranked list of the @10 run
    for s in SYS:
        slots = judged = 0
        per_query = []
        for r in scored["at10"][s]:
            if r["task_type"] != "documentation_qa":
                continue
            labels = per[r["query_id"]]
            ranks = r["ranked_repos"]
            cov_slots = len(ranks[5:10])
            cov_judged = sum(1 for repo in ranks[5:10] if repo in labels["judged"])
            slots += cov_slots
            judged += cov_judged
            per_query.append({"query_id": r["query_id"],
                              "ranks6_10_slots": cov_slots,
                              "ranks6_10_judged": cov_judged})
        payload["docqa_6_10_coverage"][s] = {
            "slots": slots, "judged": judged,
            "coverage": round(judged / slots, 4) if slots else None,
            "per_query": per_query}

    # per-query files
    for mode in ("pool", "at10"):
        for s in SYS:
            dsrlib.write_jsonl(os.path.join(OUT_DIR, f"per_query_{mode}_{s}.jsonl"),
                               scored[mode][s])
    dsrlib.write_json(args.out, payload)

    # console summary
    for mode in ("pool", "at10"):
        print(f"\n== {mode} ==")
        for s in SYS:
            g = payload[f"{mode}_depth"][s]["overall"]
            print(f"  {s:<6} nDCG@depth={g['strict_ndcg_at_depth']:.4f} "
                  f"R@depth={g['strict_recall_at_depth']:.4f} "
                  f"evHit={g['evidence_hit_at_depth']} spanR={g['span_recall_at_depth']} "
                  f"unjudged={g['unjudged_at_depth']:.4f}")
    b = payload["bootstrap"]["hybrid_minus_bm25:pool"]["strict_ndcg_at_depth"]
    print(f"\nhybrid - BM25 primary nDCG: {b['delta']:+.4f} "
          f"[{b['ci95_low']:+.4f}, {b['ci95_high']:+.4f}] n={b['n_queries']}")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
