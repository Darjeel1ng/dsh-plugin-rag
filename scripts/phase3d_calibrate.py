#!/usr/bin/env python3
"""Phase 3D — rubric calibration on two dev docQA cases, before test judging.

The calibration is a check of the card design and the frozen rubric, not a
measurement: it uses the two dev questions named in the protocol.

* ``q-beginner-023`` — dsh-dual-browser: two sibling browser plugins must be
  rejected even though their READMEs are topically similar; only the plugin that
  documents the requested configuration path may be credited.
* ``q-devops_infra-030`` — dsh-plugin-store without an owner: the judge must
  record that the question does not identify one package, and must not treat a
  different-owner same-name repository as the same object on name alone.

Outputs
    data/phase3d_test/calibration/batch.json      blinded cards (no labels)
    data/phase3d_test/calibration/CALIBRATION.json verification summary

    python scripts/phase3d_calibrate.py --build
    python scripts/phase3d_calibrate.py --ingest data/phase3d_test/calibration/out.jsonl
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import phase3c_judging as J  # noqa: E402

DIR = os.path.join(dsrlib.DATA, "phase3d_test", "calibration")
BATCH = os.path.join(DIR, "batch.json")
OUT = os.path.join(dsrlib.RESULTS, "phase3d_test", "CALIBRATION.json")
POOL = os.path.join(hybridlib.RESULTS_DIR, "phase3c_pool_dev_v1.jsonl")

CASES = {
    "q-beginner-023": {
        "expect": {
            "SiliconSailor/dsh-dual-browser": {"positive": True},
            "Shad0wwa1ker/dsh-browser-mode": {"positive": False, "object": "different"},
            "wqty123/dsh-browser": {"positive": False, "object": "different"},
        },
        "check": "sibling browser plugins are rejected by object identity; the target is credited",
    },
    "q-devops_infra-030": {
        "expect": {
            "0xKcyzz/dsh-plugin-store": {"ambiguous_object": True},
            "izliang/dsh-plugin-store": {"ambiguous_object": True},
        },
        "check": "missing owner is recorded and same-name different-owner repos are not assumed same",
    },
}


def build() -> dict:
    dsrlib.ensure_dir(DIR)
    pool = [r for r in dsrlib.read_jsonl(POOL)]
    by_q = {}
    for r in pool:
        if r["query_id"] in CASES:
            by_q.setdefault(r["query_id"], []).append(r)
    con = cs.connect()
    cache: dict = {}
    queries = []
    for qid in sorted(CASES):
        rows = sorted(by_q.get(qid) or [], key=lambda x: x["repo"])
        wanted = set(CASES[qid]["expect"])
        rows = [r for r in rows if r["repo"] in wanted]
        if len(rows) != len(wanted):
            raise SystemExit(f"{qid}: missing candidates {sorted(wanted - {r['repo'] for r in rows})}")
        cards = []
        for r in rows:
            card = J.build_card(r, con, cache)
            cards.append({k: card[k] for k in (
                "pair_id", "repo", "repo_description", "repo_language", "headings",
                "excerpt_mode", "readme_excerpt", "surfaced_passage", "full_readme_command")})
        queries.append({
            "query_id": qid,
            "query": rows[0]["query"],
            "task_type": rows[0]["task_type"],
            "subtype": rows[0].get("subtype"),
            "candidates": cards,
        })
    con.close()
    payload = {
        "schema": "phase3d-calibration/v1",
        "rubric_version": "phase3d-rubric/v1",
        "purpose": "pre-test rubric calibration on two dev docQA cases; no labels or provenance shown",
        "queries": queries,
    }
    dsrlib.write_json(BATCH, payload)
    return {"path": BATCH, "queries": len(queries),
            "cards": sum(len(q["candidates"]) for q in queries)}


def norm_q(quote: str) -> str:
    return J.norm(quote)


def ingest(out_path: str) -> dict:
    records = {r["pair_id"]: r for r in dsrlib.read_jsonl(out_path)}
    batch = json.load(open(BATCH, encoding="utf-8"))
    con = cs.connect()
    checks, rows = [], []
    for q in batch["queries"]:
        qid = q["query_id"]
        exp = CASES[qid]["expect"]
        for card in q["candidates"]:
            repo = card["repo"]
            rec = records.get(card["pair_id"])
            row = {"query_id": qid, "repo": repo, "expected": exp.get(repo, {}),
                   "record": rec}
            rows.append(row)
            if rec is None:
                checks.append({"check": f"{qid}:{repo}:present", "ok": False})
                continue
            checks.append({"check": f"{qid}:{repo}:label_valid",
                           "ok": rec.get("label") in J.LABELS})
            if exp.get(repo, {}).get("positive") is True:
                checks.append({"check": f"{qid}:{repo}:positive",
                               "ok": rec.get("label") in ("relevant", "partially_relevant")})
            if exp.get(repo, {}).get("positive") is False:
                checks.append({"check": f"{qid}:{repo}:negative",
                               "ok": rec.get("label") == "not_relevant"})
                checks.append({"check": f"{qid}:{repo}:object_different",
                               "ok": (rec.get("object") or {}).get("match") == "different"})
            if exp.get(repo, {}).get("ambiguous_object"):
                obj = rec.get("object") or {}
                checks.append({"check": f"{qid}:{repo}:object_ambiguous",
                               "ok": obj.get("scope") == "ambiguous"
                                     or obj.get("match") in ("unverifiable", "different")})
            for ev in rec.get("evidence") or []:
                readme = (cs.get_repo(repo, con) or {}).get("readme") or ""
                chunk = cs.get_chunk(ev["chunk_id"], con) if ev.get("chunk_id") else None
                chk = J.verify_quote(ev.get("quote", ""), readme,
                                     chunk["text"] if chunk else None)
                checks.append({"check": f"{qid}:{repo}:quote", "ok": bool(chk.get("ok")),
                               "why": chk.get("why")})
    con.close()
    ok = all(c["ok"] for c in checks)
    report = {
        "calibration_version": "phase3d-calibration/v1",
        "passed": ok,
        "checks": checks,
        "records": rows,
        "cases": {qid: CASES[qid]["check"] for qid in CASES},
        "input": os.path.relpath(out_path, dsrlib.ROOT).replace("\\", "/"),
    }
    dsrlib.ensure_dir(os.path.dirname(OUT))
    dsrlib.write_json(OUT, report)
    print(json.dumps({"passed": ok, "checks": len(checks),
                      "failed": [c["check"] for c in checks if not c["ok"]]}, indent=2))
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--ingest", default=None)
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.build:
        print(json.dumps(build(), indent=2))
    if args.ingest:
        rep = ingest(args.ingest)
        return 0 if rep["passed"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
