#!/usr/bin/env python3
"""Cross-check the Markdown report/README numbers against SCORES.json.

Guards the two errata:
* E1: discovery 100/168 = 59.52%, constrained 22/61 = 36.07% (not the stale
  101/168 / 23/61 that predate the q-devops_infra-011 override).
* E2: citation support 202/219 = 92.24%, citation_not_supporting 17,
  generation_error 12 (not 202/220 / 18 / 11).

The historical "before" values are allowed only inside the report's errata
subsection (§9.1); anywhere else they are a regression.

    python scripts/check_phase4_test_en_report_numbers.py
"""

from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402

REPORT = os.path.join(dsrlib.REPORTS, "PHASE4_TEST_EN_REPORT.md")
README = os.path.join(dsrlib.ROOT, "README.md")
OUT = os.path.join(L.OUT_DIR, "REPORT_NUMBER_CHECK.json")

STALE = ["101/168", "60.12", "23/61", "37.70", "202/220", "91.82", "18/220", "220/318",
         "0.6012", "0.3770"]


def errata_slice(text: str) -> tuple[str, str]:
    """Return (text_without_errata_subsection, errata_subsection)."""
    start = text.find("### 9.1 本版勘误")
    if start < 0:
        return text, ""
    end = text.find("\n## 10.", start)
    if end < 0:
        end = len(text)
    return text[:start] + text[end:], text[start:end]


def main() -> int:
    scores = json.load(open(os.path.join(L.OUT_DIR, "SCORES.json"), encoding="utf-8"))
    report = open(REPORT, encoding="utf-8").read()
    readme = open(README, encoding="utf-8").read()
    report_body, report_errata = errata_slice(report)

    disco = scores["categories"]["plugin_discovery"]
    docqa = scores["categories"]["documentation_qa"]
    facts = scores["facts"]
    errs = scores["error_attribution"]
    pq = scores["per_question"]
    derived = {
        "macro": f"{scores['macro_f_ans']:.4f}",
        "micro": f"{scores['micro']['answered']}/{scores['micro']['required']}",
        "discovery": f"{disco['facts_answered']}/{disco['facts_required']} = "
                     f"{disco['micro_f_ans']:.4f}",
        "docqa": f"{docqa['facts_answered']}/{docqa['facts_required']} = "
                 f"{docqa['micro_f_ans']:.4f}",
        "citation": f"{facts['citation_supported_among_expressed']}/"
                    f"{facts['expressed']}",
        "citation_rate": f"{facts['citation_support_rate'] * 100:.2f}%",
        "citation_not_supporting": errs["citation_not_supporting"],
        "generation_error": errs["generation_error"],
        "perfect": sum(1 for p in pq if p["f_ans"] == 1.0),
        "partial": sum(1 for p in pq if 0 < p["f_ans"] < 1.0),
        "zero": sum(1 for p in pq if p["f_ans"] == 0.0),
    }
    constrained = scores["subtypes"]["plugin_discovery/constrained"]

    required_report = {
        "macro": derived["macro"],
        "discovery_micro": "100/168 = 0.5952",
        "docqa_micro": "102/150 = 0.6800",
        "citation": "202/219 = 92.24%",
        "expressed_share": "219/318 = 68.9%",
        "constrained": f"22/61 | **{constrained['micro_f_ans']:.4f}**",
        "citation_not_supporting": "`citation_not_supporting` | **17**",
        "generation_error": "`generation_error` | **12**",
        "micro": "202/318",
        "per_question": "**92 题**；零分：**40 题**；部分：**32 题**",
        "zero_groups": "29 / 2 / 2 / 7",
        "closed": "已收尾（closed）",
        "errata_e1": "100/168 = 59.52%",
        "errata_e2": "202/219 = 92.24%",
    }
    required_readme = {
        "macro": "0.6575",
        "micro": "202/318",
        "discovery": "100/168 = 59.52%",
        "constrained": "22/61 = 36.07%",
        "docqa": "102/150 = 68.00%",
        "citation": "202/219 = 92.24%",
        "closed": "已收尾（closed）",
        "acceptance": "36/36",
    }
    missing_report = [k for k, v in required_report.items() if v not in report]
    missing_readme = [k for k, v in required_readme.items() if v not in readme]
    stale_report_body = [s for s in STALE if s in report_body]
    stale_readme = [s for s in STALE if s in readme]
    # the errata subsection must still document the before-values
    errata_has_before = all(s in report_errata for s in
                            ["101/168", "23/61", "202/220", "220/318"])

    checks = {
        "scores_read": True,
        "report_exists": bool(report),
        "readme_exists": bool(readme),
        "report_contains_current_numbers": not missing_report,
        "readme_contains_current_numbers": not missing_readme,
        "report_body_has_no_stale_numbers": not stale_report_body,
        "readme_has_no_stale_numbers": not stale_readme,
        "errata_subsection_documents_before_values": errata_has_before,
        "macro_matches": derived["macro"] == "0.6575",
        "micro_matches": derived["micro"] == "202/318",
        "per_question_matches": [derived["perfect"], derived["partial"],
                                 derived["zero"]] == [92, 32, 40],
    }
    payload = {
        "checked_at": __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ",
                                                  __import__("time").gmtime()),
        "derived_from_scores": derived,
        "expected_report_strings": required_report,
        "expected_readme_strings": required_readme,
        "missing_in_report": missing_report,
        "missing_in_readme": missing_readme,
        "stale_in_report_body": stale_report_body,
        "stale_in_readme": stale_readme,
        "errata_documents_before_values": errata_has_before,
        "checks": checks,
        "all_ok": all(checks.values()),
    }
    dsrlib.write_json(OUT, payload)
    print(json.dumps({k: payload[k] for k in
                      ("derived_from_scores", "missing_in_report", "missing_in_readme",
                       "stale_in_report_body", "stale_in_readme", "all_ok")},
                     ensure_ascii=False, indent=1))
    return 0 if payload["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
