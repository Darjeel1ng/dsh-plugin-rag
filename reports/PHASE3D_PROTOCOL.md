# Phase 3D — test 检索评测协议（最终版，冻结于任何 test 检索之前）

- 协议版本：`phase3d-test-protocol/v1`
- 机器可读配置：`configs/phase3d_test.json`（sha256 记录在 `results/phase3d_test/PROTOCOL_FREEZE.json`）
- 语料：frozen Tier A **24,339 repos / 239,037 chunks**（`md_cap512`），`dataset_id` `sha256:ef566c55…168c`
- test split：**164 条 query**（`plugin_discovery` 93 / `documentation_qa` 71；semantic discovery 25）
- 状态：**FROZEN**。本文件与配置在第一次 test 检索之前写入并计算 SHA-256。
  此后任何偏离只能追加到 `results/phase3d_test/PROTOCOL_DEVIATIONS.md`，不得回改本文件。

> **必须如实声明的前置事实**：Phase 2 已经在**同一个 test split** 上报告过 BM25
> （R@10 0.865 / MRR 0.796 / nDCG@10 0.787）。test 因此不是"从未使用"。
> Phase 3D 是 **三套冻结系统第一次在统一补判后的 test qrels 上比较**；
> 那条旧的 BM25 数字只用于衔接说明，不参与任何选择，也不与 v4-test 指标混在同一张表里。

---

## 1. 范围与冻结对象

### 1.1 数据

| 项 | 值 |
|---|---|
| corpus | `data/processed/tier_a_corpus.jsonl`，24,339 repos |
| chunk | `md_cap512`，239,037 chunks，`chunk_file_sha256` `1b39ca6a…e6fd` |
| test qrels 输入 | `data/eval_reviewed/v2/eval_test.jsonl`（sha256 `b7243585…1152`） |
| 正文索引 | `data/index/content.sqlite`（sha256 `a18df59e…2188`），只用于读取冻结 README 与 chunk |

### 1.2 三套系统（全部冻结，不重训、不调参）

| 系统 | 冻结配置 | 每 query 输出 |
|---|---|---|
| BM25 | `md_cap512`，k1=2.0，b=0.75，chunk→repo `max` 聚合，index sha `4d33f1b3…155c` | 10 repos |
| Dense | `qwen3_emb_06b_hctx` = Qwen/Qwen3-Embedding-0.6B（rev `97b0c614…`）+ Markdown heading，dim 1024，index sha `4262f666…0dd` | 10 repos |
| Hybrid | repo 级 weighted RRF：`rrf_k=10`，`w_bm25=1.5`，`w_dense=1.0`，`candidate_depth=100`，`final_depth=10`；配置 sha `8c2ec6f9…0e6`，选择记录 sha `92c92203…fea` | 10 repos |

- 三个系统接收**原始 test 问句**，不附加 seed、owner、gold、任务类型提示或任何元数据。
- hybrid **复用**两路基础排名（同一批 100 深 repo 排名），不重新检索、不重新编码。
- 证据预算沿用 dev：每 repo 最多 3 个 chunk，两路 chunk 排名按 `chunk_id` 去重后取并集。

**禁止**：任何基于 test 结果的权重、路由、池深、k1/b、chunking、模型、证据预算或指标口径改动。

---

## 2. 检索、排名保存与候选池

### 2.1 顺序（硬约束）

1. 冻结本协议与配置 → 计算 SHA-256；
2. 生成并保存 docQA 物体范围表（§3，只读题面）；
3. 运行 BM25 / dense 两路基础排名（每 query 保存 100 深 repo 排名 + 300 深 chunk 排名 + 分数）；
4. 用同一批基础排名计算 hybrid；
5. 保存三套逐题排名与证据 chunk；**校验通过后**才允许开始盲判。

### 2.2 排名产物

每系统一个 `results/phase3d_test/rankings/<system>_test_per_query.jsonl`，每题记录：

