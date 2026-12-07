#!/usr/bin/env python3
"""BM25 vs dense: complementarity, failure modes, and unjudged-candidate export.

Three jobs:

1. **Head-to-head per query.** For every dev query, did each system put a gold
   repository in the top 10, and was the *evidence chunk* among what it returned?
   This separates "retrieved the right repo" from "retrieved the right passage".
2. **Stratified deltas.** Same comparison per task type, subtype, difficulty,
   exact-string cue, lexical-overlap band and gold-README language band, with a
   paired bootstrap 95% CI so a +0.01 is not read as a win.
3. **Pooled-judging hand-off.** Every retrieved repository that the current qrels
   never judged is exported as a candidate card for Phase 3C. Dense retrieval is
   expected to surface plausible repositories that BM25 never returned, and those
   are exactly the pairs the existing qrels cannot score.

    python scripts/compare_systems.py --systems bm25_md_cap512_dev_v2 dense_bge_m3_dev_v2
    python scripts/compare_systems.py --all-dense
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402

BOOT = 10000
RNG_SEED = 20261204
WS_RE = re.compile(r"\s+")
WORD_RE = re.compile(r"[A-Za-z0-9_]+")
STOP = set("""a an the and or but if then than that this these those i me my we our you your it its
is are was were be been being do does did have has had to of in on at by for with about into over
after before from up down out off again further once here there when where why how all any both each
few more most other some such no nor not only own same so too very can will just should would could
may might must shall want need like get make let also really instead without while what which who
am""".split())


def norm_tokens(text: str) -> set[str]:
    return {w for w in (m.group(0).lower() for m in WORD_RE.finditer(text or ""))
            if len(w) >= 3 and w not in STOP}


def load_run(run_id: str) -> tuple[dict, dict[str, dict]]:
    base = os.path.join(denselib.RESULTS_DIR, run_id)
    with open(base + ".json", "r", encoding="utf-8") as fh:
        res = json.load(fh)
    pq = {}
    with open(base + "_per_query.jsonl", "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                r = json.loads(line)
                pq[r["query_id"]] = r
    return res, pq


def paired_bootstrap(a: np.ndarray, b: np.ndarray, n: int = BOOT,
                     seed: int = RNG_SEED) -> dict:
    """Mean(a - b) with a percentile CI from resampling queries."""
    if len(a) == 0 or len(a) != len(b):
        return {}
    d = np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n, len(d)))
    means = d[idx].mean(axis=1)
    return {
        "delta": round(float(d.mean()), 4),
        "ci95_low": round(float(np.percentile(means, 2.5)), 4),
        "ci95_high": round(float(np.percentile(means, 97.5)), 4),
        "p_positive": round(float((means > 0).mean()), 4),
        "n_queries": int(len(d)),
    }


def topk_repo_set(row: dict, k: int = 10) -> set[str]:
    return set(row["ranked_repos"][:k])


def first_gold_rank(row: dict) -> int | None:
    gold = set(row["relevant_repos"])
    for i, r in enumerate(row["ranked_repos"], 1):
        if r in gold:
            return i
    return None


def classify(bm: dict, dn: dict, k: int = 10) -> str:
    b = bool(topk_repo_set(bm, k) & set(bm["relevant_repos"]))
    d = bool(topk_repo_set(dn, k) & set(dn["relevant_repos"]))
    if b and d:
        return "both_hit"
    if d:
        return "dense_only"
    if b:
        return "bm25_only"
    return "both_miss"


def bucket_stats(rows: list[dict], sys_a: str, sys_b: str, key_a: str, key_b: str) -> dict:
    a = np.array([r[sys_a]["metrics"][key_a] for r in rows], dtype=float)
    b = np.array([r[sys_b]["metrics"][key_b] for r in rows], dtype=float)
    return {
        "n": len(rows),
        "value": round(float(a.mean()), 4) if len(a) else None,
        "baseline_value": round(float(b.mean()), 4) if len(b) else None,
        "delta": round(float(a.mean() - b.mean()), 4) if len(a) else None,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", default="bm25_md_cap512_dev_v2")
    ap.add_argument("--systems", nargs="*", default=None,
                    help="dense run ids to compare against the baseline")
    ap.add_argument("--all-dense", action="store_true")
    ap.add_argument("--features", default=os.path.join(dsrlib.DATA, "dense",
                                                       "query_features_dev_v2.jsonl"))
    ap.add_argument("--out", default=os.path.join(denselib.RESULTS_DIR,
                                                  "dense_error_analysis.json"))
    ap.add_argument("--candidates-out", default=os.path.join(denselib.RESULTS_DIR,
                                                            "phase3c_unjudged_candidates.jsonl"))
    ap.add_argument("--max-candidates-per-query", type=int, default=12)
    args = ap.parse_args()

    dsrlib.load_frozen()
    base_res, base_pq = load_run(args.baseline)
    systems = args.systems or []
    if args.all_dense:
        systems = [rid for rid in sorted(
            f[:-5] for f in os.listdir(denselib.RESULTS_DIR)
            if f.startswith("dense_") and f.endswith(".json") and not f.endswith("_per_query.jsonl")
            and os.path.isfile(os.path.join(denselib.RESULTS_DIR, f[:-5] + "_per_query.jsonl")))]
    if not systems:
        raise SystemExit("pass --systems <run_id> ... or --all-dense")

    feats = {}
    if os.path.isfile(args.features):
        for r in dsrlib.read_jsonl(args.features):
            feats[r["query_id"]] = r

    runs = {args.baseline: (base_res, base_pq)}
    for sid in systems:
        runs[sid] = load_run(sid)

    common = sorted(set.intersection(*[set(pq) for _, pq in runs.values()]))
    print(f"baseline={args.baseline}  systems={len(systems)}  aligned queries={len(common)}")

    analysis = {
        "analysis_version": "phase3a-error-analysis/v1",
        "generated_at": str(np.datetime64("now")),
        "baseline_run": args.baseline,
        "qrels_version": "dsh-readme-eval/v2",
        "split": "dev",
        "n_queries": len(common),
        "provisional_warning": (
            "All metrics here are provisional. The v2 qrels were pooled from one BM25 "
            "configuration only, so any repository a dense model finds that BM25 never "
            "returned is unjudged, not wrong. Compare systems on judged pairs and treat "
            "the unjudged-candidate file as the Phase 3C work queue."),
        "systems": {},
        "head_to_head": {},
        "evidence_gap": {},
        "per_model_unjudged_pull": {},
    }

    for sid in systems:
        d_res, d_pq = runs[sid]
        analysis["systems"][sid] = {
            "overall": d_res["metrics"]["overall"],
            "baseline_overall": base_res["metrics"]["overall"],
            "latency": d_res["latency"],
            "retriever": d_res["retriever"],
        }

    # ---------------------------------------------------------- head to head
    for sid in systems:
        _, d_pq = runs[sid]
        rows = []
        for qid in common:
            bm, dn = base_pq[qid], d_pq[qid]
            set_b, set_d = topk_repo_set(bm), topk_repo_set(dn)
            gold = set(bm["relevant_repos"])
            union = (set_b | set_d) & gold
            rows.append({
                "query_id": qid,
                "bm": bm, "dn": dn,
                "cls": classify(bm, dn),
                "gold": gold,
                "union_recall@10": len(union) / len(gold) if gold else 0.0,
                "bm_rank1": first_gold_rank(bm),
                "dn_rank1": first_gold_rank(dn),
                "bm_only_repos": sorted((set_b & gold) - set_d),
                "dn_only_repos": sorted((set_d & gold) - set_b),
            })
        counts = {}
        for r in rows:
            counts[r["cls"]] = counts.get(r["cls"], 0) + 1

        union_r10 = float(np.mean([r["union_recall@10"] for r in rows]))
        bm_r10 = float(np.mean([r["bm"]["metrics"]["recall@10"] for r in rows]))
        dn_r10 = float(np.mean([r["dn"]["metrics"]["recall@10"] for r in rows]))
        rank1_bm = sum(1 for r in rows if r["bm"]["metrics"]["recall@1"] > 0)
        rank1_dn = sum(1 for r in rows if r["dn"]["metrics"]["recall@1"] > 0)

        analysis["head_to_head"][sid] = {
            "counts": counts,
            "pct": {k: round(v / len(rows), 4) for k, v in counts.items()},
            "union_recall@10": round(union_r10, 4),
            "bm25_recall@10": round(bm_r10, 4),
            "dense_recall@10": round(dn_r10, 4),
            "union_gain_over_best_single": round(union_r10 - max(bm_r10, dn_r10), 4),
            "rank1_hits": {"bm25": rank1_bm, "dense": rank1_dn},
            "bootstrap_ndcg@10_vs_bm25": paired_bootstrap(
                np.array([r["dn"]["metrics"]["ndcg@10"] for r in rows]),
                np.array([r["bm"]["metrics"]["ndcg@10"] for r in rows])),
            "bootstrap_recall@10_vs_bm25": paired_bootstrap(
                np.array([r["dn"]["metrics"]["recall@10"] for r in rows]),
                np.array([r["bm"]["metrics"]["recall@10"] for r in rows])),
            "bootstrap_span_recall@10_vs_bm25": paired_bootstrap(
                np.array([r["dn"].get("span_recall@10") or 0.0 for r in rows]),
                np.array([r["bm"].get("span_recall@10") or 0.0 for r in rows])),
        }

        # ---- evidence gap: repo found but the evidence passage not returned
        gaps = {"bm25": 0, "dense": 0}
        detail = []
        for r in rows:
            for name, row in (("bm25", r["bm"]), ("dense", r["dn"])):
                repo_hit = bool(topk_repo_set(row) & set(row["relevant_repos"]))
                ev_hit = (row.get("evidence_hit@10") or 0) > 0
                if repo_hit and not ev_hit:
                    gaps[name] += 1
            if (topk_repo_set(r["bm"]) & r["gold"]) and not (r["bm"].get("evidence_hit@10") or 0) > 0:
                detail.append({
                    "query_id": r["query_id"],
                    "task_type": r["bm"]["task_type"],
                    "subtype": r["bm"]["subtype"],
                    "gold_in_bm25_top10": sorted(topk_repo_set(r["bm"]) & r["gold"]),
                    "bm25_evidence_hit@10": r["bm"].get("evidence_hit@10"),
                    "dense_gold_in_top10": sorted(topk_repo_set(r["dn"]) & r["gold"]),
                    "dense_evidence_hit@10": r["dn"].get("evidence_hit@10"),
                })
        analysis["evidence_gap"][sid] = {
            "repo_hit_but_evidence_missed_bm25": gaps["bm25"],
            "repo_hit_but_evidence_missed_dense": gaps["dense"],
            "examples": detail[:15],
        }

        # ---- stratified deltas
        def stratify(key: str, buckets: list[str]) -> dict:
            out = {}
            for b in buckets:
                sel = [r for r in rows if feats.get(r["query_id"], {}).get(key) == b]
                if not sel:
                    continue
                out[b] = {
                    "n": len(sel),
                    "bm25_ndcg@10": round(float(np.mean([r["bm"]["metrics"]["ndcg@10"] for r in sel])), 4),
                    "dense_ndcg@10": round(float(np.mean([r["dn"]["metrics"]["ndcg@10"] for r in sel])), 4),
                    "delta_ndcg@10": round(float(np.mean([r["dn"]["metrics"]["ndcg@10"] - r["bm"]["metrics"]["ndcg@10"] for r in sel])), 4),
                    "bm25_recall@10": round(float(np.mean([r["bm"]["metrics"]["recall@10"] for r in sel])), 4),
                    "dense_recall@10": round(float(np.mean([r["dn"]["metrics"]["recall@10"] for r in sel])), 4),
                    "delta_span_recall@10": round(float(np.mean([
                        (r["dn"].get("span_recall@10") or 0) - (r["bm"].get("span_recall@10") or 0)
                        for r in sel])), 4),
                    "bootstrap_ndcg@10": paired_bootstrap(
                        np.array([r["dn"]["metrics"]["ndcg@10"] for r in sel]),
                        np.array([r["bm"]["metrics"]["ndcg@10"] for r in sel])),
                }
            return out

        # recompute by task type / subtype from the run rows themselves
        def stratify_row(key: str) -> dict:
            vals = sorted({str(r["bm"].get(key)) for r in rows})
            out = {}
            for v in vals:
                sel = [r for r in rows if str(r["bm"].get(key)) == v]
                out[v] = {
                    "n": len(sel),
                    "bm25_ndcg@10": round(float(np.mean([r["bm"]["metrics"]["ndcg@10"] for r in sel])), 4),
                    "dense_ndcg@10": round(float(np.mean([r["dn"]["metrics"]["ndcg@10"] for r in sel])), 4),
                    "delta_ndcg@10": round(float(np.mean([r["dn"]["metrics"]["ndcg@10"] - r["bm"]["metrics"]["ndcg@10"] for r in sel])), 4),
                    "delta_recall@10": round(float(np.mean([r["dn"]["metrics"]["recall@10"] - r["bm"]["metrics"]["recall@10"] for r in sel])), 4),
                    "bootstrap_ndcg@10": paired_bootstrap(
                        np.array([r["dn"]["metrics"]["ndcg@10"] for r in sel]),
                        np.array([r["bm"]["metrics"]["ndcg@10"] for r in sel])),
                }
            return out

        analysis["head_to_head"][sid]["stratified"] = {
            "task_type": stratify_row("task_type"),
            "subtype": stratify_row("subtype"),
            "difficulty": stratify_row("difficulty"),
            "specificity": stratify_row("specificity"),
            "exact_string_query": stratify("exact_string_query", [True, False]),
            "has_code_span": stratify("has_code_span", [True, False]),
            "has_cli_flag": stratify("has_cli_flag", [True, False]),
            "has_file_ext": stratify("has_file_ext", [True, False]),
            "has_identifier": stratify("has_identifier", [True, False]),
            "has_quoted": stratify("has_quoted", [True, False]),
            "lexical_band": stratify("lexical_band", ["low_lt_0.35", "mid_0.35_0.55", "high_ge_0.55"]),
            "language_band": stratify("language_band", ["english_dominant_lt_0.05", "mixed_0.05_0.30", "cjk_heavy_ge_0.30"]),
            "multi_constraint": stratify("multi_constraint", [True, False]),
        }
        analysis["head_to_head"][sid]["_rows"] = rows

    # --------------------------------------------- unjudged candidate export
    # Accumulate across *all* dense systems first, so no model's candidates get
    # dropped just because another model ran earlier, then cap per query.
    pooled: dict[tuple[str, str], dict] = {}
    pull: dict[str, int] = {}
    for sid in systems:
        _, d_pq = runs[sid]
        n_new = 0
        for qid in common:
            bm, dn = base_pq[qid], d_pq[qid]
            judged = set(bm["relevant_repos"]) | set(bm["partially_relevant_repos"]) | set(
                bm["ambiguous_repos"])
            qtext = bm["query"]
            q_tok = norm_tokens(qtext)
            for name, row in ((args.baseline, bm), (sid, dn)):
                for rank, repo in enumerate(row["ranked_repos"][:10], 1):
                    if repo in judged:
                        continue
                    key = (qid, repo)
                    ent = pooled.get(key)
                    if ent is None:
                        top = next((t for t in (row.get("top_repos") or [])
                                    if t["repo"] == repo), {})
                        text = top.get("chunk_preview") or ""
                        overlap = (len(q_tok & norm_tokens(text)) / len(q_tok)
                                   if q_tok and text else None)
                        ent = {
                            "candidate_id": f"{qid}__{repo.replace('/', '_')}",
                            "query_id": qid,
                            "query": qtext,
                            "task_type": bm["task_type"],
                            "subtype": bm["subtype"],
                            "difficulty": bm["difficulty"],
                            "split": "dev",
                            "repo": repo,
                            "found_by": [],
                            "ranks": {},
                            "chunk_id": top.get("top_chunk_id"),
                            "chunk_score": top.get("score"),
                            "heading_path": top.get("heading_path"),
                            "chunk_preview": text[:700],
                            "readme_url": top.get("readme_url"),
                            "chunk_query_overlap": (round(overlap, 4)
                                                    if overlap is not None else None),
                            "status": "unjudged",
                            "note": "no qrel exists for this (query, repo) pair; "
                                    "do not treat it as negative",
                        }
                        pooled[key] = ent
                        n_new += 1
                    if name not in ent["found_by"]:
                        ent["found_by"].append(name)
                    ent["ranks"][name] = rank
        pull[sid] = n_new

    by_q: dict[str, list[dict]] = {}
    for ent in pooled.values():
        ent["found_by"] = sorted(ent["found_by"])
        ent["best_rank"] = min(ent["ranks"].values())
        by_q.setdefault(ent["query_id"], []).append(ent)
    cand_rows = []
    for qid in sorted(by_q):
        lst = sorted(by_q[qid],
                     key=lambda c: (c["best_rank"], -(c["chunk_query_overlap"] or 0)))
        cand_rows.extend(lst[:args.max_candidates_per_query])
    analysis["per_model_unjudged_pull"] = pull
    analysis["unjudged_candidates"] = {
        "total_pooled": len(pooled),
        "exported": len(cand_rows),
        "per_query_cap": args.max_candidates_per_query,
        "queries_with_candidates": len(by_q),
    }

    # strip the bulky per-query rows before writing JSON
    for sid in systems:
        analysis["head_to_head"][sid].pop("_rows", None)

    dsrlib.write_json(args.out, analysis)
    dsrlib.write_jsonl(args.candidates_out, cand_rows)

    # ------------------------------------------------------------- console
    print(f"\n{'system':<28}{'R@10':>7}{'MRR':>7}{'nDCG10':>8}{'evHit10':>9}{'spanR10':>9}{'unjudg':>8}")
    for sid in [args.baseline] + systems:
        m = runs[sid][0]["metrics"]["overall"]
        print(f"{sid:<28}{m['recall@10']:>7.3f}{m['mrr']:>7.3f}{m['ndcg@10']:>8.3f}"
              f"{m.get('evidence_hit@10') or 0:>9.3f}{m.get('span_recall@10') or 0:>9.3f}"
              f"{m['unjudged@10']:>8.3f}")
    for sid in systems:
        h = analysis["head_to_head"][sid]
        print(f"\n{sid}: {h['counts']}  union R@10={h['union_recall@10']:.4f} "
              f"(+{h['union_gain_over_best_single']:.4f} over best single)")
        bs = h["bootstrap_ndcg@10_vs_bm25"]
        print(f"  nDCG@10 delta {bs['delta']:+.4f}  95% CI [{bs['ci95_low']:+.4f}, "
              f"{bs['ci95_high']:+.4f}]  P(delta>0)={bs['p_positive']:.3f}")
        print(f"  unjudged candidates contributed: {pull[sid]}")
    print(f"\nwrote {args.out}\n      {args.candidates_out}  ({len(cand_rows)} cards)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
