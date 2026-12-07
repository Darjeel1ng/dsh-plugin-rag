# Phase 3B — BM25 + Dense 混合检索：融合、冻结与 3C 候选池

- 语料：`data/processed/tier_a_corpus.jsonl`，24,339 repos，`dataset_id` `sha256:ef566c55…168c`（未改动）
- Chunking：`md_cap512`，239,037 chunks（复用 Phase 2 文件，sha `1b39ca6a…`）
- Qrels：`dsh-readme-eval/v2`，**dev 171 queries**（test 一次都没有检索）
- 单路：BM25 `md_cap512` k1=2.0 b=0.75 max；dense `qwen3_emb_06b_hctx`（Qwen3-Embedding-0.6B，chunk 前拼接 heading path）
- 聚合：`max`（沿用 Phase 2/3A），融合：**repo 级 weighted RRF**
- 硬件：RTX 5070（sm 12.0，12.79 GB）+ 16 核 / 33.4 GB RAM，Windows 11

> 本轮止于候选池准备。**正式 pooled judging、test 检索、reranker、LLM 生成均未执行。**
> 所有跨系统质量结论在 3C 补判后仍需复核：v2 的扩展候选主要来自 BM25。

---

## 1. 本轮完成的工作

| 要求 | 状态 | 产物 |
|---|---|---|
| 修正 README 最佳 dense 摘要 | ✅ | `README.md`（正文版与加标题版分列） |
| 修正 unjudged 与候选清单逻辑 | ✅ | `scripts/judgments.py`、`results/phase3b/judgment_fix_impact.json` |
| repo 级 RRF + 等权基准 + 加权变体 | ✅ | `scripts/hybridlib.py`、24 点网格 |
| 运行前写死深度/网格/主指标/并列规则 | ✅ | `configs/hybrid_experiments.json`（sha `8c2ec6f9…`）+ 冻结记录 |
| 复用两路深排名 | ✅ | `data/hybrid/rankings_dev_v2.jsonl`，与 3A 逐条一致 |
| 证据段落 + 来源 + 原始名次 + 去重 + 预算 | ✅ | 每 repo ≤3 chunk，`found_by` + `rank_by` |
| 正常查询入口 | ✅ | `scripts/query_hybrid.py` |
| 同一把尺子评估 4 个系统 | ✅ | `scripts/evaluate_hybrid.py`、`results/phase3b/hybrid_eval.json` |
| 3A 的 11/24 条 case 追踪 | ✅ | §7 |
| warm P50/P95 端到端延迟 | ✅ | `scripts/bench_hybrid_latency.py`、`results/phase3b/hybrid_latency.json` |
| 冻结配置 + 3C 候选池（含盲判视图） | ✅ | `HYBRID_SELECTION.json`、`phase3c_pool_dev_v1{,_blind}.jsonl` |
| 完整性检查 | ✅ | `scripts/smoke_test_phase3b.py`（15/15） |

未执行：test 检索、pooled judging、reranker、LLM 生成、全量 embedding 重算。

---

## 2. 修正 3A 的两个问题

### 2.1 README 的最佳 dense 摘要

此前 `README.md` 把 **Qwen 正文版**的 `R@10 0.702 / nDCG@10 0.583` 写成"dev 最佳 dense"。
实际最佳是**加 heading 版**。现在两行分列，数值直接取自最终运行产物：

| 配置 | R@10 | MRR | nDCG@10 | evidence hit@10 | span recall@10 |
|---|---:|---:|---:|---:|---:|
| Qwen3-Embedding-0.6B（正文版，`dense_qwen3_emb_06b_dev_v2`） | 0.7017 | 0.5871 | 0.5829 | 0.6257 | 0.6122 |
| **Qwen3-Embedding-0.6B + heading（`..._hctx_dev_v2`）** | **0.7473** | **0.5918** | **0.5976** | **0.6667** | **0.6560** |

`reports/PHASE3A_REPORT.md` 与 `DENSE_BENCHMARK.md` 的分模型表格本来就是两行分列的，未改动。