- `query_id`、`task_type`、`subtype`；
- `ranked_repos`（最终 10 个，顺序即名次）；
- `repo_scores` / `repo_provenance`（BM25 分数、dense 余弦、hybrid 的 RRF 分数与两路名次）；
- `repo_top_chunks`（每 repo ≤3 个 chunk_id）与 `evidence`（chunk_id、heading、repo、预览）；
- `ranked_full`（100 深，便于复算与审计）。

校验（在盲判前，全部通过才继续）：

| 检查 | 判据 |
|---|---|
| query 齐全 | 164 × 3 系统，query_id 与 v2 test 完全一致 |
| 名次合法 | 每题恰 10 个 repo、无重复、顺序稳定 |
| 分数单调 | BM25 / dense 的深排名分数随名次不增 |
| hybrid 可复算 | 从两路 100 深基础排名独立重算 RRF top-10，与落盘结果逐字节一致 |
| 证据可定位 | 每个 evidence chunk_id 在 content store 中存在，且其 `repo` 等于所归属的 repo |
| 内容一致 | 抽样 chunk 的正文 / heading 与冻结 chunk 文件一致 |

### 2.3 候选池

- discovery：三系统各取前 **10**；docQA：各取前 **5**；按 `(query_id, repo)` 并集去重。
- 池表保存完整溯源（`found_by`、各系统名次、分数、是否 seed）；盲判卡不含这些字段。
- docQA 第 6–10 名**不成池、不判**；只在辅助 @10 表中报告其判定覆盖率。

---

## 3. docQA 物体范围（检索前预注册）

### 3.1 为什么需要

dev 的定向修订（Phase 3C）证明：不给 judge 目标插件、又允许"同类功能"类比，会把
另一个插件的 README 判成正例（197/197 全降级）。本阶段不把 seed 塞进盲判卡（那是出题信息），
而是在**检索前**按题面把对象范围记录下来，作为分析与判定 rubric 的一部分。

### 3.2 记录时点与输入

- 时点：**任何 test 检索之前**。
- 允许输入：query_id、题面原文、冻结语料的仓库名与 README。
- **禁止输入**：`seed_repos`、gold 标签、系统排名/分数、历史判定。

### 3.3 分类与依据

对 71 条 docQA query，逐条记录：

| 字段 | 含义 |
|---|---|
| `object_scope` | `identified` / `ambiguous` |
| `refs` | 题面中抽出的对象指称（`owner/repo`、包名、产品名、文档标题） |
| `resolution` | 每个指称在冻结语料中的解析结果：命中仓库列表与数量、所用方法 |
| `basis` | 一句话依据（引用题面片段 + 解析结果） |
| `note` | 边界说明（例如"bare name, 2 repos"） |

解析方法（按顺序）：

1. 题面含 `owner/repo` → 精确匹配 `full_name`；
2. 归一化 basename 匹配（小写，去 `dsh-` / `dsh-plugin-` / `plugin-` / `theme-` 前缀，去空格与标点）；
3. basename 无法解析时，匹配 README 中声明的 package 名或文档标题；
4. 命中 **恰好 1 个** repo → `identified`；命中 **0 或 ≥2 个** → `ambiguous`。
   即使其中之一是 benchmark 的 seed，也仍是 ambiguous（不得用品名相似替代身份）。

### 3.4 判定规则

- **对象明确**（`identified`）：候选必须满足下列之一才可能成为正例：
  同一包（同一 repo full_name，或 README 声明的 npm/package 名相同）、可验证别名、
  官方迁移/继任者明确承接目标行为、文档**明确记录目标插件的行为**。
  下列**不足以确认身份**：仓库名相似、同属一个功能类别、实现相近、README 高度相似的兄弟包。
- **对象有歧义**（`ambiguous`）：题面确实容许多个解释。此时允许"能支持合理解释、并能回答所问细节"的
  文档获得对应标签；保留这些 query，**单列数量与结果**，并另外报告对象明确题的成绩。
- **不得事后改写题面**：不把 owner、gold 仓库名、seed 信息补进问句来消除歧义。

### 3.5 dev 校准（判定开始前必须通过）

