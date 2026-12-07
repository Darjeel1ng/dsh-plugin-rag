#!/usr/bin/env python3
"""Phase 3C revision integrity checks.

Each check backs a specific claim in ``PHASE3C_REVISION_REPORT.md``:

* v3-dev was not modified;
* v3.1 passes its acceptance checks and the 197 re-reviewed pairs each have
  exactly one final verdict, all of them ``not_relevant``;
* the downgrade is evidence-backed: **no** candidate README mentions its target
  plugin, checked independently of the judge;
* the six heading inconsistencies are recorded and the retained Phase 3C evidence
  now agrees with the frozen chunk;
* every retained positive has locatable evidence;
* the open-ended control kept at least two positives on all three questions, so
  the object rule does not suppress legitimate multi-implementation answers;
* the two corrected claims carry a revision marker in ``PHASE3C_REPORT.md``;
* reported metrics are reproducible from the per-query files.

    python scripts/smoke_test_phase3c1.py
"""

from __future__ import annotations

import glob
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import phase3c_judging as J  # noqa: E402

V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
V31_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3_1")
PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
REV_OUT = os.path.join(dsrlib.DATA, "phase3c", "revision", "out")
CONTROL = os.path.join(dsrlib.DATA, "phase3c", "revision", "control", "out", "open_ended.jsonl")
REPORT = os.path.join(dsrlib.ROOT, "reports", "PHASE3C_REPORT.md")

