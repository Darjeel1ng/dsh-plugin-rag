#!/usr/bin/env python3
"""Record the first round of human decisions into the decision-list CSV.

The decisions below were given explicitly, with the evidence quoted from the
frozen README. Everything else in the CSV is left untouched, the original v1
evaluation set is not modified, and no qrels v2 is generated.

    python scripts/record_review_round1.py

Adds a ``review_state`` column (confirmed / deferred / open) so the state of
every row is explicit, and keeps the ``decision`` column compatible with
apply_review_decisions.py.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

# (query_id, repo) -> decision + rationale + the verbatim evidence relied on
DECISIONS = {
    ("q-advanced_dsh_user-004", "Alphainfix/wechat-clawbot"): {
        "decision": "incorrect_relevance",
        "rationale": ('群聊是本题核心要求；README Limitations 明确写 "No group chats."，'
                      '该仓库无法满足主需求，判定为不相关。'),
        "evidence": "No group chats.",
    },
    ("q-advanced_dsh_user-004", "luzhengyangtx/dsh-telegram-duty"): {
        "decision": "incorrect_relevance",
        "rationale": ('群聊是本题核心要求；README FAQ 直接回答 '
                      '"Will the bot answer messages in groups? No — the whitelist only serves '
                      'your own chat id; everything else is logged and ignored."，判定为不相关。'),
        "evidence": ("Will the bot answer messages in groups? No — the whitelist only serves "
                     "your own chat id; everything else is logged and ignored."),
    },
    ("q-beginner-004", "czNail/Stellane"): {
        "decision": "accept",
        "rationale": ("README 开头即覆盖 Postgres、普通聊天、理解表关系，并说明可借 "
                      "Neon 或 Stello 在独立分支尝试修改且保持源数据不变；保留相关。"),
        "evidence": ("Stellane is a DeepSeek Harness plugin for asking questions and testing "
                     "ideas in ordinary chat. / **A Postgres connection is enough to start.** "
                     "Analysis and memory do not require Docker, Stello or a Neon API key. / "
                     "With Neon branching or Stello, the Agent can try alternative changes on "
                     "separate database branches, compare their results and keep the source "
                     "unchanged through Stellane."),
    },
}

# rows the reviewer explicitly parked for a later round
DEFERRED = {
    ("q-advanced_dsh_user-009", "ApeInCodeMountain/llm-wiki-sidebar"),
    ("q-advanced_dsh_user-009", "SyaJask/dsh-2sidebar"),
    ("q-advanced_dsh_user-009", "Wilyte/dsh-codegraph-search"),
    ("q-advanced_dsh_user-009", "ice-ai-lab/dsh-plugin-pi-ui"),
    ("q-advanced_dsh_user-009", "jimorsm/dsh-browser-view"),
    ("q-advanced_dsh_user-009", "wyzh0117/dsh-notebook"),
    ("q-beginner-014", "0xRabit/dsh-crypto-portfolio"),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=os.path.join(dsrlib.DATA, "audit", "EVAL_DECISION_LIST.csv"))
    args = ap.parse_args()

    dsrlib.load_frozen()  # refuse to touch anything if the corpus moved

    with open(args.csv, "r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    fields = list(rows[0].keys())
    if "review_state" not in fields:
        fields.append("review_state")

    applied = 0
    deferred = 0
    for r in rows:
        key = (r["query_id"], r["repo_id"])
        r.setdefault("review_state", "")
        # a query can carry both a repo-level row and a query-level row for the same
        # seed repo; relevance decisions apply to the repo rows only
        is_repo_row = r.get("item_type") in ("repo", "missing_repo")
        if key in DECISIONS and is_repo_row:
            d = DECISIONS[key]
            r["decision"] = d["decision"]
            r["rationale"] = d["rationale"] + " | 依据原文: " + d["evidence"]
            r["review_state"] = "confirmed"
            applied += 1
        elif key in DEFERRED and is_repo_row:
            r["review_state"] = "deferred"
            if not r.get("rationale"):
                r["rationale"] = "待定：等待定点补证据后裁决。"
            deferred += 1

    tmp = args.csv + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    os.replace(tmp, args.csv)

    dsrlib.write_json(os.path.join(dsrlib.DATA, "audit", "REVIEW_ROUND1_RECORD.json"), {
        "dataset_id": dsrlib.dataset_id(),
        "csv": args.csv,
        "csv_sha256": dsrlib.sha256_file(args.csv),
        "confirmed": [{**{"query_id": q, "repo": r}, **v} for (q, r), v in DECISIONS.items()],
        "deferred": sorted([{"query_id": q, "repo": r} for q, r in DEFERRED],
                           key=lambda x: (x["query_id"], x["repo"])),
        "rows_confirmed": applied,
        "rows_deferred": deferred,
        "qrels_v2_generated": False,
        "note": "Original v1 eval set untouched; decisions recorded but not applied.",
    })

    print(f"confirmed rows : {applied}")
    print(f"deferred rows  : {deferred}")
    print(f"csv            : {args.csv}  sha256={dsrlib.sha256_file(args.csv)[:16]}")
    print("v2 generated   : no (waiting for the remaining decisions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
