# Phase 3C — dev 盲判、证据补全、v3-dev 与复评

- 语料：24,339 repos，`md_cap512` 239,037 chunks，`dataset_id` `sha256:ef566c55…168c`（未改动）
- 查询：**dev 171 条**（test 未检索）
- 三个系统（冻结排名，未重新检索）：BM25 `md_cap512` k1=2.0 b=0.75 max；Dense `qwen3_emb_06b_hctx`；Hybrid RRF k=10, w_bm25=1.5, w_dense=1.0
- 池深：discovery 10 / docQA 5（沿用 3B）
- Judge：`deepseek-official/deepseek-flash`（与两个检索器都不是同一模型族）
- 硬件：RTX 5070（sm 12.0，12.79 GB）+ 16 核 / 33.4 GB RAM

> 所有结论都来自 dev。本轮止于 **v3-dev + 复评报告**；test、pooled judging（v3 之外的新池）、reranker、生成模型均未执行。

> ⚠ **已修订（Phase 3C 定向修订）**
>
> 本报告记录的 **v3-dev** 后来被 docQA 对象身份复核修订为 **v3.1-dev**：
> Phase 3C 新增的 197 个 docQA 正例（85 relevant + 112 partial）经逐条复核后**全部判为对象错误**，
> 降为 `not_relevant`。因此：
>
> - 本报告的 **v3 主表、分组表、bootstrap、结论数字都基于 v3**，保留作为历史记录，**不再是当前 qrels 的结果**；
> - 当前版本是 **v3.1-dev**（strict relevant 466 → **381**，partial 489 → **377**），
>   复评结果与修订说明见 **`reports/PHASE3C_REVISION_REPORT.md`**；
> - 下文 §6 与 §7 中涉及 `q-technical_power_user-029` 和 semantic discovery 路由的两处结论
>   已就地更正，并标注为「修订记录」。

---

## 0. 首页：三个问题的直接回答

**Q1 — 1,789 个新增候选里，有多少真正满足需求？哪些是 BM25 单路漏掉的？**

| 标签 | 数量 | 占比 |
|---|---:|---:|
| relevant | **206** | 11.5% |
| partially_relevant | **483** | 27.0% |
| not_relevant | 1,097 | 61.3% |
| ambiguous | 3 | 0.2% |

即 **689 个（38.5%）新候选至少部分满足需求**，其中 206 个完全满足。
在这 206 个新 relevant 中，**BM25 的 top-10 只覆盖 66 个（32.0%）**，dense 覆盖 **164 个（79.6%）**，
hybrid 覆盖 104 个（50.5%）。**94 个新 relevant 只有 dense 找到**，只有 8 个是 BM25 独有。
也就是说：**这批被 BM25 单系统成池挡在 qrels 之外的真相关仓库，绝大多数只有 dense 能召回。**

**Q2 — 用 v3-dev 后，hybrid 相对 BM25 的优势扩大、缩小还是反转？semantic discovery 上如何？**

- **整体优势扩大**：hybrid − BM25 的 nDCG@10 差从 **+0.0416** → **+0.0716**
  （95% CI 从 [+0.0158, +0.0672] 变为 [+0.0480, +0.0960]），R@10 差从 +0.0480 → **+0.0805**，
  span recall@10 差从 +0.0702 → **+0.1275**。方向没变，幅度约翻倍，且全部显著。
- **semantic discovery 发生反转**：BM25 0.536 → **0.368**，dense 0.397 → **0.626**，hybrid 0.662 → **0.535**。
  **在 v3 上 dense 单路（0.626）已经超过 hybrid（0.535）**，BM25 垫底。
  这是 Phase 2 以来一直被 BM25 成池掩盖的事实：dense 的语义能力真实存在，只是旧 qrels 无法承认它。

**Q3 — 当前证据是否仍支持把冻结 hybrid 作为默认检索器？独立 test 前还有哪些规则要定稿？**

**仍然支持，但需要限定。** hybrid（0.796 nDCG@10 / 0.831 R@10）仍是 strict overall 最好的一档，
且 unjudged@10 最低（0.1415）。但 v3 暴露了两个它不再领先的维度：

| 维度 | 谁最好 | hybrid |
|---|---|---|
| strict overall nDCG@10 / R@10 | **hybrid**（0.796 / 0.831） | — |
| semantic discovery nDCG@10 | dense（0.626），**但差值不显著** | 0.535 |
| multi-relevant nDCG@10 | **hybrid**（0.705） | — |
| lenient R@10 | **dense**（0.8054） | 0.6618 |
| graded nDCG@10 | **hybrid**（0.7328） | — |
| unjudged@10 | **hybrid**（0.1415） | — |

因此结论是：**hybrid 作为默认检索器仍然成立**。semantic discovery 上 dense 领先
（0.626 vs 0.535），但该差值 95% CI 跨 0，**只能作为待验证假设**，不写成路由规则。

test 之前需要定稿的规则见 §8。

---

## 1. 先修证据评测与正文读取

