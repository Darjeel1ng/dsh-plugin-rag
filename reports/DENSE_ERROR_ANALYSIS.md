# Phase 3A — BM25 vs Dense Retrieval 错误分析与互补性分析

- 语料：`data/processed/tier_a_corpus.jsonl`，24,339 repos，`dataset_id` `sha256:ef566c55…168c`
- Chunking：`md_cap512`，239,037 chunks（与 Phase 2 完全一致）
- Qrels：`dsh-readme-eval/v2`（`data/eval_reviewed/v2/eval_dev.jsonl`，171 条 dev query）
- 对照：`bm25_md_cap512_dev_v2`（冻结参数 k1=2.0 b=0.75 max）
- **焦点 dense 系统**：`dense_qwen3_emb_06b_hctx_dev_v2`（本阶段推荐的配置，见 `PHASE3A_REPORT.md` §7）
- 全部数字来自 `results/phase3a/*.json`；可复现入口：`scripts/compare_systems.py`、`scripts/extract_error_cases.py`、`scripts/analyze_siblings.py`、`scripts/diagnose_dense.py`

> **重要前提**：v2 qrels 的候选池只由**一个 BM25 配置的 top-6** 扩展而来。凡是 dense 召回、而 BM25 从未召回的仓库，在 qrels 里都是 **unjudged**，不是"不相关"。本阶段的 dense 指标因此是 **provisional lower bound**。§7 给出这一偏差的定量证据。

---

## 1. 一句话结论

在 dev 上 **dense 整体劣于 BM25**（推荐配置 nDCG@10 0.598 vs 0.799，R@10 0.747 vs 0.866，R@10 差值的 paired bootstrap 95% CI 为 [−0.186, −0.051]）。但三个限定同样重要：

1. **两者高度互补**：top-10 并集的 R@10 达到 **0.9421**，比 BM25 高 **+0.0762**。
2. **evidence 层面已经打平**：span recall@10 的差值 **−0.075，95% CI [−0.152, +0.003]**——CI 跨过 0，**不能**说 dense 在证据覆盖上劣于 BM25。
3. **在真正的 vocabulary mismatch 上 dense 明显更好**：词面重叠 <0.35 的 query 上 ΔnDCG@10 = **+0.290**；中等重叠档 Δ = **−0.038**（基本持平）。但这样的 query 只占 **31/171**，因为 qrels 的池来自 BM25。

dense 的失败不是"embedding 坏了"：它在 top-1000 chunk 里能碰到 gold repo 的比例是 **98.2%**（BM25 98.2%，bge-m3 94.7%）。**问题是 rank 1–10 的精度**，而精度损失的主要机制是近重复插件生态（§4.1）。

---

## 2. 整体对照

| 指标 | BM25 | dense (qwen3+hctx) | 差值 | 95% CI（paired bootstrap, 10k, n=171） |
|---|---:|---:|---:|---|
| R@1 | 0.626 | 0.421 | −0.205 | — |
| R@10 | 0.866 | 0.747 | −0.119 | **[−0.186, −0.051]**, P(Δ>0)=0.0003 |
| MRR | 0.806 | 0.592 | −0.214 | — |
| nDCG@10 | 0.799 | 0.598 | −0.201 | **[−0.266, −0.136]**, P(Δ>0)=0.000 |
| evidence hit@10 | 0.749 | 0.667 | −0.082 | — |
| **span recall@10** | 0.731 | 0.656 | **−0.075** | **[−0.152, +0.003]**, P(Δ>0)=0.028 |
| full evidence@10 | 0.708 | 0.637 | −0.071 | — |
| unjudged@10 | 0.816 | 0.892 | +0.076 | — |

两个关键读法：

- **repo 排序的差距显著**（nDCG@10 CI 完全在 0 以下）。
- **evidence 覆盖的差距不显著**（span recall CI 跨 0）。也就是说 dense 把"哪个仓库"排得差，但"返回的 chunk 里有没有答案"并没有比 BM25 差多少。这对 RAG 场景是有意义的：如果下游只消费 top-k chunk 而不依赖仓库名次，差距比 repo 指标显示的小得多。

`unjudged@10` 这一行是理解全篇的钥匙：dense 的 top-10 里 **89.2%** 的仓库从未被判定过，BM25 是 81.6%。dense 越"不同"，未判定比例越高。

---

## 3. 不是召回问题，是排序问题——但精度差距是真实的

