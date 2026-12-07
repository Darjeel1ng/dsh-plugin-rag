#!/usr/bin/env python3
"""Generate the human-review CSV template.

One row per query (query-level decision) and one row per currently labelled
repository (repo-level decision), so a single query can carry several concrete
repository opinions.

Every row starts empty: nothing is pre-decided, and the template never modifies
the frozen labels.

    python scripts/make_review_template.py
    -> data/audit/EVAL_REVIEW_DECISIONS_TEMPLATE.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

DECISIONS = [
    "accept",
    "incorrect_relevance",
    "partially_relevant",
    "missing_relevant_repo",
    "incomplete_evidence",
    "query_formulation_problem",
    "ambiguous",
    "suggested_correction",
]

COLUMNS = [
    "review_id",
    "row_type",            # query | relevant_repo | ambiguous_repo
    "query_id",
    "split",
    "task_type",
    "subtype",
    "difficulty",
    "repo_id",
    "current_label",       # relevant | ambiguous | (blank for query rows)
    "current_origin",      # seed | expansion | (blank)
    "decision",            # one of DECISIONS, empty by default
    "suggested_action",    # keep | remove_relevant | add_relevant | rewrite_query | none
    "suggested_repo",      # owner/repo for add_relevant
    "suggested_query_text",
    "rationale",           # required whenever decision != accept
    "reviewer",
    "reviewed_at",         # ISO-8601
    "needs_second_review", # yes | no
    "status",              # open | resolved
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(dsrlib.DATA, "audit",
                                                  "EVAL_REVIEW_DECISIONS_TEMPLATE.csv"))
    ap.add_argument("--guide", default=os.path.join(dsrlib.DATA, "audit",
                                                    "EVAL_REVIEW_DECISIONS_VALUES.json"))
    args = ap.parse_args()

    dev = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl")))
    test = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))
    queries = sorted(dev + test, key=lambda r: r["query_id"])

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    n_rows = 0
    with open(args.out, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        for q in queries:
            base = {
                "query_id": q["query_id"],
                "split": q["split"],
                "task_type": q["task_type"],
                "subtype": q["subtype"],
                "difficulty": q.get("difficulty"),
                "decision": "",
                "suggested_action": "",
                "suggested_repo": "",
                "suggested_query_text": "",
                "rationale": "",
                "reviewer": "",
                "reviewed_at": "",
                "needs_second_review": "",
                "status": "open",
            }
            writer.writerow({**base, "review_id": f"{q['query_id']}::query",
                             "row_type": "query", "repo_id": "", "current_label": "",
                             "current_origin": ""})
            n_rows += 1
            for repo in q["relevant_repos"]:
                writer.writerow({**base, "review_id": f"{q['query_id']}::{repo}",
                                 "row_type": "relevant_repo", "repo_id": repo,
                                 "current_label": "relevant",
                                 "current_origin": "seed" if repo in q["seed_repos"] else "expansion"})
                n_rows += 1
            for repo in q.get("ambiguous_repos") or []:
                writer.writerow({**base, "review_id": f"{q['query_id']}::{repo}",
                                 "row_type": "ambiguous_repo", "repo_id": repo,
                                 "current_label": "ambiguous", "current_origin": "expansion"})
                n_rows += 1

    guide = {
        "decisions": DECISIONS,
        "suggested_action": ["keep", "remove_relevant", "add_relevant", "rewrite_query", "none"],
        "row_type": ["query", "relevant_repo", "ambiguous_repo"],
        "rules": [
            "row_type=query rows carry query-level judgements (formulation, missing repo, evidence).",
            "row_type=relevant_repo rows carry per-repository judgements.",
            "decision is empty by default; fill only rows you actually reviewed.",
            "partially_relevant moves the repo from relevant_repos to partially_relevant_repos (grade 1).",
            "rationale is mandatory for any decision other than accept.",
            "suggested_repo must be filled when suggested_action=add_relevant.",
            "never delete rows; add new rows for repositories not listed here.",
        ],
    }
    dsrlib.write_json(args.guide, guide)
    print(f"wrote {args.out} ({n_rows} rows, {len(queries)} queries)")
    print(f"wrote {args.guide}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
