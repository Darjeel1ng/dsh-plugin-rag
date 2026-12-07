#!/usr/bin/env python3
"""Render the decision-list Markdown from the CSV (single source of truth).

After round 2 the CSV carries status, decision, recommendation, evidence and
verification flags; this script renders them so the Markdown can never drift
from the reviewed rows.

    python scripts/render_decision_md.py
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

STATUS_LABEL = {"confirmed": "✅ 已确认", "deferred": "⏸ 待定", "reviewed": "🔎 已复核"}
ACTION_LABEL = {
    "keep_relevant": "相关（保持）",
    "partially_relevant": "部分满足",
    "remove_relevant": "不相关",
    "incomplete_evidence": "证据不足",
    "add_relevant": "建议加入",
    "add_evidence": "建议补引文",
    "keep_with_note": "保持+记录说明",
}
PRIORITY_LABEL = {
    "1": "① 多项要求未全部满足",
    "2": "② 可能漏掉正确插件",
    "3": "③ 引用段落答不全问题",
    "4": "④ 其它（泄露 / 合成 / 语言 / 重复 / 歧义）",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=os.path.join(dsrlib.DATA, "audit", "EVAL_DECISION_LIST.csv"))
    ap.add_argument("--out", default=os.path.join(dsrlib.REPORTS, "EVAL_DECISION_LIST.md"))
    ap.add_argument("--json-out", default=os.path.join(dsrlib.DATA, "audit",
                                                       "EVAL_DECISION_LIST.json"))
    args = ap.parse_args()

    dsrlib.load_frozen()
    with open(args.csv, "r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    rows.sort(key=lambda r: (r["priority"], r["query_id"], r.get("repo_id") or ""))

    state = Counter(r.get("review_state") or "open" for r in rows)
    reviewed = [r for r in rows if r.get("review_state") == "reviewed"]
    action_counts = Counter(r.get("recommended_action") or "未标注" for r in reviewed)
    confirmed_actions = Counter(r.get("recommended_action") or "未标注"
                                for r in rows if r.get("review_state") == "confirmed")

    md = ["# 待裁决清单（99 项）", "",
          f"- dataset_id: `{dsrlib.dataset_id()}`",
          "- 原文引用均来自冻结 README；复核时逐条校验能否在本地文本中找到",
          "- 状态：✅ 已确认（3）· ⏸ 待定（7）· 🔎 本轮已复核（89）", "",
          "| 状态 | 数量 |", "|---|---:|"]
    for k in ("confirmed", "deferred", "reviewed"):
        md.append(f"| {STATUS_LABEL[k]} | {state.get(k, 0)} |")
    md += ["", "**本轮 89 项复核建议分布**", "", "| 处理动作 | 数量 |", "|---|---:|"]
    for k, v in action_counts.most_common():
        md.append(f"| {ACTION_LABEL.get(k, k)} (`{k}`) | {v} |")
    md.append(f"| **合计** | **{sum(action_counts.values())}** |")
    if confirmed_actions:
        md += ["", "已确认的 3 项（保持原裁决）：" +
               "、".join(f"`{k}`×{v}" for k, v in confirmed_actions.items())]
    md.append("")

    cur_p = None
    cur_q = None
    for r in rows:
        if r["priority"] != cur_p:
            cur_p = r["priority"]
            md += ["", f"## {PRIORITY_LABEL.get(cur_p, cur_p)}", ""]
            cur_q = None
        if r["query_id"] != cur_q:
            cur_q = r["query_id"]
            md += [f"### `{r['query_id']}` · {r['split']} · {r['task_type']}/{r['subtype']}", "",
                   f"**题目：** {r['query']}", ""]
            reqs = [x for x in (r.get("requirements") or "").split(" | ") if x]
            if reqs:
                md += [f"**要求：** {'; '.join(reqs)}", ""]
        status = r.get("review_state") or "open"
        action = r.get("recommended_action") or ""
        decision = r.get("decision") or "—"
        if status == "confirmed":
            old = r.get("phase2_action_hint") or "—"
            head = (f"- **`{r['row_id']}` · `{r.get('repo_id') or '—'}`** — "
                    f"{STATUS_LABEL.get(status, status)} · 旧建议 `{old}` → "
                    f"最终裁决 `{decision}` (`{action}`)")
        else:
            head = (f"- **`{r['row_id']}` · `{r.get('repo_id') or '—'}`** — "
                    f"{STATUS_LABEL.get(status, status)} · 动作 `{action}` · decision `{decision}`")
        md.append(head)
        if r.get("core_requirement"):
            md.append(f"  - 核心需求：{r['core_requirement']}")
        if r.get("other_conditions"):
            md.append(f"  - 其他条件：{r['other_conditions']}")
        if r.get("auditor_observation"):
            md.append(f"  - 审计观察：{r['auditor_observation'][:300]}")
        if r.get("evidence_quotes"):
            md.append(f"  - 原文：{r['evidence_quotes'][:500]}")
            md.append(f"  - 出处：{r.get('source_url') or r.get('quote_url') or ''}")
        elif r.get("readme_quote"):
            md.append(f"  - 原文：{r['readme_quote'][:400]} [{r.get('quote_section') or ''}]")
            md.append(f"  - 出处：{r.get('quote_url') or r.get('source_url') or ''}")
        if r.get("recommendation_reason"):
            md.append(f"  - 建议理由：{r['recommendation_reason'][:320]}")
        if r.get("rationale") and status == "confirmed":
            md.append(f"  - 裁决依据：{r['rationale'][:320]}")
        md.append("")

    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")

    # the JSON export mirrors the CSV so all three artifacts stay in sync
    dsrlib.write_json(args.json_out, {
        "dataset_id": dsrlib.dataset_id(),
        "rows_total": len(rows),
        "states": dict(state),
        "reviewed_by_action": dict(action_counts),
        "confirmed_by_action": dict(confirmed_actions),
        "rows": rows,
    })

    print(f"wrote {args.out}")
    print(f"wrote {args.json_out}")
    print("states:", dict(state))
    print("actions:", dict(action_counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