### 2.2 unjudged@10 与待判清单的判定集合缺陷

**问题**：3A 把"已判定集合"定义成 v2 文件的三个列表（relevant / partially_relevant / ambiguous），
**漏掉了 Phase 2 ground-truth expansion 产出的 810 条 `not_relevant`**（dev 部分 389 条）。
结果：被明确判过"不相关"的仓库被当成"从未判定"，既虚增了 unjudged 率，又让 **161 个已判负例**
重新进入了 3C 待判清单。

**修正**：新增 `scripts/judgments.py`，按 (query_id, repo) 合并三路来源，**显式修订优先**，并保留来源：

| 优先级 | 来源 | dev 对数 | 说明 |
|---|---|---:|---|
| 1 | `qrels_v2_label` | 350 | v2 文件里的 relevant / partial / ambiguous |
| 2 | `qrels_v2_revision` | 4 | v2 `review_changeset` 中 `incorrect_relevance` 等显式改动 |
| 3 | `phase2_expansion_v1` | 389 | Phase 2 expansion verdicts（其中 385 not_relevant 等） |

合并后 **dev 已判定 743 对**（350 → 743，**+393 全为 not_relevant**）。原始判定与冻结数据未修改。

**修正前后数量**：

| 项 | 修正前（3A） | 修正后（3B） |
|---|---:|---:|
| dev 已判定 pair | 350 | **743** |
| Phase 3A 候选卡 | 2,052 | — |
| ↳ 与历史负例重合 | **161** | 0 |
| ↳ 与完整已判集合重合 | 163 | 0 |
| Phase 3B 候选池 | — | 2,493 对（704 可继承 + **1,789 新增**，新增 ∩ 已判 = **0**） |

（161 是"与历史 `not_relevant` 重合"的数；163 是"与完整已判集合重合"的数，差额 2 来自 v2 显式
改判为 not_relevant 的两个 pair。两个数都是对的，只是定义不同。）

**哪些指标受影响**：

| 系统 | unjudged@10（3A 判定集） | unjudged@10（修正后） | Δ | 受影响 query 数 | relevance 指标 |
|---|---:|---:|---:|---:|---|
| BM25 | 0.8164 | **0.5988** | −0.2175 | 90 | 不变 |
| Qwen + heading | 0.8918 | **0.8801** | −0.0117 | 15 | 不变 |
| equal RRF (k=60) | 0.8398 | 0.7626 | −0.0772 | 64 | 不变 |
| **frozen hybrid** | 0.8129 | **0.6228** | −0.1901 | 87 | 不变 |

**只有 unjudged@10 和候选清单位置变了；Recall / MRR / nDCG / evidence 指标逐位不变**
（`analyze_judgment_fix.py` 用同一份排名在两种判定集下重算，最大漂移 < 1e-9）。
原因是这些指标只看正例集合，从不查阅负例。

一个值得注意的不对称：**dense 的 unjudged 几乎没降（0.892 → 0.880）**，而 BM25 降了 0.218。
这说明 dense 的 top-10 里有大量仓库**从来不在 BM25 expansion 的候选池里**——这正是 3C 必须补判的原因。

---

## 3. 实现

### 3.1 融合

repo 级加权 RRF：

```
rrf(repo) = Σ_r  w_r / (rrf_k + rank_r(repo))
```

- `rank` 从 1 开始；两路都取 **repo 排名**（各自已用 `max` 聚合过 chunk）。
- **单路缺失**：该路贡献 0，但仓库**不会被丢弃**——只被一路命中的仓库照样能进 top-10。
- **去重**：以 `repo full_name` 为键（Phase 2 聚合键）。两个索引的 `chunk_ids_sha256` 都是
  `208a5fd3…`，所以 chunk id 在两路含义完全一致。
- **同分**：先比融合分，再比"任一路取得的最好名次"（更小者优先），最后比 repo 名字典序（确定性）。
- 最终统一截到 **top-10**。候选深度 100。

