#!/usr/bin/env python3
"""Run the repaired automatic rules and compare them with the semantic review.

The automatic rules are intentionally kept separate from the authoritative
``ADJUDICATION.jsonl`` table.  This script writes:

* ``RULE_SCORES.json`` — fixed-rule per-question scores;
* ``RULE_VS_REVIEW.csv`` — one row per fact / unknown with both verdicts and the
  reason for disagreement.

    python scripts/rescore_phase4b_final_en.py
"""

from __future__ import annotations

import csv
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4b_final_en_lib as lib  # noqa: E402

OUT = lib.RESULTS
RULE = os.path.join(OUT, "RULE_SCORES.json")
CSV = os.path.join(OUT, "RULE_VS_REVIEW.csv")


def _review_table() -> dict:
    path = os.path.join(OUT, "ADJUDICATION.jsonl")
    out = {}
    for row in dsrlib.read_jsonl(path):
        key = (row["question_id"], row["arm"])
        if "fact_id" in row:
            out[key + ("fact", row["fact_id"])] = row
        else:
            out[key + ("unknown", row["unknown_id"])] = row
    return out


def main() -> int:
    rows = lib.load_english_rows()
    records = lib.load_records(rows)
    review = _review_table()
    per_q = []
    disagreements = []
    for row in rows:
        qid = row["question_id"]
        rec = records[qid]
        entry = {"question_id": qid, "category": row["category"], "arms": {}}
        for arm in lib.ARMS:
            rule = lib.score_arm(row, rec["arms"][arm])
            entry["arms"][arm] = rule
            for f in rule["facts"]:
                rv = review[(qid, arm, "fact", f["fact_id"])]
                if bool(f["answered"]) != (rv["verdict"] == "answered"):
                    disagreements.append({
                        "question_id": qid, "category": row["category"], "arm": arm,
                        "kind": "fact", "id": f["fact_id"],
                        "rule": "answered" if f["answered"] else "missed",
                        "review": rv["verdict"],
                        "rule_expressed": f["expressed"],
                        "rule_citation": f["citation_supports"],
                        "rule_error": f["error"],
                        "review_reason": rv["reason"],
                        "answer_sentence": (f["answer_sentence"] or "")[:500],
                        "review_sentence": (rv["answer_sentence"] or "")[:500],
                    })
            for u in rule["unknowns"]:
                rv = review[(qid, arm, "unknown", u["unknown_id"])]
                if u["status"] != rv["status"]:
                    disagreements.append({
                        "question_id": qid, "category": row["category"], "arm": arm,
                        "kind": "unknown", "id": u["unknown_id"],
                        "rule": u["status"], "review": rv["status"],
                        "rule_error": "",
                        "review_reason": rv["reason"],
                        "answer_sentence": (u["answer_sentence"] or "")[:500],
                        "review_sentence": (rv["answer_sentence"] or "")[:500],
                    })
        per_q.append(entry)

    # aggregate the fixed rules
    summary = {}
    for arm in lib.ARMS:
        rs = [q["arms"][arm] for q in per_q]
        req = sum(r["facts_required"] for r in rs)
        ans = sum(r["facts_answered"] for r in rs)
        summary[arm] = {
            "macro_F_ans": round(statistics.fmean(r["macro_F_ans"] for r in rs), 4),
            "micro_F_ans": round(ans / req, 4),
            "facts_answered": ans, "facts_required": req,
            "facts_in_prompt": sum(r["facts_in_prompt"] for r in rs),
            "unknown_ok": sum(r["unknown_ok"] for r in rs),
            "claim_absence": sum(r["claim_absence"] for r in rs),
            "truncated": sum(1 for r in rs if r["truncated"]),
        }
    payload = {
        "phase": "4b-final-en/fixed-rules",
        "note": "Automatic rules; the authoritative score remains the semantic ADJUDICATION.jsonl.",
        "summary": summary,
        "disagreements": disagreements,
        "disagreement_n": len(disagreements),
        "per_question": per_q,
    }
    dsrlib.write_json(RULE, payload)
    with open(CSV, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(disagreements[0].keys()) if disagreements else
                           ["question_id", "category", "arm", "kind", "id", "rule", "review"])
        w.writeheader()
        for d in disagreements:
            w.writerow(d)
    print(json.dumps({"rule": {a: summary[a] for a in lib.ARMS},
                      "disagreements": len(disagreements)}, indent=1))
    print(f"wrote {RULE}\nwrote {CSV}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