### 1.1 证据匹配修正（仓库身份 + 正文匹配）

**缺陷**：3A/3B 的 `evidence_metrics` 把 top-K 仓库的 chunk 展平成一个池，
`chunk_covers_span` 只比对正文文本，**没有校验 chunk 是否属于该 span 的仓库**。
在这个满是近重复插件的语料里，兄弟仓库的样板文字会顶替真正的证据。

**修正**（`scripts/dense_metrics.py`）：

- `chunk_covers_span(..., chunk_repo, ...)` 先判 `chunk_repo == ev["repo"]`，不一致直接 False；
- `evidence_metrics(..., require_repo_match=True, allow_section=False)`：默认开启仓库校验，
  并关闭"仅 heading 相同就算命中"的旧回退（heading 相同但正文不含 span 不算证据）。

**回归检查 `q-beginner-009`**：该 query 有 7 个 `opencode` 族近重复仓库，
标注证据属于 `1624318455/dsh-plugin-adapter`（"Free OpenCode Zen models… No API key. No registration."）。
兄弟仓库 README 里同样的样板文字让旧评测器误判为命中；修正后不再命中。
**全 dev 只有这 1 条 query 的 evidence 结论改变**。

用修正后的评测器重算 v2（与 3B 相同的冻结排名）：

| 系统 | evidence hit@10（旧） | **hit@10（修正）** | span recall@10（旧） | **spanR@10（修正）** |
|---|---:|---:|---:|---:|
| BM25 | 0.7485 | **0.7427** | 0.7311 | **0.7252** |
| Qwen3 + heading | 0.6667 | 0.6667 | 0.6560 | 0.6560 |
| frozen hybrid | 0.8246 | **0.8187** | 0.8013 | **0.7954** |

与任务给定的期望值（hybrid 0.8187 / 0.7954，BM25 0.7427 / 0.7252）**逐位吻合**。
下文所有 v2/v3 比较都用这个修正后的 evaluator，因此补标收益不会被代码修复污染。

### 1.2 正文读取入口（不再全量扫描）

**问题**：`query_hybrid.py` 为了取几段正文会流式扫描全部 239,037 个 chunk（约 10 s/次），
judge 也需要按 chunk_id 或 repo 读取冻结正文。

**实现**（`scripts/content_store.py`）：从冻结语料与 `md_cap512` 构建 SQLite 索引
`data/index/content.sqlite`（667 MB，2.4 s 建 repos + 7.3 s 建 chunks），两张表：

- `chunks(chunk_id PK, repo, heading_path, chunk_index, token_count, text)`
- `repos(full_name PK, readme, readme_url, description, language, stars)`

**一致性验证**（`--verify --sample 300`）：8/8 通过 —— chunk 文件 hash、chunk stream hash、dataset_id、
chunk 数（239,037）、repo 数（24,339）、无孤儿 chunk、**300 个随机 chunk 的正文/仓库/heading 与冻结源逐字节相同**、
**300 个随机 repo 的 README 逐字节相同**。judge 与 `query_hybrid.py` 共用这一个入口。

### 1.3 正常查询入口的实测延迟

用 `scripts/query_hybrid.py` 的真实路径（`HybridSearcher` + content store），3 轮 × 171 query = 513 次：

| 阶段 | P50 | P95 | P99 |
|---|---:|---:|---:|
| 纯检索（BM25 + dense + 聚合 + RRF + 证据选择，不含正文） | **103.5 ms** | 116.4 ms | 123.5 ms |
| 证据正文取出（chunk_id → SQLite） | **1.5 ms** | 4.4 ms | 5.6 ms |
| **收到问题 → 可引用证据正文可用** | **105.4 ms** | **118.9 ms** | 126.5 ms |

阶段 P50：query 编码 66.1 ms、BM25 检索 11.0 ms、dense 向量检索 23.1 ms、RRF 融合 0.48 ms、证据选择 0.25 ms。
冷启动：进程就绪 46.7 s（索引 + 模型），首个 query 16.1 s（CUDA 预热）。

> 该测量在**有其他进程占用 GPU 的桌面上**完成；同一条命令在机器空闲时的同一轮测量为
> P50 71.3 ms / P95 78.3 ms。**run-to-run 方差约 ±35%**，报告以较保守的 105.4 ms 为准。
> content store 把正文取出从 ~10 s 降到 **1.5 ms**，这是本轮的实际工程收益。

---

## 2. 盲判

### 2.1 协议与执行

- 池内 2,493 pair → **1,789 个 `new_to_judge`**（与有效已判集合交集 **0**，已断言），704 个继承已有判定。
- **judge 视图只含**：问题、候选仓库、仓库描述、README 摘录、heading 列表、池surfaced 的段落。
  **不含**检索器名称、名次、分数、`judged_before`、旧标签、seed 身份。溯源表
  `results/phase3b/phase3c_pool_dev_v1.jsonl` 单独保存，判定后才按 `pair_id` 关联。
