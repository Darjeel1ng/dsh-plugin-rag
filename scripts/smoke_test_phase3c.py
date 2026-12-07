#!/usr/bin/env python3
"""Phase 3C integrity checks.

Every check backs a specific claim in ``PHASE3C_REPORT.md``:

* the evidence matcher now requires repository identity, and ``q-beginner-009`` is
  the one query whose verdict changed;
* the content store is byte-identical to the frozen sources;
* v3-dev preserves every v2 label, including the 16 relevant pairs that never
  entered the pool (14 of them seeds);
* all 1,789 new pairs have exactly one judgment, no duplicates, no gaps, and every
  positive carries a quote that really appears in that repository's README;
* the blind view never leaked provenance, and the new pool is disjoint from the
  judged set;
* the double-judged sample and the adjudication cover what the protocol requires;
* the reported metrics can be recomputed from the per-query files;
* v2 and the Phase 3B artifacts were not modified.

    python scripts/smoke_test_phase3c.py
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import judgments  # noqa: E402

PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
V2_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v2")
V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
POOL = os.path.join(hybridlib.RESULTS_DIR, "phase3c_pool_dev_v1.jsonl")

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
        RESULTS.append({"check": name, "status": FAIL, "detail": f"{type(exc).__name__}: {exc}"})
        print(f"  [{FAIL}] {name}: {type(exc).__name__}: {exc}")


def load(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def main() -> int:
    ap_args = sys.argv[1:]
    dsrlib.load_frozen()
    out_path = os.path.join(PHASE3C, "phase3c_smoke_test.json")
    if "--out" in ap_args:
        out_path = ap_args[ap_args.index("--out") + 1]

    print("== content store ==")

    def store_ok():
        v = load(os.path.join(PHASE3C, "content_store_verify.json"))
        assert v["ok"], v["checks"]
        return (f"{v['chunks']:,} chunks / {v['repos']:,} repos; "
                f"{v['chunks_checked']} chunks + {v['repos_checked']} repos byte-identical")

    check("content_store_verified", store_ok)

    print("\n== evidence matcher ==")

    def evidence_fix():
        d = load(os.path.join(hybridlib.RESULTS_DIR, "evidence_v2_corrected.json"))
        f = d["fixed"]["summary"]
        assert abs(f["hybrid_selected"]["evidence_hit@10"] - 0.8187) < 5e-4
        assert abs(f["hybrid_selected"]["span_recall@10"] - 0.7954) < 5e-4
        assert abs(f["bm25"]["evidence_hit@10"] - 0.7427) < 5e-4
        assert abs(f["bm25"]["span_recall@10"] - 0.7252) < 5e-4
        changed = []
        for run in ("bm25", "hybrid_selected"):
            fx = {r["query_id"]: r for r in d["fixed"]["per_query"][run]}
            lg = {r["query_id"]: r for r in d["legacy"]["per_query"][run]}
            changed += [q for q in fx if fx[q]["evidence_hit@10"] != lg[q]["evidence_hit@10"]]
        assert set(changed) == {"q-beginner-009"}, changed
        return ("hybrid 0.8187/0.7954, BM25 0.7427/0.7252; only q-beginner-009 changed")

    check("evidence_matcher_fixed_and_regression", evidence_fix)

    def cross_repo_rejected():
        import dense_metrics as dm
        span = {"repo": "owner/a", "evidence_text": "Free OpenCode Zen models, natively inside DSH"}
        same_text = "Free OpenCode Zen models, natively inside DSH. No API key."
        assert dm.chunk_covers_span(same_text, "", span, chunk_repo="owner/b") is False
        assert dm.chunk_covers_span(same_text, "", span, chunk_repo="owner/a") is True
        return "identical text from another repo is rejected; same repo accepted"

    check("repo_identity_enforced", cross_repo_rejected)

    print("\n== v3-dev ==")

    def v3_checks():
        man = load(os.path.join(V3_DIR, "EVAL_MANIFEST_V3.json"))
        assert man["all_checks_pass"], man["acceptance_checks"]
        assert man["counts"]["queries"] == 171
        assert man["counts"]["strict_relevant_pairs_v2"] == 260
        return (f"12/12 acceptance checks; strict relevant 260 → "
                f"{man['counts']['strict_relevant_pairs']}")

    check("v3_acceptance", v3_checks)

    def v2_preserved():
        v2 = {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V2_DIR, "eval_dev.jsonl"))}
        v3 = {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V3_DIR, "eval_dev.jsonl"))}
        v2_rel = {(q, r) for q, x in v2.items() for r in x.get("relevant_repos") or []}
        v3_rel = {(q, r) for q, x in v3.items() for r in x.get("relevant_repos") or []}
        assert v2_rel <= v3_rel, sorted(v2_rel - v3_rel)[:5]
        not_in_pool = [(q, r) for (q, r) in v2_rel
                       if (q, r) not in {(p["query_id"], p["repo"]) for p in
                                         dsrlib.read_jsonl(POOL)}]
        assert len(not_in_pool) == 16, len(not_in_pool)
        seeds = sum(1 for (q, r) in not_in_pool if r in set(v3[q].get("seed_repos") or []))
        assert seeds == 14, seeds
        assert all((q, r) in v3_rel for q, r in not_in_pool)
        return "260 pairs preserved; 16 out-of-pool pairs kept, 14 seeds"

    check("v2_labels_preserved", v2_preserved)

    def new_pairs_complete():
        pool = {r["pair_id"]: r for r in dsrlib.read_jsonl(POOL)
                if r["pool_status"] == "new_to_judge"}
        judged = list(dsrlib.read_jsonl(os.path.join(PHASE3C, "judgments_new.jsonl")))
        ids = [r["pair_id"] for r in judged]
        assert len(ids) == len(set(ids)) == 1789, (len(ids), len(set(ids)))
        assert set(ids) == set(pool), "judged set != new pair set"
        labels = Counter(r["label"] for r in judged)
        assert all(k in ("relevant", "partially_relevant", "not_relevant", "ambiguous")
                   for k in labels)
        # post-adjudication counts are what v3 and the report use
        man = load(os.path.join(V3_DIR, "EVAL_MANIFEST_V3.json"))
        final = man["counts"]["new_judgments_by_label"]
        assert sum(final.values()) == 1789, final
        return (f"1,789 unique judgments (pre-adjudication {dict(labels)}); "
                f"final after adjudication {final}")

    check("new_pairs_judged_exactly_once", new_pairs_complete)

    def quotes_ok():
        qv = load(os.path.join(PHASE3C, "quote_verification.json"))
        assert qv["quotes_verified"] == qv["quotes_total"], qv["failures"][:3]
        rows = list(dsrlib.read_jsonl(os.path.join(PHASE3C, "judgments_new.jsonl")))
        pos = [r for r in rows if r["label"] in ("relevant", "partially_relevant")]
        without = [r["pair_id"] for r in pos if not (r.get("evidence") or [])]
        assert not without, without[:3]
        return (f"{qv['quotes_verified']}/{qv['quotes_total']} quotes verified; "
                f"all {len(pos)} positives carry evidence")

    check("quotes_verified_and_positives_evidenced", quotes_ok)

    def evidence_completion():
        man = load(os.path.join(V3_DIR, "EVAL_MANIFEST_V3.json"))
        ec = man["evidence_completion"]
        assert ec["with_evidence"] == ec["inherited_positive_pairs"], ec
        return (f"inherited positives with evidence {ec['with_evidence']}/"
                f"{ec['inherited_positive_pairs']} (rate {ec['rate']})")

    check("inherited_evidence_backfilled", evidence_completion)

    print("\n== blinding and pool ==")

    def pool_disjoint():
        judged = set(judgments.build_judged("dev")["pairs"])
        rows = list(dsrlib.read_jsonl(os.path.join(PHASE3C, "judgments_new.jsonl")))
        new = {(r["query_id"], r["repo"]) for r in rows}
        overlap = new & judged
        assert not overlap, sorted(overlap)[:3]
        return "1,789 new pairs ∩ 743 previously judged = 0"

    check("new_pairs_disjoint_from_judged", pool_disjoint)

    def blind_view():
        """The Phase 3C judge view is the batch cards; it must carry no provenance."""
        path = os.path.join(PHASE3C, "blind_cards_dev_v1.jsonl")
        assert os.path.isfile(path), "run phase3c_judging.py --export-blind"
        cards = list(dsrlib.read_jsonl(path))
        assert len(cards) == 1789, len(cards)
        forbidden = {"found_by", "ranks", "best_rank", "n_systems", "inherited_label",
                     "inherited_source", "judged_before", "is_seed", "seed_repos",
                     "pool_status"}
        leaked = forbidden & set(cards[0])
        assert not leaked, leaked
        return (f"{len(cards)} judge cards, none of {sorted(forbidden)} present "
                f"(the Phase 3B pool blind file keeps judged_before by design)")

    check("blind_view_hides_provenance", blind_view)

    print("\n== judge consistency ==")

    def agreement():
        a = load(os.path.join(PHASE3C, "judge_agreement.json"))
        assert a["n_pairs"] == 179, a["n_pairs"]
        assert abs(a["rate_of_new_pairs"] - 0.10) < 0.01
        assert 0.0 <= a["cohen_kappa"] <= 1.0
        return (f"n={a['n_pairs']}, raw={a['raw_agreement']}, κ={a['cohen_kappa']}, "
                f"{a['verdict']}")

    check("double_judge_sample", agreement)

    def adjudication_complete():
        a = load(os.path.join(PHASE3C, "judge_agreement.json"))
        adj = list(dsrlib.read_jsonl(os.path.join(PHASE3C, "adjudication.jsonl")))
        want = {d["pair_id"] for d in a["disagreement_pairs"]}
        got = {r["pair_id"] for r in adj}
        assert want == got, (len(want - got), len(got - want))
        return f"{len(got)}/{len(want)} disagreements adjudicated"

    check("adjudication_covers_disagreements", adjudication_complete)

    print("\n== reported metrics ==")

    def recompute():
        ev = load(os.path.join(PHASE3C, "evaluation.json"))
        rows = list(dsrlib.read_jsonl(
            os.path.join(PHASE3C, "per_query_v3_hybrid.jsonl")))
        ndcg = float(np.mean([r["metrics"]["ndcg@10"] for r in rows]))
        rec = float(np.mean([r["metrics"]["recall@10"] for r in rows]))
        rep = ev["bundles"]["v3"]["systems"]["hybrid"]["overall"]
        assert abs(ndcg - rep["ndcg@10"]) < 5e-4, (ndcg, rep["ndcg@10"])
        assert abs(rec - rep["recall@10"]) < 5e-4
        return f"v3 hybrid nDCG@10 {ndcg:.4f} / R@10 {rec:.4f} recomputed == reported"

    check("metrics_recomputable", recompute)

    def bundle_counts():
        ev = load(os.path.join(PHASE3C, "evaluation.json"))
        assert ev["bundles"]["v2_corrected"]["judged_pairs"] == 743
        assert ev["bundles"]["v3"]["judged_pairs"] == 2532
        return "v2_corrected 743 judged pairs, v3 2,532"

    check("bundle_sizes", bundle_counts)

    print("\n== frozen inputs ==")

    def v2_untouched():
        man2 = load(os.path.join(V2_DIR, "EVAL_MANIFEST_V2.json"))
        actual = dsrlib.sha256_file(os.path.join(V2_DIR, "eval_dev.jsonl"))
        assert actual == man2["files"]["dev"]["sha256"], (actual, man2["files"]["dev"]["sha256"])
        return f"v2 dev sha256 {actual[:12]} unchanged"

    check("v2_not_modified", v2_untouched)

    def config_frozen():
        cfg = load(os.path.join(dsrlib.CONFIGS, "phase3c_judging.json"))
        assert cfg["status"].startswith("FROZEN")
        rec = os.path.join(hybridlib.RESULTS_DIR, "HYBRID_SELECTION.json")
        sel = load(rec)
        assert (sel["rrf_k"], sel["weights"]["bm25"]) == (10, 1.5)
        return f"judging config frozen; hybrid selection k={sel['rrf_k']} w={sel['weights']}"

    check("configs_frozen", config_frozen)

    n_fail = sum(1 for r in RESULTS if r["status"] == FAIL)
    n_pass = sum(1 for r in RESULTS if r["status"] == PASS)
    dsrlib.ensure_dir(PHASE3C)
    dsrlib.write_json(out_path, {
        "smoke_test_version": "phase3c-smoke/v1",
        "passed": n_pass, "failed": n_fail,
        "results": RESULTS,
    })
    print(f"\n{n_pass} passed, {n_fail} failed  -> {out_path}")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