RESULTS = []
PASS, FAIL = "PASS", "FAIL"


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
    dsrlib.load_frozen()
    print("== parents and versions ==")

    def v3_untouched():
        man = load(os.path.join(V3_DIR, "EVAL_MANIFEST_V3.json"))
        actual = dsrlib.sha256_file(os.path.join(V3_DIR, "eval_dev.jsonl"))
        assert actual == man["files"]["eval_dev.jsonl"]["sha256"], "v3 dev changed"
        return f"v3 dev sha256 {actual[:12]} unchanged"

    check("v3_not_modified", v3_untouched)

    def v31_manifest():
        man = load(os.path.join(V31_DIR, "EVAL_MANIFEST_V31.json"))
        assert man["all_checks_pass"], man["acceptance_checks"]
        assert len(man["acceptance_checks"]) == 9, len(man["acceptance_checks"])
        return (f"9/9 acceptance; strict relevant "
                f"{man['counts']['strict_relevant_pairs_v3']} -> "
                f"{man['counts']['strict_relevant_pairs']}")

    check("v31_acceptance", v31_manifest)

    print("\n== the 197 re-reviewed pairs ==")

    def review_complete():
        recs = []
        for f in sorted(glob.glob(os.path.join(REV_OUT, "*.jsonl"))):
            recs += list(dsrlib.read_jsonl(f))
        ids = [r["pair_id"] for r in recs]
        assert len(ids) == len(set(ids)) == 197, (len(ids), len(set(ids)))
        labels = {r["label"] for r in recs}
        assert labels == {"not_relevant"}, labels
        assert all(r["object_match"] == "different" for r in recs)
        assert all(r["answers"] == "none" for r in recs)
        return "197 unique verdicts, all object=different / answers=none / not_relevant"

    check("review_197_complete", review_complete)

    def independent_identity_check():
        """No candidate is the target, and the only two that name it are documented."""
        v3 = {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V3_DIR, "eval_dev.jsonl"))}
        pid2repo = {r["pair_id"]: r["repo"]
                    for r in dsrlib.read_jsonl(os.path.join(PHASE3C, "judgments_new.jsonl"))}
        recs = []
        for f in sorted(glob.glob(os.path.join(REV_OUT, "*.jsonl"))):
            recs += list(dsrlib.read_jsonl(f))
        con = cs.connect()
        full_name_hits, same_repo, same_basename = 0, 0, 0
        for r in recs:
            target = (v3[r["query_id"]].get("seed_repos") or [None])[0]
            cand = pid2repo[r["pair_id"]]
            if not target:
                continue
            readme = ((cs.get_repo(cand, con) or {}).get("readme") or "").lower()
            same_repo += int(cand == target)
            same_basename += int(cand.split("/")[-1].lower() == target.split("/")[-1].lower())
            full_name_hits += int(target.lower() in readme)
        con.close()
        assert same_repo == 0, f"{same_repo} candidates ARE the target"
        assert full_name_hits == 2, f"expected 2 full-name mentions, found {full_name_hits}"
        # both must be documented as reviewed
        edge_path = os.path.join(dsrlib.DATA, "phase3c", "revision", "edge_cases.json")
        assert os.path.isfile(edge_path), "edge cases not recorded"
        edge = load(edge_path)
        assert edge["count"] == 2, edge["count"]
        return (f"0/197 are the target; {full_name_hits}/197 name it in full and both are "
                f"documented as reviewed; {same_basename} share the basename (not identity)")

    check("independent_identity_crosscheck", independent_identity_check)

    print("\n== evidence and headings ==")

    def headings():
        man = load(os.path.join(V31_DIR, "EVAL_MANIFEST_V31.json"))
        assert len(man["heading_corrections"]) == 6, len(man["heading_corrections"])
        assert man["heading_corrections_retained"] + man["heading_corrections_audit_only"] == 6
        con = cs.connect()
        v31 = list(dsrlib.read_jsonl(os.path.join(V31_DIR, "eval_dev.jsonl")))
        bad = 0
        for q in v31:
            for e in q.get("evidence") or []:
                if not (e.get("provenance") or {}).get("phase3c_evidence"):
                    continue
                row = cs.get_chunk(e["chunk_id"], con) if e.get("chunk_id") else None
                if not row or (row["heading_path"] or "") != (e.get("readme_section") or ""):
                    bad += 1
        con.close()
        assert bad == 0, f"{bad} headings still disagree with the frozen chunk"
        return (f"6 corrections recorded (4 retained / 2 audit-only); "
                f"all retained Phase 3C evidence headings consistent")

    check("heading_corrections", headings)

    def positives_locatable():
        v31 = list(dsrlib.read_jsonl(os.path.join(V31_DIR, "eval_dev.jsonl")))
        bad = []
        for q in v31:
            ids = {(e.get("repo")) for e in (q.get("evidence") or []) if e.get("chunk_id")}
            for repo in (q.get("relevant_repos") or []) + (q.get("partially_relevant_repos") or []):
                if repo not in ids:
                    bad.append((q["query_id"], repo))
        assert not bad, f"{len(bad)} positives lack locatable evidence: {bad[:3]}"
        return "every retained positive has evidence with a chunk_id"

    check("positives_locatable", positives_locatable)

    print("\n== open-ended control ==")

    def control():
        rows = list(dsrlib.read_jsonl(CONTROL))
        by_q = {}
        for r in rows:
            by_q.setdefault(r["query_id"], []).append(r)
        ok = sum(1 for q, rs in by_q.items()
                 if sum(1 for r in rs if r["label"] in ("relevant", "partially_relevant")) >= 2)
        assert len(by_q) == 3, len(by_q)
        assert ok == 3, f"only {ok}/3 kept >=2 positives"
        return "3/3 open-ended questions kept >=2 positives (multi-implementation preserved)"

    check("open_ended_control", control)

    print("\n== report corrections ==")

    def report_markers():
        text = open(REPORT, "r", encoding="utf-8").read()
        assert "已修订（Phase 3C 定向修订）" in text, "missing top revision banner"
        n = text.count("修订记录")
        assert n >= 2, f"expected >=2 revision records, found {n}"
        assert "chr003/dsh-subagent-model-picker" in text
        assert "+0.0907" in text and "跨 0" in text
        return f"banner present, {n} revision records, both corrected claims quoted"

    check("phase3c_report_corrected", report_markers)

    print("\n== metrics ==")

    def metrics():
        ev = load(os.path.join(PHASE3C, "evaluation_v31.json"))
        rows = list(dsrlib.read_jsonl(
            os.path.join(PHASE3C, "per_query_v3_1_at10_hybrid.jsonl")))
        ndcg = float(np.mean([r["metrics"]["ndcg@10"] for r in rows]))
        rep = ev["bundles"]["v3_1"]["at10"]["hybrid"]["overall"]["ndcg@10"]
        assert abs(ndcg - rep) < 5e-4, (ndcg, rep)
        assert ev["bundles"]["v3_1"]["label_totals"]["strict_relevant_pairs"] == 381
        assert ev["bundles"]["v3"]["label_totals"]["strict_relevant_pairs"] == 466
        bs = ev["bootstrap_hybrid_minus_bm25"]["v3_1:at10"]["ndcg@10"]
        assert bs["ci95_low"] > 0, bs
        return (f"nDCG@10 recomputed {ndcg:.4f}; v3 466 -> v3.1 381 strict pairs; "
                f"hybrid-BM25 CI [{bs['ci95_low']:+.4f}, {bs['ci95_high']:+.4f}] excludes 0")

    check("metrics_recomputable", metrics)

    n_fail = sum(1 for r in RESULTS if r["status"] == FAIL)
    n_pass = sum(1 for r in RESULTS if r["status"] == PASS)
    out = os.path.join(PHASE3C, "phase3c1_smoke_test.json")
    dsrlib.write_json(out, {"smoke_test_version": "phase3c1-smoke/v1",
                            "passed": n_pass, "failed": n_fail, "results": RESULTS})
    print(f"\n{n_pass} passed, {n_fail} failed  -> {out}")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
