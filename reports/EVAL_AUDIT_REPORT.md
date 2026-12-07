# Evaluation Set Audit Report

- dataset_id: `sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`（24,339 条 Tier A，Phase 2 frozen corpus）
- eval set: **335 queries**（dev 171 / test 164），`dsh-readme-eval/v1`
- 审计对象：Phase 2 原始 qrels v1（502 relevant / 151 ambiguous），**未修改任何原始标签**
- 审计执行：自动统计 + 14 个独立审计 agent（每个 25 条，互不可见）

---

## 1. 结论摘要

- 全部 **335** 条 query 已完整导出，导出校验 **11/11 通过**（无缺失、无重复、ID 一一对应、文本逐字一致）。
- **73 条 query（21.8%）被标记**，共 76 个问题；其中 **62 条建议人工重点复核**。
- Repo-level 满足度：446 个 relevant 标签判定为“完全满足”，**55 个为“仅部分满足”**（11.0%），1 个“证据不足”。
- 最集中的问题是 **answer_leakage（18）** 与 **query_evidence_mismatch（20）**；前者 **18/18 全部落在 `lexical` 子类**——这是 Phase 2 规范显式允许的写法（lexical 可含精确命令/键名），但会让该类 query 退化为 known-item lookup，因此**不构成对规范的违反，而是对指标解读的限制**。
- **Ground truth 不是穷尽的**：用现有 4 个 BM25 索引模拟候选池，池并集为 21.0 repo/query，单一 BM25 配置会漏掉 11.6%–20.1% 的当前 gold repo。Phase 3 必须做 pooled judging（协议见 `PHASE3_EVALUATION_PROTOCOL.md`）。
- **Evidence 标注只覆盖 seed repo**：335/335 条 query 的 evidence 全部落在 seed 上，82 条 multi-relevant query 的 167 个 expansion relevant repo 没有任何 evidence span，现有 evidence-level 指标只能反映 seed repo。

**没有发现需要立刻推翻整个 eval set 的问题。** 建议按 §9 的优先级分批修正，并在 Phase 3 pooling 之前先产出 qrels v2。

---

## 2. 审计方法

| 步骤 | 做法 | 覆盖 |
|---|---|---|
| 自动统计 | 约束词检测、evidence 覆盖、语言比例、重复意图（token Jaccard）、泄露正则、pool 模拟 | 335/335 |
| 独立审计 | 14 个 agent，每个 25 条，与生成者不同、互不可见；逐条做约束抽取、逐 repo 满足度、ambiguous 复核、问题标记 | 335/335 |
| 合并校验 | 去重、类别白名单、严重度归一、缺失/多余检查 | 335/335 |

审计 rubric 要求：不得改写标签，只报告；每个 flag 必须给出可执行的说明；对 discovery 的“宽泛”保持宽容（宽泛本身不是缺陷）。

---

## 3. 问题分布

| 类别 | 数量 | high | medium | low |
|---|---:|---:|---:|---:|
| query_evidence_mismatch | 20 | 0 | 17 | 3 |
| answer_leakage | 18 | 6 | 12 | 0 |
| multi_constraint_mismatch | 13 | 2 | 11 | 0 |
| synthetic_bias | 7 | 0 | 7 | 0 |
| ambiguous_reconfirm | 6 | 0 | 3 | 3 |
| language_sampling_bias | 5 | 0 | 1 | 4 |
| missing_relevant | 3 | 1 | 2 | 0 |
| evaluation_dependency | 3 | 1 | 2 | 0 |
| duplicate_intent | 1 | 0 | 1 | 0 |
| **合计** | **76** | 10 | 56 | 10 |

被标记 query：73；其中 62 条标记为需要人工确认。约束类问题集中在 `constrained` 子类（13 个 flag）。

---

## 4. 逐类发现

### query_evidence_mismatch — 20

**问题**：Query 的某一部分在证据里没有对应支持，validator 却按“整体合理”放行。

**示例**：`q-advanced_dsh_user-022` — `Do I need DSH installed globally ... install from latest or next?` 的 evidence 只回答了 latest/next，“是否需要全局安装”这一半靠 validator 从别处补，不在引用的 evidence 里。

**建议**：补 second evidence span（global install 那一段），再决定是否保留。

### multi_constraint_mismatch — 13

**问题**：多约束 query 中，仓库只满足部分约束却被标 relevant。

