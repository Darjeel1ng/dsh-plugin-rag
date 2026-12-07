# Phase 3A — Dense Retrieval 实现与基准

- 语料：`dsh-plugin-readme-corpus-20261118` Tier A，**24,339 repos**，`dataset_id` `sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`（未改动）
- Qrels：**`dsh-readme-eval/v2`**（`data/eval_reviewed/v2/`，dev sha `1ba92e1d522d…`），171 dev / 164 test
- Chunking：**`md_cap512`**，239,037 chunks（与 Phase 2 同一份文件，sha `1b39ca6aab1b…`）
- 聚合：**`max`**（沿用 Phase 2）
- 实验划分：**只用 dev**。test 本阶段**一次都没有检索过**。
- 硬件：RTX 5070（sm 12.0，12.79 GB）+ 16 核 CPU + 33.4 GB RAM，Windows 11

> 本阶段所有指标都是 **provisional**。v2 qrels 的候选池只由单一 BM25 配置的 top-6 扩展而来，dense 新召回的仓库在 qrels 里是 unjudged 而非不相关（dense `unjudged@10` = 0.90）。详见 `DENSE_ERROR_ANALYSIS.md` §7 与 `reports/PHASE3_EVALUATION_PROTOCOL.md`。

---

## 1. 任务完成情况

| 要求 | 状态 | 产物 |
|---|---|---|
| 前置状态检查 | ✅ | §2 |
| 模型调研与选型（2–3 个） | ✅ 3 个主候选 + 3 个表示变体 | `configs/dense_models.json` |
| 小规模 benchmark 决定策略 | ✅ 2048 chunks × 5 batch × 3 模型 | `results/phase3a/dense_benchmark.json` |
| 完整 embedding pipeline（批处理/持久化/断点恢复/完整性检查） | ✅ | `scripts/denselib.py`、`scripts/build_dense_index.py` |
| 向量索引构建与加载 | ✅ 精确检索，无 ANN | `data/dense/index/*.npy` + `.meta.json` |
| Dense retrieval + repo 聚合 + evaluator 集成 | ✅ | `scripts/evaluate_dense.py`、`scripts/dense_metrics.py` |
| 模型/实验配置参数化 | ✅ 登记表驱动，无 `if model ==` 分支 | `configs/*.json` |
| BM25 dev baseline 在最新 qrels 上重跑 | ✅ 参数未改 | `results/phase3a/bm25_md_cap512_dev_v2.json` |
| 各候选模型完整 dev evaluation | ✅ 6 个配置 | `results/phase3a/dense_*_dev_v2.json` |
| Per-query 结果（repo rank / chunk rank / score / evidence） | ✅ | `results/phase3a/dense_*_dev_v2_per_query.jsonl` |
| 未标注潜在相关候选（Phase 3C 输入） | ✅ | `results/phase3a/phase3c_unjudged_candidates.jsonl` |
| manifest | ✅ | `results/phase3a/PHASE3A_ARTIFACTS.json` |
| 三份报告 | ✅ | `PHASE3A_REPORT.md` / `DENSE_BENCHMARK.md` / `DENSE_ERROR_ANALYSIS.md` |
| 未执行项（test / hybrid / reranker / LLM / 前端 / 训练） | ✅ 均未触碰 | — |

---

## 2. 前置状态检查结果

| 项 | 结论 |
|---|---|
| Frozen corpus | 24,339 条，`sha256` 与 manifest 一致，`smoke_test_phase3a.py` 复验通过 |
| v2 qrels | 已落盘，dev 171 / test 164，dev sha 与 `EVAL_MANIFEST_V2.json` 一致；标签数 260 relevant / 6 partial / 84 ambiguous（dev）与 manifest 完全吻合 |
| v2 变更记录 | `CHANGELOG.jsonl` + `V2_CHANGES.md` + `review_changeset_5ba0b5f58683.json` 齐全；v1 未被覆盖 |
| `md_cap512` chunks | 239,037，`chunk_stream_sha256` `ced4dfbb…`，0 oversized、0 empty |
| BM25 index | `data/work/index/md_cap512.npz` 可加载，索引 sha `4d33f1b3…`；evaluator 与 repo 聚合可直接复用 |
| 硬件 | RTX 5070 12.79 GB（sm 12.0）、16 核、33.4 GB RAM、C 盘可用 58.8 GB |
| **阻塞项（已解决）** | 见 §3 |

