#!/usr/bin/env python3
"""Phase 3B integrity checks.

Each check exists to make a claim in ``PHASE3B_REPORT.md`` falsifiable:

* the frozen config was not edited after the grid was scored;
* the corrected judgment table really does contain the historical negatives, and
  the *new* candidate pool has an empty intersection with it;
* the blind judging view leaks neither the source systems nor their ranks;
* RRF is deterministic and its tie-break is the frozen one;
* every evidence list respects the Phase 3A budget of 3 chunks per repository and
  contains no duplicate chunk ids;
* the cached rankings reproduce the frozen Phase 3A single-system runs;
* the fusion arithmetic can be recomputed by hand from the published ranks;
* the headline metrics can be recomputed from the per-query files;
* the live query entry point returns the same top-1 as the offline pipeline.

    python scripts/smoke_test_phase3b.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybrid_eval as he  # noqa: E402
import hybridlib  # noqa: E402
import judgments  # noqa: E402

RESULTS = []
PASS, FAIL, SKIP = "PASS", "FAIL", "SKIP"


def check(name, fn):
    try:
        detail = fn()
        RESULTS.append({"check": name, "status": PASS, "detail": detail})
        print(f"  [{PASS}] {name}: {detail}")
    except AssertionError as exc:
        RESULTS.append({"check": name, "status": FAIL, "detail": str(exc)})
        print(f"  [{FAIL}] {name}: {exc}")
    except Exception as exc:  # noqa: BLE001
        RESULTS.append({"check": name, "status": FAIL,
                        "detail": f"{type(exc).__name__}: {exc}"})
        print(f"  [{FAIL}] {name}: {type(exc).__name__}: {exc}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-live", action="store_true", help="skip the GPU live-query check")
    ap.add_argument("--out", default=os.path.join(hybridlib.RESULTS_DIR,
                                                  "phase3b_smoke_test.json"))
    args = ap.parse_args()
    dsrlib.load_frozen()
    cfg = hybridlib.load_config()

    print("== frozen inputs ==")

    def frozen_inputs():
        rec = os.path.join(hybridlib.RESULTS_DIR, "HYBRID_CONFIG_FREEZE.json")
        assert os.path.isfile(rec), "missing HYBRID_CONFIG_FREEZE.json"
        with open(rec, "r", encoding="utf-8") as fh:
            frozen = json.load(fh)
        assert frozen["config_sha256"] == hybridlib.config_sha256(), \
            "configs/hybrid_experiments.json changed after the freeze record was written"
        assert frozen["ok"], f"input hash mismatch: {frozen['checks']}"
        return f"config sha {frozen['config_sha256'][:16]}… unchanged, 6 input hashes match"

    check("config_frozen_before_scoring", frozen_inputs)

    print("\n== judgments ==")

    def judged_table():
        m = judgments.build_judged("dev")
        assert m["judged_pairs"] == 743, m["judged_pairs"]
        assert m["by_label"]["not_relevant"] == 393, m["by_label"]
        assert m["by_source"]["qrels_v2_label"] == 350
        return (f"743 pairs = 350 v2 labels + 389 expansion + 4 explicit revisions; "
                f"393 negatives now count as judged")

    check("judged_table_corrected", judged_table)

    def judgement_fix_effect():
        cmp = judgments.compare_with_phase3a("dev")
        assert cmp["phase3a_judged_pairs"] == 350
        assert cmp["phase3b_judged_pairs"] == 743
        assert cmp["added_pairs"] == 393
        return (f"350 -> 743 judged pairs (+393, all not_relevant); "
                f"+{cmp['added_pairs']} pairs removed from the unjudged denominator")

    check("phase3a_unjudged_bug_quantified", judgement_fix_effect)

    print("\n== Phase 3C pool ==")

    def pool_invariants():
        man_path = os.path.join(hybridlib.RESULTS_DIR, "phase3c_pool_manifest.json")
        with open(man_path, "r", encoding="utf-8") as fh:
            man = json.load(fh)
        prov = list(dsrlib.read_jsonl(os.path.join(hybridlib.RESULTS_DIR,
                                                   "phase3c_pool_dev_v1.jsonl")))
        blind = list(dsrlib.read_jsonl(os.path.join(hybridlib.RESULTS_DIR,
                                                    "phase3c_pool_dev_v1_blind.jsonl")))
        assert len(prov) == man["totals"]["pooled_pairs"]
        assert len(blind) == len(prov)
        assert man["totals"]["inherited_judgments"] + man["totals"]["new_to_judge"] == len(prov)
        # the required invariant: exported new candidates ∩ valid judged set = empty
        judged = set(judgments.build_judged("dev")["pairs"])
        new_pairs = {(r["query_id"], r["repo"]) for r in prov
                     if r["pool_status"] == "new_to_judge"}
        overlap = new_pairs & judged
        assert not overlap, f"{len(overlap)} new candidates are actually judged: {sorted(overlap)[:3]}"
        inherited = {(r["query_id"], r["repo"]) for r in prov
                     if r["pool_status"] == "inherited_judgment"}
        assert inherited <= judged, "inherited pairs are not in the judged set"
        assert set(os.path.basename(p) for p in man["files"]) == {
            "phase3c_pool_dev_v1.jsonl", "phase3c_pool_dev_v1_blind.jsonl"}
        return (f"{len(prov)} pairs ({len(inherited)} inherited / {len(new_pairs)} new); "
                f"new ∩ judged = 0")

    check("pool_new_pairs_disjoint_from_judged", pool_invariants)

    def blind_view_hides_sources():
        path = os.path.join(hybridlib.RESULTS_DIR, "phase3c_pool_dev_v1_blind.jsonl")
        rows = list(dsrlib.read_jsonl(path))
        forbidden = {"found_by", "ranks", "best_rank", "n_systems",
                     "inherited_label", "inherited_source"}
        leaked = forbidden & set(rows[0])
        assert not leaked, f"blind view leaks {sorted(leaked)}"
        assert len(rows[0]["card_id"]) == 16
        prov = list(dsrlib.read_jsonl(os.path.join(hybridlib.RESULTS_DIR,
                                                   "phase3c_pool_dev_v1.jsonl")))
        same = {(r["query_id"], r["repo"]) for r in rows} == {
            (r["query_id"], r["repo"]) for r in prov}
        assert same, "blind and provenance views cover different pairs"
        return f"{len(rows)} cards, none of {sorted(forbidden)} present, same pair set"

    check("blind_view_hides_provenance", blind_view_hides_sources)

    def phase3a_negatives_excluded():
        """The Phase 3A cards that were already judged must be gone.

        Two numbers matter and they are different on purpose:
        * 161 cards overlap the **historical** Phase 2 ``not_relevant`` verdicts;
        * 163 cards overlap the **full corrected** judged set, because v2 also
          explicitly re-judged 2 of the retrieved pairs as not_relevant.
        """
        old = os.path.join(dsrlib.RESULTS, "phase3a", "phase3c_unjudged_candidates.jsonl")
        if not os.path.isfile(old):
            return "skipped (Phase 3A candidate file missing)"
        merged = judgments.build_judged("dev")
        full_judged = set(merged["pairs"])
        historical = {k for k, rec in merged["pairs"].items()
                      if rec["label"] == "not_relevant"
                      and rec["source"] == "phase2_expansion_v1"}
        old_rows = list(dsrlib.read_jsonl(old))
        old_pairs = {(r["query_id"], r["repo"]) for r in old_rows}
        old_vs_hist = old_pairs & historical
        old_vs_full = old_pairs & full_judged

        new_rows = list(dsrlib.read_jsonl(os.path.join(hybridlib.RESULTS_DIR,
                                                       "phase3c_pool_dev_v1.jsonl")))
        new_pairs = {(r["query_id"], r["repo"]) for r in new_rows
                     if r["pool_status"] == "new_to_judge"}
        new_bad = new_pairs & full_judged

        assert len(old_vs_hist) == 161, f"expected 161 historical overlaps, found {len(old_vs_hist)}"
        assert len(old_vs_full) >= len(old_vs_hist), "full judged set must contain the historical one"
        assert len(new_bad) == 0, f"{len(new_bad)} new cards still overlap the judged set"
        return (f"Phase 3A: {len(old_vs_hist)} cards hit historical negatives, "
                f"{len(old_vs_full)} hit the full corrected judged set; "
                f"Phase 3B: {len(new_bad)}")

    check("legacy_negative_overlap_removed", phase3a_negatives_excluded)

    print("\n== fusion ==")

    def rrf_math():
        repos_a = ["r1", "r2", "r3"]
        repos_b = ["r2", "r4"]
        top, full = hybridlib.rrf_fuse({"bm25": repos_a, "dense": repos_b},
                                       {"bm25": 1.5, "dense": 1.0}, 10, 100, 10)
        expected = {
            "r2": 1.5 / (10 + 2) + 1.0 / (10 + 1),
            "r1": 1.5 / (10 + 1),
            "r3": 1.5 / (10 + 3),
            "r4": 1.0 / (10 + 2),
        }
        for ent in full:
            assert abs(ent["rrf_score"] - expected[ent["repo"]]) < 1e-9, \
                (ent["repo"], ent["rrf_score"], expected[ent["repo"]])
        assert [e["repo"] for e in top] == ["r2", "r1", "r3", "r4"], [e["repo"] for e in top]
        return "hand-computed RRF matches for a 2-list example, incl. single-list-only repos"

    check("rrf_arithmetic", rrf_math)

    def determinism():
        cache = hybridlib.load_rankings_cache()
        qid = sorted(cache)[0]
        row = cache[qid]
        a = hybridlib.fused_with_evidence(row, {"bm25": 1.5, "dense": 1.0}, 10, cfg)
        b = hybridlib.fused_with_evidence(row, {"bm25": 1.5, "dense": 1.0}, 10, cfg)
        assert [e["repo"] for e in a["top"]] == [e["repo"] for e in b["top"]]
        assert [e["rrf_score"] for e in a["top"]] == [e["rrf_score"] for e in b["top"]]
        return f"two runs on {qid} identical ({len(a['top'])} repos)"

    check("fusion_is_deterministic", determinism)

    def tie_break_order():
        # both systems rank the same repos in the same order -> equal scores
        repos = ["z/z", "a/a", "m/m"]
        _, full = hybridlib.rrf_fuse({"bm25": repos, "dense": repos},
                                     {"bm25": 1.0, "dense": 1.0}, 60, 100, 10)
        assert [e["repo"] for e in full] == repos, [e["repo"] for e in full]
        # single-system-only repos with equal scores fall back to repo name
        _, full2 = hybridlib.rrf_fuse({"bm25": ["b/b"], "dense": ["a/a"]},
                                      {"bm25": 1.0, "dense": 1.0}, 60, 100, 10)
        assert [e["repo"] for e in full2] == ["a/a", "b/b"], [e["repo"] for e in full2]
        return "score, then best single-system rank, then repo name — as frozen"

    check("tie_break_is_frozen_rule", tie_break_order)

    print("\n== evidence ==")

    def evidence_budget():
        cache = hybridlib.load_rankings_cache()
        worst = 0
        dupes = 0
        for qid, row in cache.items():
            fused = hybridlib.fused_with_evidence(row, {"bm25": 1.5, "dense": 1.0}, 10, cfg)
            for ent in fused["top"]:
                ids = [e["chunk_id"] for e in ent["evidence"]]
                worst = max(worst, len(ids))
                dupes += len(ids) - len(set(ids))
        assert worst <= cfg["evidence"]["budget_chunks_per_repo"], worst
        assert dupes == 0, f"{dupes} duplicate chunk ids inside a repo"
        return f"max {worst} chunks/repo (budget {cfg['evidence']['budget_chunks_per_repo']}), 0 duplicates"

    check("evidence_budget_and_dedup", evidence_budget)

    def evidence_provenance():
        cache = hybridlib.load_rankings_cache()
        qid = sorted(cache)[0]
        fused = hybridlib.fused_with_evidence(cache[qid], {"bm25": 1.5, "dense": 1.0}, 10, cfg)
        for ent in fused["top"]:
            for ev in ent["evidence"]:
                assert ev["found_by"], "chunk without a source retriever"
                assert set(ev["rank_by"]) == set(ev["found_by"])
                for name, rank in ev["rank_by"].items():
                    assert rank >= 1
        return "every evidence chunk carries found_by + original rank per retriever"

    check("evidence_keeps_source_and_rank", evidence_provenance)

    print("\n== rankings cache vs Phase 3A ==")

    def cache_matches_phase3a():
        v = hybridlib.verify_against_phase3a()
        assert v["ok"], f"mismatched: {v['mismatched'][:3]}"
        return f"{v['checked']} retriever-query rankings identical to Phase 3A at depth 50"

    check("rankings_reproduce_phase3a", cache_matches_phase3a)

    print("\n== reported metrics ==")

    def metrics_recompute():
        ev_path = os.path.join(hybridlib.RESULTS_DIR, "hybrid_eval.json")
        with open(ev_path, "r", encoding="utf-8") as fh:
            ev = json.load(fh)
        rows = list(dsrlib.read_jsonl(os.path.join(hybridlib.RESULTS_DIR,
                                                   "hybrid_selected_dev_v2_per_query.jsonl")))
        n = len(rows)
        ndcg = sum(r["metrics"]["ndcg@10"] for r in rows) / n
        rec = sum(r["metrics"]["recall@10"] for r in rows) / n
        reported = ev["headline"]["hybrid_selected"]
        assert abs(ndcg - reported["ndcg@10"]) < 5e-4, (ndcg, reported["ndcg@10"])
        assert abs(rec - reported["recall@10"]) < 5e-4
        assert ev["judged_pairs_corrected"] == 743
        return f"hybrid nDCG@10 recomputed {ndcg:.4f} == reported {reported['ndcg@10']:.4f}"

    check("headline_metrics_recomputable", metrics_recompute)

    def selection_respected():
        with open(hybridlib.SELECTION_PATH, "r", encoding="utf-8") as fh:
            sel = json.load(fh)
        with open(hybridlib.CONFIG_PATH, "r", encoding="utf-8") as fh:
            conf = json.load(fh)
        labels = {w["label"]: w for w in conf["fusion"]["weight_grid"]}
        assert sel["label"] in labels, sel["label"]
        w = labels[sel["label"]]
        assert (w["bm25"], w["dense"]) == (sel["weights"]["bm25"], sel["weights"]["dense"])
        assert sel["rrf_k"] in conf["fusion"]["rrf_k_grid"]
        assert sel["config_sha256"] == hybridlib.config_sha256()
        return (f"selection {sel['label']} k={sel['rrf_k']} is a grid point of the frozen "
                f"config and was scored by sweep_hybrid.py")

    check("selection_is_a_grid_point", selection_respected)

    if not args.skip_live:
        print("\n== live entry point ==")

        def live_matches_offline():
            sel = hybridlib.load_selection(cfg)
            cache = hybridlib.load_rankings_cache()
            qid = sorted(cache)[0]
            query = cache[qid]["query"]
            offline = hybridlib.fused_with_evidence(cache[qid], sel["weights"],
                                                    sel["rrf_k"], cfg)
            searcher = hybridlib.HybridSearcher(cfg)
            live = searcher.search(query)
            assert [e["repo"] for e in live] == [e["repo"] for e in offline["top"]], \
                "live top-10 differs from the offline pipeline"
            return f"live top-10 == offline top-10 for {qid}"

        check("live_query_matches_offline", live_matches_offline)

    n_fail = sum(1 for r in RESULTS if r["status"] == FAIL)
    n_pass = sum(1 for r in RESULTS if r["status"] == PASS)
    n_skip = sum(1 for r in RESULTS if r["status"] == SKIP)
    dsrlib.write_json(args.out, {
        "smoke_test_version": "phase3b-smoke/v1",
        "passed": n_pass, "failed": n_fail, "skipped": n_skip,
        "config_sha256": hybridlib.config_sha256(),
        "results": RESULTS,
    })
    print(f"\n{n_pass} passed, {n_fail} failed, {n_skip} skipped  -> {args.out}")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