### 3.2 证据选择

融合完成后，对每个入选仓库：

1. 从两路的 chunk 排名里各取该 repo 的前 3 个 chunk；
2. 按 `chunk_id` 取并集（两路命中同一 chunk 只存一份）；
3. 按"最原始名次"排序，再按分数降序；
4. 截到 **每 repo ≤3 个 chunk**（与 3A 完全相同，保证 evidence 指标可比）。

每个 chunk 保留 `chunk_id` / `heading_path` / `found_by[{retriever, rank}]` / `score_by`。

### 3.3 复用与一致性

`scripts/hybridlib.py` 一次性缓存两路深排名（100 repo + 300 chunk / query / retriever），
参数扫描只读缓存（融合+证据 **P50 0.457 ms**），但**延迟测量走真实检索路径**。
缓存与 3A 冻结结果做了强校验：**342 条 retriever-query 排名在 depth 50 上逐条相同**（0 mismatched）。

### 3.4 正常查询入口

```bash
python scripts/query_hybrid.py --query "插件崩了 web UI，想只扫描我装的插件并隔离坏掉的那个"
python scripts/query_hybrid.py --query "..." --json --timings
python scripts/query_hybrid.py          # 交互模式
```

输出融合后的仓库、rrf 分数、两路原始名次、以及每个仓库的证据 chunk（heading + 预览 + 来源）。
权重与 `rrf_k` 来自冻结的 `HYBRID_SELECTION.json`，入口本身不含任何调参。

实测（dev query `q-advanced_dsh_user-012`）：rank-1 = `wuwei6666/dsh-pluginGuard`
（bm25#3 + dense#2，rrf 0.198718），证据 chunk 的 heading 为
`dsh-plugin-guard > Why it cannot crash`，两路都命中。

---

## 4. 冻结的实验配置

`configs/hybrid_experiments.json` 在**任何融合跑分之前**写定并哈希：
sha256 `8c2ec6f9aaabde3f75d274bd3522c3a28d5751ab759d426a21c493112fcca0e6`，
冻结记录 `results/phase3b/HYBRID_CONFIG_FREEZE.json`（6 项输入哈希全部校验通过，
`freeze_hybrid_config.py` 拒绝用不同哈希覆盖）。

| 项 | 值 |
|---|---|
| 候选深度 | 100 repo / 路 |
| 最终深度 | 10 |
| rrf_k 网格 | 10, 60, 100 |
| 权重网格 | equal、bm25×1.25/1.5/2/3、dense×1.25/1.5/2（共 8 组） |
| 网格规模 | 24 |
| 主指标 | repo-level **strict nDCG@10** |
| 并列规则 | 差 <0.002 视为并列 → R@10 → MRR → span recall@10 → 更小 rrf_k → 更接近等权 |
| 证据预算 | 3 chunk/repo |
| 选择集 | **dev only** |

**选定结果（规则自动产生，无人工干预）**：

> **rrf_k = 10, w_bm25 = 1.5, w_dense = 1.0** → `HYBRID_SELECTION.json`

选择时只有 1 个网格点落在 0.002 并列带内（0.8404），因此并列规则未被触发。
最接近的等权点（k=10）为 0.8368。

---

## 5. 主要结果

### 5.1 四个系统并列（dev，171 queries，全部按实际输出的 10 个仓库计算）

| 系统 | R@1 | R@5 | R@10 | MRR | nDCG@5 | nDCG@10 | lenient R@10 | graded nDCG@10 | unjudged@10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 0.6265 | 0.8190 | 0.8659 | 0.8037 | 0.7816 | 0.7988 | 0.8659 | 0.8002 | **0.5988** |
| Qwen3 + heading | 0.4213 | 0.6699 | 0.7473 | 0.5864 | 0.5691 | 0.5976 | 0.7442 | 0.5962 | 0.8801 |
| 等权 RRF（k=60，预登记基准） | 0.6418 | 0.8341 | 0.8844 | 0.8094 | 0.7869 | 0.8052 | 0.8801 | 0.8039 | 0.7626 |
| 等权 RRF（k=10，等权最佳） | 0.6672 | 0.8556 | 0.9022 | 0.8433 | 0.8195 | 0.8368 | 0.8999 | 0.8355 | 0.6854 |
| **冻结 hybrid（k=10, w_bm25=1.5）** | 0.6618 | **0.8725** | **0.9138** | 0.8420 | **0.8254** | **0.8404** | **0.9144** | **0.8400** | 0.6228 |

