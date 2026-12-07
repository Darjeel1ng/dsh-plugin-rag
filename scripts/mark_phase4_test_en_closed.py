#!/usr/bin/env python3
"""Mark the Phase 4 English test generation evaluation as closed.

Reads the final artefacts (scores, acceptance, recompute, lead audit, freezes),
asserts the headline numbers that the report quotes, and writes
``results/phase4_test_en/CLOSEOUT.json``. It does not touch the frozen
questions, rubric, model configuration or any raw answer.

    python scripts/mark_phase4_test_en_closed.py
"""

from __future__ import annotations

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402

OUT = os.path.join(L.OUT_DIR, "CLOSEOUT.json")
EXPECTED = {
    "questions": 164,
    "macro_f_ans": 0.65752,
    "micro_answered": 202,
    "micro_required": 318,
    "perfect": 92,
    "partial": 32,
    "zero": 40,
    "discovery_answered": 100,
    "discovery_required": 168,
    "docqa_answered": 102,
    "docqa_required": 150,
    "expressed": 219,
    "citation_support_answered": 202,
    "citation_not_supporting": 17,
    "generation_error": 12,
    "truncated": 73,
}


def main() -> int:
    scores = json.load(open(os.path.join(L.OUT_DIR, "SCORES.json"), encoding="utf-8"))
    acceptance = json.load(open(os.path.join(L.OUT_DIR, "ACCEPTANCE.json"), encoding="utf-8"))
    recompute = json.load(open(os.path.join(L.OUT_DIR, "RECOMPUTE.json"), encoding="utf-8"))
    audit = json.load(open(os.path.join(L.OUT_DIR, "LEAD_AUDIT.json"), encoding="utf-8"))
    rubric_freeze = json.load(open(os.path.join(L.OUT_DIR, "RUBRIC_FREEZE.json"),
                                   encoding="utf-8"))

    pq = scores["per_question"]
    actual = {
        "questions": len(pq),
        "macro_f_ans": scores["macro_f_ans"],
        "micro_answered": scores["micro"]["answered"],
        "micro_required": scores["micro"]["required"],
        "perfect": sum(1 for p in pq if p["f_ans"] == 1.0),
        "partial": sum(1 for p in pq if 0 < p["f_ans"] < 1.0),
        "zero": sum(1 for p in pq if p["f_ans"] == 0.0),
        "discovery_answered": scores["categories"]["plugin_discovery"]["facts_answered"],
        "discovery_required": scores["categories"]["plugin_discovery"]["facts_required"],
        "docqa_answered": scores["categories"]["documentation_qa"]["facts_answered"],
        "docqa_required": scores["categories"]["documentation_qa"]["facts_required"],
        "expressed": scores["facts"]["expressed"],
        "citation_support_answered": scores["facts"]["citation_supported_among_expressed"],
        "citation_not_supporting": scores["error_attribution"]["citation_not_supporting"],
        "generation_error": scores["error_attribution"]["generation_error"],
        "truncated": scores["truncation"]["questions"],
    }
    mismatches = {k: {"expected": v, "actual": actual[k]}
                  for k, v in EXPECTED.items() if actual[k] != v}

    payload = {
        "phase": "phase4_test_en",
        "status": "closed" if not mismatches else "blocked",
        "closed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "scope": {
            "split": "english test",
            "questions": 164,
            "task_types": {"plugin_discovery": 93, "documentation_qa": 71},
            "system": "frozen Phase 3 hybrid + v1 evidence selection + Qwen/Qwen3.5-4B@851bf6e8",
            "decoding": "bf16, greedy, thinking off",
            "budget": "prompt_budget=2600, max_new_tokens=280",
            "out_of_scope": ["v2", "9B", "Chinese questions", "frontend", "deployment"],
            "prior_use": "the same questions were used in Phase 3D retrieval evaluation; "
                         "this round freezes generation performance only",
        },
        "final_numbers": {
            "macro_f_ans": scores["macro_f_ans"],
            "micro_f_ans": scores["micro_f_ans"],
            "micro": f"{scores['micro']['answered']}/{scores['micro']['required']}",
            "categories": {
                t: {"macro": v["macro_f_ans"], "micro": f"{v['facts_answered']}/{v['facts_required']}"}
                for t, v in scores["categories"].items()
            },
            "citation_support": f"{scores['facts']['citation_supported_among_expressed']}"
                                 f"/{scores['facts']['expressed']} = "
                                 f"{scores['facts']['citation_support_rate']:.4f}",
            "illegal_citations": 0,
            "unsupported_assertions": scores["unsupported_assertions"]["total"],
            "unknown_conditions": "0/0 (no doc-gap conditions in the frozen rubric)",
            "truncated": scores["truncation"]["questions"],
            "per_question": {"perfect": actual["perfect"], "partial": actual["partial"],
                             "zero": actual["zero"]},
            "errors": scores["error_attribution"],
            "latency": {
                "generation_ms_p50": scores["latency"]["generation_ms"]["p50"],
                "generation_ms_p95": scores["latency"]["generation_ms"]["p95"],
                "end_to_end_sum_ms_p50": scores["latency"]["end_to_end_sum_ms"]["p50"],
                "end_to_end_sum_ms_p95": scores["latency"]["end_to_end_sum_ms"]["p95"],
                "cold_start": scores["latency"]["cold_start"],
            },
        },
        "verification": {
            "acceptance_passed": acceptance["passed"],
            "acceptance_total": len(acceptance["checks"]),
            "acceptance_all_ok": acceptance["all_ok"],
            "recompute_all_checks_ok": recompute["all_checks_ok"],
            "recompute_model_free": recompute["model_free"],
            "command": "python scripts/recompute_phase4_test_en.py",
        },
        "errata": [{"id": e["id"], "kind": e["kind"]} for e in audit.get("errata", [])],
        "artifacts": {
            "report": "reports/PHASE4_TEST_EN_REPORT.md",
            "scores": "results/phase4_test_en/SCORES.json",
            "adjudication": "results/phase4_test_en/ADJUDICATION.jsonl",
            "rubric": "results/phase4_test_en/RUBRIC_FROZEN.jsonl",
            "rubric_sha256": rubric_freeze["rubric_sha256"],
            "questions_sha256": L.sha256_file(L.QUESTIONS_PATH),
            "freeze": "results/phase4_test_en/FREEZE.json",
        },
        "expected": EXPECTED,
        "mismatches": mismatches,
        "note": "Closed for the 4B/v1/2600-280 English test configuration only; the numbers "
                "are reproduced by mark_phase4_test_en_closed.py and the report quotes them.",
    }
    dsrlib.write_json(OUT, payload)
    print(json.dumps({"status": payload["status"], "mismatches": mismatches,
                      "macro": scores["macro_f_ans"],
                      "micro": f"{actual['micro_answered']}/{actual['micro_required']}",
                      "perfect_partial_zero": [actual["perfect"], actual["partial"],
                                               actual["zero"]]}, indent=1))
    print(f"wrote {OUT}")
    return 0 if not mismatches else 1


if __name__ == "__main__":
    sys.exit(main())