- **1,402 张卡的预览达到 700 字符上限**：因此每张卡额外提供 `readme_excerpt`（≤2,600 字符，
  含 preview 所在 section 与优先 section），并明确允许 judge 用
  `python scripts/content_store.py --repo <name>` 读完整 README、
  `--chunk <id> --json` 读单段、`--sections` 拿 chunk_id。judge 自行记录 `context_used`。
- 四类标签：`relevant` / `partially_relevant` / `not_relevant` / `ambiguous`；
  每条判定带简短理由；多约束问题逐项记录 `satisfied` / `missing` / `unconfirmed`；
  relevant/partial **必须**给出 repo + heading + chunk_id + 逐字引文。
- **判定配置在批量前冻结**：`configs/phase3c_judging.json`（rubric、prompt 版本、批次计划、抽样种子、
  双判比例、低一致性策略、裁决规则）+ `configs/phase3c_judge_prompt.md`（prompt 正文）。
- 批次：**75 批 × 24 卡**，`data/phase3c/batches/batch_XXX.json` → `data/phase3c/out/batch_XXX.jsonl`。
- **断点续跑**：以 `batch_id` 为单位，`--status` 显示 75 done / 0 pending；中途一次额度中断丢失了 39 个
  批次，重跑时只补这 39 个（前 36 个直接复用磁盘产物），最终 `missing_in_batch = 0`。
- **失败与证据不足分开记录**：`NEEDS_RETRY:` 前缀表示判定失败（需重试），
  `INSUFFICIENT_EVIDENCE:` 表示文档确实沉默（按 rubric 记 ambiguous）。本轮最终
  **NEEDS_RETRY 0 条、INSUFFICIENT_EVIDENCE 3 条**（即 3 个 ambiguous）。

### 2.2 引文校验

每条 positive 判定都必须带逐字引文。自动校验把引文在该仓库冻结 README 中定位并记录字符区间：

- **1,440 / 1,440 条引文全部验证通过（100%）**。
- 其中 1 条是"引文真实、但 chunk_id 指错段"：脚本定位到真正包含它的 chunk 并修正，
  记为 `repaired`。**0 条伪造引文**。
- 每条 evidence 记录 `repo`、`heading_path`、`chunk_id`、`quote`、`char_start`/`char_end`。

### 2.3 继承正例的证据补全

池内 95 个继承正例（244 relevant + 6 partial 中缺 evidence 的那部分）没有证据 span。
单独跑 5 个补证据批次（**标签不变，只找引文**）：**95/95 找到证据，0 not_found**。
合并后：**继承正例 266 个全部有 evidence（完成率 100%）**；新增正例 689 个全部带 evidence。
标签来源保留在 `source` 字段（`qrels_v2_label` / `qrels_v2_revision` / `phase2_expansion_v1` /
`phase3c_blind_judgment` / `adjudication`）。

### 2.4 一致性

按协议对 10% 新 pair 做**独立双判**（第二次判定看不到第一次结果）：

| 项 | 值 |
|---|---|
| 复判 pair 数 | **179**（1,789 的 10.01%） |
| 原始一致率 | **0.7933** |
| **Cohen's κ（四类）** | **0.6225** |
| 期望一致率 | 0.4524 |
| 分歧数 | 37 |
| 判定 | **acceptable（≥0.60，无需重判）** |

按类一致率：not_relevant 0.882、relevant 0.810、partially_relevant 0.596、ambiguous 0.000（仅 1 例）。

主要分歧类型（共 37）：

| 类型 | 数量 |
|---|---:|
| not_relevant → partially_relevant | 12 |
| partially_relevant → not_relevant | 10 |
| partially_relevant → relevant | 9 |
| relevant → partially_relevant | 4 |
| ambiguous ↔ not_relevant | 2 |

**分歧集中在 partial 与相邻类别的边界**，即"缺一条约束算 partial 还是 not_relevant"。这与 rubric 的
R2（沉默不算负例）直接相关：两位 judge 对"README 没提到"的容忍度不同。

按协议：37 个分歧全部交给**第三位裁决者**（看到两个标签但不看理由，自主重判），
裁决结果 **37/37 采纳**（`results/phase3c/adjudication.jsonl`，`source=adjudication`）。
裁决后标签分布：relevant 206、partial 483、not_relevant 1,097、ambiguous 3。

**人工复核**：本轮**没有发生人工复核**——所有判定由机器 judge 完成，其中 179 个经过独立机器复判、
37 个经过机器裁决。报告不把机器裁决称为人工复核。

---

## 3. v3-dev 的生成与验收

以**完整 v2-dev** 为底，追加 Phase 3C 判定与证据，池外标签一并继承（v2 三个列表 + 历史 389 条负例 +
v2 显式修订）。产物在 `data/eval_reviewed/v3/`，v2 未被修改。

| 项 | v2 | v3 |
|---|---:|---:|
| queries | 171 | 171 |
| strict relevant pair | 260 | **466** |
| partially_relevant pair | 6 | **489** |
| ambiguous pair | 84 | 87 |
| 已判 pair 合计（含负例） | 743 | **2,532** |
| evidence span | 263 | **1,788** |