| 系统 | evidence hit@10 | span recall@10 | full evidence@10 | multi-constraint coverage@10 |
|---|---:|---:|---:|---:|
| BM25 | 0.7485 | 0.7311 | 0.7076 | 0.4598 |
| Qwen3 + heading | 0.6667 | 0.6560 | 0.6374 | 0.3966 |
| 等权 RRF（k=60） | 0.8246 | 0.8013 | 0.7719 | 0.5460 |
| 等权 RRF（k=10） | 0.8246 | 0.8013 | 0.7719 | 0.5460 |
| **冻结 hybrid** | **0.8246** | **0.8013** | **0.7719** | **0.5460** |

### 5.2 结论

1. **hybrid 在每一项 repo 指标上都超过 BM25**：nDCG@10 +0.042、R@10 +0.048、MRR +0.038、
   R@5 +0.054。**paired bootstrap 的 95% CI 全部不含 0**（§5.3）。
2. **evidence 级提升更大**：evidence hit@10 0.749 → **0.825**（+0.076，CI [+0.029, +0.123]），
   span recall@10 0.731 → **0.801**（+0.070）。融合把"选对仓库"和"返回证据段"同时改善了。
3. **dense 单路仍然远差于 BM25**（nDCG@10 −0.201，CI [−0.264, −0.139]），
   但作为第二路信号足以带来可观增益——这与 3A 的互补性结论一致。
4. **k=10 比 k=60 好得多**：等权下 0.8368 vs 0.8052。小 `k` 让头部名次主导，"两路都排前面"
   才得分，更契合"只有一个正确答案"的插件检索；大 `k` 让深层名次也有贡献，噪声更大。
5. **偏向 BM25 有正收益但不激进**：w_bm25=1.5 是最优点，但 w_bm25=2、3 与等权的差距都在 0.005 内；
   这是个**平台而不是尖峰**，说明融合对权重不敏感——好事，说明配置可迁移。
6. **unjudged@10**：hybrid 0.6228，介于 BM25（0.5988）与 dense（0.8801）之间。融合引入了少量
   BM25 池外的新仓库，但远少于 dense 单路。

> **evidence 指标三行完全相同（0.8246 / 0.8013 / 0.7719 / 0.5460）不是 bug。**
> 证据只标注在 seed repo 上，所以覆盖与否几乎完全由"gold repo 是否进入 top-10"决定；
> 三个 hybrid 变体在 167/171 条 query 上该状态相同，差异出现在 4–6 条 query 上且相互抵消
> （逐 query 检查：k60 vs selected 有 4 条不同、k10 vs selected 有 2 条不同，但总数都是 141/171）。
> 也就是说 evidence 指标在当前标注下**已经饱和**，无法区分融合变体的优劣。

### 5.3 逐 query 配对 bootstrap（vs BM25，10,000 重采样）

| 系统 | nDCG@10 Δ | 95% CI | R@10 Δ | 95% CI | span recall@10 Δ | 95% CI |
|---|---|---|---|---|---|---|
| Qwen + heading | −0.2012 | [−0.2644, −0.1389] | −0.1186 | [−0.1851, −0.0531] | −0.0750 | [−0.1511, +0.0010] |
| 等权 RRF (k=60) | +0.0064 | [−0.0323, +0.0438] | +0.0186 | [−0.0219, +0.0599] | +0.0702 | [+0.0175, +0.1228] |
| 等权 RRF (k=10) | +0.0380 | [+0.0041, +0.0732] | +0.0364 | [+0.0008, +0.0749] | +0.0702 | [+0.0205, +0.1228] |
| **冻结 hybrid** | **+0.0416** | **[+0.0158, +0.0672]** | **+0.0480** | **[+0.0175, +0.0813]** | **+0.0702** | **[+0.0234, +0.1199]** |

