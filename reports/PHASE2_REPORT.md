# Phase 2 — Evaluation Set, Chunking, Repo-Level Retrieval, BM25 Baseline

- Dataset：`dsh-plugin-readme-corpus-20261118`，Tier A，**24,339 repos**
- `dataset_id`：`sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`
- Eval：**335 queries**（dev 171 / test 164），10 个角色、3 阶段生成/验证
- Baseline：BM25 + `md_cap512` + `max` 聚合，test **R@10 = 0.865**，**MRR = 0.796**，**nDCG@10 = 0.787**
- 本阶段未做：dense embedding、hybrid、reranker、LLM 生成、前端、HPC

---

## A. Re-freeze（正式重新冻结）

上一版冻结 **24,340** 条；按你的要求移除 `losebird/dsh-plugin-market` 后重新冻结为 **24,339** 条。

| 项 | 上一版 | 本版 |
|---|---:|---:|
| records | 24,340 | **24,339** |
| dataset_id | `sha256:ca29cfdd…0962` | **`sha256:ef566c55…168c`** |
| corpus size | 314,232,144 B | **311,717,830 B** |
| corpus sha256 | `ca29cfdd…0962` | **`ef566c55…168c`** |
| tier_a_manifest | 24,340 | **24,339** |

- 唯一删除的 repo：**`losebird/dsh-plugin-market`**，原因：source README 在 acquisition 阶段被 2.5 MB 抓取上限截断（`raw.truncated=true`），清洗后 2,097,323 字符且为第二名 4.8 倍的异常值。
- **不涉及重新分类、重新校验或改写任何其它记录**：处理过程仍是逐字段原样复制，仅少了这 1 条。
- 被删记录完整保留在 `data/holdout/excluded_corpus.jsonl`（1 条，2,514,314 B，`54ef2b03…b8a7`），可逆——从 `EXCLUDED_REPOS` 白名单删掉即可恢复。
- 原 snapshot 未被修改：`readme_corpus.jsonl` = `f187a781…537f`（与上一阶段一致），49 个文件 checksum 全部匹配。

**入口**：`python scripts/refreeze_dataset.py`

**验证**：refreeze 11/11 通过；`smoke_test.py` 21/21 通过（记录数、manifest 1:1、repo_id/full_name/content_sha256 唯一、JSONL parse 0、schema 一致、README 非空、Tier B holdout、排除项留档、被排除 repo 不在主 corpus）。

`FROZEN_DATASET_MANIFEST.json` 新增 `lineage` 段，明确记录 previous dataset、removed repo、removal_reason、`change_type: exclusion_only`。

Phase 2 的每个脚本启动时都会调用 `dsrlib.load_frozen()`，重新核验 corpus SHA-256 与记录数，不一致直接拒绝运行。

---

## B. Evaluation dataset

### 生成 / 验证 / 展开三段式

| 阶段 | 谁做 | 产出 |
|---|---|---|
| A. Generation | **10 个独立 persona agent**，各自 30 个互不重叠的 repo digest | 350 candidates（每角色 35：20 discovery + 15 doc QA） |
| B. Validation | **7 个独立 validator agent**（与生成者不同，按 50 条/批，互不可见） | 335 accept / 15 reject |
| C. Ground-truth expansion | **19 个独立 judge agent**，对 BM25 召回的其它候选 repo 逐对判定 | 1,128 个 (query, repo) 判定，0 缺失 |

10 个 persona：beginner、advanced_dsh_user、plugin_developer、security_privacy、devops_infra、windows_desktop、web_profile、troubleshooting、vague_requirement、technical_power_user。

### 数量

| 项 | 数量 |
|---|---:|
| candidates generated | 350 |
| rejected by validation | 15（4.3%） |
| accepted | **335** |
| dev / test | **171 / 164** |
| multi-relevant queries | 82（**24.5%**） |
| avg relevant repos / query | **1.50**（dev 1.55 / test 1.45） |
| queries with ambiguous repos | 97 |
| query words min/median/max | 10 / 27 / 53 |

> 说明：目标写的是“约 200 条”。实际生成了 350、验证通过率 95.7%，得到 335 条。我**没有为了凑 200 而丢弃合格样本**——这会让 dev/test 各少 60+ 条、削弱统计功效。dev 171 / test 164 规模接近，taxonomy 分布接近（见下）。如果你确实要 200（100/100），按 (task_type, subtype) 分层抽样即可裁到 200，脚本可加 `--limit`。