**验收（12/12 全部 PASS）**：

| 检查 | 结果 |
|---|---|
| 171 条 query | PASS |
| 原有 260 个 strict relevant pair 全部保留且仍为 relevant | PASS |
| v2 的 relevant pair 集合是 v3 的子集 | PASS |
| 未进池的 16 个既有 relevant pair 仍存在 | PASS |
| 其中 14 个是 seed | PASS |
| 16 个未进池 pair 仍为 relevant | PASS |
| 1,789 个新 pair 全部有判定 | PASS |
| 无多余判定（判定集 == 新 pair 集） | PASS |
| 无重复判定 | PASS |
| 标签合法 | PASS |
| 正例均带证据 | PASS |
| 引文全部验证 | PASS |

**重复/缺失/引文**：新 pair 判定 1,789 条，重复 0、缺失 0、引文校验失败 0。
逐条最终状态可在 `data/eval_reviewed/v3/judged_pairs_v3.jsonl` 与
`eval_dev.jsonl[*].v3.added_pairs` 追溯。

---

## 4. 复评：同一批冻结排名，只换 qrels

### 4.1 主表

Strict（只算 `relevant_repos`）、lenient（加 `partially_relevant_repos`）、graded（gain = 2^grade−1）。
所有 repo 指标都按系统**实际输出的 top-10** 计算。

**v2（修正后）** — 已判 743 pair、strict 260：

| 系统 | R@10 | MRR | nDCG@10 | graded nDCG@10 | lenient R@10 | evidence hit@10 | span recall@10 | full evidence@10 | unjudged@10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | **0.8659** | 0.8037 | **0.7988** | **0.8002** | **0.8659** | 0.7427 | 0.7252 | 0.7018 | 0.5988 |
| Qwen3 + heading | 0.7473 | 0.5864 | 0.5976 | 0.5962 | 0.7442 | 0.6667 | 0.6560 | 0.6374 | 0.8801 |
| frozen hybrid | 0.9138 | **0.8420** | 0.8404 | 0.8400 | 0.9144 | **0.8187** | **0.7954** | 0.7661 | 0.6228 |

**v3** — 已判 2,532 pair、strict 466：

| 系统 | R@10 | MRR | nDCG@10 | graded nDCG@10 | lenient R@10 | evidence hit@10 | span recall@10 | full evidence@10 | unjudged@10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 0.7502 | 0.8269 | 0.7247 | 0.6415 | 0.5339 | 0.9181 | 0.4519 | 0.1988 | 0.1994 |
| Qwen3 + heading | 0.7835 | 0.6924 | 0.6681 | 0.7184 | **0.8054** | 0.9532 | **0.6369** | **0.2398** | 0.2111 |
| **frozen hybrid** | **0.8307** | **0.8797** | **0.7964** | **0.7328** | 0.6618 | **0.9708** | 0.5794 | **0.2398** | **0.1415** |

### 4.2 分母口径（必须与数字一起读）

- **strict recall / nDCG / MRR**：分母是该 query 的 `relevant_repos`。`ambiguous` 完全排除出分母；
  `not_relevant` 只是永不得分，不影响分母。
- **lenient**：分母加上 `partially_relevant_repos`。
- **graded**：grade 2 → gain 3，grade 1 → gain 1，`ambiguous` 不计入理想 DCG。
- **unjudged@10**：10 个槽位中"没有任何判定"的比例；`not_relevant` 算已判定。
- **evidence 指标**：分母是该 query 的已标注 span 集合；**没有 span 的 query 跳过，不算 0 分**；
  未被检索到的仓库的 span 无法被覆盖，按 miss 计入。v3 里 171 条 query 全部有 span。
- **`full_evidence@10` 显著下降（0.70 → 0.20）不是系统变差**：v3 给每条 query 标注了更多 span
  （平均 1.5 → 10.5 个），"全部 span 都被覆盖"自然变难。这是分母扩张，不是退化。

### 4.3 指标变化的解释

| 现象 | 原因 |
|---|---|
| 三系统 R@10 全部下降（BM25 0.866→0.750） | strict 分母从 260 涨到 466。新 positive 里大量是只有 dense 能召回的仓库，没有任何系统能全部覆盖 |
| dense 的 R@10 反超 BM25（0.747→0.783 vs 0.750） | 因为新 relevant 的 80% 在 dense 的 top-10 里、只有 32% 在 BM25 里（§5） |
| evidence hit@10 大涨（0.74→0.92 等） | 证据从 263 个 span 扩到 1,788 个，覆盖 171/171 条 query，更多 query 的证据落在被检索到的仓库里 |
| span recall@10 下降（BM25 0.725→0.452） | span 分母扩大 6.8 倍，且新增 span 大量属于 BM25 召不到的仓库 |
| unjudged@10 大幅下降（0.60→0.20） | 2,532 个已判 pair 覆盖了几乎全部 top-10 槽位 |
| hybrid 的 span recall 反超 BM25（0.579 vs 0.452） | hybrid 召回了更多带新 span 的仓库；BM25 在新 span 上几乎无覆盖 |