- **等权 RRF（k=60）的 repo 增益并不显著**（CI 跨 0），只有 evidence 增益显著。
  这解释了为什么"等权作为基准"是合理的起点，但不足以作为最终配置。
- 冻结 hybrid 的三项主指标 CI 全部不含 0，MRR 也显著（+0.0384，CI [+0.0054, +0.0716]）。

### 5.4 分组结果

| 分组 | n | BM25 nDCG@10 | dense | 等权 k=10 | **hybrid** | hybrid R@10 |
|---|---:|---:|---:|---:|---:|---:|
| overall | 171 | 0.7988 | 0.5976 | 0.8368 | **0.8404** | 0.9138 |
| plugin_discovery | 95 | 0.7202 | 0.4903 | 0.7684 | **0.7734** | 0.8554 |
| documentation_qa | 76 | 0.8971 | 0.7317 | 0.9223 | **0.9242** | 0.9868 |
| **semantic discovery** | 25 | 0.5362 | 0.3966 | 0.6640 | **0.6624** | 0.7767 |
| multi-relevant | 39 | 0.8005 | 0.3619 | 0.7624 | **0.8198** | 0.9042 |

**semantic discovery 是最大的收获**：Phase 2 指出它是 BM25 的最弱环节（R@10 0.607 / nDCG@10 0.435），
3A 里 dense 也没救回来（0.3966）。**hybrid 把它从 0.5362 提到 0.6624（+0.126 nDCG@10），
R@10 0.6233 → 0.7767（+0.153）**。这是本轮最有价值的结果。

docQA 也从 0.8971 提到 0.9242（R@10 0.9605 → 0.9868），几乎到顶。
multi-relevant 从 0.8005 提到 0.8198。

---

## 6. 冻结 hybrid vs 3A 的并集参照

| 量 | 值 | 说明 |
|---|---:|---|
| BM25 top-10 R@10 | 0.8659 | 单路 |
| **3A 并集 R@10** | **0.9421** | 两路各取 10 个后合并的召回，**不是任何 10 条系统的成绩**，只是上界参照 |
| **hybrid 实际 R@10** | **0.9138** | 实际输出的 10 个仓库 |
| 冻結 hybrid 的 top-10 与 BM25 的 Jaccard | 0.6627 | 明显不同于 BM25，但仍以 BM25 为主 |

hybrid 拿到了并集上界与 BM25 之间约 **63%** 的空间（(0.9138−0.8659)/(0.9421−0.8659)）。
剩余部分不可能靠 10 个名额全部拿到：并集里最多有 20 个候选，而系统只能输出 10 个。

**`0.9421` 绝不能当作 hybrid 的成绩**，本报告所有 hybrid 数字都由实际输出的 10 个仓库计算。

---

## 7. 3A case 追踪：11 条 dense-only / 24 条 BM25-only

| 3A 分组 | 数量 | 融合后保住 | 融合后丢掉 |
|---|---:|---:|---:|
| dense-only（dense 命中、BM25 未命中） | 11 | **7** | 4 |
| BM25-only（BM25 命中、dense 未命中） | 24 | **24** | 0 |

**BM25-only 的 24 条一条没丢**——这是 BM25 偏置 RRF 的直接体现，也是选它的主要原因。

**丢掉的 4 条 dense-only**（都是 dense 名次本身很靠后的低置信命中）：

| query | 类型 | dense 名次 | hybrid 名次 | gold |
|---|---|---:|---:|---|
| `q-devops_infra-030` | commands | 10 | 未进 | `anjaymi/dsh-plugin-store` |
| `q-vague_requirement-004` | semantic | 3 | 未进 | `Doub1eS/dsh-Private-Browsing` |
| `q-vague_requirement-011` | constrained | 6 | 未进 | `a903067276-rgb/dsh-backup` |
| `q-windows_desktop-013` | constrained | 8 | 未进 | `mario03690/dsh-writer` |