| 校准题 | 要检验的边界 | 通过判据 |
|---|---|---|
| `q-beginner-023`（dsh-dual-browser） | 能否区分不同插件的配置路径 | `dsh-dual-browser` 的模式存在 `plugin-data/dsh-dual-browser/settings.json`；`dsh-browser-mode` 记录的是 `browser-source.json`，属**另一个插件**，即使 README 主题相近也不能回答该题 → 判 `not_relevant` |
| `q-devops_infra-030`（dsh-plugin-store，题面无 owner） | 能否识别题面没有给出 owner | 同名不同 owner 的 `dsh-plugin-store` 不能仅凭名字视为同一对象；该题登记为 `ambiguous`（missing owner），只有能回答"store tab 如何出现、出现在哪里"的实现才可获标签 |

两个校准结果连同 judge 记录、卡片哈希一起保存；任一不通过则不得开始 test 盲判。

---

## 4. 判定 rubric（四分类边界）

### 4.1 标签

| 标签 | 定义 |
|---|---|
| `relevant` | 核心需求被满足，且题面每一条显式要求都有 README 原文支持；没有任何被明确陈述的约束被违反 |
| `partially_relevant` | 核心需求有支持，但至少一条显式约束在 README 中缺失或只部分满足，且该约束**不是决定性**的；或能力有文档、某个决定性条件未交代但文档没有反驳 |
| `not_relevant` | 对象不同；或 README **明确违反**必要条件；或只是词面重叠/记录的是另一种能力。必须点名决定性的不匹配 |
| `ambiguous` | 文档对决定性要求**确实没有交代**，或对象身份根本无法确认，且没有任何反驳；**不是**"看起来无关" |

### 4.2 关键边界（写入 rubric，可执行）

- **B1 明确违反** → `not_relevant`：README 明确写出与必要条件相反的事实（例："No group chats."、"requires admin rights"）。
- **B2 没有交代 + 非决定性** → `partially_relevant`：核心能力已证实，缺的是一条不影响核心能力的约束。
- **B3 没有交代 + 决定性** → `ambiguous`：不能把"文档没写"当成负例；必须写明缺什么。
- **B4 对象不同** → `not_relevant`：docQA 中即使 README 与本目标高度相似、功能同类，只要身份证据不成立就不给正例。
- **B5 开放式 discovery**：按能力与显式约束评判，多个独立实现可以同时是正例。
- **B6 正例必须有逐字引文**：quote 必须出现在候选仓库冻结 README 中，且能在所声明 chunk 内定位。

多约束题必须逐条列 `constraints`，状态为 `satisfied` / `missing` / `unconfirmed`；
任一 `missing` 且非决定性 → partial；决定性条件 `unconfirmed` → ambiguous。

### 4.3 盲判卡

卡片只含：题面、候选 repo 全名、描述、语言、heading 列表、README 摘录、被池召回的段落、读取全文的命令。

**不进入卡片**：seed、`is_seed`、历史标签、标签来源、系统名、名次、分数、`found_by`、`n_systems`、`pool_status`。

---

## 5. 标签继承（test 专用）

### 5.1 继承表

以 `(query_id, repo)` 为键，按优先级合并：

1. **v2 test qrels 标签**（`relevant` / `partially_relevant` / `ambiguous`）→ source `qrels_v2_label`；
2. **v2 显式修订**（`review_changeset`：`incorrect_relevance` / `partially_relevant` / `missing_relevant_repo`）→ source `qrels_v2_revision`；
3. **Phase 2 expansion 历史判定**（`data/eval/work/expand/verdicts_*.jsonl`）→ source `phase2_expansion_v1`。

严格按 test query_id 过滤。预期对账（合并前）：

| 历史 expansion（test） | 数量 |
|---|---:|
| `not_relevant` | **421** |
| `relevant` | **73** |
| `ambiguous` | **64** |
| 合计 | **558** |

再应用 v2 显式修订、按 pair 去重，分别报告最终继承数与来源。**池外已有标签全部保留**，
尤其是三个系统都没召回的相关仓库（必须在报告中逐条可追溯）。

### 5.2 旧标签与物体规则的冲突