### 4.4 分组

nDCG@10 / R@10：

| 分组 | n | v2 BM25 | v2 dense | v2 hybrid | **v3 BM25** | **v3 dense** | **v3 hybrid** |
|---|---:|---|---|---|---|---|---|
| overall | 171 | 0.799 / 0.866 | 0.598 / 0.747 | 0.840 / 0.914 | 0.725 / 0.750 | 0.668 / 0.783 | **0.796 / 0.831** |
| plugin_discovery | 95 | 0.720 / 0.790 | 0.490 / 0.629 | 0.773 / 0.855 | 0.632 / 0.663 | 0.578 / 0.709 | **0.706 / 0.745** |
| documentation_qa | 76 | 0.897 / 0.961 | 0.732 / 0.895 | 0.924 / 0.987 | 0.841 / 0.859 | 0.781 / 0.877 | **0.910 / 0.938** |
| **semantic discovery** | 25 | 0.536 / 0.623 | 0.397 / 0.517 | 0.662 / 0.777 | 0.368 / 0.379 | **0.626 / 0.721** | 0.535 / 0.552 |
| constrained discovery | 25 | 0.645 / 0.691 | 0.448 / 0.597 | 0.673 / 0.739 | 0.596 / 0.620 | 0.496 / 0.644 | **0.639 / 0.683** |
| multi_relevant | 81 | 0.800 / 0.873 | 0.362 / 0.430 | 0.820 / 0.904 | 0.611 / 0.608 | 0.627 / 0.691 | **0.705 / 0.729** |

**semantic discovery 是本轮最重要的结论**：v2 上 BM25（0.536）> dense（0.397），
v3 上 dense（0.626）> hybrid（0.535）> BM25（0.368）。原来的排序完全是成池偏差造成的。

### 4.5 配对 bootstrap（hybrid − BM25，10,000 次重采样）

| qrels | 指标 | Δ | 95% CI | P(Δ>0) |
|---|---|---:|---|---:|
| v2 | nDCG@10 | +0.0416 | [+0.0158, +0.0672] | 0.9993 |
| v2 | R@10 | +0.0480 | [+0.0175, +0.0813] | 0.9994 |
| v2 | span recall@10 | +0.0702 | [+0.0234, +0.1199] | 0.9990 |
| **v3** | **nDCG@10** | **+0.0716** | **[+0.0480, +0.0960]** | 1.0000 |
| **v3** | **R@10** | **+0.0805** | **[+0.0512, +0.1130]** | 1.0000 |
| **v3** | **span recall@10** | **+0.1275** | **[+0.1017, +0.1558]** | 1.0000 |
| v3 | MRR | +0.0529 | [+0.0211, +0.0848] | 0.9994 |

**补池后 hybrid 的优势不但没有消失，反而扩大**，且仍全部显著。

### 4.6 docQA 的池深限制

docQA 只成池到深度 5，第 6–10 名大多从未判定：

| qrels | 系统 | R@5 | nDCG@5 | 6–10 已判槽位 | coverage 6–10 |
|---|---|---:|---:|---:|---:|
| v2 | BM25 | 0.9474 | 0.8924 | 1/380 | 0.0026 |
| v2 | frozen hybrid | 0.9605 | 0.9158 | 2/380 | 0.0053 |
| v3 | BM25 | 0.8250 | 0.8308 | 39/380 | 0.1026 |
| v3 | Qwen3 + heading | 0.8575 | 0.7825 | 19/380 | 0.0500 |
| v3 | frozen hybrid | 0.8536 | 0.8781 | **138/380** | **0.3632** |

**因此 docQA 的 @10 数字不可用于跨系统比较**（6–10 名有 64%–95% 未判定）。
docQA 一律以 **@5** 报告：v3 上 dense 0.8575 略高于 hybrid 0.8536 / BM25 0.8250（R@5），
hybrid 的 nDCG@5 最高（0.8781）。这是本报告唯一使用 @5 的地方。

---

## 5. 谁找到了新增正例

对 1,789 个新 pair 中判为 positive 的 689 个，检查它们是否出现在各系统**冻结的 top-10** 中：

| pair 集 | 系统 | 命中 | 比例 | 该系独有 |
|---|---|---:|---:|---:|
| **206 个新 relevant** | BM25 | 66 | **0.3204** | 8 |
| | Qwen3 + heading | 164 | **0.7961** | **94** |
| | frozen hybrid | 104 | 0.5049 | 3 |
| | 无人命中 | 0 | — | — |
| **689 个新 positive** | BM25 | 179 | **0.2598** | 29 |
| | Qwen3 + heading | 547 | **0.7939** | **356** |
| | frozen hybrid | 304 | 0.4412 | 22 |
| | 无人命中 | 0 | — | — |