机制：这 4 条的 gold 只有 dense 看到，且 dense 把它排在 3/6/8/10 位。RRF 里 1.5:1.0 的权重
下，一个 dense#3 + BM2520 开外的候选，融合分约 `1.0/13 = 0.077`；而 BM25 前排候选
`1.5/11 = 0.136`，轻易压过。**这正是偏向 BM25 的代价。**

**保住的 7 条**（这是融合真正的增量价值）：

| query | 类型 | dense 名次 | BM25 名次 | hybrid 名次 | gold |
|---|---|---:|---:|---:|---|
| `q-advanced_dsh_user-001` | semantic | 5 | 未进 100 | 4 | `n431mn/lazy-workspace-manager` |
| `q-advanced_dsh_user-012` | constrained | 1 | 未进 100 | 5 | `wuwei6666/dsh-pluginGuard` |
| `q-beginner-006` | technical_capability | 2 | 未进 100 | 4 | `SiyuQian/dsh-secrets` |
| `q-technical_power_user-029` | limitations | 1 | 未进 100 | 4 | `chr003/dsh-subagent-model-picker` |
| `q-troubleshooting-001` | semantic | 1 | 未进 100 | 4 | `vamyane/dsh-local-studio` |
| `q-troubleshooting-027` | capabilities | 4 | 未进 100 | 7 | `Tim-ReJet/dsh-plugin-durable-subagent` |
| `q-vague_requirement-007` | technical_capability | 1 | 未进 100 | 3 | `codehz/dsh-git-ops` |

以 `q-troubleshooting-001` 为例：query 说"想在聊天窗口里把文字变成图、把粘贴的文字变成语音，
生成的文件留在本地文件夹"，gold `vamyane/dsh-local-studio` 的 README 用的是 image/TTS/local-studio
这类词，两路词面完全不重叠，BM25 前 100 名都没有它；dense 排第 1，融合后落到第 4，
**因为是 dense#1，`1.0/11 = 0.091` 足以赢过 BM25 的中游候选**。

以 `q-advanced_dsh_user-012` 为例：query 是"我自己的插件把 web UI 弄崩了，想要只扫描我装的插件、
隔离坏的那个、别动内置的"。gold `wuwei6666/dsh-pluginGuard`：BM25 前 100 无，dense#1，
融合后第 5。**证据 chunk** 的 heading 是 `dsh-plugin-guard > Why it cannot crash`，
正文写明"The guard imports every user plugin entry in isolation; anything that throws…"——
正是 query 要的隔离语义。这条在 3A 里是 dense 的贡献，在 3B 里被融合保住了。

**综合读法**：融合的净收益来自 7 条 dense-only，代价是 4 条低名次 dense-only；
BM25 的 24 条一条没丢。这与 `+0.042 nDCG@10` 的量级一致。

---

## 8. 端到端延迟

真实检索路径（不含缓存），每个 mode 在**独立进程**里测，所以 cold 是真冷启动。
计时包含：query 编码、BM25 chunk 检索、dense chunk 检索、repo 聚合、RRF 融合、证据选择。

| mode | warm P50 | warm P95 | warm P99 | cold 准备 | cold 首查 | 峰值显存 |
|---|---:|---:|---:|---:|---:|---:|
| 串行（默认） | **68.37 ms** | **71.56 ms** | 74.76 ms | 9.55 s | 15.5 s | 1,240.5 MB |
| 并行（2 线程） | 66.74 ms | 69.65 ms | 71.69 ms | 9.52 s | 15.5 s | 1,240.5 MB |

n = 513 次（3 轮 × 171 query），硬件 RTX 5070 + 16 核。

**串行分解（P50）**：

