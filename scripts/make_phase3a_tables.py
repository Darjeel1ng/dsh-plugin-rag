#!/usr/bin/env python3
"""Render every Phase 3A number the reports quote, straight from the artifacts.

No metric is typed by hand anywhere: this script reads the run JSONs, the
benchmark JSON, the diagnostics and the error-analysis JSON, and prints markdown
tables that are also saved to ``results/phase3a/phase3a_tables.md``.

    python scripts/make_phase3a_tables.py
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402

BASELINE = "bm25_md_cap512_dev_v2"
OUT_MD = os.path.join(denselib.RESULTS_DIR, "phase3a_tables.md")
OUT_JSON = os.path.join(denselib.RESULTS_DIR, "phase3a_tables.json")

LINES: list[str] = []
SHORT = {
    "bge_small_en_v15": "bge-small",
    "bge_small_en_v15_hctx": "bge-small +hctx",
    "bge_m3": "bge-m3",
    "bge_m3_hctx": "bge-m3 +hctx",
    "qwen3_emb_06b": "qwen3-0.6b",
    "qwen3_emb_06b_hctx": "qwen3-0.6b +hctx",
}


def w(s: str = "") -> None:
    LINES.append(s)


def load_json(name: str) -> dict | None:
    p = os.path.join(denselib.RESULTS_DIR, name)
    if not os.path.isfile(p):
        return None
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def f3(x) -> str:
    return "—" if x is None else f"{x:.3f}"


def f4(x) -> str:
    return "—" if x is None else f"{x:.4f}"


def table(headers: list[str], rows: list[list[str]]) -> None:
    w("| " + " | ".join(headers) + " |")
    w("|" + "|".join(["---"] * len(headers)) + "|")
    for r in rows:
        w("| " + " | ".join(str(c) for c in r) + " |")
    w()


def model_of(run_id: str) -> str:
    return run_id[len("dense_"):-len("_dev_v2")] if run_id.startswith("dense_") else run_id


def label_of(run_id: str) -> str:
    if run_id == BASELINE:
        return "BM25"
    return f"`{SHORT.get(model_of(run_id), model_of(run_id))}`"


def main() -> int:
    bench = load_json("dense_benchmark.json")
    analysis = load_json("dense_error_analysis.json")
    build = load_json("dense_build_report.json")
    siblings = load_json("sibling_analysis.json")

    runs: dict[str, dict] = {}
    for key in denselib.model_keys(include_variants=True):
        rid = f"dense_{key}_dev_v2"
        r = load_json(rid + ".json")
        if r:
            runs[rid] = r
    base = load_json(BASELINE + ".json")
    if base is None:
        raise SystemExit(f"missing baseline run {BASELINE}.json")

    order = [BASELINE] + [f"dense_{k}_dev_v2" for k in denselib.model_keys(include_variants=True)
                          if f"dense_{k}_dev_v2" in runs]
    all_runs = {BASELINE: base, **runs}

    tables: dict = {}
    w("# Phase 3A — generated tables")
    w()
    w(f"Generated from `results/phase3a/*.json` by `scripts/make_phase3a_tables.py`. "
      f"Dataset `{dsrlib.dataset_id()[:19]}…`, qrels `dsh-readme-eval/v2`, split **dev** "
      f"(171 queries). Test was never retrieved.")
    w()

    # ---------------------------------------------------------- 1. inventory
    reg = denselib.registry()
    w("## 1. Model inventory")
    w()
    rows = []
    for key, spec in {**reg["models"], **reg.get("variants", {})}.items():
        rows.append([
            f"`{SHORT.get(key, key)}`", f"`{key}`", spec["hf_id"], spec["params_m"],
            spec["embedding_dim"], spec["native_max_seq_length"], spec["max_seq_length"],
            spec["pooling"], "heading_path" if spec.get("doc_context") else "—",
            (spec["query_prefix"][:44] + "…") if spec["query_prefix"] else "—",
            spec["license"],
        ])
    table(["label", "key", "HF id", "params (M)", "dim", "native ctx", "used ctx", "pooling",
           "doc context", "query prefix", "license"], rows)
    tables["inventory"] = {**reg["models"], **reg.get("variants", {})}

    # ---------------------------------------------------------- 2. benchmark
    if bench:
        w("## 2. Embedding throughput benchmark (RTX 5070, 2,048-chunk sample)")
        w()
        w(f"Device: {bench['device']['device_name']} (sm {bench['device']['capability']}), "
          f"{bench['device']['total_memory_gb']} GB, torch {bench['device']['torch']} / "
          f"CUDA {bench['device']['torch_cuda_build']}. Sample = deterministic even stride "
          f"through the chunk stream, mean {bench['sample']['mean_chars']} chars/chunk. "
          f"This is the only **single-job, uncontended** throughput measurement; the "
          f"full-run wall times in §3 include shared-GPU interference.")
        w()
        rows = []
        for r in bench["results"]:
            if "error" in r:
                rows.append([f"`{r['model_key']}`", r["batch_size"], "OOM / error", "—", "—", "—"])
                continue
            rows.append([f"`{r['model_key']}`", r["batch_size"],
                         f"{r['chunks_per_second']:.1f}", f"{r['tokens_per_second']/1000:.1f}k",
                         f"{r['gpu_mem_peak_mb']:.0f}",
                         f"{r['sample_tokens']/r['sample_chunks']:.0f}"])
        table(["model", "batch", "chunks/s", "tokens/s", "peak GPU MB", "model tok/chunk"], rows)
        rows = []
        for key, p in bench["projection"].items():
            rows.append([f"`{SHORT.get(key, key)}`", p["best_batch_size"],
                         f"{p['chunks_per_second']:.1f}",
                         f"{p['projected_full_embedding_minutes']:.1f}",
                         f"{p['projected_peak_gpu_mb']:.0f}",
                         f"{p['index_bytes_fp16']/1e6:.0f}"])
        table(["model", "best batch", "chunks/s", "projected full run (min)", "peak GPU MB",
               "index MB (fp16)"], rows)
        tables["benchmark"] = bench

    # ------------------------------------------------------ 3. system perf
    w("## 3. System performance — measured full-corpus runs")
    w()
    w("Cold = index load + model load, then the first query (includes CUDA context and "
      "kernel warm-up). Warm = steady state over 3 passes of all 171 dev queries, measured "
      "with all evaluation runs executed **sequentially on an otherwise idle GPU**.")
    w()
    rows = []
    rows.append([label_of(BASELINE), "—", "—", "0.0 s (pre-built, Phase 2)",
                 f"{os.path.getsize(os.path.join(dsrlib.WORK, 'index', 'md_cap512.npz'))/1e6:.0f}",
                 f"{base['latency']['cold']['prepare_seconds']:.2f}",
                 f"{base['latency']['warm']['total_ms']['p50_ms']:.2f}",
                 f"{base['latency']['warm']['total_ms']['p95_ms']:.2f}",
                 str((base.get('ram') or {}).get('peak_mb', '—'))])
    for rid in order[1:]:
        r = runs[rid]
        key = model_of(rid)
        em, im = {}, {}
        mpath = os.path.join(denselib.emb_dir(key), "manifest.json")
        if os.path.isfile(mpath):
            with open(mpath, "r", encoding="utf-8") as fh:
                em = json.load(fh)
        ipath = denselib.index_paths(key)[1]
        if os.path.isfile(ipath):
            with open(ipath, "r", encoding="utf-8") as fh:
                im = json.load(fh)
        n_tok = em.get("n_tokens")
        secs = (em.get("timing") or {}).get("wall_seconds_this_run")
        idx_mb = (im.get("npy_bytes") or 0) / 1e6
        rows.append([label_of(rid),
                     f"{n_tok/1e6:.1f} M" if n_tok else "—",
                     f"{secs/60:.1f} min" if secs else "—",
                     f"{(im.get('build') or {}).get('total_seconds', 0):.1f} s",
                     f"{idx_mb:.0f}",
                     f"{r['latency']['cold']['prepare_seconds']:.2f}",
                     f"{r['latency']['warm']['total_ms']['p50_ms']:.2f}",
                     f"{r['latency']['warm']['total_ms']['p95_ms']:.2f}",
                     str((r.get('ram') or {}).get('peak_mb', '—'))])
    table(["system", "tokens embedded", "embed wall", "index build", "index MB (fp16)",
           "cold prepare s", "warm P50 ms", "warm P95 ms", "peak RAM MB"], rows)

    w("Latency decomposition (warm, ms):")
    w()
    rows = []
    for rid in order:
        r = all_runs[rid]
        lat = r["latency"]["warm"]
        rows.append([label_of(rid),
                     f"{lat['encode_ms']['p50_ms']:.2f}" if "encode_ms" in lat else "—",
                     f"{lat['search_ms']['p50_ms']:.2f}" if "search_ms" in lat else "—",
                     f"{lat['agg_ms']['p50_ms']:.2f}" if "agg_ms" in lat else "—",
                     f"{lat['total_ms']['p50_ms']:.2f}" if "total_ms" in lat else "—",
                     f"{lat['total_ms']['p95_ms']:.2f}" if "total_ms" in lat else "—",
                     str((r.get('gpu') or {}).get('peak_allocated_mb', '—'))])
    table(["system", "query encode P50", "vector search P50", "aggregation P50",
           "end-to-end P50", "end-to-end P95", "peak GPU MB"], rows)
    tables["system_performance"] = {rid: {"latency": all_runs[rid]["latency"],
                                          "gpu": all_runs[rid].get("gpu"),
                                          "ram": all_runs[rid].get("ram")}
                                    for rid in order}

    # --------------------------------------------------- 4. repo-level table
    w("## 4. Repository-level metrics (dev, qrels v2) — strict / lenient / graded")
    w()
    w("Strict = `relevant_repos` only. Lenient = adds `partially_relevant_repos`. "
      "Graded gain = 2^grade−1 where grade 2 = relevant, 1 = partial. "
      "`unjudged@10` = fraction of the top-10 repositories that no qrel has ever judged.")
    w()
    rows = []
    for rid in order:
        m = all_runs[rid]["metrics"]["overall"]
        rows.append([label_of(rid), f3(m["recall@1"]), f3(m["recall@5"]), f3(m["recall@10"]),
                     f3(m["mrr"]), f3(m["ndcg@5"]), f3(m["ndcg@10"]),
                     f3(m["lenient_recall@10"]), f3(m["lenient_mrr"]),
                     f3(m["graded_ndcg@10"]), f3(m["unjudged@10"])])
    table(["system", "R@1", "R@5", "R@10", "MRR", "nDCG@5", "nDCG@10",
           "lenient R@10", "lenient MRR", "graded nDCG@10", "unjudged@10"], rows)
    tables["repo_level_overall"] = {rid: all_runs[rid]["metrics"]["overall"] for rid in order}

    w("## 5. By task type")
    w()
    rows = []
    for rid in order:
        for t in ("plugin_discovery", "documentation_qa"):
            m = all_runs[rid]["metrics"]["by_task_type_and_subtype"].get(t)
            if not m:
                continue
            rows.append([label_of(rid), t, m["n"], f3(m["recall@1"]), f3(m["recall@10"]),
                         f3(m["mrr"]), f3(m["ndcg@10"]), f3(m.get("span_recall@10")),
                         f3(m["unjudged@10"])])
    table(["system", "task type", "n", "R@1", "R@10", "MRR", "nDCG@10", "spanR@10",
           "unjudged@10"], rows)
    tables["by_task_type"] = {rid: all_runs[rid]["metrics"]["by_task_type_and_subtype"]
                              for rid in order}

    w("## 6. By subtype (nDCG@10 / R@10)")
    w()
    subt = sorted({s.split(":", 1)[1] for rid in order
                   for s in all_runs[rid]["metrics"]["by_task_type_and_subtype"] if ":" in s})
    rows = []
    for s in subt:
        row = [s]
        n = ""
        for rid in order:
            b = all_runs[rid]["metrics"]["by_task_type_and_subtype"]
            m = b.get(f"plugin_discovery:{s}") or b.get(f"documentation_qa:{s}")
            row.append(f"{f3(m['ndcg@10'])} / {f3(m['recall@10'])}" if m else "—")
            if m:
                n = m["n"]
        row.append(n)
        rows.append(row)
    table(["subtype"] + [label_of(rid) for rid in order] + ["n"], rows)
    tables["by_subtype"] = {rid: all_runs[rid]["metrics"]["by_task_type_and_subtype"]
                            for rid in order}

    w("## 7. By difficulty / specificity / multi-relevant (nDCG@10)")
    w()
    for dim in ("by_difficulty", "by_specificity", "by_multi_relevant"):
        w(f"**{dim}**")
        w()
        keys = sorted({k for rid in order for k in all_runs[rid]["metrics"][dim]})
        rows = []
        for kk in keys:
            row = [kk]
            for rid in order:
                m = all_runs[rid]["metrics"][dim].get(kk)
                row.append(f"{f3(m['ndcg@10'])} (n={m['n']})" if m else "—")
            rows.append(row)
        table(["bucket"] + [label_of(rid) for rid in order], rows)
    tables["by_difficulty"] = {rid: all_runs[rid]["metrics"]["by_difficulty"] for rid in order}
    tables["by_specificity"] = {rid: all_runs[rid]["metrics"]["by_specificity"] for rid in order}
    tables["by_multi_relevant"] = {rid: all_runs[rid]["metrics"]["by_multi_relevant"]
                                   for rid in order}

    # ------------------------------------------------------ 8. evidence table
    w("## 8. Evidence-level metrics")
    w()
    w("`phase2 probe` is the Phase-2 diagnostic (single best chunk per repo, first 160 chars "
      "of the quote). The other columns use up to 3 chunks per retrieved repository and "
      "multi-probe quote matching. Evidence is annotated for the seed repo only, so these "
      "are coverage-of-annotated-spans numbers, not complete evidence coverage.")
    w()
    rows = []
    for rid in order:
        m = all_runs[rid]["metrics"]["overall"]
        cov = all_runs[rid]["evidence_coverage"]
        rows.append([label_of(rid), f3(m.get("evidence_hit@10")), f3(m.get("evidence_hit@20")),
                     f3(m.get("evidence_hit_phase2@10")), f3(m.get("span_recall@10")),
                     f3(m.get("span_recall@20")), f3(m.get("full_evidence@10")),
                     f3(m.get("full_evidence@20")),
                     f"{cov['relevant_repos_with_evidence']}/{cov['relevant_repo_pairs']}"])
    table(["system", "evidence hit@10", "hit@20", "phase2 probe@10", "spanR@10", "spanR@20",
           "full@10", "full@20", "annotated gold repos"], rows)
    tables["evidence_level"] = {rid: {
        "metrics": {k: all_runs[rid]["metrics"]["overall"].get(k) for k in
                    ("evidence_hit@10", "evidence_hit@20", "evidence_hit_phase2@10",
                     "evidence_hit_phase2@20", "span_recall@5", "span_recall@10",
                     "span_recall@20", "full_evidence@5", "full_evidence@10",
                     "full_evidence@20")},
        "coverage": all_runs[rid]["evidence_coverage"]} for rid in order}

    w("**Constraint coverage** — v2 has no per-constraint annotation, so this is span "
      "recall over queries whose answer needs several annotated spans, and over the "
      "multi-constraint subset (constrained subtype or a partially_relevant gold repo):")
    w()
    rows = []
    for rid in order:
        cc = all_runs[rid].get("constraint_coverage")
        if not cc:
            rows.append([label_of(rid), "—", "—", "—", "—"])
            continue
        rows.append([label_of(rid),
                     f"{f3(cc['multi_span_support']['constraint_coverage@10'])} "
                     f"(n={cc['multi_span_support']['n']})",
                     f3(cc['multi_span_support']['all_constraints_met@10']),
                     f"{f3(cc['multi_constraint']['constraint_coverage@10'])} "
                     f"(n={cc['multi_constraint']['n']})",
                     f3(cc['multi_constraint']['all_constraints_met@10'])])
    table(["system", "multi-span cov@10", "all met@10", "multi-constraint cov@10",
           "all met@10"], rows)
    tables["constraint_coverage"] = {rid: all_runs[rid].get("constraint_coverage")
                                     for rid in order}

    # ------------------------------------------------------- 9. head to head
    if analysis:
        w("## 9. BM25 vs dense — complementarity and paired significance")
        w()
        w("Paired bootstrap over the 171 dev queries, 10,000 resamples. "
          "`union R@10` = recall if the two systems' top-10 lists were merged, i.e. the "
          "ceiling a perfect fusion could reach.")
        w()
        rows = []
        for rid in order[1:]:
            h = analysis["head_to_head"].get(rid)
            if not h:
                continue
            bs = h["bootstrap_ndcg@10_vs_bm25"]
            br = h["bootstrap_recall@10_vs_bm25"]
            bsp = h["bootstrap_span_recall@10_vs_bm25"]
            rows.append([label_of(rid),
                         h["counts"].get("both_hit", 0), h["counts"].get("dense_only", 0),
                         h["counts"].get("bm25_only", 0), h["counts"].get("both_miss", 0),
                         f4(h["union_recall@10"]), f"+{h['union_gain_over_best_single']:.4f}",
                         f"{bs['delta']:+.4f}",
                         f"[{bs['ci95_low']:+.4f}, {bs['ci95_high']:+.4f}]",
                         f3(bs["p_positive"]), f"{br['delta']:+.4f}", f"{bsp['delta']:+.4f}"])
        table(["dense system", "both hit", "dense only", "BM25 only", "both miss",
               "union R@10", "union gain", "ΔnDCG@10", "95% CI", "P(Δ>0)", "ΔR@10",
               "ΔspanR@10"], rows)
        tables["head_to_head"] = analysis["head_to_head"]

        w("## 10. Where each model wins and loses — stratified ΔnDCG@10 vs BM25")
        w()
        w("Positive = dense better. Small subgroups are kept because they are the "
          "informative tails, but their intervals are wide.")
        w()
        for stratum in ("task_type", "subtype", "difficulty", "exact_string_query",
                        "has_code_span", "has_cli_flag", "has_file_ext", "has_identifier",
                        "lexical_band", "language_band", "multi_constraint"):
            w(f"**{stratum}**")
            w()
            first = next((rid for rid in order[1:] if rid in analysis["head_to_head"]), None)
            if first is None:
                w()
                continue
            buckets = sorted(analysis["head_to_head"][first]["stratified"][stratum].keys(),
                             key=str)
            rows = []
            for b in buckets:
                row = [b]
                for rid in order[1:]:
                    h = analysis["head_to_head"].get(rid)
                    s = h["stratified"][stratum].get(b) if h else None
                    row.append(f"{s['delta_ndcg@10']:+.3f} (n={s['n']})" if s else "—")
                rows.append(row)
            table(["bucket"] + [label_of(rid) for rid in order[1:]], rows)
        tables["stratified"] = {rid: analysis["head_to_head"][rid]["stratified"]
                                for rid in order[1:] if rid in analysis["head_to_head"]}

        w("## 11. Unjudged candidates for Phase 3C")
        w()
        uc = analysis.get("unjudged_candidates") or {}
        rows = [[f"`{SHORT.get(model_of(k), model_of(k))}`", v]
                for k, v in analysis["per_model_unjudged_pull"].items()]
        table(["dense system", "new unjudged (query, repo) cards added"], rows)
        w(f"Pooled total {uc.get('total_pooled', '—')} pairs; exported "
          f"{uc.get('exported', '—')} after capping at {uc.get('per_query_cap', '—')} per "
          f"query across {uc.get('queries_with_candidates', '—')} queries.")
        w()
        tables["unjudged_pull"] = analysis["per_model_unjudged_pull"]
        tables["unjudged_candidates"] = uc

        w("## 12. Near-duplicate plugin confusability")
        w()
        if siblings:
            sp = siblings["siblings_per_query"]
            w(f"Sibling = a repository sharing at least one distinctive name token with a "
              f"gold repository for the same query. Over {siblings['corpus_repos']:,} repos: "
              f"mean **{sp['mean']}** siblings per query (median {sp['median']:.0f}, "
              f"p90 {sp['p90']:.0f}, max {sp['max']}); {sp['queries_ge_10']}/"
              f"{sp['n_queries']} queries have ≥10 and {sp['queries_ge_50']}/"
              f"{sp['n_queries']} have ≥50.")
            w()
            rows = []
            for rid, s in siblings["systems"].items():
                rows.append([label_of(rid) if rid in all_runs else f"`{rid}`",
                             f3(s["sibling_share_of_top10"]),
                             f3(s["rank1_is_non_gold_sibling_rate"])])
            table(["system", "non-gold siblings in top-10", "rank-1 is a non-gold sibling"],
                  rows)
            tables["siblings"] = siblings
        else:
            w()

    # -------------------------------------------------- 13. chunk diagnostics
    diags = {}
    for key in denselib.model_keys(include_variants=True):
        d = load_json(f"diagnose_{key}.json")
        if d:
            diags[key] = d
    if diags:
        w("## 13. Chunk-level vs repo-level diagnostics")
        w()
        w("Answers the question 'is dense failing to retrieve, or failing to rank?' "
          "`gold chunk in top-K` = a chunk from any gold repository appears in the "
          "global top-K chunk list, before any repo aggregation.")
        w()
        rows = []
        levels = ["10", "50", "100", "300", "1000"]
        for key, d in diags.items():
            g = d["chunk_level_gold_repo_presence"]
            rows.append([f"`{SHORT.get(key, key)}`"] +
                        [f3(g.get(k)) for k in levels] +
                        [f"{d['distinct_repos_in_top300']['mean']:.1f}"])
        # BM25 reference row computed by diagnose_dense --model bm25 is not available;
        # its numbers live in DENSE_ERROR_ANALYSIS.md §3 from the same computation.
        table(["model", "top-10", "top-50", "top-100", "top-300", "top-1000",
               "distinct repos in top-300"], rows)
        rows = []
        for key, d in diags.items():
            sw = d.get("aggregation_sweep") or {}
            best = max(sw.items(), key=lambda kv: kv[1]["ndcg@10"]) if sw else None
            hub = d.get("hub") or {}
            ev = d.get("evidence_rank") or {}
            rows.append([f"`{SHORT.get(key, key)}`",
                         f"{best[1]['ndcg@10']:.3f} ({best[0]})" if best else "—",
                         f3(hub.get("share_retrieved_top300_in_top1pct_hubs")),
                         f3(ev.get("covered_by_rank1")),
                         f3(ev.get("covered_by_top50"))])
        table(["model", "best aggregation (nDCG@10)", "hub share of retrieved chunks",
               "evidence covered by rank-1 chunk", "evidence covered by top-50"],
              rows)
        tables["chunk_diagnostics"] = diags

    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(LINES) + "\n")
    dsrlib.write_json(OUT_JSON, tables)
    print("\n".join(LINES[:4]))
    print(f"... {len(LINES)} lines\nwrote {OUT_MD}\nwrote {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