### Taxonomy 分布（dev / test）

| task / subtype | dev | test |
|---|---:|---:|
| plugin_discovery / semantic | 25 | 25 |
| plugin_discovery / technical_capability | 25 | 25 |
| plugin_discovery / constrained | 25 | 24 |
| plugin_discovery / lexical | 20 | 19 |
| documentation_qa / installation | 9 | 9 |
| documentation_qa / configuration | 9 | 9 |
| documentation_qa / usage | 9 | 9 |
| documentation_qa / capabilities | 10 | 9 |
| documentation_qa / limitations | 10 | 9 |
| documentation_qa / commands | 10 | 9 |
| documentation_qa / options | 9 | 8 |
| documentation_qa / troubleshooting | 10 | 9 |
| **total** | **171** | **164** |

difficulty：dev {easy 43, medium 88, hard 40}，test {easy 38, medium 87, hard 39}。

### Ground-truth expansion 方法

1. 对每条 discovery query，用 BM25（`md_cap512`，chunk→repo `max` 聚合）取 top-6 **非 seed** repos；
2. 抽取每对 (query, candidate) 的命中 chunk（heading + 700 字符摘录 + 仓库 URL）；
3. 19 个独立 agent 判定 `relevant / not_relevant / ambiguous`，规则明确要求“按需求判断而不是词面重叠”“不确定时给 ambiguous 而不是 not_relevant”；
4. 只有 `relevant` 进入 `relevant_repos`，`ambiguous` 单独存 `ambiguous_repos`，**“没检查过”不会被当成 negative**——没检查的 pair 数为 0（1,128/1,128 全覆盖）。

结果：seed + 额外 relevant 共 **502** 个正例，avg 1.50/query。

### 自动 QC + 人工/agent 验证

| 检查 | 结果 |
|---|---|
| evidence_text 真的是 seed README 的子串 | **350/350** 通过（机器校验） |
| discovery query 泄露 plugin/package/repo 名 | **0**（正则 + repo 名匹配；validator 另拒 3 条私有 key 泄露） |
| 完全重复 query | **0** |
| 近似重复（token Jaccard ≥ 0.85） | **0** |
| 模板化开头（前 3 词在 ≥8 条中重复） | 23 条标记，人工检查确认只是 “I want to…” / “How do I…” 常见句式，正文各异，全部保留 |
| 被拒原因（validator flags，可多选） | leakage 8、trivial 3、duplicate 2、unnatural 2、weak_evidence 1、off_topic 1（15 条记录，其中 2 条带两个 flag） |

**拒绝示例**：`devops_infra-017` 直接把 `retrieve_spill`、`62.5%` 这类私有键写进 discovery query；`troubleshooting-016` 是通用的 `dsh --dump-config`，任何仓库都能答。

### 锁定

`data/eval/EVAL_DATASET_MANIFEST.json` 记录 dev/test 的 SHA-256 与 “test_locked: true”。**test 只跑过一次**（下方 D 节），之后未再触碰。

---

## C. Chunking

两种 family、四个配置，全部基于 tiktoken `cl100k_base`（**真 tokenizer，不是字符数**）。

| config | family | 参数 | chunks | chunks/repo(med) | tokens med/p90/max | dup | fence split |
|---|---|---|---:|---:|---|---:|---:|
| `fixed_w256_o64` | fixed | win 256, ov 64 | 445,966 | 12 | 256/256/256 | 517 | 73,937 |
| `fixed_w512_o64` | fixed | win 512, ov 64 | 198,013 | 6 | 512/512/512 | 151 | 34,384 |
| **`md_cap512`** | markdown | cap 512, min 48 | **239,037** | 7 | 370/511/512 | 2,434 | 972 |
| `md_cap1024` | markdown | cap 1024, min 48 | 120,017 | 3 | 751/998/1024 | 884 | 161 |