| 阶段 | ms |
|---|---:|
| BM25 chunk 检索 | 7.51 |
| BM25 聚合 | 0.59 |
| dense query 编码 | 38.82 |
| dense 向量检索 | 20.07 |
| dense 聚合 | 0.67 |
| **RRF 融合** | **0.42** |
| **证据选择** | **0.22** |
| **合计** | **68.37** |

- **融合本身只要 0.42 ms + 证据 0.22 ms**，占端到端 1%。开销几乎全在 dense 的 query 编码（57%）
  与向量检索（29%）。
- **并行只快 1.6 ms（2.4%）**：dense 路径主导，两路又共享同一块 GPU，重叠收益很有限。
  报告采用**串行**作为 headline（部署更简单），并行数据留档。
- **冷启动很贵**：模型与索引加载 9.55 s，首个 query 再加 15.5 s（CUDA context + kernel 预热）。
  生产部署应常驻进程；冷启动只影响第一个用户。
- 缓存排名的融合+证据只要 **0.457 ms**，所以 24 点参数扫描几乎没有成本。

---

## 9. Phase 3C 候选池

按既有协议深度（discovery 10 / docQA 5），用 **BM25 + 选定 dense + 选定 hybrid** 三路导出：

| 量 | 值 |
|---|---:|
| 池内 pair | **2,493** |
| 可继承判定 | 704 |
| **新增待判** | **1,789** |
| 不同仓库数 | 2,017 |
| seed pair | 157 |
| 若全用 depth 10 的额外新增 | 907 |

按来源系统：

| found_by | pair 数 |
|---|---:|
| dense only | 885 |
| bm25 + hybrid | 814 |
| bm25 only | 278 |
| bm25 + dense + hybrid | 238 |
| dense + hybrid | 207 |
| hybrid only | 71 |

**dense 单独贡献 885 个新候选**，hybrid 引入 71 个只有融合才出现的仓库——这就是补池的直接价值。

新增待判按 task type：discovery 1,169 / docQA 620。

产物：

- `results/phase3b/phase3c_pool_dev_v1.jsonl` — **溯源视图**：保留 `found_by`、`ranks`、
  `best_rank`、`n_systems`、`inherited_label`、`inherited_source`、证据 chunk 与 README 链接
- `results/phase3b/phase3c_pool_dev_v1_blind.jsonl` — **盲判视图**：上述字段全部移除，
  每 query 内按 `sha256(query_id + repo + salt)` 排序，只留 query / repo / 证据 chunk / heading
- `results/phase3b/phase3c_pool_manifest.json` — 计数、salt、深度规则、文件哈希

**验证**：新增待判候选与有效已判集合的交集 **= 0**（`smoke_test_phase3b.py` 断言）；
盲判视图不含任何来源/名次字段；两视图覆盖同一 pair 集合。
salt 记录在 manifest 里，按协议在判定结束后才公开（它只用于复现卡片顺序）。

---

## 10. 两个结论

### 10.1 进入 3C 候选池的 hybrid 配置

> **`rrf_k = 10`, `w_bm25 = 1.5`, `w_dense = 1.0`**（`HYBRID_SELECTION.json`）

它是按**运行前写死的规则**从 24 点网格里自动选出的最优点（dev strict nDCG@10 0.8404），
不是事后挑的。证据：pool 里 `bm25+hybrid` 814 + `dense+hybrid` 207 + `bm25+dense+hybrid` 238 +
`hybrid` 71，共 **1,330 个 pair 涉及 hybrid**。

### 10.2 按当前 dev 证据的默认检索器

> **冻结 hybrid（RRF k=10, w_bm25=1.5）**

理由：

1. 它在 **5 项主指标上全部显著优于 BM25**（nDCG@10 +0.042、R@10 +0.048、MRR +0.038、
   evidence hit@10 +0.076、span recall@10 +0.070，CI 均不含 0）。
2. 它修好了 BM25 最弱的一环：**semantic discovery 0.536 → 0.662**。
3. 代价可接受：端到端 68 ms P50（BM25 为 9 ms），在交互式检索里完全够用；
   显存 1.24 GB，索引与模型都能常驻。