**发现并修复的最小问题**（不涉及数据改动）：

1. **环境里装的是 `torch 2.13.0+cpu`，`torch.cuda.is_available()` 为 False**，但机器上有 RTX 5070。CPU 实测只有 **81 chunks/s**（22M 模型），全量 239k chunks 即使最小的模型也要约 50 分钟、bge-m3 级别要数小时。
   - 处理：把官方 `torch-2.13.0+cu130`（cp312/win_amd64，sha256 `2efab1e8…`）下载并解包到 workspace 内 `.deps/torch_cu130/`，通过 `sys.path` 前置加载，**不修改全局 Python 环境**。校验：`torch.cuda.is_available()=True`、`sm_12.0`、bf16 8192³ matmul **56.9 TFLOPS**。
   - 记录：`results/phase3a/PHASE3A_ARTIFACTS.json → environment`。
2. `venv`/`pip` 在沙箱下不可用（`ensurepip` 失败、pip 的 mkdtemp 目录 ACL 拒绝写入）。处理：改为直接下载 wheel + 自写扩展路径解包器（`\\?\` 前缀绕开 Windows MAX_PATH），**不使用 pip**。
3. HF hub 默认用 symlink 建缓存，Windows 无 symlink 权限。处理：`denselib._patch_hf_symlinks()` 回退为复制；模型缓存放 workspace 内 `.hf-cache/`，实验自包含。
4. `md_cap512` 的 chunk 上限是 512 cl100k tokens，但模型 tokenizer 会产生更多 token（实测 bge-small 平均 369、bge-m3 350、qwen3 308 model tokens/chunk）。**截断被完整统计并落盘**（§5）。
5. Qrels 中 `ambiguous` / `pending` 的计分口径：按协议排除出分母并单独报告 unjudged 率，`pending` 沿用 v1 标签且不当作负例。

未做（按要求）：不重新清洗语料、不重新审计评测集、不改 qrels、不跑 test。

---

## 3. 模型选型

### 3.1 候选

三个主候选覆盖 **参数量、语言覆盖、架构族** 三个维度，而不是同一族里的近似模型：

| key | 模型 | 参数 | 维度 | 原生 ctx | 实际 ctx | pooling | 许可 |
|---|---|---:|---:|---:|---:|---|---|
| `bge_small_en_v15` | BAAI/bge-small-en-v1.5 | 33M | 384 | 512 | 512 | CLS | MIT |
| `bge_m3` | BAAI/bge-m3 | 568M | 1024 | 8192 | 1024 | CLS | MIT |
| `qwen3_emb_06b` | Qwen/Qwen3-Embedding-0.6B | 595M | 1024 | 32768 | 2048 | last-token | Apache-2.0 |

选择理由（每条都对应本语料的一个具体问题）：

- **bge-small-en-v1.5 — 资源下界的对照**。33M/384d 是最便宜的可信 dense 检索器，且**纯英文**：语料里 63.4% 的 README 中英混排，用一个只会英文的模型正好能测出"语言覆盖"值多少分。它的 512 上下文又恰好等于 `md_cap512` 的 chunk 预算，截断行为可以被测量而不是假设。
- **bge-m3 — 多语言能力**。dev 里 gold repo 有 163/171 是英文主导、7 条混排、1 条 CJK 重（见 `query_features_dev_v2.jsonl` 的 `language_band`），但**整个语料**以中文为主。bge-m3 的 8192 上下文让它完全没有截断混淆项，是判断"跨语言语义匹配能不能补 BM25 的洞"的唯一候选。
- **Qwen3-Embedding-0.6B — 能力上限 + 不同架构族**。decoder-based、instruction-aware，预训练混入大量代码，是"能不能把命令/配置字段这类精确信号用语义方式表达"的主要假设。

**被排除的**：`multilingual-e5-large`（与 bge-m3 高度同质）、`jina-embeddings-v3` / `nomic-embed-text-v1.5`（都需 `trust_remote_code`，且能力不优于 bge-m3）、纯中文模型（query 全英文）、Instruction-free 的 MiniLM 系（能力明显低于 bge-small）。理由记录在 `configs/dense_models.json` 的 `selection_rationale`。

### 3.2 官方输入格式（逐条落实，不是"通用 encode"）

| 模型 | query 侧 | document 侧 | pooling | normalize |
|---|---|---|---|---|
| bge-small-en-v1.5 | 前缀 `Represent this sentence for searching relevant passages: ` | 原文，无前缀 | CLS | L2 |
| bge-m3 | 原文，无需 instruction | 原文 | CLS | L2 |
| Qwen3-Embedding-0.6B | `Instruct: {task}\nQuery: {query}` | 原文 | 最后一个非 pad token | L2 |

Qwen3 用 **right padding + 按 `attention_mask` 求和取最后一个真实 token**，等价于官方 left-padding 取末位，但对 causal attention 更安全（pad 不在左侧被 attend 到）。

### 3.3 表示变体（不是新模型，是消融）

`md_cap512` 的 chunk 可能从 section 中间开始，或本身就是一段裸代码围栏，单独看没有主题。因此加了 **heading context** 变体：把 markdown heading path 作为一行前缀拼在 chunk 文本前，**chunk 边界、chunk id、检索单位都不变**。

- `bge_small_en_v15_hctx`、`bge_m3_hctx`、`qwen3_emb_06b_hctx`
- 效果：bge-small nDCG@10 **0.451 → 0.494**，bge-m3 **0.483 → 0.502**（见 `DENSE_BENCHMARK.md`）。这是本阶段最大的单点工程收益，成本为 0（不增加模型、不增加索引维度）。
- **注意**：BM25 索引只含 chunk 正文，不含 heading。这是**有意的表示差异**，在 `DENSE_BENCHMARK.md` 中显式标注，不隐藏。

---

## 4. 实现架构

```
Frozen README Corpus (24,339, sha ef566c55…)
        ↓  data/chunks/md_cap512.jsonl.gz  (239,037 chunks，Phase 2 复用，未重算)
        ↓  configs/dense_models.json  →  query/doc prefix、pooling、max_length、dtype
   Encoder (transformers, bf16, 长度分桶批处理)
        ↓  data/dense/embeddings/<key>/shard_XXXXX.npy (fp16) + .json sidecar
   Vector Index  data/dense/index/<key>.npy (fp16) + .meta.json   ← 精确余弦
        ↓  query → encode → 归一化 → 全量点积 → top-300 chunks
   Repository Aggregation  max(score) over chunks   ← 与 Phase 2 同一语义
        ↓  ranked repos (depth 100) + top-3 chunks/repo
   Evaluator  strict / lenient / graded / evidence-span / unjudged
        ↓
   results/phase3a/<run_id>.json + _per_query.jsonl
