#!/usr/bin/env python3
"""Shared scoring for Phase 3B: one ruler for BM25, dense and every hybrid.

Everything is scored on the **ten repositories the system actually emits**. That
is the only way the fused system and the two single systems are measured the same
way, because the fused output is by construction depth 10.

Metric definitions (all over the emitted top-10, matching Phase 3A's strict /
lenient / graded definitions):

* ``recall@k`` / ``mrr`` / ``ndcg@k``      strict: only ``relevant_repos`` count
* ``lenient_*``                            adds ``partially_relevant_repos``
* ``graded_ndcg@k``                        gain = 2^grade - 1
* ``unjudged@10``                          share of the emitted repos that no
                                           judgment source has ever ruled on
                                           (the corrected Phase 3B judged set)
* ``evidence_hit@k`` / ``span_recall@k`` / ``full_evidence@k`` / ``constraint_coverage@k``
                                           identical code to Phase 3A

``mrr_at_100`` and ``ndcg_at_100`` are kept alongside as the Phase-3A-comparable
depth-100 view, so the 3A numbers can be reconciled without redefining anything.
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dense_metrics as dm  # noqa: E402
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import judgments  # noqa: E402

K_LIST = (1, 5, 10)
EVIDENCE_KS = (5, 10, 20)
BOOT = 10000
RNG_SEED = 20261205


# --------------------------------------------------------------- dev context

def load_dev_context(config: dict | None = None) -> dict:
    cfg = config or hybridlib.load_config()
    queries = list(dsrlib.read_jsonl(hybridlib.DEV_PATH))
    merged = judgments.build_judged("dev")
    per_query = {}
    for q in queries:
        qid = q["query_id"]
        per_query[qid] = {
            "query": q,
            "labels": judgments.label_sets_for_query(merged, qid),
            "evidence": q.get("evidence") or [],
        }
    return {
        "config": cfg,
        "queries": queries,
        "judged": merged,
        "per_query": per_query,
        "judged_pairs": len(merged["pairs"]),
    }


# -------------------------------------------------------------- predictions

def predictions_for_system(cache: dict[str, dict], ctx: dict, spec: dict,
                           evidence_depth: int = 10) -> dict[str, dict]:
    """Return per-query ranked repos + evidence for one system specification.

    ``spec`` is ``{"kind": "single", "name": "bm25"}`` or
    ``{"kind": "hybrid", "weights": {...}, "rrf_k": int}``.
    """
    cfg = ctx["config"]
    budget = cfg["evidence"]["budget_chunks_per_repo"]
    out: dict[str, dict] = {}
    for qid, row in cache.items():
        if spec["kind"] == "single":
            name = spec["name"]
            full = [r["repo"] for r in row["retrievers"][name]["repo_ranking"]]
            ranked = full[:cfg["retrieval"]["final_depth"]]
            chunk_rankings = {name: row["retrievers"][name]["chunk_ranking"]}
            provenance = None
        else:
            fused = hybridlib.fused_with_evidence(row, spec["weights"], spec["rrf_k"],
                                                  cfg, evidence_depth=evidence_depth)
            ranked = [e["repo"] for e in fused["top"]]
            full = ranked
            chunk_rankings = {n: row["retrievers"][n]["chunk_ranking"]
                              for n in row["retrievers"]}
            provenance = {e["repo"]: {"rrf_score": e["rrf_score"], "ranks": e["ranks"],
                                      "contrib": e["contrib"], "found_by": e["found_by"]}
                          for e in fused["top"]}
        repo_chunks = {}
        for repo in ranked[:evidence_depth]:
            repo_chunks[repo] = [e["chunk_id"] for e in
                                 hybridlib.select_evidence(repo, chunk_rankings, budget=budget)]
        out[qid] = {"ranked": ranked, "ranked_full": full, "repo_chunks": repo_chunks,
                    "chunk_rankings": chunk_rankings, "provenance": provenance}
    return out


def needed_chunk_ids(preds: dict[str, dict]) -> set[str]:
    ids = set()
    for row in preds.values():
        for lst in row["repo_chunks"].values():
            ids.update(lst)
    return ids


# ------------------------------------------------------------------ scoring

def score_predictions(preds: dict[str, dict], ctx: dict, chunk_meta: dict,
                      evidence_depth: int = 10) -> list[dict]:
    rows = []
    for qid, pred in preds.items():
        qctx = ctx["per_query"][qid]
        labels = qctx["labels"]
        ranked = pred["ranked"]
        m = dm.repo_metrics(ranked, labels)
        m["unjudged@10"] = dm.unjudged_rate(ranked, labels["judged"], 10)
        # Phase-3A-comparable depth-100 view; only meaningful for a system whose
        # real output is deeper than 10 (i.e. the single retrievers).
        if pred.get("ranked_full") and len(pred["ranked_full"]) > len(ranked):
            deep = dm.repo_metrics(pred["ranked_full"], labels)
            m["ndcg_at_100"] = deep["ndcg@10"]
            m["mrr_at_100"] = deep["mrr"]
            m["unjudged@100"] = dm.unjudged_rate(pred["ranked_full"], labels["judged"], 100)
        else:
            m["ndcg_at_100"] = None
            m["mrr_at_100"] = None
            m["unjudged@100"] = None
        ev = dm.evidence_metrics(qctx["evidence"], ranked[:evidence_depth],
                                 pred["repo_chunks"], chunk_meta, k_values=EVIDENCE_KS)
        row = {
            "query_id": qid,
            "task_type": qctx["query"].get("task_type"),
            "subtype": qctx["query"].get("subtype"),
            "difficulty": qctx["query"].get("difficulty"),
            "specificity": qctx["query"].get("specificity"),
            "n_relevant": len(labels["strict"]),
            "n_partial": len(labels["partial"]),
            "n_ambiguous": len(labels["ambiguous"]),
            "n_negative": len(labels["negative"]),
            "relevant_repos": sorted(labels["strict"]),
            "partially_relevant_repos": sorted(labels["partial"]),
            "ambiguous_repos": sorted(labels["ambiguous"]),
            "judged_repos": sorted(labels["judged"]),
            "ranked_repos": ranked,
            "repo_top_chunks": pred["repo_chunks"],
            "repo_provenance": pred.get("provenance"),
            "metrics": m,
        }
        for k in EVIDENCE_KS:
            row[f"evidence_hit@{k}"] = ev.get(f"evidence_hit@{k}")
            row[f"span_recall@{k}"] = ev.get(f"span_recall@{k}")
            row[f"full_evidence@{k}"] = ev.get(f"full_evidence@{k}")
        row["n_spans"] = ev.get("n_spans", 0)
        row["multi_constraint"] = (qctx["query"].get("subtype") == "constrained"
                                   or len(labels["partial"]) > 0)
        rows.append(row)
    return rows


METRIC_KEYS = (
    [f"recall@{k}" for k in K_LIST]
    + [f"lenient_recall@{k}" for k in K_LIST]
    + ["mrr", "lenient_mrr"]
    + [f"ndcg@{k}" for k in (5, 10)]
    + [f"lenient_ndcg@{k}" for k in (5, 10)]
    + [f"graded_ndcg@{k}" for k in (5, 10)]
    + ["unjudged@10"]
    + [f"evidence_hit@{k}" for k in EVIDENCE_KS]
    + [f"span_recall@{k}" for k in EVIDENCE_KS]
    + [f"full_evidence@{k}" for k in EVIDENCE_KS]
)


def summarize(rows: list[dict]) -> dict:
    out = {}
    for key in METRIC_KEYS:
        if key.startswith(("evidence_hit", "span_recall", "full_evidence")):
            vals = [r.get(key) for r in rows if r.get(key) is not None]
        else:
            vals = [r["metrics"].get(key) for r in rows if r["metrics"].get(key) is not None]
        out[key] = round(sum(vals) / len(vals), 4) if vals else None
    out["n"] = len(rows)
    deep = [r["metrics"].get("ndcg_at_100") for r in rows
            if r["metrics"].get("ndcg_at_100") is not None]
    out["ndcg_at_100"] = round(sum(deep) / len(deep), 4) if deep else None
    deep_mrr = [r["metrics"].get("mrr_at_100") for r in rows
                if r["metrics"].get("mrr_at_100") is not None]
    out["mrr_at_100"] = round(sum(deep_mrr) / len(deep_mrr), 4) if deep_mrr else None
    # constraint coverage: span recall restricted to multi-span / multi-constraint queries
    multi_span = [r for r in rows if (r.get("n_spans") or 0) >= 2]
    multi_cons = [r for r in rows if r.get("multi_constraint")]
    for name, sel in (("multi_span", multi_span), ("multi_constraint", multi_cons)):
        vals = [r.get("span_recall@10") for r in sel
                if r.get("span_recall@10") is not None]
        out[f"{name}_constraint_coverage@10"] = (
            round(sum(vals) / len(vals), 4) if vals else None)
        out[f"{name}_n"] = len(sel)
    return out


def grouped(rows: list[dict]) -> dict:
    def sel(pred):
        return [r for r in rows if pred(r)]

    out = {"overall": summarize(rows)}
    for t in ("plugin_discovery", "documentation_qa"):
        out[t] = summarize(sel(lambda r, t=t: r["task_type"] == t))
    out["plugin_discovery:semantic"] = summarize(
        sel(lambda r: r["task_type"] == "plugin_discovery" and r["subtype"] == "semantic"))
    for t in ("plugin_discovery", "documentation_qa"):
        for s in sorted({r["subtype"] for r in rows if r["task_type"] == t}):
            out[f"{t}:{s}"] = summarize(
                sel(lambda r, t=t, s=s: r["task_type"] == t and r["subtype"] == s))
    for d in sorted({str(r["difficulty"]) for r in rows}):
        out[f"difficulty:{d}"] = summarize(sel(lambda r, d=d: str(r["difficulty"]) == d))
    out["multi_relevant"] = summarize(sel(lambda r: r["n_relevant"] > 1))
    out["single_relevant"] = summarize(sel(lambda r: r["n_relevant"] <= 1))
    return out


def paired_bootstrap(a: list[float], b: list[float], n: int = BOOT,
                     seed: int = RNG_SEED) -> dict:
    a_arr = np.asarray([x if x is not None else 0.0 for x in a], dtype=np.float64)
    b_arr = np.asarray([x if x is not None else 0.0 for x in b], dtype=np.float64)
    if a_arr.size == 0 or a_arr.size != b_arr.size:
        return {}
    d = a_arr - b_arr
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n, len(d)))
    means = d[idx].mean(axis=1)
    return {
        "delta": round(float(d.mean()), 4),
        "ci95_low": round(float(np.percentile(means, 2.5)), 4),
        "ci95_high": round(float(np.percentile(means, 97.5)), 4),
        "p_positive": round(float((means > 0).mean()), 4),
        "p_negative": round(float((means < 0).mean()), 4),
        "n_queries": int(len(d)),
    }


def bootstrap_table(rows_a: list[dict], rows_b: list[dict]) -> dict:
    """Paired bootstrap of A vs B on the headline metrics."""
    by_b = {r["query_id"]: r for r in rows_b}
    keys = [("ndcg@10", "metrics"), ("recall@10", "metrics"), ("mrr", "metrics"),
            ("span_recall@10", "top"), ("evidence_hit@10", "top")]
    out = {}
    for key, where in keys:
        a_vals, b_vals = [], []
        for r in rows_a:
            other = by_b.get(r["query_id"])
            if other is None:
                continue
            a_vals.append(r["metrics"].get(key) if where == "metrics" else r.get(key))
            b_vals.append(other["metrics"].get(key) if where == "metrics" else other.get(key))
        out[key] = paired_bootstrap(a_vals, b_vals)
    return out


def load_chunk_meta_union(preds_by_system: dict[str, dict[str, dict]], config: dict) -> dict:
    from evaluate_retrieval import load_chunk_meta

    needed = set()
    for preds in preds_by_system.values():
        needed |= needed_chunk_ids(preds)
    path = os.path.join(dsrlib.CHUNKS, f"{config['inputs']['chunk_config']}.jsonl.gz")
    return load_chunk_meta(path, needed)


def repo_set_overlap(rows_a: list[dict], rows_b: list[dict], k: int = 10) -> dict:
    by_b = {r["query_id"]: r for r in rows_b}
    jac, identical = [], 0
    for r in rows_a:
        a = r["ranked_repos"][:k]
        b = by_b[r["query_id"]]["ranked_repos"][:k]
        sa, sb = set(a), set(b)
        jac.append(len(sa & sb) / len(sa | sb) if (sa | sb) else 0.0)
        identical += int(a == b)
    return {"mean_jaccard@10": round(float(np.mean(jac)), 4),
            "identical_top10_queries": identical, "n": len(rows_a)}
