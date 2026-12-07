#!/usr/bin/env python3
"""Verify that the live test retrieval equals the frozen Phase 3D hybrid ranking.

The Phase 4 generation stage does not reuse the Phase 3D cache: it calls the
same frozen ``HybridSearcher`` live, because the evidence chunks and the full
passages must come from the normal query entry point. This script proves the
two are the same ranking, so a cached Phase 3D result could have been used
without changing what the generator saw.

Checks per question: the query text is the reviewed test query, the top-10
repository order is byte-identical, and the retrieval configuration
(rrf_k / weights / depths / evidence budget) equals the frozen values.

    python scripts/phase4_test_en_verify_retrieval.py
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402

PHASE3D = os.path.join(dsrlib.RESULTS, "phase3d_test", "rankings", "hybrid_test_per_query.jsonl")
OUT = os.path.join(L.OUT_DIR, "RETRIEVAL_VERIFICATION.json")


def main() -> int:
    frozen = {r["query_id"]: r for r in dsrlib.read_jsonl(PHASE3D)}
    eval_rows = {r["query_id"]: r for r in L.load_eval_rows()}
    mismatches = []
    config_mismatch = []
    checked = 0
    for qid, ev in eval_rows.items():
        path = os.path.join(L.RETRIEVAL_DIR, f"{qid}.json")
        if not os.path.isfile(path):
            mismatches.append({"query_id": qid, "reason": "no live retrieval record"})
            continue
        live = json.load(open(path, "r", encoding="utf-8"))
        if live["query"] != ev["query"]:
            mismatches.append({"query_id": qid, "reason": "query text differs"})
        got = [e["repo"] for e in live["top"]]
        want = (frozen.get(qid) or {}).get("ranked_repos") or []
        checked += 1
        if got != want:
            first = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), None)
            mismatches.append({"query_id": qid, "reason": "ranking differs",
                               "first_diff_rank": (first + 1) if first is not None else None,
                               "live": got, "frozen": want})
        cfg = live.get("config") or {}
        if not (cfg.get("rrf_k") == 10
                and cfg.get("weights") == {"bm25": 1.5, "dense": 1.0}
                and cfg.get("candidate_depth") == 100
                and cfg.get("final_depth") == 10
                and cfg.get("evidence_budget_per_repo") == 3):
            config_mismatch.append({"query_id": qid, "config": cfg})

    payload = {
        "checked_questions": checked,
        "frozen_cache": os.path.relpath(PHASE3D, dsrlib.ROOT),
        "frozen_questions": len(frozen),
        "ranking_mismatches": mismatches,
        "config_mismatches": config_mismatch,
        "ranking_identical": not mismatches,
        "config_identical": not config_mismatch,
        "note": "Phase 3D cached hybrid rankings were reproduced live by the generation "
                "entry point; the live run is authoritative and the cache was not reused.",
    }
    dsrlib.write_json(OUT, payload)
    print(json.dumps({k: payload[k] for k in
                      ("checked_questions", "ranking_identical", "config_identical")}, indent=1))
    if mismatches:
        for m in mismatches[:5]:
            print(json.dumps(m, ensure_ascii=False)[:500])
    return 0 if payload["ranking_identical"] and payload["config_identical"] else 1


if __name__ == "__main__":
    sys.exit(main())