把 repo 聚合拆开看（`scripts/diagnose_dense.py`，对全量 239,037 chunks 取 top-1000）：

| 深度 | BM25 | dense (qwen3+hctx) | dense (bge-m3) |
|---|---:|---:|---:|
| top-10 | **0.889** | **0.807** | 0.661 |
| top-50 | 0.942 | 0.895 | 0.784 |
| top-100 | 0.947 | 0.924 | 0.836 |
| top-300 | 0.971 | 0.977 | 0.895 |
| top-1000 | 0.982 | 0.982 | 0.947 |

- 三个系统最终都能"看到" gold repo（top-1000 ≈ 98%），**召回不是瓶颈**。
- 差距全在 **top-10 chunk 精度**：qwen3+hctx 0.807、bge-m3 0.661、BM25 0.889。
- 这也解释了模型排序：qwen3+hctx 的 chunk 精度最接近 BM25，所以它的 repo 指标也最好。

另外注意 **top-300 时 dense 已经略微超过 BM25**（0.977 vs 0.971）——dense 的召回曲线更"平"，只是头部不够尖。

聚合器本身不是瓶颈。在同一份 chunk 排序上换聚合方式（qwen3+hctx，dev）：

| 聚合 | R@1 | R@10 | MRR | nDCG@10 |
|---|---:|---:|---:|---:|
| **max** | **0.421** | **0.747** | **0.592** | **0.596** |
| max + second | — | — | — | 0.554 |
| top3mean | — | — | — | 0.539 |
| sum_top3 | — | — | — | 0.443 |
| max × √count | — | — | — | 0.292 |

`max` 依然最好，因此**沿用 Phase 2 的 `max` 不需要改动**，Phase 3B 也应继续用它。

**hub（通用 chunk）假设被否决**：dense 检索到的 top-300 chunk 里只有 **7.1%** 属于"与所有 query 平均相似度最高的 1%"通用 chunk；只有 **8/171** 条 query 的 rank-1 是 hub。dense 的失败不是被 License/致谢段落污染的。

**证据位置**：dense 的 rank-1 chunk 覆盖 evidence span 的比例是 0.304（BM25 未单列，但 BM25 的 evidence hit@10 0.749 已经说明它的 chunk 命中更准）。dense 的 evidence 分布在 top-50 内达到 0.766——证据**在**返回集合里，只是不在第一名。

---

## 4. 主要失败模式

### 4.1 近重复插件生态（首要原因）

语料里同一个功能被实现很多次。以黄金仓库名字 token 计算"兄弟仓库"（共享 ≥1 个有辨识度的 name token，去掉 `dsh`/`plugin` 等通用词）：

- 每个 query 平均 **243.9** 个兄弟仓库（中位 126，p90 639，最多 1526）
- 171 条 query 中 **136 条**兄弟数 ≥10，**112 条** ≥50

| 系统 | top-10 里非 gold 兄弟占比 | rank-1 是非 gold 兄弟的比例 |
|---|---:|---:|
| BM25 | **0.139** | **0.076** |
| bge-m3 | 0.194 | 0.135 |
| bge-m3 +hctx | 0.229 | 0.170 |
| bge-small | 0.208 | 0.181 |
| bge-small +hctx | 0.246 | 0.175 |
| qwen3-0.6b | 0.299 | 0.210 |
| **qwen3-0.6b +hctx（推荐）** | **0.327** | **0.199** |

**越强的语义模型，兄弟占比越高。** 这不是"dense 更差"的证据，而是机制证据：embedding 把"这个插件做什么"编码得很好，于是一整族功能相同的插件落在向量空间的同一点附近；而 BM25 的稀有词 IDF 恰好把名字里带唯一标识符的那个仓库顶到第一。

典型（`q-beginner-002`，semantic/easy，query："The interface feels sterile. Is there a little creature in the corner that reacts while the model thinks?"）：

- gold：`FenyxHuang/dsh-desktop-pet`、`orxz/deepseek-harness-pets`
- BM25：gold 排第 1
- dense：`cyanfish-x/dsh-live2d-pets`、`txlznbzsdj-collab/dsh-deepseek-pet`、`qjf44/dsh-plugin-thinking-api` —— 全是同族，gold 完全不在 top-10

### 4.2 显式专有名词 / 精确实体

`q-devops_infra-021`（installation/easy）："Trying to install the plugin called **dsh-plugin-devkit** — does it come from npm, from GitHub, or a local path…"