206 个新 relevant 的命中组合：
`dense` 独有 94、`dense+hybrid` 43、`bm25+dense+hybrid` 27、`bm25+hybrid` 31、`bm25` 独有 8、`hybrid` 独有 3。

**解读**：新增正例的候选池显然偏向 dense——它们本来就是 dense 在 3B 池里贡献的候选
（885 个 dense-only 卡）。这既是 3C 的价值（补上了 BM25 看不到的相关仓库），
也意味着**这批标签对 dense 相对有利**。第三点很重要：即便如此，
**hybrid 的 strict overall 仍然第一**，说明它靠的是排序质量而不是被偏好。

按 task type 的新 positive 命中组合：

| task | 组合计数 |
|---|---|
| discovery | dense 299、dense+hybrid 93、bm25+hybrid 33、bm25 29、hybrid 22、三者 16 |
| docQA | bm25+hybrid 58、dense 57、bm25+dense+hybrid 43、dense+hybrid 39 |

docQA 的新 positive 里 `bm25+hybrid` 最多（58），而 discovery 里 `dense` 独有最多（299）——
与"docQA 靠词面、discovery 靠语义"的直觉一致。

---

## 6. 分数变化的实例

hybrid 变化最大的几条（`results/phase3c/analysis.json`）：

| query | 类型 | relevant 数 v2→v3 | nDCG v2→v3 | Δ | 解释 |
|---|---|---|---:|---:|---:|---|
| `q-plugin_developer-001` | semantic | 2 → 7 | 0.877 → 0.393 | −0.484 | 原来只认 2 个仓库，补池后确认了 5 个新相关仓库，系统只召回其中 2 个，分母变大 |
| `q-web_profile-002` | semantic | 3 → 11 | 1.000 → 0.564 | −0.436 | 从"满分"变"及格"：新标注了 8 个相关仓库，hybrid 只覆盖 3–4 个 |
| `q-beginner-002` | semantic | 2 → 6 | 1.000 → 0.594 | −0.406 | 同上；这条在 3A 里是 BM25-only 命中，现在发现另外 4 个也相关 |
| `q-technical_power_user-029` | limitations | **1 → 5** | 0.431 → 0.884 | **+0.453** | **修订：v3 新增的 4 个 relevant 全是对象错误的 docQA 候选；v3.1 复评后回到 1 个相关仓库，hybrid nDCG 回到 0.431** |
| `q-vague_requirement-022` | configuration | 1 → 2 | 0.387 → 0.850 | **+0.464** | 新增一个相关仓库且 hybrid 排第 2 |
| `q-devops_infra-030` | commands | 1 → 3 | 0.000 → 0.317 | **+0.317** | 补池确认了 2 个此前未判的 `dsh-plugin-store` 同族仓库 |

> **修订记录（Phase 3C 定向修订，见 `PHASE3C_REVISION_REPORT.md`）**
>
> 本节此前写成"relevant 数 1 → 2"并解释为"3A 的 dense-only 命中 `chr003/dsh-subagent-model-picker`
> 在 v3 被确认 relevant"。**这两点都不对**：
>
> 1. `chr003/dsh-subagent-model-picker` **在 v2 就已经是 relevant**（v2 的 `relevant_repos` 里只有它），
>    不是 v3 新确认的；
> 2. v2→v3 的相关仓库数是 **1 → 5**（另加 1 个 partial）。新增的 4 个 relevant 全部是
>    docQA 候选，在 v3.1 的对象身份复核中**全部降为 not_relevant**——它们描述的是别的插件。
>
> 因此这个 +0.453 的"涨分"来源是：**hybrid 把这 4 个对象错误的候选排得很高，它们在 v3 里被
> 错误计分**。v3.1 复评后该题只剩 `chr003/dsh-subagent-model-picker` 一个正例，
> hybrid nDCG@10 回到 **0.431**（与 v2 相同），BM25 回到 **0.000**。
> 也就是说这不是 dense/hybrid 的胜利，而是 **3C docQA 误标制造的假涨分**。

**`q-plugin_developer-001` 是反例**：v2 只标注 2 个相关仓库时 hybrid 拿 0.877，
3C 补出 7 个相关仓库后降到 0.393。**这不是 hybrid 变差，而是旧 qrels 把它的成绩高估了。**

---

## 7. 结论

### 7.1 hybrid 相对 BM25

- **整体：优势扩大**（nDCG@10 +0.042 → +0.072，R@10 +0.048 → +0.081，span recall +0.070 → +0.128），
  全部 95% CI 不含 0。
- **semantic discovery：反转**，dense（0.626）> hybrid（0.535）> BM25（0.368）。
  hybrid 的 BM25 偏置（w=1.5）在这个子类上是负担。**但 dense − hybrid 的差值是 +0.0907，
  95% CI [−0.0277, +0.2087] 跨 0（n=25）**，只能作为待验证假设，不足以支撑路由决策。
- **multi-relevant / constrained / docQA：hybrid 仍第一。**