```

### 4.1 关键模块

| 文件 | 职责 |
|---|---|
| `scripts/denselib.py` | 模型登记表、Encoder（格式/pooling/截断统计/分桶批处理）、分片 embedding 与断点恢复、索引构建与加载、`aggregate_repos`、资源与延迟统计 |
| `scripts/dense_metrics.py` | strict/lenient/graded repo 指标、unjudged 率、evidence span 指标（hit / span recall / full evidence）、Phase-2 兼容探针 |
| `scripts/build_dense_index.py` | 入口：embed + build + verify（`--limit` / `--index-only` / `--no-resume` / `--verify-only`） |
| `scripts/benchmark_dense.py` | 小样本吞吐/显存/外推 |
| `scripts/evaluate_dense.py` | 统一的 BM25 / dense 评测入口（同一份指标代码、同一份 per-query schema） |
| `scripts/diagnose_dense.py` | chunk 级 vs repo 级拆解、聚合 sweep、hub 检测、evidence 自排名 |
| `scripts/compare_systems.py` | BM25 vs dense 逐条对比、paired bootstrap、分组、未标注候选导出 |
| `scripts/analyze_siblings.py` | 近重复插件（兄弟仓库）量化 |
| `scripts/extract_error_cases.py` | 可引用的具体失败案例 |
| `scripts/enrich_queries.py` | query 特征（精确串线索、词面重叠、语言档） |
| `scripts/make_phase3a_tables.py` | 从产物直接渲染报告里的每张表 |
| `scripts/smoke_test_phase3a.py` | 完整性 / 等价性 / 精确性检查 |
| `scripts/make_phase3a_manifest.py` | 交付 manifest |

### 4.2 工程决策与理由

1. **复用 Phase 2 的 `md_cap512`，不重新分块**。BM25 与 dense 的唯一变量是"chunk 排序函数"，这样差异可解释。
2. **精确检索，不用 ANN**。239k × 1024 的全量点积在 CPU 上是 10–22 ms（见 `DENSE_BENCHMARK.md` §3），完全不需要近似检索，因此不存在"近似召回损失"这个混淆项。`smoke_test_phase3a.py` 用一份独立的 float64 全扫描实现验证了 top-10 **逐条相同**。
3. **fp16 存盘、fp32 检索**。索引减半（490 MB vs 979 MB）。已验证 fp16→fp32 加载不改变 top-100 顺序。
4. **分片 + sidecar 自校验的断点恢复**。每个 shard 是 `(n, dim) fp16` + JSON（含自身 `npy_sha256`、`chunk_ids_sha256`、模型 revision、`max_length`）。重跑时逐片校验，不匹配才重算；整轮跑完的 manifest 再记录每个 shard 的 hash。实测中断后重跑只补缺失分片。
5. **显式截断记录，不静默**。每批统计超长条数，落 `truncated_chunks.jsonl` + manifest `truncation` 段（`smoke_test` 校验条数一致）。
6. **长度分桶批处理**。同一 batch 内按 token 长度排序，减少 padding 浪费；实测 bge-small 723.8 chunks/s（bs=32）。
7. **bf16 推理**。与 fp32 的输出余弦相似度 **≥0.9999**（bge-small 0.99992、bge-m3 0.99956），排序无实质变化；显存与速度收益明确。
8. **不覆盖 Phase 2 产物**。所有新文件写在 `data/dense/`、`results/phase3a/`、`reports/`，BM25 索引与 Phase 2 报告未修改。
9. **per-query schema 向后兼容**。`evaluate_dense.py` 的输出是 Phase 2 schema 的 **超集**（Phase 2 的 14 个 key 全部保留，附加扩展指标与 chunk ranking），`smoke_test` 校验之。
10. **模型登记表驱动**。新增模型只改 JSON；代码里没有针对具体模型的分支。

### 4.3 完整性保证

- 每个 shard 写入前检查：形状、`isfinite`、L2 范数与 1 的偏差 < 1e-3。
- 索引构建时再校验：`chunk_stream_sha256` 与 chunk 文件一致、行数一致、`chunk_ids_sha256` 一致。
- `verify_embeddings()` 独立复验 13 项（dataset_id、chunk 流、行数、dtype、有限性、单位范数、分片与 chunk 流的顺序对齐、索引 sha…）。
- `smoke_test_phase3a.py` 在 171 条 query 上验证 `aggregate_repos` 与 `bm25.BM25.aggregate_repos` **逐字段相同**、`repo_metrics` 与 `evaluate_retrieval.metrics_for` **逐指标相同**（差 <1e-9）。

---

## 5. 实验协议（保持条件一致）

| 条件 | 取值 |
|---|---|
| Corpus | 同一份 frozen corpus（sha `ef566c55…`） |
| Qrels | 同一份 v2 dev（sha `1ba92e1d…`） |
| Chunking | `md_cap512`（239,037） |
| Repo 聚合 | `max` |
| chunk_topk | 300 |
| report depth | 100 |
| 指标 | 同一份 `dense_metrics.py`；BM25 与 dense 走同一函数 |
| BM25 参数 | k1=2.0, b=0.75 —— **冻结，未重新调参** |
| 选择依据 | dev nDCG@10 → MRR → span recall@10 → 延迟（规则在看结果前写入 `configs/dense_experiments.json`） |

唯一的受控差异是 **dense 的 document 表示**（是否加 heading），以及 **dense 的 chunk 排序函数**本身。

---

## 6. 主要结果

（见下方 §6.1，完整表格在 `DENSE_BENCHMARK.md`；本节的每个数字都由 `scripts/make_phase3a_tables.py` 从 `results/phase3a/*.json` 直接生成。）

### 6.1 Dev 主表（qrels v2，171 queries）

| 系统 | R@1 | R@5 | R@10 | MRR | nDCG@5 | nDCG@10 | lenient R@10 | graded nDCG@10 | unjudged@10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **BM25** `md_cap512` k1=2.0 b=0.75 | **0.626** | **0.819** | **0.866** | **0.806** | **0.782** | **0.799** | **0.866** | **0.800** | 0.816 |
| `bge_small_en_v15` | 0.294 | 0.497 | 0.592 | 0.446 | 0.417 | 0.451 | 0.585 | 0.450 | 0.912 |
| `bge_small_en_v15_hctx` | 0.332 | 0.543 | 0.621 | 0.490 | 0.464 | 0.494 | 0.617 | 0.493 | 0.907 |
| `bge_m3` | 0.364 | 0.494 | 0.590 | 0.491 | 0.450 | 0.483 | 0.582 | 0.482 | 0.914 |
| `bge_m3_hctx` | 0.374 | 0.541 | 0.613 | 0.511 | 0.477 | 0.502 | 0.608 | 0.501 | 0.912 |
| `qwen3_emb_06b` | 0.423 | 0.620 | 0.702 | 0.587 | 0.553 | 0.583 | 0.697 | 0.582 | 0.901 |
| **`qwen3_emb_06b_hctx`（推荐）** | 0.421 | **0.670** | **0.747** | 0.592 | 0.569 | **0.598** | 0.744 | 0.596 | 0.892 |

Evidence 级（同样 dev，`spanR` = 已标注 span 的覆盖比例）：

| 系统 | evidence hit@10 | spanR@10 | full evidence@10 | multi-constraint cov@10 |
|---|---:|---:|---:|---:|
| BM25 | **0.749** | **0.731** | **0.708** | **0.460** |
| bge-small | 0.485 | 0.474 | 0.456 | 0.236 |
| bge-m3 | 0.556 | 0.526 | 0.491 | 0.322 |
| qwen3 | 0.626 | 0.612 | 0.591 | 0.379 |
| bge-small +hctx | 0.561 | 0.548 | 0.526 | 0.259 |
| bge-m3 +hctx | 0.579 | 0.553 | 0.520 | 0.287 |
| **qwen3 +hctx** | 0.667 | 0.656 | 0.637 | 0.397 |

### 6.2 核心结论

1. **dense 在 repo 级全面落后 BM25**：最好配置 nDCG@10 **0.598 vs 0.799**、R@10 **0.747 vs 0.866**。
   paired bootstrap（10k，171 query）给出 ΔnDCG@10 = **−0.201，95% CI [−0.266, −0.136]**，CI 不含 0。
2. **但 dense 与 BM25 高度互补**：两者 top-10 的并集把 R@10 从 0.866 提到 **0.9421（+0.0762）**；
   `dense only` 成功 11 条、`BM25 only` 成功 24 条、双方都失败仅 7 条。这就是 Phase 3B 的性能上界。
3. **evidence 级已经打平**：span recall@10 的差值 **−0.075，95% CI [−0.152, +0.003]**，CI 跨 0。
   dense 的 repo 排序差，但"返回的 chunk 里有没有答案"与 BM25 无显著差异。
4. **heading context 是零成本增益**：bge-small **+0.043** nDCG@10、bge-m3 **+0.019**、qwen3 **+0.015**。
   参数越小收益越大；不改变模型排序。这是本阶段最大的单点工程收益，成本为零。
5. **Qwen3-Embedding-0.6B 是最强 dense**：比 bge-m3 base 高 **+0.115** nDCG@10 / +0.157 R@10 / +0.096 MRR，
   比同尺寸的 bge-m3_hctx 高 **+0.096** nDCG@10 / +0.134 R@10。参数量只差 5%，
   说明**架构与训练目标比参数量更重要**。
6. **dense 连 semantic discovery 都没赢**（0.397 vs 0.536）。原因不是 embedding 差——它在 top-1000 chunk 里
   碰到 gold repo 的比例是 98.2%（BM25 98.2%）——而是语料里同一功能平均有 **244 个"兄弟仓库"**，
   而 qrels 只认其中一个（见 `DENSE_ERROR_ANALYSIS.md` §4.1）。
7. **dense 在真正的 vocabulary mismatch 上确实更强**：词面重叠 <0.35 的 query 上 ΔnDCG@10 = **+0.290**，
   中档（0.35–0.55）Δ = **−0.038**（已打平）。但这两档合计只有 **31/171**，因为 qrels 的池来自 BM25。
   这是本阶段最重要的限定。

---

## 7. 推荐模型

**主推：`qwen3_emb_06b_hctx`（Qwen/Qwen3-Embedding-0.6B + heading context）。**

理由（不是单一指标）：

1. **检索质量**：三个主候选里最强，且领先幅度大——比 bge-m3_hctx 高 **+0.096 nDCG@10 / +0.134 R@10 / +0.081 MRR**，比 bge-small_hctx 高 +0.104 / +0.126。
2. **证据检索质量**：evidence hit@10 **0.667**、span recall@10 **0.656**、full evidence@10 **0.637**、multi-constraint coverage@10 **0.397**，全部为 dense 中最高；对比 BM25 的 0.749 / 0.731 / 0.708 / 0.460，差距在 span recall 上已不显著（CI 跨 0）。
3. **与 BM25 的互补性最强**：union R@10 **0.9421（+0.0762）**，`dense only` 成功 **11** 条（最多），`BM25 only` 失败 **24** 条（最少），双方都失败仅 **7** 条。Phase 3B 要的正是这个。
4. **不同 query 类型上的表现**：在最难的 semantic（Δ −0.140）与 constrained（Δ −0.196）子类上相对最优；`commands` 上**反超 BM25**（0.892 vs 0.863），`configuration` 接近持平（0.848 vs 0.891）。
5. **代价可接受**：全量 embedding 47–53 分钟（一次性）、索引 490 MB（fp16）、峰值显存 1.24 GB、query 端 **61 ms P50 / 64 ms P95**、峰值 RAM 3.3 GB、冷启动 10.5 s。向量检索本身只要 20 ms，其余是模型前向。对后续 hybrid 融合完全可接受。
6. **实现复杂度最低档**：与其他候选同一套 pipeline，只是 pooling 换成 last-token、多一条 `Instruct:` 前缀；无 `trust_remote_code`、无自定义建模代码、无 tokenizer 改动。

**备选：`bge_small_en_v15_hctx`。** 33M / 384d / 184 MB 索引 / 6.6 分钟全量 embedding / **14 ms P50** 的"轻量档"，nDCG@10 0.494（比主推低 0.104），但端到端延迟低 4.4 倍、显存 102 MB、RAM 2.0 GB，且互补性并不差（union +0.048）。如果 Phase 3B 受限于在线延迟或磁盘，这是唯一合理的降级选项；索引已构建可直接用。

**不推荐 `bge_m3` 作为主推**：多语言是它唯一的设计优势，但 dev 的 gold repo 里 **163/171 是英文主导**、只有 1 条 CJK 重、7 条混排；这个优势在当前评测集上无处发挥。同时它在主候选里与 bge-small 几乎同分（0.502 vs 0.494），却要 25 分钟嵌入与 5.6 GB RAM。它作为"多语言假设未被证伪"的对照保留，索引也留着。

**这个推荐允许在 Phase 3C pooled judging 之后被推翻**：本阶段的排序是在"BM25 单系统成池"的 qrels 上得到的，主推配置的 top-10 有 **89.2%** 未判定。如果补池后 qwen3 的新召回被判为 relevant，它的相对位置只会上升；反之若被判为 not_relevant，则推荐需要重新审视。**test set 未参与任何选择。**

---

## 8. 已知限制

1. **Qrels 的池化偏差是本阶段最大的限制。** v2 的 gold 只来自 BM25 `md_cap512` 的 top-6 扩展，因此 dense 的指标被系统性低估。dense 的 `unjudged@10` 为 0.90，意味着"未命中"里可能有相当比例是真相关。**在 Phase 3C 之前，本阶段的所有跨系统结论都不能当作最终结论。**
2. **只有 dev（171 条）**，单个子类只有 9–25 条，分组结论的 CI 很宽；报告里所有 CI 都按 171 条 query 重采样。
3. **证据标注只覆盖 seed repo**：dev 的 260 个 relevant repo 里只有 171 个有 evidence span（其余 89 个扩招仓库无标注）。因此 `span_recall` / `full_evidence` 是在已标注 span 上的比例，不能读作完整证据覆盖。约束覆盖（constraint coverage）也只能用"多 span 需求"近似，因为 v2 没有逐约束标注。
4. **BM25 与 dense 的文本表示不完全对等**：dense 的 heading 变体多了一行 heading，BM25 索引只看正文。这是有意的（dense 侧表示选择），但对比时必须记住。
5. **嵌入时间受共享 GPU 影响**：本机有桌面/浏览器占用显存；`dense_benchmark.json` 的数字是单作业独占测量的，全量 wall-clock 时间包含其他进程干扰，两者在 `DENSE_BENCHMARK.md` §3 分开列。
6. **未做 ANN**：精确检索在 239k 规模下可以接受；如果语料扩到 10× 需要重新评估（HNSW/IVF 的召回损失必须重新验证）。
7. **未做 hybrid / reranker / 生成**：超出本阶段边界。
8. **不覆盖池外仓库**：pooled judging 也只能发现"至少被一个系统召回过"的仓库；完全未被召回的 gold 仍然不可见。

---

## 9. Phase 3B 可直接复用的产物与接口

### 9.1 代码接口

```python
import denselib

# 1) 加载一个已构建的索引（fp16 存盘 → fp32 检索，精确余弦）
idx = denselib.DenseIndex.load("qwen3_emb_06b_hctx")
#    idx.mat          -> (239037, 1024) float32，已 L2 归一化
#    idx.chunk_ids / idx.repo_names / idx.repo_of_chunk / idx.heading_path
#    idx.index_sha256 / idx.meta（含 revision、truncation、dataset_id）

# 2) 查询侧编码（自动套用该模型的 query prefix 与 pooling）
enc = denselib.load_encoder("qwen3_emb_06b_hctx", device="cuda")
qvec = enc.encode_queries(["...query..."], batch_size=1)      # (1, 1024) float32

# 3) chunk 检索 + repo 聚合（与 Phase 2 同一语义，min_score=None 因为余弦可为负）
chunk_idx, chunk_scores = idx.search(qvec[0], top_k=300)
ranked = denselib.aggregate_repos(idx.repo_of_chunk, idx.repo_names, idx.chunk_ids,
                                  chunk_idx, chunk_scores, agg="max", min_score=None)
```

**Phase 3B 融合时注意**：BM25 用 `min_score=0.0`（Phase 2 会丢弃非正分），dense 必须用 `min_score=None`。两者的分数尺度不可直接相加，必须先做 rank 融合或分数归一化。

### 9.2 数据产物

| 产物 | 路径 | 说明 |
|---|---|---|
| 6 个索引 | `data/dense/index/<key>.{npy,meta.json}` | fp16，精确余弦，含 chunk→repo→heading 映射 |
| 6 套 embeddings | `data/dense/embeddings/<key>/` | 分片 + manifest + 截断清单 |
| BM25 dev baseline | `results/phase3a/bm25_md_cap512_dev_v2.json` | v2 qrels，k1=2.0 b=0.75 |
| 6 份 dense dev 结果 | `results/phase3a/dense_*_dev_v2.json` | 全部分组指标 + 延迟 + GPU/RAM |
| per-query 结果 | `results/phase3a/*_per_query.jsonl` | repo 排名、top-3 chunk/repo、top-50 chunk 分数、evidence 指标 |
| Phase 3C 候选 | `results/phase3a/phase3c_unjudged_candidates.jsonl` | 未判定 (query, repo) 卡，含 `found_by`（盲判时须隐藏） |
| 全部表 | `results/phase3a/phase3a_tables.json` / `.md` | 报告里每张表的机器可读版 |
| manifest | `results/phase3a/PHASE3A_ARTIFACTS.json` | 所有产物的 sha256 + 环境 + 模型 revision |

### 9.3 重新生成 / 复现

```bash
python scripts/build_dense_index.py --all                 # 可断点续跑
python scripts/evaluate_dense.py --retriever bm25 --run-id bm25_md_cap512_dev_v2
python scripts/evaluate_dense.py --retriever dense --model qwen3_emb_06b_hctx \
    --run-id dense_qwen3_emb_06b_hctx_dev_v2
python scripts/compare_systems.py --all-dense
python scripts/analyze_siblings.py --all
python scripts/extract_error_cases.py --dense dense_qwen3_emb_06b_hctx_dev_v2
python scripts/make_phase3a_tables.py
python scripts/smoke_test_phase3a.py
python scripts/make_phase3a_manifest.py
```

### 9.4 Phase 3B 的具体下一步

1. 在 `md_cap512` + `max` 聚合上做 BM25 ⊕ dense 融合（RRF 或加权 rank 融合），权重只使用 dev。
2. 目标区间：dev R@10 ∈ [**0.866**（BM25）, **0.9421**（并集上界）]，nDCG@10 ∈ [0.799, 未测上界]。
3. 必须同时评估 **evidence 级**指标：span recall 的差距已不显著（CI 跨 0），融合很可能改善 repo 排序而对 evidence 位置无帮助。
4. 对含精确串的 query（backtick / `--flag` / 文件名 / 标识符，dev 33 条）单独检查融合是否伤害了 BM25 的优势——dense 在这一档落后 0.254。
5. 兄弟仓库抑制（name-token 去重/惩罚）是 dense 侧的独立改进点，可与融合并行试验：主推配置 top-10 里有 32.7% 是非 gold 兄弟。
6. 融合时注意分数尺度：BM25 用 `min_score=0.0`、dense 用 `min_score=None`，分数不可直接相加。
