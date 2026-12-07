#!/usr/bin/env python3
"""Re-score BM25, dense and the frozen hybrid on v2(corrected) and v3, same rankings.

Rankings are read from the frozen Phase 3B per-query files; nothing is re-retrieved.
Only two things change between the two columns of the comparison: the judgment set
and the annotated evidence. That is what makes the v2→v3 delta attributable to
pooling rather than to a different retrieval run.

Denominator conventions (stated explicitly because they differ per metric):

* **strict recall / nDCG / MRR** — denominator is the query's ``relevant_repos``.
  ``ambiguous`` pairs are excluded from the denominator entirely; ``not_relevant``
  pairs simply never score.
* **lenient** — denominator adds ``partially_relevant_repos``.
* **unjudged@10** — over the 10 emitted slots, the share of repositories that no
  judgment source has ruled on (``not_relevant`` counts as judged).
* **evidence metrics** — denominator is the set of annotated spans of a query.
  A query with no annotated span is skipped, not scored as zero. Spans whose
  repository is never retrieved cannot be covered and therefore count as misses,
  which is the intended behaviour.

``docQA`` pool depth is 5, so ranks 6-10 were never pooled for docQA. Those rows are
reported separately as ``coverage_6_10`` instead of being silently mixed into @10.

    python scripts/phase3c_evaluate.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dense_metrics as dm  # noqa: E402
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import judgments  # noqa: E402

V2_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v2")
V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
OUT = os.path.join(PHASE3C, "evaluation.json")

SYSTEMS = {
    "bm25": "bm25_dev_v2_per_query.jsonl",
    "dense": "dense_dev_v2_per_query.jsonl",
    "hybrid": "hybrid_selected_dev_v2_per_query.jsonl",
}
K_LIST = (1, 5, 10)
BOOT = 10000
RNG_SEED = 20261205


# ------------------------------------------------------------ qrels adapters

def v2_bundle() -> dict:
    """v2 labels plus the historical negatives, i.e. the corrected 3B judged set."""
    merged = judgments.build_judged("dev")
    queries = {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V2_DIR, "eval_dev.jsonl"))}
    per_query = {qid: judgments.label_sets_for_query(merged, qid) for qid in queries}
    return {"name": "v2_corrected", "queries": queries, "per_query": per_query,
            "judged_pairs": len(merged["pairs"])}


def v3_bundle() -> dict:
    v3_path = os.path.join(V3_DIR, "eval_dev.jsonl")
    judged_path = os.path.join(V3_DIR, "judged_pairs_v3.jsonl")
    queries = {q["query_id"]: q for q in dsrlib.read_jsonl(v3_path)}
    per_query = {qid: {"strict": set(q.get("relevant_repos") or []),
                       "partial": set(q.get("partially_relevant_repos") or []),
                       "ambiguous": set(q.get("ambiguous_repos") or []),
                       "negative": set()}
                 for qid, q in queries.items()}
    n_pairs = 0
    for r in dsrlib.read_jsonl(judged_path):
        qid = r["query_id"]
        if qid not in per_query:
            continue
        n_pairs += 1
        lab = r["label"]
        if lab == "relevant":
            per_query[qid]["strict"].add(r["repo"])
        elif lab == "partially_relevant":
            per_query[qid]["partial"].add(r["repo"])
        elif lab == "ambiguous":
            per_query[qid]["ambiguous"].add(r["repo"])
        else:
            per_query[qid]["negative"].add(r["repo"])
    for qid, s in per_query.items():
        s["strict"] -= s["partial"]
        s["strict"] -= s["ambiguous"]
        s["partial"] -= s["ambiguous"]
        s["lenient"] = s["strict"] | s["partial"]
        s["judged"] = s["strict"] | s["partial"] | s["ambiguous"] | s["negative"]
    return {"name": "v3", "queries": queries, "per_query": per_query,
            "judged_pairs": n_pairs}


# ------------------------------------------------------------------ evidence

def load_chunk_meta(needed: set[str]) -> dict:
    from evaluate_retrieval import load_chunk_meta as lcm
    cfg = hybridlib.load_config()
    return lcm(os.path.join(dsrlib.CHUNKS, f"{cfg['inputs']['chunk_config']}.jsonl.gz"), needed)


def evidence_for(spans: list[dict], ranked: list[str], repo_chunks: dict,
                 meta: dict, k: int) -> dict:
    return dm.evidence_metrics(spans, ranked[:k], repo_chunks, meta,
                               k_values=(5, 10), max_chunks_per_repo=3,
                               require_repo_match=True, allow_section=False)


# ------------------------------------------------------------------ scoring

def score_system(run_rows: list[dict], bundle: dict, meta: dict, depth: int = 10) -> dict:
    per_query = []
    for row in run_rows:
        qid = row["query_id"]
        labels = bundle["per_query"].get(qid)
        if labels is None:
            continue
        q = bundle["queries"][qid]
        ranked = row["ranked_repos"][:depth]
        m = dm.repo_metrics(ranked, labels)
        m["unjudged@10"] = dm.unjudged_rate(ranked, labels["judged"], len(ranked))
        m["hit@10"] = 1.0 if (set(ranked) & labels["strict"]) else 0.0
        ev = evidence_for(q.get("evidence") or [], ranked, row.get("repo_top_chunks") or {},
                          meta, depth)
        per_query.append({
            "query_id": qid,
            "task_type": q.get("task_type"),
            "subtype": q.get("subtype"),
            "difficulty": q.get("difficulty"),
            "n_relevant": len(labels["strict"]),
            "n_partial": len(labels["partial"]),
            "n_ambiguous": len(labels["ambiguous"]),
            "n_negative": len(labels["negative"]),
            "ranked_repos": ranked,
            "metrics": m,
            "evidence": {k: ev.get(k) for k in
                         ("n_spans", "n_span_repos", "evidence_hit@5", "evidence_hit@10",
                          "span_recall@5", "span_recall@10", "full_evidence@10")},
        })
    return {"per_query": per_query}


METRIC_KEYS = (
    [f"recall@{k}" for k in K_LIST] + [f"lenient_recall@{k}" for k in K_LIST]
    + ["mrr", "lenient_mrr", "hit@10"]
    + [f"ndcg@{k}" for k in (5, 10)] + [f"lenient_ndcg@{k}" for k in (5, 10)]
    + [f"graded_ndcg@{k}" for k in (5, 10)] + ["unjudged@10"]
)


def summarize(rows: list[dict]) -> dict:
    out = {}
    for k in METRIC_KEYS:
        vals = [r["metrics"][k] for r in rows if r["metrics"].get(k) is not None]
        out[k] = round(sum(vals) / len(vals), 4) if vals else None
    for key in ("evidence_hit@5", "evidence_hit@10", "span_recall@5", "span_recall@10",
                "full_evidence@10"):
        vals = [r["evidence"][key] for r in rows if r["evidence"].get(key) is not None]
        out[key] = round(sum(vals) / len(vals), 4) if vals else None
    out["n"] = len(rows)
    out["queries_with_spans"] = sum(1 for r in rows if (r["evidence"].get("n_spans") or 0) > 0)
    out["spans_total"] = sum(r["evidence"].get("n_spans") or 0 for r in rows)
    multi = [r for r in rows if (r["evidence"].get("n_spans") or 0) >= 2]
    out["multi_span_n"] = len(multi)
    out["multi_span_span_recall@10"] = (
        round(sum(r["evidence"]["span_recall@10"] for r in multi) / len(multi), 4)
        if multi else None)
    return out


def grouped(rows: list[dict]) -> dict:
    def sel(pred):
        return [r for r in rows if pred(r)]

    out = {"overall": summarize(rows)}
    out["plugin_discovery"] = summarize(sel(lambda r: r["task_type"] == "plugin_discovery"))
    out["documentation_qa"] = summarize(sel(lambda r: r["task_type"] == "documentation_qa"))
    out["semantic_discovery"] = summarize(
        sel(lambda r: r["task_type"] == "plugin_discovery" and r["subtype"] == "semantic"))
    out["constrained_discovery"] = summarize(
        sel(lambda r: r["task_type"] == "plugin_discovery" and r["subtype"] == "constrained"))
    out["multi_relevant"] = summarize(sel(lambda r: r["n_relevant"] > 1))
    return out


def docqa_depth(rows: list[dict], bundle: dict) -> dict:
    """docQA was pooled to depth 5; report @5 and judgment coverage of ranks 6-10."""
    doc = [r for r in rows if r["task_type"] == "documentation_qa"]
    at5 = []
    cov_slots = cov_judged = 0
    for r in doc:
        labels = bundle["per_query"][r["query_id"]]
        ranked = r["ranked_repos"]
        m5 = dm.repo_metrics(ranked[:5], labels)
        at5.append(m5)
        for repo in ranked[5:10]:
            cov_slots += 1
            if repo in labels["judged"]:
                cov_judged += 1
    out = {k: round(sum(x[k] for x in at5) / len(at5), 4) for k in
           ("recall@5", "ndcg@5", "mrr", "graded_ndcg@5")}
    out["n"] = len(doc)
    out["ranks6_10_slots"] = cov_slots
    out["ranks6_10_judged"] = cov_judged
    out["coverage_6_10"] = round(cov_judged / cov_slots, 4) if cov_slots else None
    return out


def paired_bootstrap(a: list[float], b: list[float], n: int = BOOT,
                     seed: int = RNG_SEED) -> dict:
    a_arr = np.asarray(a, dtype=np.float64)
    b_arr = np.asarray(b, dtype=np.float64)
    d = a_arr - b_arr
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n, len(d)))
    means = d[idx].mean(axis=1)
    return {"delta": round(float(d.mean()), 4),
            "ci95_low": round(float(np.percentile(means, 2.5)), 4),
            "ci95_high": round(float(np.percentile(means, 97.5)), 4),
            "p_positive": round(float((means > 0).mean()), 4),
            "n_queries": int(len(d))}


def bootstrap_hybrid(bundle_name: str, scored: dict[str, dict]) -> dict:
    hy = {r["query_id"]: r for r in scored["hybrid"]["per_query"]}
    bm = {r["query_id"]: r for r in scored["bm25"]["per_query"]}
    ids = sorted(set(hy) & set(bm))
    out = {}
    for key, where in (("ndcg@10", "metrics"), ("recall@10", "metrics"), ("mrr", "metrics"),
                       ("hit@10", "metrics")):
        out[key] = paired_bootstrap([hy[q]["metrics"][key] for q in ids],
                                    [bm[q]["metrics"][key] for q in ids])
    for key in ("evidence_hit@10", "span_recall@10"):
        out[key] = paired_bootstrap([hy[q]["evidence"][key] for q in ids],
                                    [bm[q]["evidence"][key] for q in ids])
    out["_bundle"] = bundle_name
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()
    dsrlib.load_frozen()

    bundles = {"v2_corrected": v2_bundle(), "v3": v3_bundle()}
    runs = {name: list(dsrlib.read_jsonl(os.path.join(hybridlib.RESULTS_DIR, f)))
            for name, f in SYSTEMS.items()}

    needed: set[str] = set()
    for rows in runs.values():
        for r in rows:
            for lst in (r.get("repo_top_chunks") or {}).values():
                needed.update(lst)
    meta = load_chunk_meta(needed)
    print(f"chunk metadata: {len(meta):,} chunks")

    payload = {
        "eval_version": "phase3c-eval/v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "split": "dev",
        "systems": {k: v for k, v in SYSTEMS.items()},
        "rankings": "frozen Phase 3B per-query rankings, no re-retrieval",
        "bundles": {},
        "bootstrap_hybrid_minus_bm25": {},
        "denominators": {
            "strict": "|relevant_repos| per query; ambiguous excluded, not_relevant never scores",
            "lenient": "|relevant_repos ∪ partially_relevant_repos|",
            "unjudged@10": "share of the 10 emitted repos with no judgment at all",
            "evidence": "per query over its annotated spans; queries without spans are skipped; "
                        "spans of unretrieved repos count as misses",
            "docqa_depth": "pooled to depth 5; @5 reported, ranks 6-10 reported as coverage only",
        },
    }

    scored_all = {}
    for bname, bundle in bundles.items():
        scored = {name: score_system(runs[name], bundle, meta) for name in SYSTEMS}
        scored_all[bname] = scored
        payload["bundles"][bname] = {
            "judged_pairs": bundle["judged_pairs"],
            "systems": {name: grouped(scored[name]["per_query"]) for name in SYSTEMS},
            "docqa_depth": {name: docqa_depth(scored[name]["per_query"], bundle)
                            for name in SYSTEMS},
            "label_totals": {
                "strict_relevant_pairs": sum(len(v["strict"]) for v in bundle["per_query"].values()),
                "partially_relevant_pairs": sum(len(v["partial"]) for v in bundle["per_query"].values()),
                "ambiguous_pairs": sum(len(v["ambiguous"]) for v in bundle["per_query"].values()),
                "judged_pairs": sum(len(v["judged"]) for v in bundle["per_query"].values()),
            },
        }
        payload["bootstrap_hybrid_minus_bm25"][bname] = bootstrap_hybrid(bname, scored)

    # per-query results for both bundles
    dsrlib.ensure_dir(PHASE3C)
    for bname, scored in scored_all.items():
        for name in SYSTEMS:
            dsrlib.write_jsonl(os.path.join(PHASE3C, f"per_query_{bname}_{name}.jsonl"),
                               scored[name]["per_query"])

    dsrlib.write_json(args.out, payload)

    for bname in bundles:
        b = payload["bundles"][bname]
        print(f"\n=== {bname}  (judged pairs {b['judged_pairs']}, "
              f"strict {b['label_totals']['strict_relevant_pairs']}) ===")
        print(f"{'system':<10}{'R@10':>8}{'MRR':>8}{'nDCG10':>9}{'evHit10':>9}"
              f"{'spanR10':>9}{'unjudg':>8}")
        for name in SYSTEMS:
            o = b["systems"][name]["overall"]
            print(f"{name:<10}{o['recall@10']:>8.4f}{o['mrr']:>8.4f}{o['ndcg@10']:>9.4f}"
                  f"{(o['evidence_hit@10'] or 0):>9.4f}{(o['span_recall@10'] or 0):>9.4f}"
                  f"{o['unjudged@10']:>8.4f}")
        bs = payload["bootstrap_hybrid_minus_bm25"][bname]
        print(f"  hybrid-BM25 nDCG@10 {bs['ndcg@10']['delta']:+.4f} "
              f"[{bs['ndcg@10']['ci95_low']:+.4f}, {bs['ndcg@10']['ci95_high']:+.4f}]  "
              f"R@10 {bs['recall@10']['delta']:+.4f} "
              f"[{bs['recall@10']['ci95_low']:+.4f}, {bs['recall@10']['ci95_high']:+.4f}]")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
