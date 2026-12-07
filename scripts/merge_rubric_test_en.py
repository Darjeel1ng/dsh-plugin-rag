#!/usr/bin/env python3
"""Merge the 14 authored batches into RUBRIC_FROZEN.jsonl, in eval order.

Refuses to write unless every batch is present, every question appears exactly
once, the order matches ``rubric_batches.json``, and the full validator passes
(164 ids, 93/71, literal quotes, correct repos, in-scope acceptable repos).

    python scripts/merge_rubric_test_en.py
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402
import phase4_test_en_support as S  # noqa: E402

DRAFT_DIR = os.path.join(L.OUT_DIR, "rubric_drafts")
PLAN = os.path.join(L.OUT_DIR, "rubric_batches.json")
STATS = os.path.join(L.OUT_DIR, "RUBRIC_STATS.json")


def main() -> int:
    plan = json.load(open(PLAN, "r", encoding="utf-8"))
    merged = []
    problems = []
    for b in plan:
        path = os.path.join(DRAFT_DIR, f"batch_{b['batch']:02d}.json")
        if not os.path.isfile(path):
            problems.append(f"missing {path}")
            continue
        rows = json.load(open(path, "r", encoding="utf-8"))
        if isinstance(rows, dict):
            rows = [rows]
        by_id = {r.get("query_id"): r for r in rows}
        if len(by_id) != len(rows):
            problems.append(f"batch {b['batch']}: duplicate ids")
        if set(by_id) != set(b["query_ids"]):
            problems.append(f"batch {b['batch']}: ids differ from plan "
                            f"(missing {sorted(set(b['query_ids']) - set(by_id))[:3]}, "
                            f"extra {sorted(set(by_id) - set(b['query_ids']))[:3]})")
        for qid in b["query_ids"]:
            if qid in by_id:
                merged.append(by_id[qid])
    if problems:
        print("NOT MERGED")
        for p in problems:
            print("  ", p)
        return 1
    if len(merged) != 164:
        print(f"NOT MERGED: {len(merged)} rows")
        return 1
    report = S.validate(merged, L.load_eval_rows(), full=True)
    if not report["ok"]:
        print("VALIDATION FAILED")
        for e in report["errors"][:30]:
            print("  ", e)
        return 1
    dsrlib.write_jsonl(L.RUBRIC_PATH, merged)
    facts = sum(len(r.get("facts") or []) for r in merged)
    unknowns = sum(len(r.get("unknowns") or []) for r in merged)
    kinds = {}
    for r in merged:
        for f in r.get("facts") or []:
            kinds[f.get("kind")] = kinds.get(f.get("kind"), 0) + 1
    stats = {
        "questions": len(merged),
        "facts": facts,
        "unknowns": unknowns,
        "kinds": kinds,
        "by_task_type": report["by_task_type"],
        "facts_per_question": {str(n): sum(1 for r in merged if len(r.get("facts") or []) == n)
                               for n in sorted({len(r.get("facts") or []) for r in merged})},
        "discovery_candidates": sum(len((r.get("discovery") or {}).get("acceptable_candidates")
                                        or []) for r in merged),
        "validation": {"ok": report["ok"], "warnings": report["warnings"]},
        "rubric_sha256": dsrlib.sha256_file(L.RUBRIC_PATH),
    }
    dsrlib.write_json(STATS, stats)
    print(json.dumps(stats, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