- **markdown 分块**：按 heading 切 section，保留 heading hierarchy；section 超 cap 时按空行分块装箱，单个超大 block（通常是长 code fence）才按 token 硬切，因此 fence split 只有 972（占 0.4%），而 fixed 窗口有 73,937 次切在 fence 中间（16.6%）。
- **fixed 分块**：按 token 滑窗，末尾过短窗口并入前一块。
- `duplicate_chunks`：完全相同的 chunk 文本（多为 License/致谢段），fixed 少、markdown 多；因 chunk_id 含 repo，不影响检索。
- 所有配置 `empty_chunks = 0`、`oversized = 0`、chunks/repo 与 token 上限一致。

### 选择理由

在 dev 上（171 queries）跑 4×2 组合，**`md_cap512` + `max` 的 nDCG@10 最高（0.800）**，R@10 也最高（0.870）；`fixed_w512` 的 MRR 略高（0.816 vs 0.806）但 nDCG 较低。选择规则在看 test 之前就固定为 “dev nDCG@10 优先，MRR 次之”。

`md_cap512` 的 chunk 中位数 370 token，正好落在 corpus 中位 README（约 2,546 token）能切成 ~7 段的粒度上；它保住了 section 边界，又不像 `md_cap1024` 那样把多个主题混进同一 chunk。

---

## D. BM25 benchmark

实现：手写 Okapi BM25，`idf = ln(1 + (N-df+0.5)/(df+0.5))`，tokenizer 为保留标识符的正则（`dsh-plugin-foo`、`@scope/pkg`、`package.json`、`--flag` 均为整词，同时展开子词，不做 stemming、不做停用词）。索引只存 tf，k1/b 在查询期应用。

| config | docs | terms | postings | avgdl |
|---|---:|---:|---:|---:|
| fixed_w256_o64 | 445,966 | 798,002 | 49,714,426 | 159.0 |
| fixed_w512_o64 | 198,013 | 781,966 | 36,702,474 | 307.4 |
| md_cap512 | 239,037 | 770,444 | 34,047,120 | 225.2 |
| md_cap1024 | 120,017 | 769,682 | 28,616,372 | 448.5 |

### Dev（171 queries，仅用于调参）

| Chunking | Agg | R@1 | R@5 | R@10 | MRR | nDCG@5 | nDCG@10 |
|---|---|---:|---:|---:|---:|---:|---:|
| fixed_w256_o64 | max | 0.604 | 0.764 | 0.834 | 0.780 | 0.730 | 0.757 |
| fixed_w512_o64 | max | 0.644 | 0.801 | 0.845 | **0.816** | 0.774 | 0.792 |
| md_cap1024 | max | 0.629 | 0.795 | 0.843 | 0.791 | 0.760 | 0.781 |
| **md_cap512** | **max** | 0.618 | 0.805 | **0.870** | 0.806 | 0.776 | **0.800** |
| md_cap512 | top3mean | 0.556 | 0.767 | 0.798 | 0.734 | 0.708 | 0.720 |

`max` 聚合在全部 4 个 chunking 上都明显优于 `top3mean`（-0.06~-0.08 nDCG@10），故聚合固定为 `max`。

BM25 参数（仅 `md_cap512`，5 组）：

| k1 | b | R@10 | MRR | nDCG@10 |
|---|---:|---:|---:|---:|
| 0.9 | 0.5 | 0.844 | 0.787 | 0.775 |
| 1.2 | 0.75 | 0.870 | 0.806 | 0.800 |
| 1.5 | 0.5 | 0.848 | 0.809 | 0.790 |
| 1.5 | 0.75 | 0.870 | 0.812 | 0.804 |
| **2.0** | **0.75** | **0.871** | **0.817** | **0.806** |

选定 **k1=2.0, b=0.75**（相对默认 +0.006 nDCG@10，幅度在噪声内，报告如实标注）。

### Test（164 queries，锁定后只跑一次）

**最终配置：`md_cap512` + `max` + k1=2.0 + b=0.75**

| 分组 | n | R@1 | R@5 | R@10 | MRR | nDCG@5 | nDCG@10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **overall** | 164 | 0.625 | 0.809 | **0.865** | **0.796** | 0.764 | **0.787** |
| plugin_discovery | 93 | 0.478 | 0.716 | 0.817 | 0.747 | 0.680 | 0.721 |
| documentation_qa | 71 | 0.817 | 0.930 | 0.930 | 0.861 | 0.875 | 0.875 |