> **v3.1 修订后的补充**：docQA 误标修正后，BM25 在 docQA 上从 0.8407 升到 0.8971，
> dense 从 0.7810 降到 0.7317，hybrid 从 0.9097 升到 0.9242。整体排序仍是 hybrid 第一，
> 但 **BM25 与 hybrid 的 docQA 差距从 0.069 缩到 0.027**，而 dense 在 docQA 上明显垫底。

### 7.2 默认检索器

**冻结 hybrid 仍是默认检索器**，依据是 strict overall（0.796 nDCG@10 / 0.831 R@10）与最低
unjudged@10（0.1415），以及它在 multi-relevant、constrained、docQA 上的领先。

> **修订记录（Phase 3C 定向修订）**
>
> 本节此前写的是"必须加一条路由规则：semantic discovery 类查询应由 dense 承担（0.626 vs 0.535）"。
> 该结论**证据不足**，改为**待验证假设**：
>
> - 25 条 semantic discovery 上，dense 相对 hybrid 的 nDCG@10 平均差是 **+0.0907**，
>   但配对 bootstrap（10,000 次）的 95% 区间是 **[−0.0277, +0.2087]**，**跨 0**（P(Δ>0)=0.936）；
> - 25 条 query 的样本量不足以支撑"路由到 dense 一定更好"的工程决策，而路由本身会引入
>   分类错误、增加一套需要维护的规则；
> - 因此**保留冻结 hybrid 作为当前默认配置**，把语义路由记为待验证假设，
>   需要在更大的样本（test 或扩充 dev）上重测后再决定。
>
> 另需注意：v3.1 修订后 **docQA 上 dense 明显最差**（nDCG@5 0.7232 vs BM25 0.8924 / hybrid 0.9158），
> 所以"按类型路由"如果只看 semantic 就切到 dense，会牺牲 docQA。路由必须按 query 类型细分，
> 而不是"非 discovery 一律 dense"。

### 7.3 与 3B 结论的关系

3B 的推荐（hybrid 作默认）**没有被推翻**，但它当时的两条支撑在 v3 上被修正：

| 3B 的说法 | v3 的修正 | v3.1 修订后的说法 |
|---|---|---|
| dense 单路全面落后（nDCG 0.598 vs 0.799） | 差距缩小到 0.668 vs 0.725，且 dense 在 semantic discovery 与 lenient R@10 上反超 | v3.1 上 dense 0.6462 vs BM25 0.7498，差距重新拉开；dense 只在 semantic discovery 上领先，且该领先不显著 |
| hybrid 的互补性来自"BM25 保底" | 仍然成立，但 BM25 现在只覆盖 32% 的新 relevant；hybrid 的真正价值是**排序**而不是**候选覆盖** | 仍然成立；docQA 误标修正后，BM25 的候选覆盖优势在 docQA 上恢复（R@5 0.9474 vs dense 0.8684） |

---

## 8. 独立 test 前需要定稿的规则

1. **test 的 pooled judging 协议**：本轮只对 dev 补判。test 若沿用 v2 的 BM25 成池，
   同样的偏差会原样复现（dense 的 test `unjudged@10` 仍会接近 0.88）。**必须先对 test 做多系统成池再判。**
2. **evidence matcher 已定稿**（仓库身份 + 正文匹配，`require_repo_match=True`），
   test 必须用同一实现，否则数字不可比。
3. **docQA 深度**：当前成池 5，导致 @10 有 64%–95% 未判定。test 要么提到 10，要么只报 @5。
4. **partial 的边界**：37/179 分歧里 31 条与 partial 边界有关。需要在 test 前把
   "README 沉默" 的判定规则写成可执行的判据（例如：核心能力已证实 + 只缺一条非决定性约束 → partial；
   缺的是决定性约束 → not_relevant）。
5. **hybrid 权重需在 v3 上重调**：1.5:1.0 是 v2 的最优，v3 上 dense 的语义优势被证实，
   应重新扫权重（本轮**故意没有重调**，以保持与 3B 的可比性）。
6. **query 类型路由（待验证假设）**：semantic discovery 上 dense 领先 hybrid 0.091，
   但 25 条 query 的配对 bootstrap 95% CI 为 [−0.028, +0.209]，**跨 0**。
   路由规则需要先在更大样本上重测；**当前默认配置仍用冻结 hybrid**。

---

## 9. 交付物与复现

### 9.1 产物

