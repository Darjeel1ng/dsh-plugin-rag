# Phase 3 Evaluation Protocol — Pooled Judging & Retrieval Comparison

- 版本：`phase3-eval-protocol/v1`（设计稿，本轮不执行 pooling）
- 适用对象：Phase 2 冻结的 335 条 query（dev 171 / test 164）与 24,339 条 Tier A corpus
- 数据集：`sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`
- 本轮状态：**协议设计完成；未启动任何 embedding / dense / hybrid 实验，未修改原始 qrels**

---

## 1. 为什么现有 qrels 不是完整 ground truth

Phase 2 的 ground truth 由两段构成：

1. 每条 query 有 1 个 seed repo（生成时指定，天然视为 relevant）；
2. 对 188 条 discovery query，用 **单一 BM25 配置（`md_cap512`）的 top-6 non-seed** 候选，交独立 agent 判定，得到 167 个额外 relevant repo。

问题不在于判定质量，而在于**候选池只来自一个系统**。用 Phase 2 已有的 4 个 BM25 索引做了池模拟（深度 10，结果见 `data/audit/pooling_simulation.json`）：

| 指标 | 数值 |
|---|---|
| 单个 BM25 配置的池大小 | 10 repo/query |
| 4 个 BM25 配置的并集 | **21.0 repo/query**（min 12 / max 30） |
| 单配置漏掉的当前 gold repo（502 个） | `fixed_w256` 20.1%、`fixed_w512` 18.1%、`md_cap1024` 18.3%、`md_cap512` 11.6% |
| Phase 2 判定范围 | 仅 non-seed 候选：**1,128** 个 pair（167 relevant / 151 ambiguous / 810 not_relevant）；另有 **335 个 seed**（构造上视为 relevant），relevant 标签合计 **502** |

**即使只是换一个 BM25 分块配置，11.6%–20.1% 的当前 gold repo 就不在池里。** 换成 dense 或 hybrid，新增的召回更不可能被现有 qrels 承认——这就是必须做 pooled judging 的直接原因。

因此：

> 现有 502 个 relevant 标签应理解为「Phase 2 pooled qrels v1」，而不是「语料里所有相关仓库」。

---

## 2. Qrels 版本体系

必须能够独立复现和区分三代评测结果，且**任何一版都不覆盖前一版**。

| 版本 | 内容 | 生成方式 | 状态 |
|---|---|---|---|
| `qrels-v1` | Phase 2 原始：335 query、502 relevant、151 ambiguous | Phase 2 流程 | 已冻结（本轮的审计对象） |
| `qrels-v2` | 人工审计修正版：在 v1 基础上按 `EVAL_REVIEW_DECISIONS_TEMPLATE.csv` 的裁决增删 | `apply_review_decisions.py --apply --version v2` | 待人工复核后生成 |
| `qrels-v3` | Phase 3 pooled 版：v2 + 多系统候选池的盲判结果 | 本协议 §3–§6 | Phase 3 执行 |

规则：

- 每个版本有独立目录 `data/eval_reviewed/<version>/`、独立 `eval_dev.jsonl` / `eval_test.jsonl`、独立 SHA-256。
- `data/eval_reviewed/CHANGELOG.jsonl` 追加式记录：来源 CSV、hash、base dataset id、每个文件的 sha256、变更摘要。
- 原始 `data/eval/` **只读**，任何脚本不得写入。
- 所有报告必须标注所用 qrels 版本；v1/v2/v3 的指标不得混在同一张表里比较。

---

## 3. 候选池构建（Phase 3，配置冻结后执行）

### 3.1 参与系统

| 系统 | 说明 | 每 query 深度 |
|---|---|---|
| `bm25` | Phase 2 选定配置（`md_cap512` + max + k1=2.0 b=0.75） | discovery 10 / docQA 5 |
| `dense` | Phase 3 选定的单向量检索器（模型在 dev 上选定后冻结） | discovery 10 / docQA 5 |
| `hybrid` | Phase 3 选定的融合方案（权重在 dev 上选定） | discovery 10 / docQA 5 |

