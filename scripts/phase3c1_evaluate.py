#!/usr/bin/env python3
"""Phase 3C revision evaluation: v3-dev vs v3.1-dev on identical frozen rankings.

Depth conventions demanded by the review:

* **discovery @10** — the pool depth for discovery is 10.
* **docQA @5** — the pool depth for docQA is 5; ranks 6–10 were largely never
  judged, so docQA is scored at 5.
* **overall @10** — the original Phase 3A/3B/3C convention, kept for continuity.
* **overall @pool-depth** — discovery rows at depth 10 and docQA rows at depth 5,
  i.e. every query scored at the depth its pool actually covered.

Both overall figures are reported side by side; they are different definitions and
must not be mixed.

    python scripts/phase3c1_evaluate.py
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
import phase3c_evaluate as P3  # noqa: E402

V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
V31_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3_1")
PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
OUT = os.path.join(PHASE3C, "evaluation_v31.json")
SYS = ("bm25", "dense", "hybrid")
POOL_DEPTH = {"plugin_discovery": 10, "documentation_qa": 5}


def bundle_v3() -> dict:
    return P3.v3_bundle()


def bundle_v31() -> dict:
    queries = {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V31_DIR, "eval_dev.jsonl"))}
    per_query = {qid: {"strict": set(q.get("relevant_repos") or []),
                       "partial": set(q.get("partially_relevant_repos") or []),
                       "ambiguous": set(q.get("ambiguous_repos") or []),
                       "negative": set()}
                 for qid, q in queries.items()}
    n = 0
    for r in dsrlib.read_jsonl(os.path.join(V31_DIR, "judged_pairs_v31.jsonl")):
        qid = r["query_id"]
        if qid not in per_query:
            continue
        n += 1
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
        s["strict"] -= s["partial"] | s["ambiguous"]
        s["partial"] -= s["ambiguous"]
        s["lenient"] = s["strict"] | s["partial"]
        s["judged"] = s["strict"] | s["partial"] | s["ambiguous"] | s["negative"]
    return {"name": "v3_1", "queries": queries, "per_query": per_query, "judged_pairs": n}


def score(run_rows, bundle, meta, depth_fn) -> list[dict]:
    rows = []
    for row in run_rows:
        qid = row["query_id"]
        labels = bundle["per_query"].get(qid)
        if labels is None:
            continue
        q = bundle["queries"][qid]
        depth = depth_fn(q)
        ranked = row["ranked_repos"][:depth]
        m = dm.repo_metrics(ranked, labels)
        m["unjudged@10"] = dm.unjudged_rate(ranked, labels["judged"], len(ranked))
        ev = dm.evidence_metrics(q.get("evidence") or [], ranked,
                                 row.get("repo_top_chunks") or {}, meta,
                                 k_values=(5, 10), max_chunks_per_repo=3,
                                 require_repo_match=True, allow_section=False)
        rows.append({
            "query_id": qid, "task_type": q.get("task_type"), "subtype": q.get("subtype"),
            "difficulty": q.get("difficulty"), "depth": depth,
            "n_relevant": len(labels["strict"]), "n_partial": len(labels["partial"]),
            "n_ambiguous": len(labels["ambiguous"]),
            "ranked_repos": ranked, "metrics": m,
            "evidence": {k: ev.get(k) for k in
                         ("n_spans", "evidence_hit@5", "evidence_hit@10",
                          "span_recall@5", "span_recall@10", "full_evidence@10")},
        })
    return rows


KEYS = (["recall@1", "recall@5", "recall@10", "mrr", "ndcg@5", "ndcg@10",
         "lenient_recall@10", "lenient_mrr", "lenient_ndcg@10", "graded_ndcg@10",
         "unjudged@10"])


def summarize(rows: list[dict]) -> dict:
    out = {}
    for k in KEYS:
        vals = [r["metrics"][k] for r in rows if r["metrics"].get(k) is not None]
        out[k] = round(sum(vals) / len(vals), 4) if vals else None
    for k in ("evidence_hit@5", "evidence_hit@10", "span_recall@5", "span_recall@10",
              "full_evidence@10"):
        vals = [r["evidence"][k] for r in rows if r["evidence"].get(k) is not None]
        out[k] = round(sum(vals) / len(vals), 4) if vals else None
    out["n"] = len(rows)
    out["spans_total"] = sum(r["evidence"].get("n_spans") or 0 for r in rows)
    out["queries_with_spans"] = sum(1 for r in rows if (r["evidence"].get("n_spans") or 0) > 0)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()
    dsrlib.load_frozen()

    bundles = {"v3": bundle_v3(), "v3_1": bundle_v31()}
    runs = {name: list(dsrlib.read_jsonl(os.path.join(hybridlib.RESULTS_DIR, f)))
            for name, f in P3.SYSTEMS.items()}
    needed: set[str] = set()
    for rows in runs.values():
        for r in rows:
            for lst in (r.get("repo_top_chunks") or {}).values():
                needed.update(lst)
    meta = P3.load_chunk_meta(needed)
    print(f"chunk metadata: {len(meta):,}")

    depth_at10 = lambda q: 10
    depth_pool = lambda q: POOL_DEPTH.get(q.get("task_type"), 10)

    payload = {
        "eval_version": "phase3c1-eval/v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "split": "dev",
        "systems": P3.SYSTEMS,
        "depth_rules": {
            "overall_at10": "every query scored on the emitted top-10",
            "overall_at_pool_depth": "discovery @10, docQA @5 (each query at its pool depth)",
            "discovery": 10, "docQA": 5,
            "docqa_note": "docQA pooled to depth 5; ranks 6-10 were largely unjudged, so @5 is primary",
        },
        "bundles": {},
        "bootstrap_hybrid_minus_bm25": {},
    }

    per_query_store = {}
    for bname, bundle in bundles.items():
        scored = {s: score(runs[s], bundle, meta, depth_at10) for s in SYS}
        scored_pool = {s: score(runs[s], bundle, meta, depth_pool) for s in SYS}
        per_query_store[bname] = {"at10": scored, "pool": scored_pool}

        def grouped(rows):
            g = {"overall": summarize(rows)}
            g["plugin_discovery"] = summarize([r for r in rows if r["task_type"] == "plugin_discovery"])
            g["documentation_qa"] = summarize([r for r in rows if r["task_type"] == "documentation_qa"])
            g["semantic_discovery"] = summarize(
                [r for r in rows if r["task_type"] == "plugin_discovery" and r["subtype"] == "semantic"])
            g["multi_relevant"] = summarize([r for r in rows if r["n_relevant"] > 1])
            return g

        payload["bundles"][bname] = {
            "judged_pairs": bundle["judged_pairs"],
            "label_totals": {
                "strict_relevant_pairs": sum(len(v["strict"]) for v in bundle["per_query"].values()),
                "partially_relevant_pairs": sum(len(v["partial"]) for v in bundle["per_query"].values()),
                "ambiguous_pairs": sum(len(v["ambiguous"]) for v in bundle["per_query"].values()),
            },
            "at10": {s: grouped(scored[s]) for s in SYS},
            "pool_depth": {s: grouped(scored_pool[s]) for s in SYS},
            "docqa_depth": {},
        }
        # docQA depth report (coverage of ranks 6-10)
        for s in SYS:
            doc = [r for r in scored[s] if r["task_type"] == "documentation_qa"]
            m5 = [dm.repo_metrics(r["ranked_repos"][:5], bundle["per_query"][r["query_id"]])
                  for r in doc]
            cov_slots = cov_judged = 0
            for r in doc:
                labels = bundle["per_query"][r["query_id"]]
                full = runs[s]
                for repo in r["ranked_repos"][5:10]:
                    cov_slots += 1
                    cov_judged += int(repo in labels["judged"])
            payload["bundles"][bname]["docqa_depth"][s] = {
                "n": len(doc),
                "recall@5": round(sum(x["recall@5"] for x in m5) / len(m5), 4),
                "ndcg@5": round(sum(x["ndcg@5"] for x in m5) / len(m5), 4),
                "mrr@5": round(sum(x["mrr"] for x in m5) / len(m5), 4),
                "graded_ndcg@5": round(sum(x["graded_ndcg@5"] for x in m5) / len(m5), 4),
                "ranks6_10_slots": cov_slots, "ranks6_10_judged": cov_judged,
                "coverage_6_10": round(cov_judged / cov_slots, 4) if cov_slots else None,
            }

        # bootstrap hybrid - bm25 at pool depth (and at10)
        for dname, store in (("at10", scored), ("pool", scored_pool)):
            hy = {r["query_id"]: r for r in store["hybrid"]}
            bm = {r["query_id"]: r for r in store["bm25"]}
            ids = sorted(set(hy) & set(bm))
            res = {}
            for key, where in (("ndcg@10", "metrics"), ("recall@10", "metrics"),
                               ("mrr", "metrics")):
                res[key] = P3.paired_bootstrap([hy[q]["metrics"][key] for q in ids],
                                               [bm[q]["metrics"][key] for q in ids])
            for key in ("evidence_hit@10", "span_recall@10"):
                res[key] = P3.paired_bootstrap([hy[q]["evidence"][key] for q in ids],
                                               [bm[q]["evidence"][key] for q in ids])
            payload["bootstrap_hybrid_minus_bm25"][f"{bname}:{dname}"] = res

    # per-query movements between v3 and v3.1
    movements = []
    for qid in per_query_store["v3"]["at10"]["hybrid"]:
        pass
    v3h = {r["query_id"]: r for r in per_query_store["v3"]["at10"]["hybrid"]}
    v31h = {r["query_id"]: r for r in per_query_store["v3_1"]["at10"]["hybrid"]}
    v3b = {r["query_id"]: r for r in per_query_store["v3"]["at10"]["bm25"]}
    v31b = {r["query_id"]: r for r in per_query_store["v3_1"]["at10"]["bm25"]}
    for qid in sorted(v3h):
        movements.append({
            "query_id": qid, "task_type": v3h[qid]["task_type"],
            "subtype": v3h[qid]["subtype"],
            "n_relevant_v3": v3h[qid]["n_relevant"], "n_relevant_v31": v31h[qid]["n_relevant"],
            "n_partial_v3": v3h[qid]["n_partial"], "n_partial_v31": v31h[qid]["n_partial"],
            "hybrid_ndcg_v3": v3h[qid]["metrics"]["ndcg@10"],
            "hybrid_ndcg_v31": v31h[qid]["metrics"]["ndcg@10"],
            "delta_hybrid": round(v31h[qid]["metrics"]["ndcg@10"] - v3h[qid]["metrics"]["ndcg@10"], 4),
            "bm25_ndcg_v3": v3b[qid]["metrics"]["ndcg@10"],
            "bm25_ndcg_v31": v31b[qid]["metrics"]["ndcg@10"],
            "delta_bm25": round(v31b[qid]["metrics"]["ndcg@10"] - v3b[qid]["metrics"]["ndcg@10"], 4),
        })
    movements.sort(key=lambda r: r["delta_hybrid"])
    payload["movement"] = movements
    payload["biggest_hybrid_drops"] = movements[:8]
    payload["biggest_hybrid_gains"] = list(reversed(movements[-8:]))

    for bname in bundles:
        for s in SYS:
            for dname in ("at10", "pool"):
                dsrlib.write_jsonl(
                    os.path.join(PHASE3C, f"per_query_{bname}_{dname}_{s}.jsonl"),
                    per_query_store[bname][dname][s])

    dsrlib.write_json(args.out, payload)

    for bname in bundles:
        b = payload["bundles"][bname]
        print(f"\n=== {bname}: strict relevant {b['label_totals']['strict_relevant_pairs']}, "
              f"partial {b['label_totals']['partially_relevant_pairs']} ===")
        for dname in ("at10", "pool_depth"):
            print(f"  -- {dname} --")
            for s in SYS:
                o = b[dname][s]["overall"]
                d = b[dname][s]["documentation_qa"]
                sem = b[dname][s]["semantic_discovery"]
                print(f"    {s:<7} R@10={o['recall@10']:.4f} MRR={o['mrr']:.4f} "
                      f"nDCG@10={o['ndcg@10']:.4f} evHit={o['evidence_hit@10']:.4f} "
                      f"spanR={o['span_recall@10']:.4f} unjudg={o['unjudged@10']:.4f} | "
                      f"docQA nDCG={d['ndcg@10']:.4f} | sem nDCG={sem['ndcg@10']:.4f}")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
