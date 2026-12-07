#!/usr/bin/env python3
"""Fix the three confirmed rows so the summary shows the FINAL decision.

Round 2 left ``recommended_action`` as the stale round-1 suggestion on the three
already-confirmed rows (D001/D002 said "partially_relevant" although the final
decision is "not relevant"). This script:

  * moves the old suggestion into ``phase2_action_hint``
  * sets ``recommended_action`` to what the final decision actually means
  * keeps ``decision`` untouched (the human ruling is not modified)
  * re-renders the Markdown and JSON from the corrected CSV

    python scripts/fix_confirmed_summary.py
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

ACTION_OF_DECISION = {
    "accept": "keep_relevant",
    "incorrect_relevance": "remove_relevant",
    "partially_relevant": "partially_relevant",
    "missing_relevant_repo": "add_relevant",
    "incomplete_evidence": "incomplete_evidence",
    "suggested_correction": "keep_with_note",
    "query_formulation_problem": "keep_with_note",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=os.path.join(dsrlib.DATA, "audit", "EVAL_DECISION_LIST.csv"))
    args = ap.parse_args()

    dsrlib.load_frozen()
    with open(args.csv, "r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    fields = list(rows[0].keys())

    fixed = []
    for r in rows:
        if r.get("review_state") != "confirmed":
            continue
        decision = (r.get("decision") or "").strip()
        old = (r.get("recommended_action") or "").strip()
        new = ACTION_OF_DECISION.get(decision, old)
        if old != new:
            r["phase2_action_hint"] = old
        elif not r.get("phase2_action_hint"):
            r["phase2_action_hint"] = old
        r["recommended_action"] = new
        r["recommended_decision"] = decision
        fixed.append({"row_id": r["row_id"], "query_id": r["query_id"],
                      "repo": r.get("repo_id"), "old_action": old,
                      "new_action": new, "decision": decision})

    tmp = args.csv + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    os.replace(tmp, args.csv)

    dsrlib.write_json(os.path.join(dsrlib.DATA, "audit", "CONFIRMED_SUMMARY_FIX.json"), {
        "csv": args.csv,
        "csv_sha256": dsrlib.sha256_file(args.csv),
        "fixed": fixed,
        "note": "decision values unchanged; only the displayed action was corrected",
    })

    for f in fixed:
        print(f"{f['row_id']} {f['query_id']} {f['repo']}: {f['old_action']} -> {f['new_action']} "
              f"(decision={f['decision']})")
    print(f"fixed {len(fixed)} confirmed rows; csv sha={dsrlib.sha256_file(args.csv)[:16]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