若继承的 docQA 正例与冻结后的对象规则发生**可核实**的冲突（题面点名的插件与候选身份不符），
按同一 rubric 做**盲审**（不展示旧标签），单列旧值、新值与依据。
避免同一答案因"历史继承"或"本轮新增"采用两套标准：
新盲判与继承复核使用同一张卡、同一 rubric、同一 judge 版本。

### 5.3 证据

- 继承正例若没有可定位 span，进入独立 evidence backfill 批次补标，单列完成率。
- 被降级的 pair：其原有引文**移出该 query 的正例证据集合**（不再计入 Evidence Hit / Span Recall 的分母），
  但完整保留在 `evidence_changes_v4_test.jsonl` 审计记录中。
- evidence span 必须有 `repo` / `chunk_id` / `heading` / 逐字 `quote`，并自动验证。

---

## 6. 盲判、双判与裁决

### 6.1 主判

- 只判**真正未判**的 pool pair；已继承的 pair 不再重复判。
- 每批 ≤24 张卡，按 query 分组；judge 逐卡输出 schema `phase3d-judgment/v1`。
- 每条记录保存：`label`、`rationale`（≥8 字符）、`constraints`、`object`（docQA：scope/match/note）、
  `evidence`（repo/chunk_id/heading/quote）、`context_used`、`judge`、`batch_id`、`status`。
- 允许读完整冻结 README（`scripts/content_store.py --repo ...`），并在记录中标记 `full_readme`。

### 6.2 失败与重试

- 执行失败：`status=NEEDS_RETRY`，不进入最终集合；批次可重试，按 `pair_id` 去重。
- 证据不足：`status=INSUFFICIENT_EVIDENCE`，单列，不当作执行失败。
- 真实负例：正常 `not_relevant`，与失败、证据不足分开统计。

### 6.3 双判与一致性（在查看任何系统成绩之前完成）

- 抽样：新增 pair 的 **10%**，按 `sha256(pair_id + "phase3d-recheck-2026-12-06")` 排序取前 `ceil(0.10N)`。
- 独立性：第二次判定看不到第一次的标签与理由，卡片完全一致。
- 指标：四分类 Cohen's κ、原始一致率、按类一致率、混淆矩阵。
- 阈值：κ ≥ 0.60 通过；0.45 ≤ κ < 0.60 触发 rubric 复核并重判受影响样本；κ < 0.45 全量重判。
- 分歧：交第三位 judge；它看题面、冻结 README 与两个标签（不看理由），自主重判；
  结果记 `source=adjudication`。
- 记录实际发生的机器判定与人工复核：**本轮无人工复核**，报告中不得暗示存在人工确认。

---

## 7. 指标与统计

### 7.1 主口径

| 任务 | 深度 | 主指标 |
|---|---:|---|
| discovery | **10** | repo-level strict nDCG@10 |
| docQA | **5** | repo-level strict nDCG@5 |
| overall（主） | 每题对应深度 | 对 164 条 query 的 strict nDCG 取宏平均（discovery@10 / docQA@5） |

strict nDCG：gain 为 0/1（只有 `relevant` 得 1），IDCG 取 `min(#relevant, k)`；
宏平均即对 query 等权平均。`ambiguous` 不进任何分母，`not_relevant` 只是负例。

### 7.2 次指标与分组

- strict Recall@1/5/10、MRR、strict nDCG@5/10、graded nDCG@10（gain `2^grade−1`）。
- lenient Recall@10、lenient nDCG@10（`relevant ∪ partially_relevant`）。
- Evidence Hit@10、Span Recall@10、Full Evidence@10、unjudged@10。
- 分组：overall、discovery、docQA、semantic discovery、multi-relevant、**docQA 对象明确**、
  **docQA 对象有歧义**（单列 query 数）。
- 辅助表：统一 @10（与 Phase 2/3A/3B/3C 衔接），并注明 docQA 第 6–10 名判定覆盖率
  （已判槽位 / 全部槽位）。该表不用于主结论。

### 7.3 主要比较与置信区间