可选加一个 `bm25-alt`（`fixed_w512`）作为 lexical 第二视角，仅在预算允许时加入——它能把池并集从约 21 提到约 26/query（实测 `mean_extra_from_multi_config = 11.0`）。

**深度理由**：docQA 的答案几乎总在 seed repo 内（Phase 2 已证明 R@10 = 0.93），加深池只会增加成本；discovery 的失败主要是语义漂移，需要更深池才能捕捉。深度 10 对 21 repo 的并集来说收益率已经下降（top-10 之后的边际新 relevant 通常 <2%），故不再加深。

### 3.2 合并与去重

- 以 **repository 粒度**合并（不是 chunk 粒度）：`full_name` 为键，命中任一系统即进入池。
- 每个 pair 保留 `found_by: ["bm25","dense","hybrid"]` 与各系统内部名次——**但在判定阶段对 judge 隐藏**（见 §4）。
- 已在 v1/v2 判定过的 pair 不再重复判定，直接继承原标签；只把"未判定 pair"送judge。
- 已知 relevant（seed）不需要判定，但要记录到池中，避免重复。

### 3.3 预计规模（基于实测外推）

| 场景 | 池并集/query | 池总 slot | 已判定 | 新增待判 pair |
|---|---:|---:|---:|---:|
| 仅 4 个 BM25 变体（实测） | 21.0 | 7,035 | 1,128 | ≈ 5,900 |
| + dense / hybrid（估计 +30~50% 新 repo） | 27–32 | 9,000–10,700 | 1,128 | **≈ 7,900–9,600** |

若只对 test 做 pooling（dev 复用现有标签做快速迭代），规模约为 **3,900–4,700** pair。

### 3.4 预算分配

- 每 25 个 pair 组成一个 judging 单元，预计 **316–384 个单元**（全量）或 **160–190 个**（仅 test）。
- 先判 `severity` 高的 strata：多约束 discovery（24 条 query）、multi-relevant 已有标签（82 条）、ambiguous 已存在（97 条）。
- **早停规则**：某 strata 连续 200 个新 pair 中 relevant 率 < 2% 时，该 strata 停止加深，记录为"已饱和"。
- 允许分批：先判 test 的 top-5 深度作为试点，估计新增 relevant 率，再决定是否加深到 10。

---

## 4. 盲判协议（blind judging）

判定者不得知道候选来自哪个系统，也不得看到系统名次。

1. 每个 pair 渲染为独立卡片：`query 文本 + 候选 repo 的 README 摘要（1–2 个 chunk，来自该 repo 的高分 chunk，与系统无关）+ heading/URL`，并注明"该仓库由检索系统召回，未标注来源"。
2. 卡片顺序用 `sha256(query_id + repo + salt)` 排序，salt 在判定结束后才公开；同一 query 的卡片顺序对每个 judge 一致。
3. 判定者只看 query 与 repo 内容，不接触任何指标、其他 judge 的结论或系统排名。
4. 已有 v1 标签不展示（避免 anchoring）；判定完成后再合并。
5. 每个 judge 的 prompt 模板、rubric、模型版本写入 `data/audit/phase3/judging_config.json`。

---

## 5. 判定类别与 qrels 映射

| 判定 | 含义 | qrel grade | 进入指标 |
|---|---|---:|---|
| `relevant` | 明确满足 query 的**全部**显式要求 | 2 | 是 |
| `partially_relevant` | 满足核心需求，但缺少至少一个显式约束（多约束 query 常见） | 1 | 取决于口径（见 §6） |
| `not_relevant` | 不满足核心需求，或只是词面重叠 | 0 | 是（作为负例） |
| `ambiguous` | 证据不足以判断（不是"看起来没关系"） | — | **排除出分母**，单独报告 |