- gold：`d-ouyang/dsh-plugin-devkit`；BM25 排第 1
- dense top-3：`jsoncode/dsh-model-list`、`ting-good/dsh-cook-pet`、`WoodSettler/dsh-local-proxy` —— 一个都不是，且与 query 主题无关

更极端的是同名冲突：`q-devops_infra-030`（commands）问 `dsh-plugin-store`，语料里至少存在 `anjaymi/dsh-plugin-store`（gold）、`0xKcyzz/dsh-plugin-store`、`DSH-Store` 等多个同名/近名仓库。BM25 返回 `WJDdidi-1/dsh-plugin-toolkit`（错），dense 返回 `0xKcyzz/dsh-plugin-store`（同名但不是 gold）——**两个系统都没解对**。

`exact_string_query` 子集（n=33）上 dense 落后 **0.254** nDCG@10，比非精确串子集（−0.189）更差，方向与"dense 会忽略精确串"一致。

### 4.3 repo 命中但 evidence 未命中

用 Phase 2 口径（每个 repo 只看聚合后的那**一个**最好 chunk）：BM25 在 **25/171** 条 query 上"选对仓库但没返回证据所在段"；推荐配置 dense 是 **26/171**——两者几乎相同，说明这是**聚合方式**的问题，不是检索器的问题。

两个例子（`results/phase3a/error_cases.json`）：

| query | gold | 名次 | 返回的 chunk 来自 | 证据所在 section |
|---|---|---:|---|---|
| `q-advanced_dsh_user-014` | `ch1bug/dsh-mimo-agent-tools` | 2 | README 前言 | `mimo-agent-tools > Configuration` |
| `q-advanced_dsh_user-028` | `dsh-external/dsh-openpencil` | 1 | `Agent Design Workflow > Model tier for design turns` | `Current Limits` |

这说明 **repo 级排序对 RAG 不够**：`max` 聚合只保留一个 chunk，正确答案可能在同 repo 的另一段。本阶段的 `span_recall@K` / `full_evidence@K` 改用**每个 repo 最多 3 个 chunk**，所以数值高于 Phase 2 口径（BM25 evidence hit@10 0.608 → 0.749），这是方法差异不是系统改进——报告中两者始终分列。

### 4.4 双方都失败（7 条）

两类：

1. **gold 是"冷门实现"，两个系统都返回更热门的兄弟**：`q-beginner-003`（"a page that puts all my conversations on one timeline by day…"）gold 是 `20zxknk/dsh-session-hub`；dense 返回 `NIU-001-LIU/dsh-chat-timeline-plus`、`7A7K/DSH-Timeline-Navigator`、`Dippppper/dsh-history-search`——**语义上都对**，但没有一个被判定过。
2. **qrels 自身存疑**：`q-advanced_dsh_user-004` 的 gold 是 `gongyubai/dsh-astrbot`，两个系统返回的都是 lark/wechat/telegram 桥接类仓库，同样未被判定。

### 4.5 Dense 确实"更懂"的 11 条

| query | 类型 | gold | BM25 名次 | dense 名次 |
|---|---|---|---:|---:|
| `q-advanced_dsh_user-012` | constrained | `wuwei6666/dsh-pluginGuard` | 未进 top-100 | 1 |
| `q-technical_power_user-029` | limitations | `chr003/dsh-subagent-model-picker` | 23 | **1** |
| `q-troubleshooting-001` | semantic | `vamyane/dsh-local-studio` | 48 | **1** |
| `q-vague_requirement-007` | technical_capability | `codehz/dsh-git-ops` | 15 | **1** |

`q-technical_power_user-029` 很干净："If I enable the Subagent Model Picker mid-session, do subagents that already exist pick up the new model, or stay on their old one?" —— 这是一个**条件语义**问题，README 里没有任何一句与 query 共享关键词的表述。BM25 排 23，dense 排 1。

**注意**：即使在这些 dense 胜出的 query 上，dense 的 top-3 仍有 1–2 个是兄弟仓库。它赢在把正确的那个放到了第 1，但没有减少干扰。

---

## 5. 分组表现（dense 相对 BM25 的 ΔnDCG@10）

推荐配置，n=171，来源 `results/phase3a/dense_error_analysis.json`：

