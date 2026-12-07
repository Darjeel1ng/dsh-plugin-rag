#!/usr/bin/env python3
"""Re-export the lead-audit evidence files from the current adjudication.

Keeps ``AUDIT_MISSED_FACTS.txt`` and ``AUDIT_LENIENT_PASSES.txt`` in sync with
``ADJUDICATION.jsonl`` (so the E2 correction of q-advanced_dsh_user-022 F1 is
visible in the audit trail rather than only in the report).

    python scripts/export_phase4_test_en_audit.py
"""

from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402

HEDGE = re.compile(r"though|never|omit|implied|not explicitly|without|only says|partial|"
                   r"weak|in substance|arguabl|lenient|hedge|despite", re.I)


def main() -> int:
    rows = [json.loads(line) for line in open(os.path.join(L.OUT_DIR, "ADJUDICATION.jsonl"),
                                              encoding="utf-8")]
    facts = [r for r in rows if r["record_type"] == "fact"]
    missed = [r for r in facts if r["verdict"] == "missed"]
    passed = [r for r in facts if r["verdict"] == "answered"]
    flagged = [r for r in passed if HEDGE.search(r.get("review_reason") or "")]

    with open(os.path.join(L.OUT_DIR, "AUDIT_MISSED_FACTS.txt"), "w",
              encoding="utf-8", newline="\n") as fh:
        for r in missed:
            fh.write(f"{r['query_id']} {r['fact_id']} [{r['error']}] "
                     f"in_prompt={r['support_in_prompt']} rank={r['repo_rank']} "
                     f"kind={r['kind']}\n")
            fh.write(f"  asks: {r['asks']}\n")
            fh.write(f"  expressed={r['expressed']} cites={r['cited_numbers']} "
                     f"trunc_suspect={r['truncation_suspect']}\n")
            fh.write(f"  reason: {r['review_reason']}\n")
            if r["answer_sentence"]:
                fh.write(f"  sent: {r['answer_sentence'][:400]}\n")
            fh.write("\n")

    with open(os.path.join(L.OUT_DIR, "AUDIT_LENIENT_PASSES.txt"), "w",
              encoding="utf-8", newline="\n") as fh:
        for r in flagged:
            fh.write(f"{r['query_id']} {r['fact_id']} kind={r['kind']} "
                     f"in_prompt={r['support_in_prompt']} cites={r['cited_numbers']}\n")
            fh.write(f"  asks: {r['asks']}\n")
            fh.write(f"  reason: {r['review_reason']}\n")
            fh.write(f"  sent: {(r['answer_sentence'] or '')[:300]}\n")
            fh.write(f"  excerpt: {(r['cited_excerpt'] or '')[:240]}\n\n")

    print(json.dumps({"missed": len(missed), "answered": len(passed),
                      "lenient_flagged": len(flagged)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