**这两个结论在本轮恰好一致**，因为 hybrid 没有出现"质量换延迟"的反向 trade-off。
如果延迟是硬约束（例如要 <20 ms），默认检索器应退回 BM25——但那是工程约束，不是质量判断，
届时可以只对 discovery 类 query 启用 hybrid。

**两路单系统都不建议做默认**：dense 单路 nDCG@10 仅 0.598（低于 BM25 0.201），
BM25 单路则明显弱于融合结果。

**重要保留**：v2 的扩展候选主要来自 BM25，hybrid 引入的 1,330 个 pair 里大部分还没判过。
3C 补判后 hybrid 的相对位置**可能上升也可能下降**——如果它新召回的仓库被判为不相关，
当前 +0.042 的优势会被压缩；如果被判为相关，优势会扩大。**跨系统质量结论保留到 3C 复核。**

---

## 11. 已知限制

1. **只有 dev（171 条）**，所有 CI 只回答"这 171 条上是否稳定为正"，不回答对新 query 的泛化。
2. **qrels 仍然是 BM25 单系统成池**。BM25 的 unjudged@10 修正后降到 0.599，
   dense 仍高达 0.880——dense 的多数输出无法用现有 qrels 评价。
   这意味着 **BM25 与 hybrid 的比较对 BM25 相对有利**（BM25 的结果大多判过，hybrid 的新增部分没有）。
   即便如此 hybrid 仍然胜出，方向是稳的；但幅度不能当最终值。
3. **evidence 指标已饱和**：证据只标注 seed repo（171/260 个 relevant repo 有 span），
   三个 hybrid 变体的 evidence 数字完全相同，无法用 evidence 区分融合方案。
4. **`0.9421` 只是并集参照**，不是任何 10 条系统的成绩，也不是可达上界（并集最多 20 条）。
5. **融合对权重不敏感（0.8368–0.8404 的平台）**，说明结论稳健但也说明调权重收益有限；
   不值得为此扩大网格。
6. 延迟在**共享桌面 GPU** 上测得，后台有其他进程占用显存；串行/并行均为独立进程冷启动测量。
7. 未做 ANN、reranker、LLM 生成、test 检索。

---

## 12. 复现

```bash
# 0) 冻结实验配置（写记录，已有则校验）
python scripts/freeze_hybrid_config.py

# 1) 判定表修正
python scripts/judgments.py
python scripts/analyze_judgment_fix.py          # 修正前后对比

# 2) 深排名缓存（一次；与 3A 逐条校验）
python scripts/hybridlib.py --build-cache --verify

# 3) 24 点网格 + 按预登记规则冻结选择
python scripts/sweep_hybrid.py

# 4) 四系统评估 + per-query + bootstrap + case 追踪
python scripts/evaluate_hybrid.py

# 5) 延迟（每个 mode 独立进程）
python scripts/bench_hybrid_latency.py --mode serial
python scripts/bench_hybrid_latency.py --mode parallel
python scripts/bench_hybrid_latency.py --merge

# 6) 3C 候选池
python scripts/build_phase3c_pool.py

# 7) 表 + 完整性检查 + manifest
python scripts/make_phase3b_tables.py
python scripts/smoke_test_phase3b.py
python scripts/make_phase3b_manifest.py
```

新增脚本：`judgments.py`、`hybridlib.py`、`hybrid_eval.py`、`freeze_hybrid_config.py`、
`sweep_hybrid.py`、`evaluate_hybrid.py`、`query_hybrid.py`、`bench_hybrid_latency.py`、
`build_phase3c_pool.py`、`analyze_judgment_fix.py`、`make_phase3b_tables.py`、
`smoke_test_phase3b.py`、`make_phase3b_manifest.py`。

配置：`configs/hybrid_experiments.json`（冻结，sha `8c2ec6f9…`）。
选择：`results/phase3b/HYBRID_SELECTION.json`。
产物清单：`results/phase3b/PHASE3B_ARTIFACTS.json`。