| 分组 | n | BM25 | dense | Δ |
|---|---:|---:|---:|---:|
| plugin_discovery | 95 | 0.720 | 0.490 | −0.230 |
| documentation_qa | 76 | 0.897 | 0.732 | −0.165 |
| discovery / semantic | 25 | 0.536 | 0.397 | **−0.140** |
| discovery / lexical | 20 | 0.963 | 0.612 | −0.351 |
| discovery / constrained | 25 | 0.645 | 0.448 | −0.196 |
| docQA / commands | 10 | 0.863 | 0.892 | **+0.029** |
| docQA / configuration | 9 | 0.891 | 0.848 | **−0.043** |
| docQA / troubleshooting | 10 | 0.926 | 0.827 | −0.099 |
| docQA / options | 9 | 0.959 | 0.604 | −0.355 |
| docQA / capabilities | 10 | 0.789 | 0.483 | −0.306 |
| easy queries | 43 | 0.833 | 0.518 | −0.315 |
| hard queries | 40 | 0.804 | 0.566 | −0.238 |
| medium queries | 88 | 0.780 | 0.651 | −0.129 |

三个值得注意的点：

1. **dense 在 semantic discovery 上仍略逊**（0.397 vs 0.536，Δ −0.140），但**这是它相对最不差的 discovery 子类之一**——作为对照，lexical 子类掉了 0.351。也就是说 dense 并没有"打败 BM25 的语义短板"，只是在自己的强项上没有掉那么多。
2. **`commands` 上 dense 反超**（+0.029），`configuration` 基本持平（−0.043）。这两个是"含精确字段"的子类，方向与"Qwen3 的代码预训练有帮助"一致，但样本各只有 9–10 条，**不足以支撑结论**。
3. **`options` 掉得最狠**（−0.355）：这类 query 问的是具体配置项名，dense 明显吃亏。

### 5.1 真正的信号在 lexical-overlap 分档里

按 query 与其 gold README 的内容词重叠率分档（`data/dense/query_features_dev_v2.jsonl`）：

| lexical overlap 档 | n | BM25 nDCG@10 | dense nDCG@10 | Δ |
|---|---:|---:|---:|---:|
| 高 ≥0.55 | 140 | 0.861 | 0.616 | −0.244 |
| 中 0.35–0.55 | 28 | 0.552 | 0.514 | **−0.038** |
| **低 <0.35** | **3** | **0.210** | **0.500** | **+0.290** |

- 在**词面几乎不可达**的 query 上，dense 明显更好（+0.290），方向与假设一致。
- 重叠率中档（28 条）**已经打平**（−0.038）。
- 高重叠档（140 条，82% 的评测集）dense 大幅落后——这一档本质上是 BM25 的主场。
- 而低重叠档只有 **3/171（1.8%）**，因为 qrels 的候选池来自 BM25，词面不可达的 gold 根本没机会进入标注。

**结论：dense 的价值在现有评测集上被系统性稀释。** 128 条高/中重叠之外的 query 才是 dense 该发挥的地方，但评测集几乎没有。这直接支持"不得仅凭当前指标淘汰模型"，也说明 Phase 3C pooled judging 必须先补池再比较。

---

## 6. 互补性：本阶段最有价值的发现

| dense 系统 | both hit | dense only | BM25 only | both miss | union R@10 | 相对最好单系统 |
|---|---:|---:|---:|---:|---:|---:|
| bge-small | 110 | 5 | 43 | 13 | 0.8959 | +0.0301 |
| bge-small +hctx | 111 | 8 | 42 | 10 | 0.9135 | +0.0476 |
| bge-m3 | 109 | 5 | 44 | 13 | 0.8980 | +0.0321 |
| bge-m3 +hctx | 115 | 6 | 38 | 12 | 0.9030 | +0.0371 |
| qwen3-0.6b | 125 | 9 | 28 | 9 | 0.9304 | +0.0645 |
| **qwen3-0.6b +hctx（推荐）** | **129** | **11** | **24** | **7** | **0.9421** | **+0.0762** |

读法：

- `BM25 only`（24 条）是 dense 单独会漏的部分 → 保留 BM25 是必要的。
- `dense only`（11 条）是 BM25 单独会漏的部分 → 加入 dense 有收益。
- `union R@10` 是**混合检索的性能上界**（假设融合完美）：**0.9421** vs BM25 的 0.866。Phase 3B 的现实目标应落在这个区间内。

**即便 dense 单系统全面落后，它仍是值得进入 Phase 3B 的信号源**——这正是不能用单一 overall 指标淘汰 dense 的理由。

