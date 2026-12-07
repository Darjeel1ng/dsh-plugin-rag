#!/usr/bin/env python3
"""Render every Phase 3B number the reports quote, straight from the artefacts.

    python scripts/make_phase3b_tables.py
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402

OUT_MD = os.path.join(hybridlib.RESULTS_DIR, "phase3b_tables.md")
OUT_JSON = os.path.join(hybridlib.RESULTS_DIR, "phase3b_tables.json")
LINES: list[str] = []
SYSTEM_LABEL = {
    "bm25": "BM25",
    "dense": "Qwen3-Embedding-0.6B + heading",
    "rrf_equal_k60": "equal RRF (k=60, pre-registered baseline)",
    "rrf_equal_k10": "equal RRF (k=10, best equal point)",
    "hybrid_selected": "**frozen hybrid (k=10, w_bm25=1.5)**",
}


def w(s: str = "") -> None:
    LINES.append(s)


def load(name: str) -> dict | None:
    p = os.path.join(hybridlib.RESULTS_DIR, name)
    if not os.path.isfile(p):
        return None
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def f4(x) -> str:
    return "—" if x is None else f"{x:.4f}"


def table(headers, rows) -> None:
    w("| " + " | ".join(headers) + " |")
    w("|" + "|".join(["---"] * len(headers)) + "|")
    for r in rows:
        w("| " + " | ".join(str(c) for c in r) + " |")
    w()


def main() -> int:
    ev = load("hybrid_eval.json")
    sweep = load("hybrid_sweep.json")
    fix = load("judgment_fix_impact.json")
    lat = load("hybrid_latency.json")
    pool = load("phase3c_pool_manifest.json")
    sel = load("HYBRID_SELECTION.json")
    frozen = load("HYBRID_CONFIG_FREEZE.json")
    if ev is None:
        raise SystemExit("run scripts/evaluate_hybrid.py first")

    tables = {}
    w("# Phase 3B — generated tables")
    w()
    w(f"Source: `results/phase3b/*.json`, qrels `dsh-readme-eval/v2` dev (171 queries), "
      f"split **dev only**. Dataset `{dsrlib.dataset_id()[:19]}…`.")
    w()

    # ------------------------------------------------------- frozen selection
    w("## 1. Frozen configuration")
    w()
    w(f"Experiment config `configs/hybrid_experiments.json` sha256 "
      f"`{frozen['config_sha256']}`, frozen at {frozen['frozen_at']} **before** the grid was "
      f"scored. Selection: `{sel['label']}`, rrf_k={sel['rrf_k']}, "
      f"w_bm25={sel['weights']['bm25']}, w_dense={sel['weights']['dense']}.")
    w()
    rule = frozen["selection_rule"]
    w(f"Rule (pre-registered): primary = repo-level strict {rule['primary_metric'].split()[-1]}; "
      f"within {rule['tie_threshold_abs']} treated as a tie, then "
      + ", ".join(x.split(". ", 1)[1] if ". " in x else x
                  for x in rule["tie_break_order"][1:]) + ".")
    w()
    tables["selection"] = {"selection": sel, "freeze": frozen}

    # --------------------------------------------------------------- headline
    w("## 2. Headline comparison — all systems on the emitted top-10")
    w()
    w("Strict = `relevant_repos` only. `unjudged@10` uses the **corrected** judged set "
      "(743 dev pairs, see §4).")
    w()
    order = ["bm25", "dense", "rrf_equal_k60", "rrf_equal_k10", "hybrid_selected"]
    rows = []
    for name in order:
        m = ev["headline"][name]
        rows.append([SYSTEM_LABEL[name], f4(m["recall@1"]), f4(m["recall@5"]),
                     f4(m["recall@10"]), f4(m["mrr"]), f4(m["ndcg@5"]), f4(m["ndcg@10"]),
                     f4(m["lenient_recall@10"]), f4(m["graded_ndcg@10"]),
                     f4(m["unjudged@10"])])
    table(["system", "R@1", "R@5", "R@10", "MRR", "nDCG@5", "nDCG@10",
           "lenient R@10", "graded nDCG@10", "unjudged@10"], rows)
    tables["headline"] = ev["headline"]

    w("Evidence level, same runs (budget 3 chunks per repository, identical to Phase 3A):")
    w()
    rows = []
    for name in order:
        m = ev["headline"][name]
        rows.append([SYSTEM_LABEL[name], f4(m["evidence_hit@10"]), f4(m["span_recall@10"]),
                     f4(m["full_evidence@10"]),
                     f4(m["multi_constraint_constraint_coverage@10"])])
    table(["system", "evidence hit@10", "span recall@10", "full evidence@10",
           "multi-constraint coverage@10"], rows)

    # ---------------------------------------------------------------- grouped
    w("## 3. Grouped results")
    w()
    rows = []
    for grp in ("plugin_discovery", "documentation_qa", "plugin_discovery:semantic",
                "multi_relevant"):
        for name in order:
            g = ev["grouped"][name].get(grp) or {}
            rows.append([grp, SYSTEM_LABEL[name], g.get("n"), f4(g.get("ndcg@10")),
                         f4(g.get("recall@10")), f4(g.get("mrr")),
                         f4(g.get("span_recall@10"))])
    table(["group", "system", "n", "nDCG@10", "R@10", "MRR", "span recall@10"], rows)
    tables["grouped"] = ev["grouped"]

    # ------------------------------------------------------------- bootstrap
    w("## 4. Paired bootstrap vs BM25 (10,000 resamples, 171 queries)")
    w()
    rows = []
    for name in ("dense", "rrf_equal_k60", "rrf_equal_k10", "hybrid_selected"):
        for metric, v in ev["bootstrap_vs_bm25"][name].items():
            rows.append([SYSTEM_LABEL[name], metric, f"{v['delta']:+.4f}",
                         f"[{v['ci95_low']:+.4f}, {v['ci95_high']:+.4f}]",
                         f4(v["p_positive"])])
    table(["system", "metric", "Δ vs BM25", "95% CI", "P(Δ>0)"], rows)
    tables["bootstrap"] = ev["bootstrap_vs_bm25"]

    # ------------------------------------------------------------ judgment fix
    if fix:
        w("## 5. Judgment fix (Phase 3A defect) — what changed and what did not")
        w()
        js = fix["judged_set"]
        w(f"Judged (query, repo) pairs: **{js['phase3a_pairs']} → {js['corrected_pairs']}** "
          f"(+{js['added_pairs']}, all `not_relevant`). Sources added: "
          f"{js['added_by_source']}.")
        w()
        rows = []
        for name, v in fix["metric_impact"].items():
            rows.append([SYSTEM_LABEL.get(name, name), f4(v["unjudged@10_phase3a_judged"]),
                         f4(v["unjudged@10_corrected"]), f"{v['unjudged@10_delta']:+.4f}",
                         v["queries_whose_unjudged_changed"],
                         "unchanged" if v["relevance_metrics_unchanged"] else "DRIFT"])
        table(["system", "unjudged@10 (3A judged set)", "unjudged@10 (corrected)", "Δ",
               "queries affected", "relevance metrics"], rows)
        cp = fix["candidate_pool"]
        w(f"Candidate pool: Phase 3A exported {cp['phase3a_cards']} cards of which "
          f"**{cp['phase3a_cards_overlapping_historical_negatives']}** hit historical "
          f"negatives ({cp['phase3a_cards_overlapping_corrected_judged_set']} against the full "
          f"corrected judged set). Phase 3B exports {cp['phase3b_pool_pairs']} pairs with "
          f"{cp['phase3b_new_to_judge']} new and **{cp['phase3b_new_overlapping_judged']}** "
          f"overlapping the judged set.")
        w()
        tables["judgment_fix"] = fix

    # ------------------------------------------------------------------ sweep
    if sweep:
        w("## 6. RRF grid (all 24 points, dev nDCG@10)")
        w()
        w("Repository metrics only; evidence metrics were computed only inside the tie band.")
        w()
        rows = []
        for g in sweep["grid"]:
            rows.append([g["config_id"], g["weights"]["bm25"], g["weights"]["dense"],
                         g["rrf_k"], f4(g["metrics"]["ndcg@10"]),
                         f4(g["metrics"]["recall@10"]), f4(g["metrics"]["mrr"]),
                         f4(g["metrics"]["semantic_ndcg@10"]),
                         f4(g["metrics"]["unjudged@10"])])
        table(["config", "w_bm25", "w_dense", "rrf_k", "nDCG@10", "R@10", "MRR",
               "semantic nDCG@10", "unjudged@10"], rows)
        w(f"References: BM25 nDCG@10 {sweep['references']['bm25']['metrics']['ndcg@10']:.4f}, "
          f"dense {sweep['references']['dense']['metrics']['ndcg@10']:.4f}. "
          f"Tie band at selection: {sweep['decision']['band_size']} point(s) "
          f"within {sweep['decision']['threshold']} of {sweep['decision']['best_ndcg']}.")
        w()
        tables["sweep"] = sweep

    # ------------------------------------------------------------------ cases
    w("## 7. Phase 3A case tracking through fusion")
    w()
    c = ev["phase3a_case_tracking"]
    w(f"Phase 3A isolated **{c['dense_only_queries']} dense-only** and "
      f"**{c['bm25_only_queries']} BM25-only** dev hits. Through the frozen hybrid: "
      f"dense-only kept **{c['dense_only_kept']}/{c['dense_only_queries']}**, "
      f"BM25-only kept **{c['bm25_only_kept']}/{c['bm25_only_queries']}**.")
    w()
    rows = []
    for r in c["dense_only"]:
        rows.append(["dense-only", r["query_id"], r["subtype"], r["dense_rank"],
                     r["bm25_rank"], r["hybrid_rank"], "kept" if r["kept"] else "**lost**"])
    table(["3A bucket", "query", "subtype", "dense rank", "BM25 rank", "hybrid rank",
           "outcome"], rows)
    kept_bm = [r for r in c["bm25_only"] if r["kept"]]
    rows = [[r["query_id"], r["subtype"], r["bm25_rank"], r["dense_rank"], r["hybrid_rank"]]
            for r in kept_bm[:12]]
    table(["BM25-only query (all kept)", "subtype", "BM25 rank", "dense rank",
           "hybrid rank"], rows)
    tables["case_tracking"] = c

    # --------------------------------------------------------------- latency
    if lat:
        w("## 8. End-to-end latency")
        w()
        hw = lat["hardware"]
        w(f"Hardware: {hw['device_name']} sm {hw['capability']}, {hw['total_memory_gb']} GB, "
          f"torch {hw['torch']}; {lat.get('cpu_cores')} CPU cores. Each mode measured in its "
          f"own process, so cold numbers are real cold starts.")
        w()
        rows = []
        for mode, r in lat["modes"].items():
            wt = r["warm_total"]
            c_ = r["cold"]
            rows.append([mode, f4(wt["p50_ms"]), f4(wt["p95_ms"]), f4(wt["p99_ms"]),
                         f"{c_['prepare_seconds']:.2f}", f"{c_['first_query_ms']:.0f}",
                         f"{(r.get('gpu') or {}).get('peak_allocated_mb', '—')}"])
        table(["mode", "warm P50 ms", "warm P95 ms", "warm P99 ms", "cold prepare s",
               "cold first query ms", "peak GPU MB"], rows)
        w("Serial stage breakdown (P50, ms):")
        w()
        st = lat["modes"]["serial"]["warm_stages"]
        rows = [[k, f4(v["p50_ms"])] for k, v in st.items()]
        table(["stage", "P50 ms"], rows)
        cf = lat["cached_fusion"]
        w(f"Cached-ranking fusion + evidence selection alone: P50 {cf['p50_ms']:.3f} ms, "
          f"P95 {cf['p95_ms']:.3f} ms — parameter sweeps therefore cost almost nothing.")
        w()
        tables["latency"] = lat

    # ------------------------------------------------------------------- pool
    if pool:
        w("## 9. Phase 3C candidate pool")
        w()
        t = pool["totals"]
        rows = [["pooled pairs", t["pooled_pairs"]],
                ["inheritable judgments", t["inherited_judgments"]],
                ["new to judge", t["new_to_judge"]],
                ["distinct repositories", t["distinct_repos"]],
                ["seed pairs", t["seed_pairs"]],
                ["extra new pairs at depth 10 everywhere",
                 pool["depth10_superset"]["extra_new_pairs_if_depth_10_everywhere"]]]
        table(["quantity", "value"], rows)
        rows = [[k, v] for k, v in t["by_found_by"].items()]
        table(["found_by", "pairs"], rows)
        rows = [[k, v] for k, v in t["new_by_task_type"].items()]
        table(["task type (new pairs only)", "pairs"], rows)
        tables["pool"] = pool

    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(LINES) + "\n")
    dsrlib.write_json(OUT_JSON, tables)
    print("\n".join(LINES[:6]))
    print(f"... {len(LINES)} lines\nwrote {OUT_MD}\nwrote {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