**示例**：`q-advanced_dsh_user-004` — `group chats + Windows + 托管消息栈` 三点，而 `wechat-clawbot` 的 Limitations 明写 “No group chats”，`dsh-telegram-duty` 也说明忽略群组 —— 3 个 relevant 里有 2 个不满足主需求。

**建议**：降为 partially_relevant（qrels v2 引入 grade 1）或移出 relevant。

### incorrect_relevance — 0

**问题**：相关性判断明显错误。

**说明**：本轮 14 个 auditor 未给出该类别（0 条）；说明 Phase 2 的判定主体质量可用，问题多集中在“部分满足”和“证据不足”。

**建议**：无

> 本轮未发现该类问题。

### missing_relevant — 3

**问题**：语料中存在明显更合适的仓库，但不在 relevant 集合。

**示例**：`q-devops_infra-012` — `no Python / 仅 HTTPS 代理 / numeric allowlist` 三个约束，seed 的 upstream 仓库全部满足，却不在 relevant_repos。

**建议**：人工确认后加入（这正是 pooled judging 要系统性解决的问题）。

### ambiguous_reconfirm — 6

**问题**：现有 ambiguous 标签可以进一步确认。

**示例**：`q-devops_infra-011` — `dsh-real-time-computer-use` 被判 ambiguous，但审计认为应 resolve 为 not_relevant：帧直接送模型，无 sidebar 单窗口镜像，且需要 WSL。

**建议**：按建议 resolve，或保留 ambiguous 并记录理由。

### answer_leakage — 18

**问题**：Discovery query 携带了能唯一指纹化目标仓库的私有标识符。

**示例**：`q-windows_desktop-018` — query 逐字引用 `maxReturnedRows`、`maxCellChars` 两个只属于该插件的配置键，命中即为字符串匹配而非需求匹配。

**建议**：保留为 lexical 对照组；主 discovery 指标建议剔除，或改写为不含私有键的版本。

### synthetic_bias — 7

**问题**：措辞像 README 句子的改写，而不是真实用户提问。

**示例**：`q-beginner-017` — `replaces the stock model menu with a vertical list and an animated Three.js particle control` 几乎逐字来自 README；真实用户不会点名实现库。

**建议**：改写为需求描述，或降级为 known-item 不计入 discovery 主指标。

### duplicate_intent — 1

**问题**：两条 query 的检索意图高度重复。

**示例**：`q-web_profile-032` — 与 `q-web_profile-016` 都在问 `dsh-lockstep` 的 apply 语义与 drift 退出码，且 evidence 引用完全相同。

**建议**：合并或删除其一。

### language_sampling_bias — 5

**问题**：英文 query 的 gold README 实际是非英文（非 CJK，故现有过滤没拦住）。

**示例**：`q-beginner-010` — seed `frederico-kluser/dsh-tavily-resilient-search` 的 README 与 evidence 是葡萄牙语；另有俄语 README（`dsh-dual-browser`）。CJK 比例检查对它们返回 0.0。

**建议**：标注为非英文 gold；英文检索实验可排除或单列报告。

### evaluation_dependency — 3

**问题**：标签看起来是 BM25 expansion 的产物（词面匹配而非需求匹配）。

**示例**：`q-advanced_dsh_user-009` — 6 个 expansion 命中都只是因为共享 `ctx.sidebarRightTabs` / `sidebar.right.pane.tab` 这组 token，它们的 relevant reason 只说“注册了 tab”，没有 query 要求的 iframe 存活行为。

**建议**：复核该 repo 标签；Phase 3 pooling 时用 blind judging 重置这类判断。

---

## 5. Repo-level 满足度（不改标签，仅记录）

审计对全部 502 个 relevant 标签逐个给出满足度判断：

| 满足度 | 数量 | 含义 |
|---|---:|---|
| full | 446 | 明确满足 query 的全部显式要求 |
| partial | 55 | 满足核心需求但缺至少一个约束 |
| insufficient | 1 | 现有 evidence 无法证明其满足 |

这些只是**审计观察**，原始 `relevant_repos` 未做任何改动。它们是把 qrels 从二值升级为 `relevant / partially_relevant` 的依据（见 Phase 3 协议 §5）。

---

## 6. Ground truth pooling bias（方法论层）

Phase 2 的 expansion 只用了 **一个** BM25 配置的 top-6 非 seed 候选。用现有 4 个 BM25 索引做池模拟（深度 10）得到：