---

## 7. 未标注候选：为什么现在的 dense 指标偏低

### 7.1 结构性偏差

- v2 的 gold 扩招只看了 **BM25 `md_cap512` 的 top-6**，gold 集合天然偏向"词面可达"的仓库。
- 4 个 BM25 配置的池并集只有 21 repo/query；**换一个 BM25 分块配置就有 11.6%–20.1% 的当前 gold 落在池外**（Phase 2 审计结论）。
- 换成 dense，新召回的仓库更不可能在池里：推荐配置的 `unjudged@10` = **0.892**。

### 7.2 已导出的候选

`results/phase3a/phase3c_unjudged_candidates.jsonl`：

- 覆盖 171/171 条 query，**池化后共 6,831 个未判定 (query, repo) 对**，按 query 限 12 条导出 **2,052 张卡片**。
- 每张卡含：query、repo、`found_by`（来源系统）、各系统名次、命中 chunk 的 id / heading / 前 700 字符 / readme URL、以及 `chunk_query_overlap`（query 与该 chunk 的内容词重叠，供分诊）。
- `status: "unjudged"` + `note` 明确写"不得当作负例"。
- **`found_by` 与 `ranks` 在 Phase 3C 盲判时必须隐藏**（`reports/PHASE3_EVALUATION_PROTOCOL.md` §4）。

### 7.3 一个具体例子

`q-advanced_dsh_user-001`（semantic）：gold `n431mn/lazy-workspace-manager`。dense 的 rank-1 是 `Larrtroffen/dsh-workspace-folders`（chunk heading `dsh-workspace-folders > Features > Global session management page`，cosine 0.805）——从 README 内容看几乎同样满足"只列出正在用的 workspace、其余卸载但不丢 session 历史"。它在 qrels 里**不存在任何标签**。

这类候选无法用现有 qrels 判断，也无法用现有指标惩罚 dense。Phase 3C 的 pooled judging 必须先把它们判掉。

---

## 8. 对 Phase 3B 的直接建议

1. **不要因为 overall 指标淘汰 dense。** 互补性（union R@10 +0.076）与 11 条 `dense only` 用例是 Phase 3B 的存在理由。
2. **融合时必须保序约束。** dense 的失败集中在精确专有名词/配置项上（§4.2、§5 的 `options` −0.355），而 BM25 在这些 query 上几乎满分（lexical R@1 0.86、commands 0.80）。建议 Phase 3B 显式测试：query 含 backtick code span / `--flag` / 文件名 / 标识符时提高 BM25 权重（dev 中此类 33 条）。
3. **融合不应只看 repo 指标。** span recall 的差距已经不显著（CI 跨 0），融合很可能改善 repo 排序但对 evidence 位置无帮助；必须同时报 evidence 指标。
4. **继续用 `max` 做 repo 聚合**，但 **evidence 采集要用 top-3 chunk/repo**。
5. **兄弟仓库需要显式抑制**：这是 dense 独有的失败模式（推荐配置 32.7% 的 top-10 是兄弟）。可在 Phase 3B 试 name-token 去重/惩罚，或把同一 owner-family 的候选压成一个代表。
6. **在 Phase 3C 之前不要下调 dense 权重到 0**，也不要用 test set 做任何决策。

---

## 9. 已知局限

1. 所有比较都在 **dev（171 条）** 上完成，未触碰 test；单条 query 的差异不足以支撑个性化结论。
2. 证据标注只覆盖 **seed repo**（171/260 个 relevant repo 有 evidence，其余 89 个扩招仓库无标注），因此 `span_recall` / `full_evidence` 都是在**已标注 span 上**的比例，不能读作完整证据覆盖。
3. v2 qrels 沿用 v1 的池；`ambiguous` 84 个、`pending` 8 条在 dev 上按 v1 标签计入，未重新裁决。
4. 失败分析基于 `max` 聚合 + `md_cap512`；换 chunking 或聚合后兄弟占比与 evidence 位置会变，结论需重测。
5. 报告中的 CI 是**单次 paired bootstrap（10,000 重采样）**，只回答"这 171 条 query 上差值是否稳定为正/负"，不回答"对新 query 是否泛化"。
6. `lexical_band` 的三档划分（0.35 / 0.55）是先验设定的，未做敏感性分析；低档只有 3 条，`+0.290` 只能作为方向性证据。