- **hybrid − BM25**：主指标（overall strict nDCG@task-depth）差值 + 95% 配对 bootstrap CI；
  同时给出 nDCG@10、R@10、MRR、Evidence Hit@10、Span Recall@10 的差值与 CI。
- 配对 bootstrap：**10,000** 次重采样，按 query 配对，`numpy.random.default_rng(20261205)`，
  取 2.5/97.5 百分位；同时报告 P(Δ>0)。
- **semantic discovery 子集**：单列样本数，报 **dense − hybrid** 的 nDCG@10 差值与 95% CI。
- 无论领先、持平还是反转，全部按本协议报告；不因结果更换主指标或口径。

---

## 8. test qrels 的生成与验收

版本：`dsh-readme-eval/v4-test`，目录 `data/eval_reviewed/v4_test/`。

验收（全部通过才允许算分）：

| 检查 | 判据 |
|---|---|
| query 齐全 | 164 条，query_id 与 v2 完全一致 |
| pair 状态完整 | 池内每个 pair 恰有一个最终标签 |
| 无重复 | `(query_id, repo)` 唯一 |
| 继承对账 | v2 标签 + v2 修订 + 558 条 expansion 记录可逐项解释 |
| 池外正例 | 全部保留并有来源 |
| 降级引文 | 已移出正例证据集合，审计记录完整 |
| 正例证据 | 每个正例有可定位 span，或在 backfill 记录中明确说明 |
| 哈希 | qrels 的 sha256 在任何系统评分之前写入 manifest |

---

## 9. 交付物与复现

| 产物 | 路径 |
|---|---|
| 本协议 / 配置 / 冻结记录 | `reports/PHASE3D_PROTOCOL.md`、`configs/phase3d_test.json`、`results/phase3d_test/PROTOCOL_FREEZE.json` |
| docQA 物体范围表 | `data/phase3d_test/object_scope/docqa_object_scope.jsonl` |
| 三套逐题排名 | `results/phase3d_test/rankings/*.jsonl` |
| 候选池与溯源 | `results/phase3d_test/pool/*` |
| 继承表 | `data/phase3d_test/inheritance/*` |
| 盲判 / 复判 / 裁决 / 补标 | `data/phase3d_test/{out,recheck,adjudication,backfill}/` |
| test qrels 与证据 | `data/eval_reviewed/v4_test/*` |
| 逐题指标与汇总 | `results/phase3d_test/per_query_*.jsonl`、`phase3d_tables.md/json` |
| manifest | `results/phase3d_test/PHASE3D_ARTIFACTS.json` |
| 报告 | `reports/PHASE3D_TEST_REPORT.md` |

复现命令（最终脚本在交付时固定并计入 manifest）：

```bash
python scripts/phase3d_object_scope.py --build      # 检索前：docQA 物体范围
python scripts/phase3d_retrieve.py --all            # 三套系统 + 排名校验
python scripts/phase3d_pool.py                      # 候选池 + 溯源
python scripts/phase3d_inherit.py                   # 继承表（含 558 对账）
python scripts/phase3d_batches.py --build           # 盲判批次
python scripts/phase3d_ingest.py --ingest           # 校验、引文定位、合并
python scripts/phase3d_recheck.py --sample 0.10     # 双判 + κ + 裁决
python scripts/phase3d_backfill.py                  # 继承正例补证据
python scripts/phase3d_build_qrels.py               # v4-test qrels + 验收
python scripts/phase3d_evaluate.py                  # 主表 + bootstrap
python scripts/phase3d_tables.py                    # 汇总表
python scripts/make_phase3d_manifest.py             # manifest（报告定稿后重跑以纳入最终哈希）
```

---

## 10. 冻结声明

- 本协议在**任何 test 检索、判定、评分之前**完成并哈希；顺序由 `PROTOCOL_FREEZE.json` 的时间戳与输入哈希证明。
- 本协议不包含任何来自 test 排名的信息；唯一已存在的 test 结果是 Phase 2 的 BM25 汇总值，已在 §1 声明。
- 出现任何偏离（脚本 bug、批次失败、重跑）都记入 `PROTOCOL_DEVIATIONS.md`，并在最终报告中单列。
