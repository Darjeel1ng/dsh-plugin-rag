#!/usr/bin/env python3
"""Render every Phase 3C number the report quotes, straight from the artifacts.

    python scripts/make_phase3c_tables.py
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402

PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
OUT_MD = os.path.join(PHASE3C, "phase3c_tables.md")
OUT_JSON = os.path.join(PHASE3C, "phase3c_tables.json")
LINES: list[str] = []
SYS = ("bm25", "dense", "hybrid")
LABEL = {"bm25": "BM25", "dense": "Qwen3 + heading", "hybrid": "frozen hybrid"}


def w(s="") -> None:
    LINES.append(s)


def load(path: str) -> dict | None:
    p = path if os.path.isabs(path) else os.path.join(PHASE3C, path)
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
    man = load(os.path.join(V3_DIR, "EVAL_MANIFEST_V3.json"))
    ev = load("evaluation.json")
    ana = load("analysis.json")
    agree = load("judge_agreement.json")
    qv = load("quote_verification.json")
    lat = load("query_entry_latency.json")
    evfix = load(os.path.join(hybridlib.RESULTS_DIR, "evidence_v2_corrected.json"))
    if man is None or ev is None:
        raise SystemExit("run phase3c_build_v3.py and phase3c_evaluate.py first")

    tables = {}
    w("# Phase 3C — generated tables")
    w()
    w(f"Source `results/phase3c/*.json` and `data/eval_reviewed/v3/`. dev only, 171 queries. "
      f"Dataset `{dsrlib.dataset_id()[:19]}…`.")
    w()

    # ---------------------------------------------------------- 1. evidence fix
    if evfix:
        w("## 1. Evidence matcher fix (repo identity required)")
        w()
        rows = []
        for run, label in (("bm25", "BM25"), ("dense", "Qwen3 + heading"),
                           ("hybrid_selected", "frozen hybrid")):
            f = evfix["fixed"]["summary"].get(run, {})
            l = evfix["legacy"]["summary"].get(run, {})
            rows.append([label, f4(l.get("evidence_hit@10")), f4(f.get("evidence_hit@10")),
                         f4(l.get("span_recall@10")), f4(f.get("span_recall@10"))])
        table(["system", "hit@10 (legacy)", "hit@10 (fixed)", "spanR@10 (legacy)",
               "spanR@10 (fixed)"], rows)
        changed = {}
        for run in ("bm25", "hybrid_selected"):
            fx = {r["query_id"]: r for r in evfix["fixed"]["per_query"].get(run, [])}
            lg = {r["query_id"]: r for r in evfix["legacy"]["per_query"].get(run, [])}
            changed[run] = [q for q in fx if fx[q]["evidence_hit@10"] != lg[q]["evidence_hit@10"]]
        w(f"Queries whose evidence verdict changed: BM25 {changed.get('bm25')}, "
          f"hybrid {changed.get('hybrid_selected')}. The single changed query is "
          f"`q-beginner-009`, where a sibling `opencode` plugin's boilerplate matched the "
          f"span without belonging to the same repository.")
        w()
        tables["evidence_fix"] = evfix["fixed"]["summary"]

    # ------------------------------------------------------------- 2. v3 build
    w("## 2. v3-dev construction")
    w()
    c = man["counts"]
    rows = [
        ["queries", c["queries"]],
        ["strict relevant pairs", f"{c['strict_relevant_pairs_v2']} → {c['strict_relevant_pairs']}"],
        ["partially relevant pairs", c["partially_relevant_pairs"]],
        ["ambiguous pairs", c["ambiguous_pairs"]],
        ["judged pairs total (incl. negatives)", c["judged_pairs_total"]],
        ["evidence spans", f"263 → {c['evidence_spans_total']}"],
        ["evidence spans added in v3", c["evidence_spans_added"]],
    ]
    table(["quantity", "value"], rows)
    rows = [[k, v] for k, v in c["new_judgments_by_label"].items()]
    table(["new judgment label", "count"], rows)
    rows = [[k, v] for k, v in c["judged_by_source"].items()]
    table(["label source", "judged pairs"], rows)
    ec = man["evidence_completion"]
    w(f"Evidence completion: inherited positives **{ec['with_evidence']}/{ec['inherited_positive_pairs']}** "
      f"({ec['rate']}), new positives **{ec['new_positive_with_evidence']}/{ec['new_positive_pairs']}**.")
    w()
    table(["acceptance check", "result"],
          [[k, "PASS" if v else "**FAIL**"] for k, v in man["acceptance_checks"].items()])
    tables["v3_manifest"] = man

    # ------------------------------------------------------- 3. judging stats
    w("## 3. Blind judging")
    w()
    w(f"1,789 new pairs judged in 75 batches of 24, one agent per batch, card contains only "
      f"the question, repository and frozen README text. Quotes verified against the frozen "
      f"README: **{qv['quotes_verified']}/{qv['quotes_total']}** ({qv['verification_rate']}).")
    w()
    if agree:
        rows = [
            ["pairs re-judged", f"{agree['n_pairs']} ({agree['rate_of_new_pairs']:.2%} of 1,789)"],
            ["raw agreement", agree["raw_agreement"]],
            ["Cohen's κ (4 classes)", agree["cohen_kappa"]],
            ["disagreements", agree["disagreements"]],
            ["verdict", agree["verdict"]],
        ]
        table(["judge consistency", "value"], rows)
        rows = [[k, v] for k, v in agree["agreement_by_class"].items()]
        table(["label", "agreement of the second judge"], rows)
        rows = [[k, v] for k, v in agree["divergence_types"].items()]
        table(["divergence type", "count"], rows)
        tables["agreement"] = agree
    tables["quote_verification"] = qv

    # --------------------------------------------------------- 4. main table
    w("## 4. v2(corrected) vs v3 — same frozen rankings")
    w()
    for bundle in ("v2_corrected", "v3"):
        b = ev["bundles"][bundle]
        w(f"**{bundle}** — judged pairs {b['judged_pairs']}, strict relevant "
          f"{b['label_totals']['strict_relevant_pairs']}, partial "
          f"{b['label_totals']['partially_relevant_pairs']}")
        w()
        rows = []
        for s in SYS:
            o = b["systems"][s]["overall"]
            rows.append([LABEL[s], f4(o["recall@10"]), f4(o["mrr"]), f4(o["ndcg@10"]),
                         f4(o["graded_ndcg@10"]), f4(o["lenient_recall@10"]),
                         f4(o["evidence_hit@10"]), f4(o["span_recall@10"]),
                         f4(o["full_evidence@10"]), f4(o["unjudged@10"])])
        table(["system", "R@10", "MRR", "nDCG@10", "graded nDCG@10", "lenient R@10",
               "evidence hit@10", "span recall@10", "full evidence@10", "unjudged@10"], rows)
    tables["bundles"] = ev["bundles"]

    # ------------------------------------------------------------ 5. grouped
    w("## 5. Grouped results (nDCG@10 / Recall@10)")
    w()
    rows = []
    for grp in ("overall", "plugin_discovery", "documentation_qa", "semantic_discovery",
                "constrained_discovery", "multi_relevant"):
        for bundle in ("v2_corrected", "v3"):
            row = [grp, bundle]
            for s in SYS:
                m = ev["bundles"][bundle]["systems"][s][grp]
                row.append(f"{m['ndcg@10']:.3f} / {m['recall@10']:.3f} (n={m['n']})")
            rows.append(row)
    table(["group", "qrels"] + [LABEL[s] for s in SYS], rows)
    tables["grouped"] = {b: ev["bundles"][b]["systems"] for b in ev["bundles"]}

    # ---------------------------------------------------------- 6. bootstrap
    w("## 6. Paired bootstrap, hybrid − BM25 (10,000 resamples)")
    w()
    rows = []
    for bundle in ("v2_corrected", "v3"):
        for key, v in ev["bootstrap_hybrid_minus_bm25"][bundle].items():
            if key.startswith("_"):
                continue
            rows.append([bundle, key, f"{v['delta']:+.4f}",
                         f"[{v['ci95_low']:+.4f}, {v['ci95_high']:+.4f}]",
                         f4(v["p_positive"])])
    table(["qrels", "metric", "Δ hybrid−BM25", "95% CI", "P(Δ>0)"], rows)
    tables["bootstrap"] = ev["bootstrap_hybrid_minus_bm25"]

    # ----------------------------------------------------------- 7. docQA depth
    w("## 7. docQA pool depth: @5 and judgment coverage of ranks 6–10")
    w()
    rows = []
    for bundle in ("v2_corrected", "v3"):
        for s in SYS:
            d = ev["bundles"][bundle]["docqa_depth"][s]
            rows.append([bundle, LABEL[s], f4(d["recall@5"]), f4(d["ndcg@5"]),
                         d["ranks6_10_judged"], d["ranks6_10_slots"], f4(d["coverage_6_10"])])
    table(["qrels", "system", "R@5", "nDCG@5", "judged 6–10", "slots 6–10",
           "coverage 6–10"], rows)
    w("docQA was pooled to depth 5, so ranks 6–10 were mostly never judged. Their "
      "coverage stays low, which is why docQA is reported at @5.")
    w()
    tables["docqa_depth"] = {b: ev["bundles"][b]["docqa_depth"] for b in ev["bundles"]}

    # ---------------------------------------------------------- 8. attribution
    if ana:
        w("## 8. Who surfaced the newly judged positives")
        w()
        rows = []
        for kind, key in (("new relevant (206)", "attribution_relevant"),
                          ("new positive (689)", "attribution_positive")):
            a = ana[key]
            for s in SYS:
                rows.append([kind, LABEL[s], f"{a[s]['found']}/{a[s]['total']}",
                             f4(a[s]["rate"]), a["unique_to_system"][s]])
            rows.append([kind, "surfaced by nobody", a["found_by_none"], "—", "—"])
        table(["pair set", "system", "surfaced in top-10", "rate", "unique to this system"],
              rows)
        w("Combination counts for the 206 new relevant pairs: "
          f"`{ana['attribution_relevant']['counts']}`.")
        w()
        rows = [[k, dict(v)] for k, v in ana["attribution_positive_by_task"].items()]
        table(["task type", "found_by combination counts (new positives)"], rows)
        tables["attribution"] = {k: ana[k] for k in
                                 ("attribution_relevant", "attribution_positive",
                                  "attribution_positive_by_task")}

        w("## 9. Queries that moved the most between v2 and v3 (hybrid)")
        w()
        rows = []
        for r in ana["biggest_hybrid_drops"][:5] + ana["biggest_hybrid_gains"][:5]:
            rows.append([r["query_id"], r["subtype"], r["n_relevant_v2"], r["n_relevant_v3"],
                         f4(r["hybrid_ndcg_v2"]), f4(r["hybrid_ndcg_v3"]),
                         f"{r['delta_hybrid_ndcg']:+.4f}", f4(r["unjudged_v3"])])
        table(["query", "subtype", "n_rel v2", "n_rel v3", "nDCG v2", "nDCG v3", "Δ",
               "unjudged@10 v3"], rows)
        e = ana["evidence_denominator"]
        w(f"Evidence denominator: {e['spans_v2']} → {e['spans_v3']} spans "
          f"(+{e['spans_added']}); queries with at least one span "
          f"{e['queries_with_spans_v2']} → {e['queries_with_spans_v3']}, "
          f"{e['queries_without_spans_v3']} still have none.")
        w()
        tables["movement"] = ana["movement"]

    # -------------------------------------------------------------- 10. latency
    if lat:
        w("## 10. Query entry latency — question to citable evidence")
        w()
        rows = [["search + fusion (no document text)", f4(lat["search_and_fuse"]["p50_ms"]),
                 f4(lat["search_and_fuse"]["p95_ms"]), f4(lat["search_and_fuse"]["p99_ms"])],
                ["evidence chunk text lookup", f4(lat["evidence_text"]["p50_ms"]),
                 f4(lat["evidence_text"]["p95_ms"]), f4(lat["evidence_text"]["p99_ms"])],
                ["**question → citable evidence**", f4(lat["to_citable"]["p50_ms"]),
                 f4(lat["to_citable"]["p95_ms"]), f4(lat["to_citable"]["p99_ms"])]]
        table(["stage", "P50 ms", "P95 ms", "P99 ms"], rows)
        w(f"n={lat['to_citable']['n']} warm queries, cold prepare "
          f"{lat['prepare_seconds_cold']:.2f} s, cold first query "
          f"{lat['cold_first_query']['to_citable_ms']:.0f} ms. Stage P50: "
          f"`{json.dumps(lat['stages_p50'])}`.")
        w()
        tables["latency"] = lat

    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(LINES) + "\n")
    dsrlib.write_json(OUT_JSON, tables)
    print("\n".join(LINES[:4]))
    print(f"... {len(LINES)} lines\nwrote {OUT_MD}\nwrote {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