| 指标 | 数值 |
|---|---:|
| 单配置池大小 | 10 repo/query |
| 4 配置池并集 | **21.0** repo/query（min 12 / max 30） |
| Phase 2 判定范围 | 仅 non-seed 候选：**1,128** 个 pair（167 relevant / 151 ambiguous / 810 not_relevant） |
| seed（构造上视为 relevant） | 335 |
| relevant 标签合计 | 502 = 335 seed + 167 non-seed |
| 全量池 slot（4 配置 × 深度 10） | 7,035 |

单一 BM25 配置漏掉的当前 gold repo 比例：

| 配置 | 漏掉 gold | 比例 |
|---|---:|---:|
| `fixed_w256_o64` | 101 / 502 | 20.1% |
| `fixed_w512_o64` | 91 / 502 | 18.1% |
| `md_cap512` | 58 / 502 | 11.6% |
| `md_cap1024` | 92 / 502 | 18.3% |

**含义**：即使只换成另一个 BM25 分块配置，也有 11.6%–20.1% 的当前 gold 不在池里。换成 dense / hybrid，新召回的相关仓库更不可能进入现有 qrels。因此 `qrels-v1` 必须被理解为 pooled 版本的 ground truth，而不是完整真值。详细修复方案见 `PHASE3_EVALUATION_PROTOCOL.md`。

---

## 7. Evidence-level 标注缺口

| 项 | 数量 |
|---|---:|
| query 有 evidence | 335 / 335 |
| evidence 仅覆盖 seed repo | 335 / 335 |
| evidence 覆盖全部 relevant repo | 253 / 335 |
| multi-relevant 但额外 repo 无 evidence | 82 |

Phase 2 的 `Evidence Hit@10 = 0.561` 实际上只在 seed repo 上可算。对 167 个 expansion relevant repo，**没有任何 span 可以判断“检索到的 chunk 是否支撑答案”**。Phase 3 若要用 evidence-level 指标，必须先补 span 级标注（方案见协议 §7）。

---

## 8. 审计自身的局限

1. 审计由 agent 完成，非人类专家；对“是否满足全部约束”的判断可能有系统偏差（偏严）。
2. 审计只看到 batch 内 25 条 query，跨 batch 的重复意图只能靠全局 token 相似度补充（≥0.50 的 pair 为 0，仅 1 条被 auditor 标出）。
3. `missing_relevant` 依赖 auditor 对语料的记忆/检索，覆盖有限；系统性遗漏只能靠 Phase 3 pooling 解决。
4. `answer_leakage` 的判定与 Phase 2 规范存在口径差：规范允许 lexical 子类带精确标识符，auditor 按“是否唯一指纹化仓库”判定，因此 18 条 lexical 全部被标记。报告采用“不算违规、但算指标限制”的解读。
5. 所有 flag 均为建议，未经人工确认前不改变任何标签。

---

## 9. 建议的修复优先级

| 优先级 | 动作 | 影响 |
|---|---|---|
| P0 | 人工复核 62 条 needs_human；先处理 `multi_constraint_mismatch`（13）与 `missing_relevant`（3） | 直接影响 qrels 正确性 |
| P0 | 为 82 条 multi-relevant query 的额外 repo 补 evidence span | 否则 evidence-level 指标不可用 |
| P1 | 把 55 个 partial 标签升级为 graded qrel（v2） | 支持 strict/lenient 双口径 |
| P1 | 处理 18 条 lexical 泄露 query：主 discovery 指标剔除或提供改写版本 | 避免 known-item 混淆 discovery 指标 |
| P1 | 处理 5 条非英文 gold；把 CJK 过滤器升级为 language-id | 消除语言混杂 |
| P2 | 把 7 条模板化 query 改写；合并 1 条重复意图 | 提升真实性 |
| P2 | Phase 3 pooling（v3 qrels） | 修复系统性召回遗漏 |

---

## 10. 交付物与一致性

| 文件 | 内容 |
|---|---|
| `reports/EVAL_FULL_REVIEW.md` | 全部 335 条 query 的可读审查材料（按 task/subtype 分组，含 flags 附录） |
| `data/audit/EVAL_FULL_REVIEW.jsonl` | 对应结构化导出，sha256 `517e1d2d10743ded…` |
| `data/audit/EVAL_REVIEW_DECISIONS_TEMPLATE.csv` | 人工复核模板（335 query 行 + 502 relevant 行 + 151 ambiguous 行） |
| `reports/PHASE3_EVALUATION_PROTOCOL.md` | pooled judging 与 evidence-level 评测协议 |