- `ambiguous` 不计入 relevant，也不计入 not_relevant；报告 `unjudged/ambiguous rate`。
- 未判定的 pair（预算耗尽、早停）一律按 `unjudged` 处理，**不默认当作 negative**；若必须计入，需在报告中显式声明"treat unjudged as negative"并单独给一行指标。
- 多约束判定要求逐条约束给分：judge 输出 `constraints: [{text, satisfied: bool}]`，全部满足才算 `relevant`。

---

## 6. 指标口径

对每个系统、每个 qrels 版本，report 三种口径：

1. **strict binary**：只有 grade 2 算 relevant（最保守，与 Phase 2 的 R@10 可直接比较）。
2. **lenient binary**：grade ≥ 1 算 relevant（把 partial 计入）。
3. **graded nDCG**：gain = `2^grade - 1`（grade 2 → 3，grade 1 → 1，grade 0 → 0）。

repo-level：Recall@1/5/10、MRR、nDCG@5/10；evidence-level 见 §7。
必须分 task type（discovery / docQA）与 subtype 报告，**不得只给 overall 一个数字**。

---

## 7. Evidence-level evaluation（Phase 3 重点）

Phase 2 已暴露问题：repo-level R@10 = 0.865，但 Evidence Hit@10 只有 0.561。检索到正确仓库 ≠ 检索到能回答问题的段落。

### 7.1 现有标注够不够

审计统计（`results/audit_stats.json`）：

- 335 条 query **全部**有 evidence，但 **evidence 只覆盖 seed repo**（`evidence_only_on_seed = 335`）；
- 82 条 multi-relevant query 中，**0 个** expansion relevant repo 有 evidence span；
- 因此当前只能对 seed repo 做 evidence 评估，167 个 expansion relevant repo 完全无 evidence 标注。

结论：**现有标注不足以支撑完整的 evidence-level 指标**，需要补标。

### 7.2 最小补充标注方案

对每个 `(query, relevant repo)` pair，标注 **1..n 个 evidence span**：

```json
{
  "query_id": "q-...",
  "repo": "owner/repo",
  "spans": [
    {
      "span_id": "s1",
      "heading_path": "Installation > Windows",
      "start_char": 1234,
      "end_char": 1456,
      "text": "…",
      "supports": ["constraint:windows", "answer:install_command"],
      "necessity": "required"
    }
  ],
  "min_required_spans": 1
}
```

规则：

1. **span 是段落级，不是 chunk 级**：先标 span（char offset + heading），再由 chunker 映射到 chunk；chunk 只是检索单位，不是标注单位。
2. **不得把 relevant repo 的任意 chunk 当 evidence**：一个 chunk 只有在**包含某个 span** 时才算 evidence chunk。
3. `necessity`：`required`（缺它答案不完整）或 `supporting`（有帮助但非必需）。
4. 多约束 query：每个显式约束至少 1 个 `required` span，`supports` 里标明约束 id。
5. 多 chunk 联合支持：一个答案可能需要 2 个 span 拼起来（例如"配置项在 §A，默认值在 §B"）。用 `span_group` 表达：同一 group 内需全部命中才算该答案完整。

### 7.3 指标定义

设 query q 的 required spans 集合 R(q)，检索返回的 top-K chunk 集合 C_K(q)：

| 指标 | 定义 |
|---|---|
| `SpanRecall@K` | 被 C_K 覆盖的 required spans / \|R(q)\| |
| `SpanPrecision@K` | C_K 中包含 span 的 chunk 数 / \|C_K\| |
| `EvidenceHit@K` | 至少覆盖 1 个 required span 的 query 比例（Phase 2 口径，保留作对照） |
| `FullEvidence@K` | **全部** required spans 都被覆盖的 query 比例 |
| `ConstraintCoverage@K` | 对多约束 discovery：被证据支持的约束数 / 总约束数 |
| `EvidenceMRR` | 第一个含 required span 的 chunk 的倒数排名 |

- `SpanRecall` 是主指标；`FullEvidence` 是 RAG 可用性的强指标。
- 只提供部分证据的 chunk 计入 `SpanPrecision`，不计入 `FullEvidence`。
- 报告按 task type 分开：docQA 用 `SpanRecall/FullEvidence`；多约束 discovery 额外报 `ConstraintCoverage`。

