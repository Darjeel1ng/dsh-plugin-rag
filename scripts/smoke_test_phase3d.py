#!/usr/bin/env python3
"""Phase 3D — consolidated acceptance smoke test.

Reads the persisted artifacts only (no retrieval, no judging) and checks the
frozen protocol, the qrels, the judgments, the recheck, the pool, the evaluation
and the manifest. Exit code 0 only if every check passes.

    python scripts/smoke_test_phase3d.py
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

ROOT = dsrlib.ROOT
V4 = os.path.join(ROOT, "data", "eval_reviewed", "v4_test")
P3D = os.path.join(ROOT, "results", "phase3d_test")
D3D = os.path.join(ROOT, "data", "phase3d_test")
OUT = os.path.join(P3D, "phase3d_smoke_test.json")


def read_jsonl(path):
    return list(dsrlib.read_jsonl(path))


def main() -> int:
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)})

    # ---- protocol freeze
    freeze = json.load(open(os.path.join(P3D, "PROTOCOL_FREEZE.json"), encoding="utf-8"))
    check("freeze_all_checks", freeze["all_checks_pass"])
    for a in freeze["artifacts"]:
        check(f"freeze_hash:{a['path']}",
              dsrlib.sha256_file(os.path.join(ROOT, a["path"])) == a["sha256"])
    check("freeze_before_retrieval", freeze["checks"]["no_retrieval_artifacts_yet"])

    # ---- object scope + calibration
    scope = read_jsonl(os.path.join(D3D, "object_scope", "docqa_object_scope.jsonl"))
    check("object_scope_71_queries", len(scope) == 71)
    by_scope = {}
    for r in scope:
        by_scope[r["object_scope"]] = by_scope.get(r["object_scope"], 0) + 1
    check("object_scope_48_23", by_scope.get("identified") == 48 and by_scope.get("ambiguous") == 23,
          by_scope)
    cal = json.load(open(os.path.join(P3D, "CALIBRATION.json"), encoding="utf-8"))
    check("calibration_passed", cal["passed"] and len(cal["checks"]) == 19)

    # ---- rankings
    man_r = json.load(open(os.path.join(P3D, "rankings", "RANKINGS_MANIFEST.json"),
                           encoding="utf-8"))
    for s in ("bm25", "dense", "hybrid"):
        rows = read_jsonl(os.path.join(P3D, "rankings", f"{s}_test_per_query.jsonl"))
        check(f"rankings_{s}_164", len(rows) == 164)
        check(f"rankings_{s}_sha",
              dsrlib.sha256_file(os.path.join(P3D, "rankings", f"{s}_test_per_query.jsonl"))
              == man_r["systems"][s]["sha256"])
        check(f"rankings_{s}_ten", all(len(r["ranked_repos"]) == 10
                                      and len(set(r["ranked_repos"])) == 10 for r in rows))
    val = json.load(open(os.path.join(P3D, "rankings", "RANKING_VALIDATION.json"),
                         encoding="utf-8"))
    check("ranking_validation_13", val["all_ok"] and val["checks_total"] == 13)

    # ---- pool
    pool = read_jsonl(os.path.join(P3D, "pool", "phase3d_pool_test_v1.jsonl"))
    man_pool = json.load(open(os.path.join(P3D, "pool", "phase3d_pool_manifest.json"),
                              encoding="utf-8"))
    check("pool_2424", len(pool) == 2424 == man_pool["totals"]["pooled_pairs"])
    check("pool_new_1738", man_pool["totals"]["new_to_judge"] == 1738)
    check("pool_verification", json.load(open(
        os.path.join(P3D, "pool", "POOL_VERIFICATION.json"), encoding="utf-8"))["all_ok"])

    # ---- inheritance
    inh = read_jsonl(os.path.join(D3D, "inheritance", "inherited_pairs.jsonl"))
    inh_sum = json.load(open(os.path.join(D3D, "inheritance", "inheritance_summary.json"),
                             encoding="utf-8"))
    check("inheritance_723", len(inh) == 723)
    check("inheritance_558_reconciled",
          inh_sum["inputs"]["expansion_records_test"] == 558
          and inh_sum["inputs"]["expansion_by_label"] == {"not_relevant": 421,
                                                          "relevant": 73, "ambiguous": 64})
    check("inheritance_verification", json.load(open(
        os.path.join(D3D, "inheritance", "INHERITANCE_VERIFICATION.json"),
        encoding="utf-8"))["all_ok"])

    # ---- judgments
    jud = read_jsonl(os.path.join(D3D, "judgments", "judgments_new.jsonl"))
    js = json.load(open(os.path.join(D3D, "judgments", "JUDGMENT_SUMMARY.json"),
                        encoding="utf-8"))
    check("judgments_1738_unique", len(jud) == 1738 and len({r["pair_id"] for r in jud}) == 1738)
    check("judgments_batches_96", len({r["batch_id"] for r in jud}) == 96)
    check("judgment_quotes_all_verified",
          js["quotes_total"] == js["quotes_verified"] == 664)
    check("judgment_no_execution_failures", js["execution_failures"] == 0)
    check("judgment_positives_have_evidence",
          js["positives"] == js["positives_with_verified_evidence"] == 378)

    # ---- recheck
    agr = json.load(open(os.path.join(P3D, "recheck", "AGREEMENT.json"), encoding="utf-8"))
    check("recheck_174", agr["n"] == 174)
    check("recheck_kappa_pass", agr["cohen_kappa"] >= 0.60, agr["cohen_kappa"])
    check("recheck_disagreements_adjudicated", agr["disagreement_count"] == 12)
    adj = read_jsonl(os.path.join(D3D, "adjudication", "adjudication.jsonl"))
    check("adjudication_12", len(adj) == 12)

    # ---- backfill
    bf = read_jsonl(os.path.join(D3D, "backfill", "evidence_backfill.jsonl"))
    bfr = json.load(open(os.path.join(D3D, "backfill", "BACKFILL_REPORT.json"),
                         encoding="utf-8"))
    check("backfill_75_75", len(bf) == 75 and bfr["completion_rate"] == 1.0)

    # ---- qrels
    man4 = json.load(open(os.path.join(V4, "EVAL_MANIFEST_V4_TEST.json"), encoding="utf-8"))
    qrels_path = os.path.join(V4, "eval_test.jsonl")
    qrels = read_jsonl(qrels_path)
    check("qrels_164", len(qrels) == 164)
    check("qrels_hash", dsrlib.sha256_file(qrels_path)
          == man4["files"]["eval_test.jsonl"]["sha256"])
    check("qrels_acceptance_15", man4["all_checks_pass"]
          and sum(1 for v in man4["acceptance_checks"].values() if v) == 15)
    judged = read_jsonl(os.path.join(V4, "judged_pairs_v4_test.jsonl"))
    check("qrels_judged_2461", len(judged) == 2461)
    check("qrels_labels", man4["counts"]["labels"] == {"relevant": 358, "partially_relevant": 259,
                                                       "ambiguous": 86, "not_relevant": 1758})
    check("qrels_all_positives_have_evidence",
          man4["counts"]["positives_without_evidence"] == 0)
    check("qrels_out_of_pool_positives_retained",
          man4["acceptance_checks"]["out_of_pool_positives_retained"])
    check("qrels_object_audit_2_changes", man4["counts"]["object_audit_changed"] == 2)

    # ---- evaluation + recompute
    ev = json.load(open(os.path.join(P3D, "phase3d_evaluation.json"), encoding="utf-8"))
    check("evaluation_qrels_hash", ev["qrels"]["eval_test_sha256"]
          == man4["files"]["eval_test.jsonl"]["sha256"])
    check("evaluation_164", ev["label_totals"]["judged_pairs"] == 2461)
    rec = json.load(open(os.path.join(P3D, "RECOMPUTE_CHECK.json"), encoding="utf-8"))
    check("recompute_18", rec["all_ok"] and len(rec["checks"]) == 18)
    check("main_metric_hybrid_leads",
          ev["pool_depth"]["hybrid"]["overall"]["strict_ndcg_at_depth"]
          > ev["pool_depth"]["bm25"]["overall"]["strict_ndcg_at_depth"]
          > ev["pool_depth"]["dense"]["overall"]["strict_ndcg_at_depth"])
    check("bootstrap_164", ev["bootstrap"]["hybrid_minus_bm25:pool"]
          ["strict_ndcg_at_depth"]["n_queries"] == 164)

    # ---- tables + manifest
    check("tables_md", os.path.isfile(os.path.join(P3D, "phase3d_tables.md")))
    man = json.load(open(os.path.join(P3D, "PHASE3D_ARTIFACTS.json"), encoding="utf-8"))
    check("manifest_qrels_hash", man["contracts"]["qrels_sha256"]
          == man4["files"]["eval_test.jsonl"]["sha256"])
    check("manifest_counts", man["counts"]["judged_pairs"] == 2461
          and man["counts"]["pooled_pairs"] == 2424)

    report = {"smoke_version": "phase3d-smoke/v1",
              "checks_total": len(checks),
              "checks_passed": sum(1 for c in checks if c["ok"]),
              "all_ok": all(c["ok"] for c in checks),
              "checks": checks}
    dsrlib.write_json(OUT, report)
    for c in checks:
        if not c["ok"]:
            print(f"[FAIL] {c['check']} {c['detail']}")
    print(f"{report['checks_passed']}/{report['checks_total']} checks passed")
    return 0 if report["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