导出校验：**11/11 通过**（无失败项）。

## 附录：全部 flagged queries

| query_id | split | category | sev | repo | 问题说明 | 建议 | 需人工 |
|---|---|---|---|---|---|---|---|
| `q-advanced_dsh_user-002` | test | missing_relevant | medium | `lsnnn123/dsh-screenshot-win` | Query names no OS while the only relevant repo is macOS-only; this valid Windows plugin adds a composer camera button whose region shot lands as an attachment in the curr | 人工确认后加入 relevant_repos | 是 |
| `q-advanced_dsh_user-003` | test | query_evidence_mismatch | medium | `XIANGDEEN/dsh-sidebar-video-player` | Quoted line only confirms local video playback; it never shows the resolution or exact frame count that the query asks for and the validator asserts as telemetry. | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-advanced_dsh_user-004` | dev | multi_constraint_mismatch | high | `Alphainfix/wechat-clawbot` | Query asks group chats, yet wechat-clawbot's Limitations says 'No group chats' and dsh-telegram-duty's FAQ says it ignores groups; two of three relevant repos cannot do t | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-advanced_dsh_user-009` | dev | evaluation_dependency | high | `ApeInCodeMountain/llm-wiki-sidebar` | Six expansions match the exact ctx.sidebarRightTabs / sidebar.right.pane.tab tokens; their reasons show tab registration only, not the iframe surviving a tab switch. | 复核该 repo 的 relevant 标签来源（词面匹配 vs 真实需求） | 是 |
| `q-advanced_dsh_user-022` | test | query_evidence_mismatch | medium | `dsh-external/dsh-openpencil` | Quote answers only latest vs next; the global-install half of the query is unsupported by the excerpt, and the validator supplies 'globally or via pnpm dlx' from elsewher | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-beginner-004` | test | query_evidence_mismatch | medium | `czNail/Stellane` | Query hinges on Postgres and branch experiments that keep real data untouched; the excerpt cuts the intro before the 'Neon branching or Stello ... separate database branc | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-beginner-010` | dev | language_sampling_bias | low | `frederico-kluser/dsh-tavily-resilient-search` | Seed README and its only quoted evidence are Portuguese while the query is English; auto-signals report seed_cjk_ratio 0.0, so the CJK-only check cannot see the mismatch. | 标注非英文 gold，报告中单列；英文实验可排除 | 是 |
| `q-beginner-014` | dev | query_evidence_mismatch | medium | `0xRabit/dsh-crypto-portfolio` | Query asks for self-hosting with on-chain plus exchange holdings in one dashboard; the only quoted excerpt is a privacy note that no keys, wallets or balances are committ | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-beginner-016` | dev | answer_leakage | high | `cxykyw/dsh-web-search-tavily` | Discovery query hands over the target row's exact option vocabulary (web.searchProvider, apiKeyEnv, baseURL, searchDepth), leaving only a lexical match to the Tavily prov | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-beginner-017` | dev | synthetic_bias | medium | `jiaoTaiLang404/dsh-model-ocean-selector` | Phrasing lifts the README's own description ('replaces the stock model menu with a vertical list and an animated Three.js particle control'); a beginner would not name an | 改写为真实用户口吻；或标为 known-item 不计入 discovery | 是 |
| `q-beginner-020` | test | synthetic_bias | medium | `sa998aaron/better-LVGL-for-dsh` | Query paraphrases the README title and Why paragraph ('offline', 'pins the agent to v8.4', the v9/v8 API pair), so discovery reads as a known-item search for one README. | 改写为真实用户口吻；或标为 known-item 不计入 discovery | 是 |
| `q-beginner-022` | dev | query_evidence_mismatch | low | `Vme18000yuan/dsh-plugin-cyber` | Primary ask is what goes in the scope block, but the quote ends at the patch-file intro and jumps to allowPrivate; the domains/cidrs fields are not in the evidence. | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 否 |
| `q-beginner-023` | dev | language_sampling_bias | low | `SiliconSailor/dsh-dual-browser` | Gold evidence is Russian only for an English query; the sentence that answers 'does it persist' exists only in Russian, and the CJK-ratio signal stays at 0.0. | 标注非英文 gold，报告中单列；英文实验可排除 | 否 |
| `q-beginner-034` | dev | language_sampling_bias | low | `frederico-kluser/dsh-tavily-resilient-search` | English query, Portuguese config table: both answers (round-robin rotation, default when the model does not choose) exist only in Portuguese, with CJK ratio 0.0. | 标注非英文 gold，报告中单列；英文实验可排除 | 否 |
| `q-devops_infra-001` | dev | multi_constraint_mismatch | medium | `Athosoo/dsh-git-graph-sidebar` | Labeled relevant, yet its composer chip hides on active sessions, the status data lives in a sidebar tab, and the commit card copies the SHA instead of opening the remote | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-devops_infra-010` | test | query_evidence_mismatch | low | `ddtcorex/dsh-maestro-core` | Quoted evidence is the Telegram env template line from the systemd section; it shows a unit exists but not the crash polling, restart or mid-turn resume the query asks ab | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 否 |
| `q-devops_infra-011` | test | ambiguous_reconfirm | medium | `1azybug/dsh-real-time-computer-use` | Resolve to not_relevant: frames go to the model as desktop tiles, there is no sidebar panel or single-window mirror, and it needs DSH in WSL rather than a Windows-only bo | 按审计建议 resolve 或维持 ambiguous（需人工） | 是 |
| `q-devops_infra-012` | dev | missing_relevant | medium | `hi-wenw/dsh-telegram-channel` | Seed's upstream (tier A in corpus): 'No Python required', numeric allowlist 'empty = nobody', HTTP(S)_PROXY, /sessions attach - fits all four constraints but is absent fr | 人工确认后加入 relevant_repos | 是 |
| `q-devops_infra-014` | dev | synthetic_bias | medium | `` | Reads as the README install paragraph reworded ('git spec', 'bundles committed and self-contained', 'harness seam resolved externally through the host') rather than a use | 改写为真实用户口吻；或标为 known-item 不计入 discovery | 是 |
| `q-devops_infra-014` | dev | ambiguous_reconfirm | low | `Shadoso-w/dsh-cli-mode` | Resolve to not_relevant: a web-composer shell escape with no TUI surface; only the git-install and no-build constraints match. | 按审计建议 resolve 或维持 ambiguous（需人工） | 是 |
| `q-devops_infra-023` | test | language_sampling_bias | medium | `pimili-app/dsh-jira` | English query answered only by a French README: the config table and the hot-reload sentence are French, and the pipeline's CJK-only ratio check (0.0) cannot catch it. | 标注非英文 gold，报告中单列；英文实验可排除 | 是 |
| `q-plugin_developer-002` | test | multi_constraint_mismatch | medium | `Timur-Ziyangareev/find-in-chat` | Labeled relevant although the query requires the usual shortcut to open the find bar; the README states it deliberately has no global keyboard shortcut. | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-plugin_developer-006` | dev | missing_relevant | high | `MikotoMyWife/dsh-mcp-loader` | Corpus repo absent from relevant_repos: one loader tool per MCP server (mcp_<server> plus a per-server description) and real schemas enter context only after the loader i | 人工确认后加入 relevant_repos | 是 |
| `q-plugin_developer-011` | dev | multi_constraint_mismatch | medium | `Iroul1212/DSH-Computer-Use` | Windows + approval met, but a click-through overlay + Esc switch is not a cancellable takeover mask, and the low-integrity-workspace case is unaddressed - the gaps that k | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-plugin_developer-016` | test | answer_leakage | medium | `` | Discovery query names four private mem_* tools plus the keepDays key and the exact /mem tidy and /mem export --force behaviour, so the target plugin is identifiable witho | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 否 |
| `q-plugin_developer-017` | test | answer_leakage | high | `` | Private config keys (blur/surfaceOpacity/panelOpacity) plus unique demo assets reimu.jpg and marisa.jpg, and 'config.json is created on first start' lifted verbatim: a RE | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 否 |
| `q-plugin_developer-018` | dev | synthetic_bias | medium | `` | Control list is the README row verbatim ('Alt+M replays the opening. During animation, Esc, Enter, q or click exits') plus the options table - copied documentation, not a | 改写为真实用户口吻；或标为 known-item 不计入 discovery | 否 |
| `q-plugin_developer-019` | dev | answer_leakage | medium | `` | Three private config keys (cacheTtlMs, credentialRecord, mode auto/api/server) are quoted from one repo's configuration block, so the panel is identifiable by keyword mat | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 否 |
| `q-plugin_developer-031` | dev | query_evidence_mismatch | medium | `ethanrise/dsh-model-deploy` | Four subcommand families are asked for, but the quoted evidence is a dangling example lead-in plus SSH prerequisites; no inspect/env/bench subcommand is shown, so the doc | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-security_privacy-017` | dev | answer_leakage | medium | `` | Discovery query names three private config keys plus the local-patches default, so the gold repo is fingerprinted by exact strings rather than by a described need. | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-security_privacy-018` | test | answer_leakage | high | `` | Query reproduces the README Service API snippet including literal option values, so the bundle is identified by string match rather than by any stated need. | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-security_privacy-019` | test | answer_leakage | medium | `` | Discovery query lists the plugin's private profile keys (sources, extraPaths, maxIndexEntries), which uniquely identify the gold repo without describing the need. | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-security_privacy-020` | test | answer_leakage | medium | `` | Query lists three private config keys plus the README's exact restart behaviour, so the owning plugin is identified by string match alone; no semantic need is described. | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-security_privacy-031` | test | query_evidence_mismatch | medium | `jiay98528-dev/dsh-model-sync` | Quote is the pollMs row only; the query's first half (what profile controls) has no supporting text, though the validator says the table defines profile. | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-technical_power_user-003` | dev | evaluation_dependency | medium | `xiciyang/dsh-visual-memory` | Reason echoes the query wording (byte-identical, no re-upload) but describes hash-addressed storage and recall, not putting the original back in the composer or saving a  | 复核该 repo 的 relevant 标签来源（词面匹配 vs 真实需求） | 是 |
| `q-technical_power_user-006` | dev | synthetic_bias | medium | `wowyuarm/dsh-channel-gateway` | Query reuses the Contract's field names (actor and place) and its registry framing, so it reads as a paraphrase of the README type rather than a user request. | 改写为真实用户口吻；或标为 known-item 不计入 discovery | 是 |
| `q-technical_power_user-007` | dev | multi_constraint_mismatch | medium | `Weihong-Liu/dsh-html-live-preview` | Meets the opaque-origin iframe part, but nothing shows the per-document HMAC capability-token gate the query requires; labeled relevant on two of three constraints. | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-technical_power_user-007` | dev | multi_constraint_mismatch | medium | `aur3l14no/dsh-html-render` | srcdoc iframe with allow-scripts and no allow-same-origin covers the sandbox constraint, but no capability-token gate is evidenced, so the label covers only part of the q | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-technical_power_user-013` | test | multi_constraint_mismatch | medium | `FlyGame91/dsh-helper` | Only per-type toggles/switches (FlyGame91, nishit130) or position/duration (ltao0829) are documented, not the tunable per-event delays the query requires; 3 of 5 relevant | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-technical_power_user-014` | test | multi_constraint_mismatch | medium | `sunrulin123/dsh-community-web-ui` | QR pairing covers paired devices, but no password gate is documented; aliezsq/dsh-aug-remote is likewise pairing-code-only, so 2 of 3 relevant repos miss the password req | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-technical_power_user-016` | dev | answer_leakage | medium | `JoeMartini/dsh-workspace-guard` | Discovery query names the plugin's private env var and config keys ($DSH_WORKSPACE_ROOT, root-override-by-id), making it an exact-string lookup rather than intent-based d | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-technical_power_user-018` | dev | synthetic_bias | medium | `Vmarcelo49/dsh-local-models` | Phrasing is the README Requirements bullet turned into a question, naming code constants and a file path; it reads as a fingerprint lookup, not a plausible user question. | 改写为真实用户口吻；或标为 known-item 不计入 discovery | 是 |
| `q-technical_power_user-020` | dev | answer_leakage | high | `mostkia/dsh-htmlui` | Query embeds exact private config keys/values (maxInlineBytes: 16384, allowedOrigins, $DSH_HOME) that uniquely identify the plugin; discovery should not carry the answer  | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-technical_power_user-021` | test | query_evidence_mismatch | medium | `NetMind-AI/dsh-narra-channel` | Quoted evidence only states the package is unpublished; it contains none of the build/install commands or the tarball name the query asks for. | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-troubleshooting-003` | test | ambiguous_reconfirm | medium | `adithyanraj03/dsh-schedule-later` | Left ambiguous, but its own reason says it posts into the same chat with no fresh session and no run history - the two requirements the query insists on. | 按审计建议 resolve 或维持 ambiguous（需人工） | 是 |
| `q-troubleshooting-005` | test | query_evidence_mismatch | medium | `realcloudblue/dsh-deepseek-status-monitor` | Only the status-pill bullet is quoted; the 'loud cue the moment the overall state flips' is unsupported, and the validator leans on a 'full-screen triple flash' absent fr | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-troubleshooting-011` | test | multi_constraint_mismatch | medium | `whiskypr1est/dsh-bg-image` | Four constraints, but the reason shows only the wallpaper/frosted-panel surface: web-profile support, the 0.2.2-rc pin and a no-build install are unevidenced, so one requ | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-troubleshooting-018` | test | answer_leakage | medium | `summersummer-liu/dsh-socratic-mode` | Discovery query names the private preset key `allowParallelInProgress` and asks for the validation script, so the target README's mount-time troubleshooting trap is ident | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-troubleshooting-026` | dev | query_evidence_mismatch | medium | `xiaoyanzi191/dsh-premium-themes` | Only the hot-plug removal text is quoted; nothing shows how to switch to an imported palette, which is the query's first ask, yet the validator treats that section as ans | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-troubleshooting-031` | test | query_evidence_mismatch | medium | `aleleppy/leppy-loop-deepseek` | Quoted evidence answers only the CLI-vs-slash half, then cites the --artifacts-dir row; neither requested default appears in the record. | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-vague_requirement-002` | test | query_evidence_mismatch | medium | `lucagiftzek/dsh-mail` | Evidence quote is Google/Microsoft OAuth client setup; it never shows the sidebar inbox view or the reply composer the query asks for. | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-vague_requirement-003` | test | synthetic_bias | medium | `OverDustD7/dsh-chat-digest` | Query reuses the README hook almost verbatim ('buried in group chats' / 'what you have to do'), so discovery reads as a known-item search. | 改写为真实用户口吻；或标为 known-item 不计入 discovery | 是 |
| `q-vague_requirement-014` | test | multi_constraint_mismatch | medium | `hxy91819/dsh-auth` | Labeled relevant but uses a managed Caddy, removed the Nginx flags and needs Node 24.7+, while the query asks for nginx and states Node 22.13. | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-vague_requirement-014` | test | ambiguous_reconfirm | low | `Clarklevis1995/dsh-plugin-mobile-gateway` | Reason says public-IP nginx pairing is absent, but the README documents a one-command Nginx+Certbot public-IP setup; only Node 24.9+ against 22.13 still separates it. | 按审计建议 resolve 或维持 ambiguous（需人工） | 是 |
| `q-vague_requirement-016` | dev | answer_leakage | high | `AmeliaCai67/dsh-cron` | Discovery query names the private config keys `vaultPath` and `notifyWechat`, so the target plugin is identifiable by keyword match alone. | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-vague_requirement-019` | dev | answer_leakage | high | `memorax-ai/dsh-turn-fold` | Discovery query hands over the exact `dsh harmony status --profile web` command and the `bound` check, so the target is a known-item lookup. | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-vague_requirement-020` | test | answer_leakage | medium | `` | Query quotes the seed's private backend enum values `whisper-local` and `say`; `whisper-local` is also a repo name in the pool, so the target is matched by string, not by | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-vague_requirement-022` | dev | query_evidence_mismatch | low | `guntur-d/dsh-memory` | Quote says the web profile 'mounts all three' but never names the three storage packages the query asks for, although the validator says the Requirements name them. | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 否 |
| `q-web_profile-001` | dev | ambiguous_reconfirm | low | `scsmash3r/dsh-ui-colors` | Static palette plugin with an OLED-friendly preset but no automatic dim or hue shift; the ambiguous label should resolve to not relevant. | 按审计建议 resolve 或维持 ambiguous（需人工） | 是 |
| `q-web_profile-005` | test | query_evidence_mismatch | medium | `victorcastro55/dsh-matrix-terminal` | The only quoted line is 'Dark only, deliberately'; neither the scanline overlay nor the blinking prompt line the query asks for appears in the evidence, though the README | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 否 |
| `q-web_profile-006` | dev | multi_constraint_mismatch | medium | `PolinniZhong/dsh-personal-center` | Both expansions miss an explicit ask: Personal Center is a Settings section, not a sidebar view, and LaoYueHanNi documents no pollable JSON endpoint. | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-web_profile-009` | dev | ambiguous_reconfirm | medium | `pd90506/dsh-ollama` | Resolve to not relevant: the README says the 19-model context/thinking metadata ships in `src/catalog.js`, regenerated only by `npm run sync` — the baked list the query e | 按审计建议 resolve 或维持 ambiguous（需人工） | 是 |
| `q-web_profile-010` | dev | query_evidence_mismatch | medium | `439436269-ctrl/dsh-preview-stl` | Quote is the routePath config row only; the sidebar 3D viewport, volume and watertightness - three of four requirements - have no supporting text in the record (seed reas | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-web_profile-012` | test | query_evidence_mismatch | medium | `hsiu1214/dsh-a2a-notify` | Validator reads this as a cwd-prefix allowlist, but the line says notifyWorkspaces silences your own GUI chats and unknown-cwd sessions always notify, so 'only two prefix | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-web_profile-017` | dev | answer_leakage | medium | `` | Discovery query reproduces private identifiers - the when_idle mode name and the X-DSH-Scheduled-Tasks header - so the gold repo is reachable by exact string match; n_ide | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-web_profile-020` | test | query_evidence_mismatch | medium | `lucagiftzek/dsh-artifacts` | The quoted evidence never names build-node.mjs, and the server snippet stops at 'falls back to its legacy', so neither the build-node comparison nor the dsh web restart a | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-web_profile-022` | dev | query_evidence_mismatch | medium | `AIMarshallLee/dsh-obsidian-bridge` | The quoted install targets github:Daseanle/dsh-obsidian-bridge while the labeled repo is AIMarshallLee/dsh-obsidian-bridge, so the documented GitHub path installs another | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |
| `q-web_profile-032` | dev | duplicate_intent | medium | `da-beda/dsh-lockstep` | Same retrieval intent as q-web_profile-016 in this batch: both ask about apply semantics and the drift exit code for da-beda/dsh-lockstep, and both are built from the ide | 合并或删除其一，保留信息量更大的那条 | 是 |
| `q-windows_desktop-005` | test | multi_constraint_mismatch | medium | `Tinger-X/dsh-session-enhance` | Labeled relevant for edit-and-regenerate, but the query also requires restoring files from that point; the README lists file rollback only under Roadmap, so one explicit  | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-windows_desktop-009` | test | evaluation_dependency | medium | `lihongxu0221/dsh-workspace-ui` | BM25 reason echoes 'workspace/browser/extra folders', but this is a session/workspace sidebar: no file-tree browser, no upload, writes pinned to the primary folder. | 复核该 repo 的 relevant 标签来源（词面匹配 vs 真实需求） | 是 |
| `q-windows_desktop-014` | test | multi_constraint_mismatch | high | `Web0926/dsh-llm-verifier` | Query requires Windows, but the seed README says 'No Windows support' and lists Platforms 'macOS and Linux'; the patch-generation half matches, the platform constraint do | 人工确认后降为 partially_relevant 或移出 relevant | 是 |
| `q-windows_desktop-017` | dev | answer_leakage | medium | `` | Discovery query names the plugin's private config keys ntfyUrl, topic and alarmCmd exactly as the README Config table does, so the target is identifiable by string match  | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-windows_desktop-018` | test | answer_leakage | medium | `` | Discovery query quotes two distinctive config keys (maxReturnedRows, maxCellChars) verbatim from the README Configuration table, turning the panel into a keyword lookup. | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-windows_desktop-019` | dev | answer_leakage | medium | `` | Discovery query names the tool convert_unit and key maxDecimals and reuses the README's exact Mbps-to-MB/s example, so the target is fixed by strings rather than a descri | 保留作 lexical 对照；主 discovery 指标建议排除或改写去掉私有键 | 是 |
| `q-windows_desktop-027` | test | language_sampling_bias | low | `dexwebcode/dsh-plugin-cost-tracker` | English query is answered only by a Russian README (title, balance, chat total, per-reply price); seed_cjk_ratio 0.0 means the non-Latin check cannot see it. | 标注非英文 gold，报告中单列；英文实验可排除 | 否 |
| `q-windows_desktop-030` | test | query_evidence_mismatch | medium | `ghbhiee/dsh-plugin-workbench` | Quote says a save overwrites whatever is on disk, but the same README's Surface notes refuse a stale write with 409 stale_version, so the save-overwrite answer contradict | 补该 repo 的 evidence；人工确认后决定是否仍标 relevant | 是 |