### 7.4 标注成本估计

335 query × 平均 1.5 relevant repo ≈ 502 pair，每 pair 1–3 span → **约 700–1,200 个 span**。可先用 agent 预标 + 人工复核 20%，与 §4 的 pooled judging 合并进行（同一个 pair 一次看两件事：相关性 + 证据 span）。

---

## 8. 重新评价所有系统

pooled judging 完成后，**用同一版 qrels 重跑全部系统**，包括 Phase 2 的 BM25：

1. 所有系统输出 repo 排名 + top chunk；
2. 用 `evaluate_retrieval.py` 的新版本（支持 graded + span 指标）统一评价；
3. 结果表按 `(system, qrels_version)` 双键保存，禁止跨版本比较；
4. BM25 在 v1 与 v3 上的差异要单独解释（池扩大后 recall 分母变大，指标通常下降——这是**正确的**，不是回归）。

---

## 9. dev / test 隔离

- **所有**模型选择、融合权重、池深度、k1/b、chunking 选择只看 dev。
- test 的 pooled judging 只在配置完全冻结后执行一次；judging 协议（深度、系统列表、rubric）必须在看到 test 指标之前写入本文件并计算 hash。
- test 在 Phase 2 已经跑过一次 BM25（必须如实声明，不能称为"未使用"）。Phase 3 的 test 结果只用于最终对比表，不用于任何选择。
- 若因 bug 重跑 test，必须记录 `bug_fix_rerun`，并在报告中区分参数调整与 bug 修复。

---

## 10. 判定一致性与分歧处理

- **双判**：随机抽 10% 的 pair 由两个独立 judge 各判一次（salt 相同、来源隐藏）。
- 一致性：Cohen's κ（四类）目标 ≥ 0.60；低于 0.45 时判定 rubric 需要重写并重判该批。
- 分歧处理：不一致的 pair 进入第三judge adjudication；三判仍不一致 → 标 `ambiguous`，并记录到 `disagreements.jsonl`。
- 全部 judge prompt、模型版本、温度、盐值写入 `judging_config.json` 并计算 hash。

---

## 11. 交付与产物布局

```
data/audit/phase3/
  judging_config.json          # rubric + 模型 + salt（salt 在判定后才公开）
  pool/<system>.jsonl          # 各系统候选（含名次，判定时隐藏）
  pooled_pairs.jsonl           # 合并去重后的 (query, repo) 池
  judgments/<batch>.jsonl      # 盲判结果
  disagreements.jsonl
data/eval_reviewed/v3/
  eval_dev.jsonl / eval_test.jsonl
  EVAL_MANIFEST.json           # 含 qrels hash、池构建参数、judging 统计
results/
  phase3_<system>_<split>_v3.json
```

---

## 12. 风险与开放问题

1. **池仍不完整**：pooling 只能发现"至少被一个系统召回"的相关仓库；完全未被任何系统召回的 gold 依然不可见。缓解：保留 seed repo 作为 always-relevant，并在报告中声明 pooled recall 的上界性质。
2. **dense/hybrid 的池会偏向新系统**：如果 dense 召回很多新 repo 且被判 relevant，BM25 的相对指标会下降——这是 pooling 的正常后果，需在报告中说明而不是"调参救回来"。
3. **judge 与被判系统同源风险**：若 judge 使用与 retriever 相同的模型家族，可能偏好同类结果；建议 judge 与 retriever 不同家族，且对 20% 样本做人工复核。
4. **成本**：全量 8,000–9,600 个新 pair 是主要开销；可先做 test-only 试点（约 4,000）验证收益，再决定是否扩到 dev。
5. **test 已使用**：Phase 2 的 test 结果已存在，Phase 3 的 test 评估不能声称"首次使用"；应在报告中明确"test 在 Phase 2 已用于最终 baseline 报告，Phase 3 仅用于 pooled qrels 下的统一对比"。