| 产物 | 路径 |
|---|---|
| v3-dev qrels | `data/eval_reviewed/v3/eval_dev.jsonl`（sha 见 manifest） |
| v3 全量已判 pair（含负例） | `data/eval_reviewed/v3/judged_pairs_v3.jsonl`（2,532） |
| v3 新增 evidence | `data/eval_reviewed/v3/evidence_v3_added.jsonl`（1,525 span） |
| v3 manifest / 变更清单 | `data/eval_reviewed/v3/EVAL_MANIFEST_V3.json`、`V3_CHANGES.md`、`CHANGELOG.jsonl` |
| 盲判原始记录 | `data/phase3c/out/batch_*.jsonl`（75 批）、`results/phase3c/judgments_new.jsonl`（1,789） |
| 双判 / 裁决 | `results/phase3c/recheck.jsonl`（179）、`results/phase3c/adjudication.jsonl`（37）、`judge_agreement.json` |
| 引文校验 | `results/phase3c/quote_verification.json`（1,440/1,440） |
| 证据补全 | `results/phase3c/evidence_backfill.jsonl`（95） |
| 修正后 v2 证据复算 | `results/phase3b/evidence_v2_corrected.json` |
| 复评结果 | `results/phase3c/evaluation.json` + `per_query_{v2_corrected,v3}_{bm25,dense,hybrid}.jsonl` |
| 归因与实例 | `results/phase3c/analysis.json` |
| 汇总表 | `results/phase3c/phase3c_tables.md` / `.json` |
| 查询入口延迟 | `results/phase3c/query_entry_latency.json` |
| 内容索引 | `data/index/content.sqlite` + `results/phase3c/content_store_verify.json` |

### 9.2 复现

```bash
# 0) 正文索引（一次）
python scripts/content_store.py --build && python scripts/content_store.py --verify --sample 300

# 1) 证据评测修正 + 回归检查 + v2 重算
python scripts/evidence_eval.py --runs bm25 dense hybrid_selected --check
python scripts/evidence_eval.py --regression            # q-beginner-009

# 2) 盲判（分批；可断点续跑）
python scripts/phase3c_judging.py --build --batch-size 24
python scripts/phase3c_judging.py --status
python scripts/phase3c_judging.py --ingest
python scripts/phase3c_judging.py --repair-quotes
python scripts/phase3c_judging.py --verify-quotes

# 3) 继承正例证据补全
python scripts/phase3c_judging.py --build-backfill
python scripts/phase3c_judging.py --ingest-backfill

# 4) 一致性：10% 双判 → κ → 分歧裁决
python scripts/phase3c_recheck.py --build
python scripts/phase3c_recheck.py --ingest
python scripts/phase3c_recheck.py --kappa
python scripts/phase3c_recheck.py --build-adjudication
python scripts/phase3c_recheck.py --ingest-adjudication

# 5) v3-dev → 复评 → 归因 → 表
python scripts/phase3c_build_v3.py
python scripts/phase3c_evaluate.py
python scripts/phase3c_analyze.py
python scripts/bench_query_entry.py
python scripts/make_phase3c_tables.py
python scripts/make_phase3c_manifest.py
python scripts/smoke_test_phase3c.py
```

judge 批次由 `workflow` 编排（每批 1 个 agent，8 并发），prompt 与 rubric 冻结在
`configs/phase3c_judging.json` 与 `configs/phase3c_judge_prompt.md`。

---

### 9.3 对既有产物的改动

Phase 3B 的 inputs / configs / scripts 共 20 项做了 hash 复核，**19 项未变**。
唯一被修改的是 `scripts/query_hybrid.py`——本轮按任务要求把它的正文读取从"流式扫描
239,037 个 chunk"改成走 `content_store`，行为与输出格式不变，仅延迟从 ~10 s 降到 1.5 ms。
其余 3B 结果文件（`results/phase3b/*`）未改动；`evidence_v2_corrected.json` 是**新增**文件，
不覆盖任何 3B 产物。v2 qrels、Phase 2/3A 的索引与报告均未修改
（`smoke_test_phase3c.py` 校验 v2 dev sha256 仍为 `1ba92e1d522d…`）。

---

## 10. 已知限制

1. **补池仍然偏向 dense**：1,789 个新候选里 885 个是 dense 独有贡献，206 个新 relevant 里 94 个只有 dense 能找到。
   这使 v3 对 dense 相对有利。但**hybrid 在 strict overall 上仍然第一**，说明它的优势不只是标签偏好。
2. **只判了池内 pair**：完全没被三个系统召回的仓库仍然不可见，v3 的 recall 分母仍有上界性质。
3. **judge 是同族模型**：1,789 条主判、179 条复判、37 条裁决全部由 `deepseek-flash` 完成，
   **没有人工复核**。κ=0.6225 只度量两个同族 judge 的一致性，不能替代人工判断。
4. **partial 边界不稳**：37 个分歧里 31 个涉及 partial；这条边界是 v3 最脆弱的部分。
5. **evidence 指标的分母扩张**：span 从 263 涨到 1,788，`full_evidence` 从 0.70 掉到 0.20。
   这是标注密度变化，不是系统退化；跨版本比较 evidence 指标时必须同时看 span 数。
6. **延迟测量受桌面负载影响**：同一命令两次运行 P50 分别为 71.3 ms 与 105.4 ms。
7. **docQA @10 不可比**：6–10 名覆盖率只有 5%–36%。
8. **未做**：test 检索、v3 之外的新池、reranker、生成、前端、权重重调。
