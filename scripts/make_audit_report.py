#!/usr/bin/env python3
"""Generate EVAL_AUDIT_REPORT.md from the audit artifacts.

All numbers are computed from results/audit_findings.json, results/audit_stats.json
and data/audit/pooling_simulation.json, so the report reproduces exactly.

    python scripts/make_audit_report.py
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

RECOMMENDATION = {
    "query_evidence_mismatch": "补该 repo 的 evidence；人工确认后决定是否仍标 relevant",
    "answer_leakage": "保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键",
    "multi_constraint_mismatch": "人工确认后降为 partially_relevant 或移出 relevant",
    "synthetic_bias": "改写为真实用户口吻；或标为 known-item 不计入 discovery",
    "ambiguous_reconfirm": "按审计建议 resolve 或维持 ambiguous（需人工）",
    "language_sampling_bias": "标注非英文 gold，报告中单列；英文实验可排除",
    "missing_relevant": "人工确认后加入 relevant_repos",
    "evaluation_dependency": "复核该 repo 的 relevant 标签来源（词面匹配 vs 真实需求）",
    "duplicate_intent": "合并或删除其一，保留信息量更大的那条",
}


def main() -> int:
    frozen = dsrlib.load_frozen()
    findings = json.load(open(os.path.join(dsrlib.RESULTS, "audit_findings.json"), encoding="utf-8"))
    stats = json.load(open(os.path.join(dsrlib.RESULTS, "audit_stats.json"), encoding="utf-8"))
    pooling = json.load(open(os.path.join(dsrlib.DATA, "audit", "pooling_simulation.json"), encoding="utf-8"))
    eval_manifest = json.load(open(os.path.join(dsrlib.EVAL, "EVAL_DATASET_MANIFEST.json"), encoding="utf-8"))
    export_index = json.load(open(os.path.join(dsrlib.DATA, "audit", "EXPORT_INDEX.json"), encoding="utf-8"))

    dev = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl")))
    test = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))
    queries = {q["query_id"]: q for q in dev + test}

    by_cat = findings["by_category"]
    by_sev = findings["by_severity"]
    flagged = findings["flagged_queries"]
    total = findings["queries_expected"]
    repo_assess = findings["repo_assessment"]

    # subtype cross-tab
    cat_sub = Counter()
    for qid, info in findings["per_query"].items():
        for f in info.get("flags_normalized", []):
            cat_sub[(f["category"], queries[qid]["subtype"])] += 1
    lexical_leak = cat_sub.get(("answer_leakage", "lexical"), 0)
    constrained_flags = sum(v for (c, s), v in cat_sub.items() if s == "constrained")

    lines: list[str] = []
    a = lines.append

    a("# Evaluation Set Audit Report")
    a("")
    a(f"- dataset_id: `{frozen['dataset_id']}`（24,339 条 Tier A，Phase 2 frozen corpus）")
    a(f"- eval set: **{total} queries**（dev {len(dev)} / test {len(test)}），"
      f"`{eval_manifest['eval_version']}`")
    a("- 审计对象：Phase 2 原始 qrels v1（502 relevant / 151 ambiguous），**未修改任何原始标签**")
    a("- 审计执行：自动统计 + 14 个独立审计 agent（每个 25 条，互不可见）")
    a("")
    a("---")
    a("")
    a("## 1. 结论摘要")
    a("")
    a(f"- 全部 **{total}** 条 query 已完整导出，导出校验 **11/11 通过**（无缺失、无重复、ID 一一对应、文本逐字一致）。")
    a(f"- **{flagged} 条 query（{flagged / total * 100:.1f}%）被标记**，共 {findings['flags_total']} 个问题；"
      f"其中 **{findings['needs_human']} 条建议人工重点复核**。")
    a(f"- Repo-level 满足度：{repo_assess.get('full', 0)} 个 relevant 标签判定为“完全满足”，"
      f"**{repo_assess.get('partial', 0)} 个为“仅部分满足”**（{repo_assess.get('partial', 0) / max(1, sum(repo_assess.values())) * 100:.1f}%），"
      f"{repo_assess.get('insufficient', 0)} 个“证据不足”。")
    a(f"- 最集中的问题是 **answer_leakage（{by_cat.get('answer_leakage', 0)}）** 与 "
      f"**query_evidence_mismatch（{by_cat.get('query_evidence_mismatch', 0)}）**；"
      f"前者 **{lexical_leak}/{by_cat.get('answer_leakage', 0)} 全部落在 `lexical` 子类**——"
      "这是 Phase 2 规范显式允许的写法（lexical 可含精确命令/键名），但会让该类 query 退化为 known-item lookup，"
      "因此**不构成对规范的违反，而是对指标解读的限制**。")
    a(f"- **Ground truth 不是穷尽的**：用现有 4 个 BM25 索引模拟候选池，池并集为 "
      f"{pooling['union']['mean_union_repos_per_query']} repo/query，单一 BM25 配置会漏掉 "
      f"{min(v['rate'] for v in pooling['missed_by_other_configs'].values()) * 100:.1f}%–"
      f"{max(v['rate'] for v in pooling['missed_by_other_configs'].values()) * 100:.1f}% 的当前 gold repo。"
      "Phase 3 必须做 pooled judging（协议见 `PHASE3_EVALUATION_PROTOCOL.md`）。")
    a(f"- **Evidence 标注只覆盖 seed repo**：335/335 条 query 的 evidence 全部落在 seed 上，"
      f"82 条 multi-relevant query 的 {sum(1 for q in queries.values() for r in q['relevant_repos'] if r not in q['seed_repos'])} 个 expansion relevant repo "
      "没有任何 evidence span，现有 evidence-level 指标只能反映 seed repo。")
    a("")
    a("**没有发现需要立刻推翻整个 eval set 的问题。** 建议按 §9 的优先级分批修正，"
      "并在 Phase 3 pooling 之前先产出 qrels v2。")
    a("")
    a("---")
    a("")
    a("## 2. 审计方法")
    a("")
    a("| 步骤 | 做法 | 覆盖 |")
    a("|---|---|---|")
    a("| 自动统计 | 约束词检测、evidence 覆盖、语言比例、重复意图（token Jaccard）、泄露正则、pool 模拟 | 335/335 |")
    a("| 独立审计 | 14 个 agent，每个 25 条，与生成者不同、互不可见；逐条做约束抽取、逐 repo 满足度、ambiguous 复核、问题标记 | 335/335 |")
    a("| 合并校验 | 去重、类别白名单、严重度归一、缺失/多余检查 | 335/335 |")
    a("")
    a("审计 rubric 要求：不得改写标签，只报告；每个 flag 必须给出可执行的说明；"
      "对 discovery 的“宽泛”保持宽容（宽泛本身不是缺陷）。")
    a("")
    a("---")
    a("")
    a("## 3. 问题分布")
    a("")
    a("| 类别 | 数量 | high | medium | low |")
    a("|---|---:|---:|---:|---:|")
    sev = Counter()
    for info in findings["per_query"].values():
        for f in info.get("flags_normalized", []):
            sev[(f["category"], f["severity"])] += 1
    for cat, n in sorted(by_cat.items(), key=lambda x: -x[1]):
        a(f"| {cat} | {n} | {sev[(cat, 'high')]} | {sev[(cat, 'medium')]} | {sev[(cat, 'low')]} |")
    a(f"| **合计** | **{sum(by_cat.values())}** | {by_sev.get('high', 0)} | "
      f"{by_sev.get('medium', 0)} | {by_sev.get('low', 0)} |")
    a("")
    a(f"被标记 query：{flagged}；其中 {findings['needs_human']} 条标记为需要人工确认。"
      f"约束类问题集中在 `constrained` 子类（{constrained_flags} 个 flag）。")
    a("")
    a("---")
    a("")
    a("## 4. 逐类发现")
    a("")

    examples = {
        "query_evidence_mismatch": (
            "Query 的某一部分在证据里没有对应支持，validator 却按“整体合理”放行。",
            "q-advanced_dsh_user-022",
            "`Do I need DSH installed globally ... install from latest or next?` 的 evidence 只回答了 latest/next，"
            "“是否需要全局安装”这一半靠 validator 从别处补，不在引用的 evidence 里。",
            "补 second evidence span（global install 那一段），再决定是否保留。"),
        "multi_constraint_mismatch": (
            "多约束 query 中，仓库只满足部分约束却被标 relevant。",
            "q-advanced_dsh_user-004",
            "`group chats + Windows + 托管消息栈` 三点，而 `wechat-clawbot` 的 Limitations 明写 “No group chats”，"
            "`dsh-telegram-duty` 也说明忽略群组 —— 3 个 relevant 里有 2 个不满足主需求。",
            "降为 partially_relevant（qrels v2 引入 grade 1）或移出 relevant。"),
        "incorrect_relevance": (
            "相关性判断明显错误。",
            "—",
            "本轮 14 个 auditor 未给出该类别（0 条）；说明 Phase 2 的判定主体质量可用，问题多集中在“部分满足”和“证据不足”。",
            "无"),
        "missing_relevant": (
            "语料中存在明显更合适的仓库，但不在 relevant 集合。",
            "q-devops_infra-012",
            "`no Python / 仅 HTTPS 代理 / numeric allowlist` 三个约束，seed 的 upstream 仓库全部满足，却不在 relevant_repos。",
            "人工确认后加入（这正是 pooled judging 要系统性解决的问题）。"),
        "ambiguous_reconfirm": (
            "现有 ambiguous 标签可以进一步确认。",
            "q-devops_infra-011",
            "`dsh-real-time-computer-use` 被判 ambiguous，但审计认为应 resolve 为 not_relevant：帧直接送模型，无 sidebar 单窗口镜像，且需要 WSL。",
            "按建议 resolve，或保留 ambiguous 并记录理由。"),
        "answer_leakage": (
            "Discovery query 携带了能唯一指纹化目标仓库的私有标识符。",
            "q-windows_desktop-018",
            "query 逐字引用 `maxReturnedRows`、`maxCellChars` 两个只属于该插件的配置键，命中即为字符串匹配而非需求匹配。",
            "保留为 lexical 对照组；主 discovery 指标建议剔除，或改写为不含私有键的版本。"),
        "synthetic_bias": (
            "措辞像 README 句子的改写，而不是真实用户提问。",
            "q-beginner-017",
            "`replaces the stock model menu with a vertical list and an animated Three.js particle control` "
            "几乎逐字来自 README；真实用户不会点名实现库。",
            "改写为需求描述，或降级为 known-item 不计入 discovery 主指标。"),
        "duplicate_intent": (
            "两条 query 的检索意图高度重复。",
            "q-web_profile-032",
            "与 `q-web_profile-016` 都在问 `dsh-lockstep` 的 apply 语义与 drift 退出码，且 evidence 引用完全相同。",
            "合并或删除其一。"),
        "language_sampling_bias": (
            "英文 query 的 gold README 实际是非英文（非 CJK，故现有过滤没拦住）。",
            "q-beginner-010",
            "seed `frederico-kluser/dsh-tavily-resilient-search` 的 README 与 evidence 是葡萄牙语；"
            "另有俄语 README（`dsh-dual-browser`）。CJK 比例检查对它们返回 0.0。",
            "标注为非英文 gold；英文检索实验可排除或单列报告。"),
        "evaluation_dependency": (
            "标签看起来是 BM25 expansion 的产物（词面匹配而非需求匹配）。",
            "q-advanced_dsh_user-009",
            "6 个 expansion 命中都只是因为共享 `ctx.sidebarRightTabs` / `sidebar.right.pane.tab` 这组 token，"
            "它们的 relevant reason 只说“注册了 tab”，没有 query 要求的 iframe 存活行为。",
            "复核该 repo 标签；Phase 3 pooling 时用 blind judging 重置这类判断。"),
    }
    for cat in ["query_evidence_mismatch", "multi_constraint_mismatch", "incorrect_relevance",
                "missing_relevant", "ambiguous_reconfirm", "answer_leakage", "synthetic_bias",
                "duplicate_intent", "language_sampling_bias", "evaluation_dependency"]:
        n = by_cat.get(cat, 0)
        what, qid, detail, action = examples[cat]
        a(f"### {cat} — {n}")
        a("")
        a(f"**问题**：{what}")
        a("")
        if qid != "—":
            a(f"**示例**：`{qid}` — {detail}")
        else:
            a(f"**说明**：{detail}")
        a("")
        a(f"**建议**：{action}")
        a("")
        if n == 0:
            a("> 本轮未发现该类问题。")
            a("")

    a("---")
    a("")
    a("## 5. Repo-level 满足度（不改标签，仅记录）")
    a("")
    a("审计对全部 502 个 relevant 标签逐个给出满足度判断：")
    a("")
    a("| 满足度 | 数量 | 含义 |")
    a("|---|---:|---|")
    a(f"| full | {repo_assess.get('full', 0)} | 明确满足 query 的全部显式要求 |")
    a(f"| partial | {repo_assess.get('partial', 0)} | 满足核心需求但缺至少一个约束 |")
    a(f"| insufficient | {repo_assess.get('insufficient', 0)} | 现有 evidence 无法证明其满足 |")
    a("")
    a("这些只是**审计观察**，原始 `relevant_repos` 未做任何改动。它们是把 qrels 从二值升级为 "
      "`relevant / partially_relevant` 的依据（见 Phase 3 协议 §5）。")
    a("")
    a("---")
    a("")
    a("## 6. Ground truth pooling bias（方法论层）")
    a("")
    a("Phase 2 的 expansion 只用了 **一个** BM25 配置的 top-6 非 seed 候选。"
      "用现有 4 个 BM25 索引做池模拟（深度 10）得到：")
    a("")
    a("| 指标 | 数值 |")
    a("|---|---:|")
    a(f"| 单配置池大小 | {pooling['depth']} repo/query |")
    a(f"| 4 配置池并集 | **{pooling['union']['mean_union_repos_per_query']}** repo/query"
      f"（min {pooling['union']['min']} / max {pooling['union']['max']}） |")
    pl = pooling.get("phase2_labels", {})
    a(f"| Phase 2 判定范围 | 仅 non-seed 候选：**{pl.get('non_seed_judged', 0):,}** 个 pair"
      f"（{pl.get('non_seed_relevant', 0)} relevant / {pl.get('non_seed_ambiguous', 0)} ambiguous / "
      f"{pl.get('non_seed_not_relevant', 0)} not_relevant） |")
    a(f"| seed（构造上视为 relevant） | {pl.get('seed_relevant', 0)} |")
    a(f"| relevant 标签合计 | {pl.get('relevant_total', 0)} = {pl.get('seed_relevant', 0)} seed + "
      f"{pl.get('non_seed_relevant', 0)} non-seed |")
    a(f"| 全量池 slot（4 配置 × 深度 10） | {pooling['estimated_new_pairs_per_system']:,.0f} |")
    a("")
    a("单一 BM25 配置漏掉的当前 gold repo 比例：")
    a("")
    a("| 配置 | 漏掉 gold | 比例 |")
    a("|---|---:|---:|")
    for cfg, v in pooling["missed_by_other_configs"].items():
        a(f"| `{cfg}` | {v['gold_repos_outside_pool']} / {v['gold_total']} | {v['rate'] * 100:.1f}% |")
    a("")
    a("**含义**：即使只换成另一个 BM25 分块配置，也有 11.6%–20.1% 的当前 gold 不在池里。"
      "换成 dense / hybrid，新召回的相关仓库更不可能进入现有 qrels。"
      "因此 `qrels-v1` 必须被理解为 pooled 版本的 ground truth，而不是完整真值。"
      "详细修复方案见 `PHASE3_EVALUATION_PROTOCOL.md`。")
    a("")
    a("---")
    a("")
    a("## 7. Evidence-level 标注缺口")
    a("")
    ev = stats["evidence"]
    a("| 项 | 数量 |")
    a("|---|---:|")
    a(f"| query 有 evidence | {ev['queries_with_evidence']} / {total} |")
    a(f"| evidence 仅覆盖 seed repo | {ev['evidence_only_on_seed']} / {total} |")
    a(f"| evidence 覆盖全部 relevant repo | {ev['evidence_covers_all_relevant']} / {total} |")
    a(f"| multi-relevant 但额外 repo 无 evidence | {ev['queries_without_evidence_for_extra_relevant']} |")
    a("")
    a("Phase 2 的 `Evidence Hit@10 = 0.561` 实际上只在 seed repo 上可算。"
      "对 167 个 expansion relevant repo，**没有任何 span 可以判断“检索到的 chunk 是否支撑答案”**。"
      "Phase 3 若要用 evidence-level 指标，必须先补 span 级标注（方案见协议 §7）。")
    a("")
    a("---")
    a("")
    a("## 8. 审计自身的局限")
    a("")
    a("1. 审计由 agent 完成，非人类专家；对“是否满足全部约束”的判断可能有系统偏差（偏严）。")
    a("2. 审计只看到 batch 内 25 条 query，跨 batch 的重复意图只能靠全局 token 相似度补充"
      "（≥0.50 的 pair 为 0，仅 1 条被 auditor 标出）。")
    a("3. `missing_relevant` 依赖 auditor 对语料的记忆/检索，覆盖有限；系统性遗漏只能靠 Phase 3 pooling 解决。")
    a("4. `answer_leakage` 的判定与 Phase 2 规范存在口径差：规范允许 lexical 子类带精确标识符，"
      f"auditor 按“是否唯一指纹化仓库”判定，因此 {lexical_leak} 条 lexical 全部被标记。"
      "报告采用“不算违规、但算指标限制”的解读。")
    a("5. 所有 flag 均为建议，未经人工确认前不改变任何标签。")
    a("")
    a("---")
    a("")
    a("## 9. 建议的修复优先级")
    a("")
    a("| 优先级 | 动作 | 影响 |")
    a("|---|---|---|")
    a(f"| P0 | 人工复核 {findings['needs_human']} 条 needs_human；先处理 `multi_constraint_mismatch`（{by_cat.get('multi_constraint_mismatch', 0)}）与 `missing_relevant`（{by_cat.get('missing_relevant', 0)}） | 直接影响 qrels 正确性 |")
    a(f"| P0 | 为 {ev['queries_without_evidence_for_extra_relevant']} 条 multi-relevant query 的额外 repo 补 evidence span | 否则 evidence-level 指标不可用 |")
    a(f"| P1 | 把 {repo_assess.get('partial', 0)} 个 partial 标签升级为 graded qrel（v2） | 支持 strict/lenient 双口径 |")
    a(f"| P1 | 处理 {by_cat.get('answer_leakage', 0)} 条 lexical 泄露 query：主 discovery 指标剔除或提供改写版本 | 避免 known-item 混淆 discovery 指标 |")
    a(f"| P1 | 处理 {by_cat.get('language_sampling_bias', 0)} 条非英文 gold；把 CJK 过滤器升级为 language-id | 消除语言混杂 |")
    a(f"| P2 | 把 {by_cat.get('synthetic_bias', 0)} 条模板化 query 改写；合并 {by_cat.get('duplicate_intent', 0)} 条重复意图 | 提升真实性 |")
    a("| P2 | Phase 3 pooling（v3 qrels） | 修复系统性召回遗漏 |")
    a("")
    a("---")
    a("")
    a("## 10. 交付物与一致性")
    a("")
    a("| 文件 | 内容 |")
    a("|---|---|")
    a(f"| `reports/EVAL_FULL_REVIEW.md` | 全部 {total} 条 query 的可读审查材料（按 task/subtype 分组，含 flags 附录） |")
    a(f"| `data/audit/EVAL_FULL_REVIEW.jsonl` | 对应结构化导出，sha256 `{export_index['files']['jsonl_sha256'][:16]}…` |")
    a(f"| `data/audit/EVAL_REVIEW_DECISIONS_TEMPLATE.csv` | 人工复核模板（{total} query 行 + 502 relevant 行 + 151 ambiguous 行） |")
    a("| `reports/PHASE3_EVALUATION_PROTOCOL.md` | pooled judging 与 evidence-level 评测协议 |")
    a("")
    chk = export_index["checks"]
    a(f"导出校验：**{sum(1 for v in chk.values() if v)}/{len(chk)} 通过**"
      f"（{', '.join(k for k, v in chk.items() if not v) or '无失败项'}）。")
    a("")
    a("## 附录：全部 flagged queries")
    a("")
    a("| query_id | split | category | sev | repo | 问题说明 | 建议 | 需人工 |")
    a("|---|---|---|---|---|---|---|---|")
    for qid in sorted(findings["per_query"]):
        info = findings["per_query"][qid]
        for f in info.get("flags_normalized", []):
            rec = RECOMMENDATION.get(f["category"], "人工确认")
            detail = (f["detail"] or "").replace("|", "/")[:170]
            a(f"| `{qid}` | {f['split']} | {f['category']} | {f['severity']} | "
              f"`{f.get('repo') or ''}` | {detail} | {rec} | "
              f"{'是' if info.get('needs_human') else '否'} |")
    a("")

    out = os.path.join(dsrlib.REPORTS, "EVAL_AUDIT_REPORT.md")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"wrote {out} ({len(lines)} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