Subtype 明细（test）：

| subtype | R@1 | R@10 | MRR | nDCG@10 |
|---|---:|---:|---:|---:|
| discovery / **lexical** | 0.947 | 1.000 | 1.000 | 0.996 |
| discovery / technical_capability | 0.551 | 0.911 | 0.889 | 0.854 |
| discovery / constrained | 0.345 | 0.792 | 0.683 | 0.661 |
| discovery / **semantic** | **0.177** | **0.607** | 0.474 | 0.435 |
| docQA / installation | 0.889 | 1.000 | 0.926 | 0.944 |
| docQA / usage | 0.778 | 1.000 | 0.870 | 0.903 |
| docQA / troubleshooting | 0.778 | 1.000 | 0.856 | 0.891 |
| docQA / limitations | 1.000 | 1.000 | 1.000 | 1.000 |
| docQA / options | 1.000 | 1.000 | 1.000 | 1.000 |
| docQA / capabilities | 0.667 | 0.889 | 0.741 | 0.778 |
| docQA / commands | 0.667 | 0.778 | 0.724 | 0.722 |
| docQA / configuration | 0.778 | 0.778 | 0.784 | 0.778 |

**Evidence-level diagnostic**（返回的 chunk 是否真的包含记录的 evidence 文本）：Hit@10 = **0.561**，Hit@20 = **0.579**。它明显低于 repo-level 指标，因为一个 repo 命中不代表命中的 chunk 就是证据所在的那一段——这正是 Phase 3 可以改进的地方。

**解读**：docQA 与 lexical discovery 几乎被 BM25 解决（R@10 0.93 / 1.00），而 **semantic discovery 才是真正困难的地方**（R@1 0.177、R@10 0.607）。这就是 Phase 3 做 dense/hybrid 的直接动机，而不是“BM25 全面不行”。

---

## E. Error analysis

test 上 **30/164 失败**（18.3%）：docQA 5/71（7.0%），discovery 25/93（26.9%）。

| failure mode | count | 说明 |
|---|---:|---|
| multi_relevant_miss | 13 | 命中了部分 gold repo，漏了其它 |
| unknown | 9 | 无单一明显词面解释（多为近义/语义漂移） |
| rank_too_low | 8 | gold 在 rank 11–100，未进 top-10 |
| vocabulary_mismatch | 2 | query 词面与 gold README 重叠 < 0.15 |

另有 **6 条 query rank-1 未中但 top-10 命中**（排序问题而非召回问题）。

代表性失败（完整清单见 `results/error_analysis_test.json`）：

1. **semantic / 近义漂移**：`"把屏幕上的小东西给 agent 看，别先存文件"` → gold `xiaoy616/dsh-screenshot-chat`，检索返回 `dsh-session-observer`、`dsh-voice-polish`。README 里写的是 “screenshot/clipboard”，query 里是 “show the agent something small”，词面不通。
2. **rank too low**：`"录屏放在文件夹里，想在对话旁边看"` → gold `XIANGDEEN/dsh-sidebar-video-player`，返回了 `dsh-recorder`、`dsh-game-preview`——同义工具太多，BM25 无法区分“播放器”和“录制器”。
3. **multi-relevant miss**：`"把一段对话彻底删掉（transcript、附件、本地副本）"` → gold `fufu1437/dsh-delete-chat`，返回 `any-audio`、`dsh-verbose`。query 里 “for good / local copy” 这类意图词在 README 中没有对应词面。
4. **identifier tokenization**：`"拉取带 `retrieve_spill` 的配置"` 类 query 会被判为泄露，已在校验阶段拒绝，不进入 eval；剩下的 lexical query 反而几乎全中（R@10 1.000），说明保留标识符整词的 tokenizer 选择是对的。

失败模式整体指向 **vocabulary mismatch + near-synonym confusion**，而不是 chunk 边界（fence split 已很低）。**没有**因此开始实现 dense retrieval。

---

## F. Human review

`reports/eval_sample_for_human_review.md`：30 条分层样本（round-robin over task_type × subtype × difficulty，不是纯随机），含 query、split、difficulty、seed、relevant/ambiguous repos、evidence 摘录与 source URL。

---

## G. Phase 3 接口（可直接复用）

