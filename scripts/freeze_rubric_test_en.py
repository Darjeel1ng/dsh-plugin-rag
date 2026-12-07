#!/usr/bin/env python3
"""Freeze the answer-level rubric for the 164 test questions before generation.

Refuses to freeze if any test answer record already exists, if the rubric does
not cover exactly the 164 test ids (93 discovery / 71 docQA), or if any support
quote is not a literal substring of its frozen chunk. Writes
``results/phase4_test_en/RUBRIC_FREEZE.json`` with the rubric hash, the fact
counts, and the time of day. Every generation record later carries that hash.

    python scripts/freeze_rubric_test_en.py
"""

from __future__ import annotations

import glob
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402
import phase4_test_en_support as S  # noqa: E402


def main() -> int:
    rows = L.load_rubric()
    report = S.validate(rows, L.load_eval_rows(), full=True)
    records = glob.glob(os.path.join(L.RECORD_DIR, "*.json"))
    facts = sum(len(r.get("facts") or []) for r in rows)
    unknowns = sum(len(r.get("unknowns") or []) for r in rows)
    by_type = {}
    for r in rows:
        e = by_type.setdefault(r["task_type"], {"questions": 0, "facts": 0, "unknowns": 0})
        e["questions"] += 1
        e["facts"] += len(r.get("facts") or [])
        e["unknowns"] += len(r.get("unknowns") or [])
    facts_per_q = [len(r.get("facts") or []) for r in rows]
    payload = {
        "freeze_version": "phase4-test-en-rubric-freeze/v1",
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "rubric_path": os.path.relpath(L.RUBRIC_PATH, dsrlib.ROOT),
        "rubric_sha256": dsrlib.sha256_file(L.RUBRIC_PATH),
        "questions": len(rows),
        "facts": facts,
        "unknowns": unknowns,
        "by_task_type": by_type,
        "facts_per_question": {"min": min(facts_per_q), "max": max(facts_per_q),
                               "mean": round(facts / len(rows), 3),
                               "distribution": {str(n): facts_per_q.count(n)
                                                for n in sorted(set(facts_per_q))}},
        "answers_present_before_freeze": len(records),
        "validation": {"ok": report["ok"], "errors": report["errors"],
                       "warnings": report["warnings"]},
        "checks": {
            "covers_164": report["questions"] == 164,
            "categories_93_71": (report["by_task_type"].get("plugin_discovery") == 93
                                 and report["by_task_type"].get("documentation_qa") == 71),
            "quotes_literal": report["ok"],
            "no_answers_before_freeze": len(records) == 0,
        },
    }
    payload["all_checks_pass"] = all(payload["checks"].values())
    print(json.dumps({k: payload[k] for k in
                      ("questions", "facts", "unknowns", "by_task_type",
                       "answers_present_before_freeze", "checks", "all_checks_pass")},
                     ensure_ascii=False, indent=1))
    if not payload["all_checks_pass"]:
        print("NOT FROZEN")
        for e in report["errors"][:20]:
            print("  ERROR", e)
        return 1
    dsrlib.write_json(os.path.join(L.OUT_DIR, "RUBRIC_FREEZE.json"), payload)
    print(f"wrote {os.path.join(L.OUT_DIR, 'RUBRIC_FREEZE.json')}")
    print(f"rubric sha256 {payload['rubric_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
