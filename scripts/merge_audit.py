#!/usr/bin/env python3
"""Merge independent audit judgments and produce the findings summary.

    python scripts/merge_audit.py

Validates that every one of the 335 queries received exactly one judgment,
normalises categories, and writes results/audit_findings.json.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

CATEGORIES = {
    "query_evidence_mismatch",
    "multi_constraint_mismatch",
    "incorrect_relevance",
    "missing_relevant",
    "ambiguous_reconfirm",
    "answer_leakage",
    "synthetic_bias",
    "duplicate_intent",
    "language_sampling_bias",
    "evaluation_dependency",
}
SEVERITIES = {"high", "medium", "low"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join(dsrlib.DATA, "audit", "judgments"))
    ap.add_argument("--out", default=os.path.join(dsrlib.RESULTS, "audit_findings.json"))
    args = ap.parse_args()

    dev = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl")))
    test = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))
    expected = {q["query_id"] for q in dev + test}

    judgments: dict[str, dict] = {}
    problems: list[str] = []
    files = sorted(f for f in os.listdir(args.dir) if f.startswith("batch_") and f.endswith(".jsonl"))
    for name in files:
        for line in open(os.path.join(args.dir, name), encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                j = json.loads(line)
            except json.JSONDecodeError:
                problems.append(f"{name}: malformed json line")
                continue
            qid = j.get("query_id")
            if qid in judgments:
                problems.append(f"duplicate judgment for {qid}")
                continue
            judgments[qid] = j

    missing = sorted(expected - set(judgments))
    extra = sorted(set(judgments) - expected)

    cat_counter: Counter = Counter()
    sev_counter: Counter = Counter()
    cat_by_split: Counter = Counter()
    needs_human = 0
    repo_assess: Counter = Counter()
    flagged_queries: dict[str, list[dict]] = defaultdict(list)

    split_of = {q["query_id"]: q.get("split") for q in dev + test}
    for qid, j in judgments.items():
        flags = []
        for f in j.get("flags") or []:
            cat = f.get("category")
            if cat not in CATEGORIES:
                problems.append(f"{qid}: unknown category {cat!r}")
                continue
            sev = f.get("severity") if f.get("severity") in SEVERITIES else "medium"
            item = {
                "query_id": qid,
                "split": split_of.get(qid),
                "category": cat,
                "severity": sev,
                "repo": f.get("repo"),
                "detail": (f.get("detail") or "")[:600],
                "evidence": (f.get("evidence_ref") or f.get("evidence") or "")[:400],
            }
            flags.append(item)
            cat_counter[cat] += 1
            sev_counter[sev] += 1
            cat_by_split[(cat, split_of.get(qid))] += 1
            flagged_queries[qid].append(item)
        if j.get("needs_human"):
            needs_human += 1
        for a in j.get("repo_assessment") or []:
            repo_assess[a.get("satisfaction", "unknown")] += 1
        judgments[qid]["flags_normalized"] = flags

    out = {
        "queries_expected": len(expected),
        "queries_judged": len(judgments),
        "missing": missing,
        "extra": extra,
        "problems": problems,
        "flagged_queries": len(flagged_queries),
        "needs_human": needs_human,
        "flags_total": sum(cat_counter.values()),
        "by_category": dict(cat_counter.most_common()),
        "by_severity": dict(sev_counter.most_common()),
        "by_category_split": {f"{c}|{s}": v for (c, s), v in sorted(cat_by_split.items())},
        "repo_assessment": dict(repo_assess.most_common()),
        "per_query": judgments,
        "flagged_index": flagged_queries,
    }
    dsrlib.write_json(args.out, out)

    print(f"judged {len(judgments)}/{len(expected)} queries; missing={len(missing)} extra={len(extra)}")
    print(f"flagged queries: {len(flagged_queries)}  flags: {sum(cat_counter.values())}  "
          f"needs_human: {needs_human}")
    for k, v in cat_counter.most_common():
        print(f"  {k:<28} {v}")
    if problems:
        print(f"problems: {problems[:5]}")
    return 0 if not missing and not extra else 2


if __name__ == "__main__":
    sys.exit(main())