| 复用项 | 路径 | SHA-256（前 12 位） |
|---|---|---|
| Frozen corpus | `data/processed/tier_a_corpus.jsonl` | `ef566c55ae1a` |
| Corpus metadata | `data/processed/tier_a_manifest.jsonl` | `e665a53d96f8` |
| Eval dev | `data/eval/eval_dev.jsonl` | `20f53ba08437` |
| Eval test（锁定） | `data/eval/eval_test.jsonl` | `7ca7fb885009` |
| Eval manifest | `data/eval/EVAL_DATASET_MANIFEST.json` | `6ba1bc8ee6be` |
| Chunks（选定） | `data/chunks/md_cap512.jsonl.gz` | `1b39ca6aab1b` |
| BM25 index（选定） | `data/work/index/md_cap512.npz` | 见 `PHASE2_ARTIFACTS.json` |
| Per-query test results | `results/bm25_test_per_query.jsonl` | `4f44cfefc7d9` |
| Test metrics | `results/bm25_test_results.json` | `83ed70046e8f` |

Phase 3 只需替换 “chunk retrieval” 这一层（BM25 → dense / hybrid），**evaluator、repo 聚合、per-query 输出格式、eval set 都不用改**：

```bash
python scripts/evaluate_retrieval.py --config <new-retriever> --queries data/eval/eval_dev.jsonl --split dev ...
```

注意：Phase 3 的模型/hybrid 权重选择**必须继续只用 dev**，test 只在最终确定后跑一次。

完整 artifact hash 清单：`results/PHASE2_ARTIFACTS.json`（18 个文件 + 环境版本）。

---

## 复现

```bash
python scripts/refreeze_dataset.py          # 24,339 冻结 + lineage + 11 项校验
python scripts/make_digests.py              # 10 角色 × 30 repos digest
# Stage A/B/C 由 agent 完成，输入输出在 data/eval/work/
python scripts/merge_candidates.py          # 自动 QC
python scripts/prepare_validation_batches.py
python scripts/build_eval_set.py            # 分层 split + 锁定 + manifest
python scripts/prepare_expansion.py --config md_cap512
python scripts/build_chunks.py --all        # 4 个 chunk 配置
python scripts/build_bm25.py --all          # 4 个索引
python scripts/run_sweep.py --stage chunking
python scripts/run_sweep.py --stage bm25 --config md_cap512
python scripts/evaluate_retrieval.py --config md_cap512 --queries data/eval/eval_test.jsonl \
    --split test --agg max --k1 2.0 --b 0.75 --out results/bm25_test_results.json
python scripts/error_analysis.py --config md_cap512 \
    --per-query results/bm25_test_per_query.jsonl --eval data/eval/eval_test.jsonl \
    --out results/error_analysis_test.json
python scripts/make_review_sample.py --n 30
python scripts/collect_artifacts.py
```

所有脚本 deterministic、config 驱动、读取前先验 frozen hash；除 agent 生成/判定环节（其结果已落盘并计算 hash）外，其余步骤可直接重跑复现。

---

## 已知限制（如实记录）

1. **语料是混合语言**：63.4% 的 README 中英混排（10–70% CJK），只有 36.6% 英文主导。eval query 全部为英文，seed repo 也限定为英文主导，因此 **ground truth 天然偏向英文可检索的仓库**；中文为主的仓库即使相关也几乎不可能被英文 query 召回（这本身是 BM25 的真实局限，但会拉低绝对指标）。
2. **expansion 用 BM25 召回候选**，因此 multi-relevant 的 gold 集合偏向“词面可达”的仓库；这是允许的方法，但会低估 BM25 的语义失败率，误差分析里已注明。
3. **expansion 只看了 top-6**：更深的候选未检查，可能漏掉少量 relevant repo。规范要求“没检查过不当 negative”，这里的处理是未检查的 pair 数 = 0（全部 top-6 都判了），但 top-6 之外确实未覆盖。
4. **eval 规模 335 > 目标 200**（见 B 节说明）。
5. BM25 为手写实现、无 stemming、无同义词扩展；这是刻意的可解释 baseline，不是最优 lexical 系统。
6. k1=2.0 落在网格边界，且相对默认仅 +0.006 nDCG@10，**不应解读为显著提升**。
