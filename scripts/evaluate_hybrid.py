#!/usr/bin/env python3
"""Final Phase 3B evaluation: BM25, dense, equal RRF and the frozen hybrid.

Everything is scored with ``hybrid_eval.py`` — the same code, the same corrected
judged set, the same emitted-top-10 ruler.

Also produced here:

* paired bootstrap CIs for the frozen hybrid vs BM25;
* the corrected ``unjudged@10`` for every system, next to the Phase 3A value, so
  the effect of the judgment fix is visible and quantified;
* tracking of the 11 dense-only and 24 BM25-only dev hits that Phase 3A isolated,
  through fusion;
* per-query rankings with full evidence provenance.

    python scripts/evaluate_hybrid.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybrid_eval as he  # noqa: E402
import hybridlib  # noqa: E402

OUT = os.path.join(hybridlib.RESULTS_DIR, "hybrid_eval.json")
PHASE3A = os.path.join(dsrlib.RESULTS, "phase3a")


def phase3a_baseline() -> dict:
    """The Phase 3A numbers we must be able to reconcile with (depth-100 ruler)."""
    out = {}
    for name, rid in (("bm25", "bm25_md_cap512_dev_v2"),
                      ("dense", "dense_qwen3_emb_06b_hctx_dev_v2")):
        path = os.path.join(PHASE3A, f"{rid}.json")
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as fh:
                m = json.load(fh)["metrics"]["overall"]
            out[name] = {"run_id": rid,
                         "ndcg@10": m.get("ndcg@10"), "recall@10": m.get("recall@10"),
                         "mrr": m.get("mrr"), "unjudged@10_phase3a": m.get("unjudged@10"),
                         "span_recall@10": m.get("span_recall@10"),
                         "evidence_hit@10": m.get("evidence_hit@10")}
    return out


def track_phase3a_cases(rows: dict[str, list[dict]], hybrid_name: str) -> dict:
    """Follow the 11 dense-only and 24 BM25-only dev hits through fusion."""
    bm = {r["query_id"]: r for r in rows["bm25"]}
    dn = {r["query_id"]: r for r in rows["dense"]}
    hy = {r["query_id"]: r for r in rows[hybrid_name]}

    def gold_of(r):
        return set(r["relevant_repos"])

    dense_only, bm25_only = [], []
    for qid in bm:
        g = gold_of(bm[qid])
        b_hit = bool(set(bm[qid]["ranked_repos"][:10]) & g)
        d_hit = bool(set(dn[qid]["ranked_repos"][:10]) & g)
        if d_hit and not b_hit:
            dense_only.append(qid)
        elif b_hit and not d_hit:
            bm25_only.append(qid)

    def outcome(qid: str) -> dict:
        g = gold_of(bm[qid])
        h_ranked = hy[qid]["ranked_repos"][:10]
        h_hit = sorted(set(h_ranked) & g)
        return {
            "query_id": qid,
            "task_type": bm[qid]["task_type"],
            "subtype": bm[qid]["subtype"],
            "gold": sorted(g),
            "bm25_rank": next((i for i, r in enumerate(bm[qid]["ranked_repos"], 1) if r in g), None),
            "dense_rank": next((i for i, r in enumerate(dn[qid]["ranked_repos"], 1) if r in g), None),
            "hybrid_rank": next((i for i, r in enumerate(h_ranked, 1) if r in g), None),
            "hybrid_ranked": h_ranked,
            "kept": bool(h_hit),
            "hybrid_gold_in_top10": h_hit,
        }

    dense_out = [outcome(q) for q in dense_only]
    bm25_out = [outcome(q) for q in bm25_only]
    return {
        "dense_only_queries": len(dense_out),
        "dense_only": dense_out,
        "dense_only_kept": sum(1 for r in dense_out if r["kept"]),
        "dense_only_lost": sum(1 for r in dense_out if not r["kept"]),
        "bm25_only_queries": len(bm25_out),
        "bm25_only": bm25_out,
        "bm25_only_kept": sum(1 for r in bm25_out if r["kept"]),
        "bm25_only_lost": sum(1 for r in bm25_out if not r["kept"]),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    dsrlib.load_frozen()
    cfg = hybridlib.load_config()
    sel = hybridlib.load_selection(cfg)
    print(f"selected hybrid: {sel['label']}  weights={sel['weights']}  rrf_k={sel['rrf_k']} "
          f"({sel['source']})")

    cache = hybridlib.load_rankings_cache()
    ctx = he.load_dev_context(cfg)
    equal = next(w for w in cfg["fusion"]["weight_grid"] if w["label"] == "equal")

    systems = {
        "bm25": {"kind": "single", "name": "bm25"},
        "dense": {"kind": "single", "name": "dense"},
        "rrf_equal_k60": {"kind": "hybrid",
                          "weights": {"bm25": equal["bm25"], "dense": equal["dense"]},
                          "rrf_k": 60},
        "rrf_equal_k10": {"kind": "hybrid",
                          "weights": {"bm25": equal["bm25"], "dense": equal["dense"]},
                          "rrf_k": 10},
        "hybrid_selected": {"kind": "hybrid", "weights": sel["weights"],
                            "rrf_k": sel["rrf_k"]},
    }
    labels = {
        "bm25": "BM25 md_cap512 k1=2.0 b=0.75",
        "dense": "Qwen3-Embedding-0.6B + heading",
        "rrf_equal_k60": "equal-weight RRF (pre-registered baseline, k=60)",
        "rrf_equal_k10": "equal-weight RRF (best equal point, k=10)",
        "hybrid_selected": f"frozen hybrid RRF k={sel['rrf_k']} "
                           f"w_bm25={sel['weights']['bm25']} w_dense={sel['weights']['dense']}",
    }

    preds = {name: he.predictions_for_system(cache, ctx, spec)
             for name, spec in systems.items()}
    meta = he.load_chunk_meta_union(preds, cfg)
    print(f"chunk metadata loaded for {len(meta):,} chunks")

    rows = {name: he.score_predictions(p, ctx, meta) for name, p in preds.items()}
    grouped = {name: he.grouped(r) for name, r in rows.items()}

    # ------------------------------------------------------------- comparisons
    boot = {}
    for name in systems:
        if name == "bm25":
            continue
        boot[name] = he.bootstrap_table(rows[name], rows["bm25"])
    overlap = {name: he.repo_set_overlap(rows[name], rows["bm25"])
               for name in systems if name != "bm25"}

    p3a = phase3a_baseline()
    cases = track_phase3a_cases(rows, "hybrid_selected")

    # corrected unjudged across every system, plus the Phase 3A value
    unjudged = {}
    for name in systems:
        unjudged[name] = {
            "corrected_unjudged@10": grouped[name]["overall"]["unjudged@10"],
            "phase3a_unjudged@10": (p3a.get(name) or {}).get("unjudged@10_phase3a"),
        }

    headline = {}
    for name in systems:
        o = grouped[name]["overall"]
        headline[name] = {k: o.get(k) for k in
                          ("recall@1", "recall@5", "recall@10", "mrr", "ndcg@5", "ndcg@10",
                           "lenient_recall@10", "lenient_mrr", "lenient_ndcg@10",
                           "graded_ndcg@10", "unjudged@10", "evidence_hit@10",
                           "span_recall@10", "full_evidence@10",
                           "multi_constraint_constraint_coverage@10",
                           "ndcg_at_100", "mrr_at_100", "n")}

    payload = {
        "eval_version": "phase3b-hybrid-eval/v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "config_sha256": hybridlib.config_sha256(),
        "selection": sel,
        "split": "dev",
        "queries": len(ctx["queries"]),
        "judged_pairs_corrected": ctx["judged_pairs"],
        "judged_pairs_phase3a": 350,
        "labels": labels,
        "systems": systems,
        "headline": headline,
        "grouped": grouped,
        "bootstrap_vs_bm25": boot,
        "top10_overlap_vs_bm25": overlap,
        "unjudged_comparison": unjudged,
        "phase3a_reference": p3a,
        "phase3a_case_tracking": cases,
        "metric_note": "All repo metrics use the 10 emitted repositories. "
                       "ndcg_at_100 / mrr_at_100 are the Phase-3A-comparable depth-100 "
                       "view and exist only for the single retrievers.",
    }
    dsrlib.write_json(args.out, payload)

    # -------------------------------------------------------- per-query files
    for name in systems:
        pq = []
        for r in rows[name]:
            qid = r["query_id"]
            evidence = []
            for repo, cids in (r["repo_top_chunks"] or {}).items():
                for cid in cids:
                    cm = meta.get(cid, {})
                    prov = (r["repo_provenance"] or {}).get(repo, {})
                    evidence.append({
                        "repo": repo,
                        "chunk_id": cid,
                        "heading_path": cm.get("heading_path"),
                        "chunk_preview": (cm.get("text") or "")[:400],
                        "readme_url": cm.get("readme_url"),
                    })
            pq.append({
                "query_id": qid,
                "query": ctx["per_query"][qid]["query"]["query"],
                "task_type": r["task_type"], "subtype": r["subtype"],
                "difficulty": r["difficulty"], "specificity": r["specificity"],
                "relevant_repos": r["relevant_repos"],
                "partially_relevant_repos": r["partially_relevant_repos"],
                "ambiguous_repos": r["ambiguous_repos"],
                "judged_repos": r["judged_repos"],
                "ranked_repos": r["ranked_repos"],
                "repo_provenance": r["repo_provenance"],
                "repo_top_chunks": r["repo_top_chunks"],
                "evidence": evidence,
                "metrics": r["metrics"],
                "evidence_hit@10": r.get("evidence_hit@10"),
                "span_recall@10": r.get("span_recall@10"),
                "full_evidence@10": r.get("full_evidence@10"),
            })
        path = os.path.join(hybridlib.RESULTS_DIR, f"{name}_dev_v2_per_query.jsonl")
        dsrlib.write_jsonl(path, pq)
        print(f"  wrote {os.path.basename(path)} ({len(pq)} rows)")

    # ------------------------------------------------------------- console
    print(f"\n{'system':<44}{'R@10':>8}{'MRR':>8}{'nDCG10':>9}{'evHit10':>9}{'spanR10':>9}{'unjudg':>8}")
    for name in systems:
        m = headline[name]
        print(f"{name:<44}{m['recall@10']:>8.4f}{m['mrr']:>8.4f}{m['ndcg@10']:>9.4f}"
              f"{(m['evidence_hit@10'] or 0):>9.4f}{(m['span_recall@10'] or 0):>9.4f}"
              f"{m['unjudged@10']:>8.4f}")

    print("\nbootstrap (hybrid_selected vs BM25), paired over 171 queries:")
    for key, v in boot["hybrid_selected"].items():
        print(f"  {key:<16} Δ={v['delta']:+.4f}  95% CI [{v['ci95_low']:+.4f}, "
              f"{v['ci95_high']:+.4f}]  P(Δ>0)={v['p_positive']:.3f}")

    print(f"\nPhase 3A case tracking (through the frozen hybrid):")
    print(f"  dense-only hits kept {cases['dense_only_kept']}/{cases['dense_only_queries']}")
    print(f"  BM25-only hits kept  {cases['bm25_only_kept']}/{cases['bm25_only_queries']}")

    print(f"\nunjudged@10 corrected vs Phase 3A:")
    for name, v in unjudged.items():
        print(f"  {name:<20} {v['corrected_unjudged@10']:.4f}"
              f"   (3A: {v['phase3a_unjudged@10']})")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
