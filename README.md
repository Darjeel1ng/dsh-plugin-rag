# DSH Plugin README Assistant

A local retrieval-augmented assistant for discovering DSH plugins and answering documentation questions with citations to frozen README passages.

- [Final project report (PDF)](reports/final_project/final-report.pdf)
- [Frozen English test results](reports/PHASE4_TEST_EN_REPORT.md)

## Reproduce the reported generation scores

From the repository root with Python 3.12, run `python scripts/recompute_phase4_test_en.py`. This uses the checked-in questions, model outputs and judgments. It does not require model weights or a GPU.

This public copy uses relative paths and substitutes example addresses for contact emails in quoted documentation. Run commands from the repository root. For a different corpus location, pass `--source` to the preparation script.

## Run inference

Live inference additionally requires the frozen corpus, retrieval indexes and model weights. These large artifacts are stored separately. The dataset manifest in `datasets/FROZEN_DATASET_MANIFEST.json` identifies the snapshot and checksums. With those artifacts and the Phase 4 Python environment in place, run `python scripts/ask_readme.py --budget-preset phase4b --question "How do I install the Phone Bridge plugin?"`. The experiment notes below describe the build and evaluation commands.

围绕 DSH plugin README 语料的检索实验工作目录。Phase 1 完成数据集准备与冻结；
Phase 2 完成 evaluation set、chunking、repo-level evaluator 与 BM25 baseline；
Phase 3A 完成 Dense Retrieval 的实现、模型选型与 dev 基准。

> 当前阶段：**Phase 4 英文 test 生成评测已收尾（closed）**。Phase 4A 的本地 RAG CLI 可用，
> 4B 在 36 题 held-out dev 上配对比较两种 README 选段策略；最终英文审计（修复盲评与判分假阴性）为
> **v1 0.6551 / v2 0.6875（+3.24pp）**，未达 +5pp 阈值，默认仍为 **v1**。按更新后的范围，
> 9B/其他候选模型的比较未执行。
> Phase 4 英文 test（164 题）在**冻结的 4B 配置**（v1 / prompt 2600 / max_new 280）下跑完并完成逐事实判读：
> **macro F_ans 0.6575、micro 202/318**；discovery **100/168 = 59.52%**、docQA **102/150 = 68.00%**；
> 引用支持率 **202/219 = 92.24%**、非法引用 0；独立复算/验收 **36/36**（不加载生成模型）。
> 详见 `reports/PHASE4B_FINAL_EN.md` 与 `reports/PHASE4_TEST_EN_REPORT.md`。

## 目录结构

```
dsh-readme-rag/
├── corpus/source/                  # 指向原始 snapshot（只读，不复制）
├── configs/                        # ★ Phase 3A：模型登记表与实验配置
│   ├── dense_models.json           #   模型/变体的 HF id、revision、前缀、pooling、max_length
│   ├── dense_experiments.json      #   协议、选择规则、检索参数、run 清单
│   └── generation_models.json      # ★ Phase 4A：生成模型 / revision / 解码 / 上下文与证据预算
├── data/
│   ├── processed/                  # ★ 主 corpus（24,339 条 Tier A）
│   │   ├── tier_a_corpus.jsonl
│   │   ├── tier_a_manifest.jsonl
│   │   └── tier_a_stats.json
│   ├── holdout/                    # 不进主实验，但一条不丢
│   │   ├── tier_b_corpus.jsonl     # 233 条
│   │   └── excluded_corpus.jsonl   # 1 条显式排除（截断的超长 README）
│   ├── eval/                       # ★ evaluation set（v1，只读）
│   │   ├── eval_dev.jsonl          # 171 条，仅用于调参
│   │   ├── eval_test.jsonl         # 164 条，锁定，只跑一次
│   │   ├── candidates.jsonl        # 350 条候选 + 最终状态
│   │   ├── EVAL_DATASET_MANIFEST.json
│   │   └── work/                   # digests / 生成 / 验证 / expansion 原始产物
│   ├── eval_reviewed/v2/           # ★ 当前使用的 qrels（dsh-readme-eval/v2）
│   │   ├── eval_dev.jsonl          #   171 条，dev sha 1ba92e1d…
│   │   ├── eval_test.jsonl         #   164 条（Phase 3A 未使用）
│   │   ├── EVAL_MANIFEST_V2.json
│   │   ├── CHANGELOG.jsonl / V2_CHANGES.md / decisions_v2.csv
│   │   └── review_changeset_5ba0b5f58683.json
│   ├── chunks/                     # 4 个 chunk 配置（jsonl.gz + stats）
│   ├── work/index/                 # 4 个 BM25 索引（npz + meta + vocab）
│   └── dense/                      # ★ Phase 3A
│       ├── embeddings/<model>/     #   分片 fp16 embeddings + manifest + 截断清单
│       ├── index/<model>.npy|.json #   精确余弦索引 + chunk→repo→heading 映射
│       └── query_features_dev_v2.jsonl
├── datasets/FROZEN_DATASET_MANIFEST.json
├── results/                        # sweep / test / per-query / error analysis / artifact hashes
│   ├── phase3a/                    # ★ Phase 3A 全部结果、表、manifest、Phase 3C 候选
│   ├── phase3b/                    # ★ Phase 3B：网格、冻结选择、4 系统 per-query、3C 候选池
│   └── phase3c/                    # ★ Phase 3C：盲判、一致性、复评、表、manifest
├── data/hybrid/                    # ★ Phase 3B：两路深排名缓存（100 repo + 300 chunk / query）
├── data/index/content.sqlite       # ★ Phase 3C：按 chunk_id / repo 读取冻结正文的索引
├── data/phase3c/                   # ★ Phase 3C：判定批次（batches/）、输出（out/）、补证据与复判
├── data/phase3d_test/              # ★ Phase 3D：物体范围 / 继承 / 盲判 / 双判 / 裁决 / 补标
├── results/phase3d_test/           # ★ Phase 3D：test 排名、池、qrels 复评、表、manifest
├── results/phase4a/                # ★ Phase 4A：验收记录、可读答案、链接抽查、人工判读
├── results/phase4b_final_en/       # ★ Phase 4B 英文最终审计：盲评包、逐事实表、分数、验收、复算
├── results/phase4_test_en/         # ★ Phase 4 英文 test：冻结、164 份答案、逐事实判读、分数、复算、收尾
├── reports/
│   ├── INSPECTION_REPORT.md        # Phase 1：数据体检与冻结
│   ├── PHASE2_REPORT.md            # Phase 2 总报告
│   ├── PHASE3A_REPORT.md           # ★ Phase 3A 总报告（实现、选型、结果、推荐）
│   ├── PHASE3B_REPORT.md           # ★ Phase 3B 总报告（融合、冻结、3C 候选池）
│   ├── PHASE3C_REPORT.md           # ★ Phase 3C 总报告（盲判、v3-dev、复评）
│   ├── PHASE3C_REVISION_REPORT.md  # ★ Phase 3C 定向修订（docQA 对象身份、v3.1-dev）
│   ├── PHASE3D_PROTOCOL.md         # ★ Phase 3D 冻结协议（检索前）
│   ├── PHASE3D_TEST_REPORT.md      # ★ Phase 3D 最终 test 报告
│   ├── PHASE4A_REPORT.md           # ★ Phase 4A 本地 RAG 问答入口（模型、预算、延迟、四类验收）
│   ├── PHASE4A_ERRATA.md           # ★ Phase 4A 审计勘误与回归样例
│   ├── PHASE4B_REPORT.md           # ★ Phase 4B 原始报告（评分已被修订，首页有提示）
│   ├── PHASE4B_REVISION_REPORT.md  # ★ Phase 4B 修订：重标 72 事实、重评 72 份答案、重判默认策略
│   ├── PHASE4B_FINAL_EN.md         # ★ Phase 4B 英文最终审计：盲评修复、逐事实复核、验收、复算、冻结判断
│   ├── PHASE4_TEST_EN_REPORT.md    # ★ Phase 4 英文 test 生成评测：164 题、逐事实判读、错误分析、勘误与收尾
│   ├── DENSE_BENCHMARK.md          # ★ 模型对比、系统性能、分组结果
│   ├── DENSE_ERROR_ANALYSIS.md     # ★ BM25 vs dense 互补性与失败模式
│   ├── EVAL_FULL_REVIEW.md         # 全量 335 条 query 人工审查材料
│   ├── EVAL_AUDIT_REPORT.md        # 评测集审计报告（76 个 flag）
│   ├── PHASE3_EVALUATION_PROTOCOL.md  # pooled judging / evidence 协议
│   ├── EVAL_DECISION_LIST.md       # 62 道重点题的逐插件裁决清单
│   ├── RESULTS_TABLES.md           # dev/test 指标表
│   ├── ERROR_ANALYSIS.md           # BM25 失败模式
│   └── eval_sample_for_human_review.md   # 30 条分层样本
├── data/audit/                     # 审计导出、复核模板、judgment、manifest
├── scripts/
└── logs/
```

## 快速开始

```bash
# 数据集（确定性，约 6 秒）
python scripts/refreeze_dataset.py     # 重建 24,339 并校验 lineage + 11 项检查
python scripts/smoke_test.py           # 21 项完整性检查

# Phase 2
python scripts/build_chunks.py --all   # 4 个 chunk 配置
python scripts/build_bm25.py --all     # 4 个索引
python scripts/run_sweep.py --stage chunking     # dev 调参（只用 dev）
python scripts/evaluate_retrieval.py --config md_cap512 \
    --queries data/eval/eval_test.jsonl --split test \
    --agg max --k1 2.0 --b 0.75 --out results/bm25_test_results.json

# Phase 3A —— dense（可断点续跑；GPU 需要 workspace 内的 CUDA torch，见下）
python scripts/benchmark_dense.py                      # 小样本吞吐/显存/外推
python scripts/build_dense_index.py --all              # 6 个配置：embed + index + verify
python scripts/run_phase3a.py --stage all              # 1 BM25 + 6 dense dev 评测 + 全部分析
python scripts/smoke_test_phase3a.py                   # 完整性 / 等价性 / 精确性检查

# Phase 3B —— hybrid（按顺序执行；全部只跑 dev）
python scripts/freeze_hybrid_config.py                 # 先冻结配置（sha 写入 freeze 记录）
python scripts/judgments.py                            # 修正后的已判定集合（743 对）
python scripts/analyze_judgment_fix.py                 # 修正前后对比
python scripts/hybridlib.py --build-cache --verify     # 两路深排名缓存 + 与 3A 校验
python scripts/sweep_hybrid.py                         # 24 点网格 + 按预登记规则冻结选择
python scripts/evaluate_hybrid.py                      # 4 系统并列评测 + per-query + bootstrap
python scripts/bench_hybrid_latency.py --mode serial   # 延迟（serial / parallel 各独立进程）
python scripts/build_phase3c_pool.py                   # 3C 候选池（溯源视图 + 盲判视图）
python scripts/make_phase3b_tables.py
python scripts/smoke_test_phase3b.py                   # 15 项完整性检查

# Phase 3D —— test（协议冻结后只跑一次；判定输出在 data/phase3d_test/out/）
python scripts/phase3d_freeze.py --verify                  # 先确认冻结记录完整
python scripts/phase3d_object_scope.py --build             # 检索前：docQA 物体范围
python scripts/phase3d_retrieve.py --build-cache           # BM25 + dense 基础排名（164 条）
python scripts/phase3d_retrieve.py --rankings              # 三套系统逐题排名
python scripts/phase3d_retrieve.py --verify                # 13 项排名校验
python scripts/phase3d_inherit.py --build                  # 继承表（558 条 expansion 对账）
python scripts/phase3d_pool.py --build                     # 2,424 pair 候选池
python scripts/phase3d_batches.py --build                  # 96 个盲判批次
python scripts/phase3d_ingest.py --ingest                  # 引文校验 / 合并
python scripts/phase3d_recheck.py --build --ingest --agreement
python scripts/phase3d_build_qrels.py                      # v4-test qrels
python scripts/phase3d_evaluate.py                         # 主表 + bootstrap
python scripts/phase3d_recompute.py                        # 独立复算
python scripts/make_phase3d_manifest.py
python scripts/verify_manifest.py results/phase3d_test/PHASE3D_ARTIFACTS.json --out results/phase3d_test/PHASE3D_MANIFEST_VERIFICATION.json

# 问一个新问题（冻结的 hybrid 配置）
python scripts/query_hybrid.py --query "插件崩了 web UI，想只扫描我装的插件并隔离坏掉的那个"

# Phase 4A —— 本地 RAG 问答（冻结 hybrid 检索 + 本地 Qwen3.5-4B 生成 + 可核验引用）
python scripts/ask_readme.py --question "我想在 headless 环境里用 Gmail，有哪些 DSH 插件可选，怎么配？"
python scripts/ask_readme.py --question "..." --json            # 完整记录（检索/证据/引用映射/耗时）
python scripts/ask_readme.py --questions-file results/phase4a/questions_dev.jsonl --out-dir results/phase4a/runs
python scripts/run_phase4a_acceptance.py                        # 四类验收 + 链接复核（约 3 分钟）
python scripts/run_phase4a_acceptance.py --only q2_repo_docqa   # 只复跑一例

# 首次（需要网络）：下载固定 revision 的生成模型到 workspace 内 .hf-cache/
python scripts/fetch_generation_model.py

# Phase 4B —— 选段策略配对实验（同一 top-10 检索、同一提示词/解码/预算）
python scripts/build_phase4b_dev.py          # 分层抽样 + 标注，生成 dev_set.jsonl
python scripts/freeze_phase4b.py             # 冻结 dev 集 / 指标协议 / 配置哈希
python scripts/run_phase4b_experiment.py --phase retrieve --prompt-budget 4000
python scripts/run_phase4b_experiment.py --phase generate --prompt-budget 4000 --max-new-tokens 400
python scripts/run_phase4b_experiment.py --only d4b_docqa_01   # 单题重跑（可中断续跑）
python scripts/score_phase4b.py              # 配对评分 -> results/phase4b/SCORES.json
python scripts/run_phase4b_regressions.py    # 4A 审计四条回归样例
python scripts/measure_phase4b_vram.py       # 峰值显存（空卡上单独测）

# Phase 4B 评分修订（事后审计）：重标 + 从原始记录重评，不重跑模型
python scripts/build_phase4b_revision.py     # 36 题 -> 72 条可判分事实 + 差异表
python scripts/rescore_phase4b_revision.py   # 重评 72 份原始答案（含旧分数自检）
python scripts/make_phase4b_blind_packet.py  # A/B 匿名盲评包

# Phase 4B 英文最终审计（36 题 / 72 答案；不重跑模型）
python scripts/build_phase4b_final_en.py           # 逐事实判定表 + 最终分数
python scripts/rescore_phase4b_final_en.py         # 修复后的自动规则 + 规则/语义分歧
python scripts/run_phase4b_final_en_acceptance.py  # 27 个验收用例 + 盲评包检查
python scripts/recompute_phase4b_final_en.py       # 从已保存记录独立复算 + 跑验收（一条命令）
python scripts/build_phase4b_zh.py           # 中文 5 题子集

# Phase 4 英文 test 生成评测（164 题；4B / v1 / 2600 / 280）
python scripts/freeze_phase4_test_en.py             # 冻结题目/语料/索引/检索/模型/预算哈希
python scripts/phase4_test_en_parity.py             # 普通 CLI vs 批处理同配置（3 道 dev）
python scripts/phase4_test_en_verify_retrieval.py   # 实时检索与 Phase 3D 冻结排名一致（164/164）
python scripts/freeze_rubric_test_en.py             # 生成前冻结 318 条答案级评分要点
python scripts/run_phase4_test_en.py --phase retrieve
python scripts/run_phase4_test_en.py --phase generate
python scripts/phase4_test_en_adjudicate_prepare.py # 逐题判读包 + 机械表
python scripts/build_adjudication.py                # 合并评审 -> ADJUDICATION.jsonl
python scripts/recompute_phase4_test_en.py          # 从已保存记录独立复算 + 36 项验收（不加载模型）
python scripts/mark_phase4_test_en_closed.py        # 写 CLOSEOUT.json（收尾标记，核对最终数字）

# 普通 CLI 调用实验预算（2600/280）而不是默认 7228/900
python scripts/ask_readme.py --question "..." --budget-preset phase4b --json
```

Python 3.12；Phase 2 依赖只有 `numpy` / `scipy` / `tiktoken`；Phase 3A 额外需要
`torch`（CUDA 构建）、`transformers`、`sentence-transformers`；Phase 4A 额外需要
`transformers`（≥5.14，支持 `Qwen3_5ForCausalLM`）与约 9.3 GB 磁盘给生成模型权重，
不需要 `accelerate` / `bitsandbytes`。

**Phase 3A 的 CUDA torch**：环境里的 `torch` 是 CPU 版，因此把官方
`torch-2.13.0+cu130`（cp312/win_amd64）解包到 `.deps/torch_cu130/`，由
`scripts/denselib.py` 在导入时前置到 `sys.path`，不改动全局 Python 环境。
模型权重缓存在 workspace 内 `.hf-cache/`，实验自包含。详见
`reports/PHASE3A_REPORT.md` §2。

**离线运行（Phase 4B 修复）**：生成模型与查询编码器都按**固定 revision** 缓存在
`.hf-cache/`，加载时优先用本地快照并带 `local_files_only`，因此断网、且**不需要**用户预设
`HF_HOME` 或 `HF_HUB_OFFLINE` 也能跑：

```bash
python scripts/verify_offline_entry.py            # 断网（socket 全禁）+ 清空 HF_* 环境跑真实 CLI
python scripts/verify_offline_entry.py --negative # 缓存缺失时检查报错是否给出下载命令
```

缓存缺失时的提示形如：

```
generation model weights are not in the local cache.
  model:    Qwen/Qwen3.5-4B
  revision: 851bf6e8...
  fix:      python scripts/fetch_generation_model.py   (needs network, one time)
  or point HF_HOME at an existing cache that already holds this snapshot.
```

## 冻结契约

```python
CORPUS = "data/processed/tier_a_corpus.jsonl"
META   = "datasets/FROZEN_DATASET_MANIFEST.json"
```

- `dataset_id`：`sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`
- 只要 `dataset_id` 与 `processed_corpus.sha256` 没变，就认为后续实验用的是同一个 dataset。
- 所有脚本启动时调用 `dsrlib.load_frozen()` 重新核验 hash 与记录数，不一致直接拒绝运行。
- 任何处理改动导致 hash 变化都算**新 dataset**，必须更新 manifest 并重跑下游。

## Qrels 版本

| 版本 | 路径 | 用途 |
|---|---|---|
| v1 | `data/eval/` | Phase 2 原始评测集，只读 |
| v2 | `data/eval_reviewed/v2/` | Phase 3A/3B/3C 的 dev qrels（人工裁决 77 项 + 3 项确认） |
| v3 / v3.1 | `data/eval_reviewed/v3/`、`v3_1/` | Phase 3C 的 dev pooled 版与定向修订版 |
| **v4-test** | `data/eval_reviewed/v4_test/` | **Phase 3D 定稿的 test qrels**（2,461 judged；sha `0a75d35f…f77fb`） |

不同版本的指标**不得混在同一张表里比较**；每份报告都标注所用 qrels 版本。

## Phase 2 关键结果（详见 `reports/PHASE2_REPORT.md`）

| 项 | 值 |
|---|---|
| eval queries | 335（dev 171 / test 164），multi-relevant 24.5%，avg 1.50 relevant/query |
| chunking 配置 | fixed 256/512、markdown cap 512/1024，共 4 个 |
| 选定配置 | `md_cap512` + `max` 聚合 + BM25 k1=2.0 b=0.75（仅凭 dev 选出） |
| test overall | R@10 0.865 · MRR 0.796 · nDCG@10 0.787 |
| test discovery | R@10 0.817 · MRR 0.747 · nDCG@10 0.721 |
| test docQA | R@10 0.930 · MRR 0.861 · nDCG@10 0.875 |
| evidence hit@10 | 0.561 |

最弱环节是 **semantic discovery**（R@1 0.177 / R@10 0.607），lexical discovery 与 docQA 已接近饱和——
这是 Phase 3 引入 dense / hybrid 的直接动机。

## Phase 3A 关键结果（详见 `reports/PHASE3A_REPORT.md`）

数值取自最终运行产物 `results/phase3a/dense_qwen3_emb_06b_dev_v2.json` 与
`..._hctx_dev_v2.json`（dev，qrels v2，171 queries，top-10 输出）。

| 项 | 值 |
|---|---|
| 候选模型 | bge-small-en-v1.5 (33M/384d)、bge-m3 (568M/1024d)、Qwen3-Embedding-0.6B (595M/1024d) |
| 表示变体 | 每个模型再加一个 "chunk 前拼接 markdown heading path" 的消融 |
| dev（v2 qrels）BM25 | R@10 0.866 · MRR 0.806 · nDCG@10 0.799 · evidence hit@10 0.749 |
| dev Qwen3-Embedding-0.6B（正文版） | R@10 0.702 · MRR 0.587 · nDCG@10 0.583 · evidence hit@10 0.626 |
| **dev Qwen3-Embedding-0.6B + heading（3A 最佳 dense）** | **R@10 0.747 · MRR 0.592 · nDCG@10 0.598 · evidence hit@10 0.667 · span recall@10 0.656** |
| 推荐 dense | **Qwen3-Embedding-0.6B + heading context**（备选 bge-small + heading，轻量档） |
| 互补性（3A 口径，未取交集） | BM25 ∪ dense top-10 的 R@10 = **0.942**（+0.076 over BM25） |
| 关键限定 | qrels 由 BM25 单系统成池；修正后的 dense `unjudged@10` = 0.880（3A 报告为 0.892，见 Phase 3B §2） |

> **更正记录（Phase 3B 第 1 项修正）**：本表此前把"Qwen 正文版"的数字（R@10 0.702 / nDCG@10 0.583）
> 当作"dev 最佳 dense"写进了摘要。实际最佳是加 heading 的版本（**R@10 0.747 / nDCG@10 0.598**）。
> 现在两行分列，数值直接取自最终运行产物。`reports/PHASE3A_REPORT.md` 与 `DENSE_BENCHMARK.md`
> 的分模型表格本来就是两行分列的，无需改动。
> `0.942` 是两路 top-10 并集召回，**不是**任何融合系统的实际成绩；融合成绩见下一节。

## Phase 3B 关键结果（详见 `reports/PHASE3B_REPORT.md`）

| 项 | 值 |
|---|---|
| 融合方式 | repo 级 weighted RRF，24 点网格（rrf_k ∈ {10,60,100} × 8 组权重） |
| 冻结配置 | **rrf_k=10, w_bm25=1.5, w_dense=1.0**（按预先写入的规则自动选出） |
| dev hybrid | R@10 **0.914** · MRR 0.842 · nDCG@10 **0.840** · evidence hit@10 **0.825** · span recall@10 **0.801** |
| 相对 BM25 | nDCG@10 **+0.042**，95% CI [+0.016, +0.067]；R@10 +0.048；span recall@10 +0.070 |
| semantic discovery | nDCG@10 0.536 → **0.662**，R@10 0.623 → 0.777 |
| 端到端延迟 | 串行 warm P50 **68.4 ms** / P95 71.6 ms（RTX 5070，含 query 编码、两路检索、融合、证据选择） |
| Phase 3C 候选池 | 2,493 pair（704 可继承判定 + **1,789 新增待判**），另有盲判视图 |

## Phase 3C 关键结果（详见 `reports/PHASE3C_REPORT.md`）

| 项 | 值 |
|---|---|
| 证据匹配修正 | 命中必须同时满足 **仓库身份一致 + 正文匹配**；全 dev 只有 `q-beginner-009` 结论改变 |
| v2 修正后（对照基准） | hybrid evidence hit@10 **0.8187** / spanR@10 **0.7954**；BM25 0.7427 / 0.7252 |
| 正文读取 | SQLite `data/index/content.sqlite`，300 chunk + 300 repo 与冻结源逐字节一致；正文取出 ~10 s → **1.5 ms** |
| 查询入口延迟 | 问题 → 可引用证据正文 **P50 105.4 ms / P95 118.9 ms**（空闲机同命令 71.3 / 78.3 ms） |
| 盲判 | 1,789 pair / 75 批；**引文 1,440/1,440 校验通过**；继承正例补证据 95/95 |
| 一致性 | 10% 双判 179 条，raw 0.7933，**Cohen's κ 0.6225**；37 分歧全部裁决 |
| v3-dev | strict relevant **260 → 466**；已判 pair 743 → **2,532**；evidence span 263 → **1,788** |
| 新增判定 | relevant 206 / partial 483 / not_relevant 1,097 / ambiguous 3 |
| **hybrid − BM25（v3）** | nDCG@10 **+0.0716** [+0.0480, +0.0960]；R@10 +0.0805；spanR@10 **+0.1275** |
| **semantic discovery 反转** | v2: BM25 0.536 > dense 0.397；**v3: dense 0.626 > hybrid 0.535 > BM25 0.368** |
| 新 relevant 归因 | 206 个中 BM25 只覆盖 66（32%），dense 覆盖 164（80%），hybrid 104（50%） |

> 结论：**冻结 hybrid 仍是默认检索器**（strict overall 最好、unjudged 最低）。
> semantic discovery 上 dense 领先 hybrid +0.0907，但 25 条 query 的 95% CI 跨 0，
> 因此只记为**待验证假设**、不作为路由规则（详见下方定向修订与 `PHASE3C_REVISION_REPORT.md`）。
> 所有结论来自 dev；test 未检索。

### Phase 3C 定向修订（v3.1-dev，详见 `reports/PHASE3C_REVISION_REPORT.md`）

| 项 | 值 |
|---|---|
| docQA 对象身份复核 | **197 条全部降级**（85 relevant + 112 partial → not_relevant） |
| 独立交叉检查 | 0/197 是目标仓库；**仅 2/197** 提到目标全名（1 派生 + 1 对比表），逐条核对后维持；21/197 与目标同名不同 owner |
| 开放式对照 | 3/3 题目保留 ≥2 个正例 ⇒ 规则没有过度压制多实现 |
| v3.1-dev | strict relevant **466 → 381**，partial **489 → 377**，evidence span **1,788 → 1,401**，sha `c86b4151…` |
| 验收 | 9/9 通过；6 处 heading 修正（4 保留集 + 2 仅审计）；正例 100% 有可定位证据 |
| **v3.1 整体（@10）** | BM25 0.7955 / dense 0.7915 / **hybrid 0.8525**（R@10）；nDCG@10 0.7498 / 0.6462 / **0.8028** |
| **docQA @5** | **hybrid 0.9158 > BM25 0.8924 ≫ dense 0.7232**（nDCG@5） |
| hybrid − BM25 | nDCG@10 **+0.0531** [+0.0279, +0.0785]；R@10 +0.0570（仍显著，幅度较 v3 缩小） |
| 修正 3C 两处结论 | `q-technical_power_user-029` 的 chr003 在 v2 已是正例（相关数 1→5，v3.1 回到 1）；semantic 路由改为**待验证假设**（dense−hybrid +0.0907，CI 跨 0） |
| test 协议 | 草案已交付（`PHASE3C_REVISION_REPORT.md` §6），本轮不执行 test |

## Phase 3D 关键结果（test，详见 `reports/PHASE3D_TEST_REPORT.md`）

| 项 | 值 |
|---|---|
| 协议冻结 | `reports/PHASE3D_PROTOCOL.md` + `configs/phase3d_test.json`，检索前哈希 |
| test | 164 条（discovery 93 / docQA 71；semantic 25），三套系统各跑一次 |
| docQA 物体范围 | **48 identified / 23 ambiguous**；dev 校准 19/19；判定后审计 4 个正例，2 个降级 |
| 候选池 | 2,424 pairs（继承 686 + **新增 1,738**）；池外 19 个正例全部保留 |
| 盲判 | 96 批 / 1,738 pair；引文 **664/664** 通过；执行失败 0；证据不足 19；补证据 75/75 |
| 双判 | 174 条（10%），raw 0.9310，**Cohen's κ 0.8048**（pass）；12 分歧全部裁决 |
| v4-test qrels | 2,461 judged；relevant **358** / partial 259 / ambiguous 86 / not-relevant 1,758；sha `0a75d35f…f77fb` |
| **overall 主指标** | BM25 0.7302 / dense 0.5757 / **hybrid 0.7543**（strict nDCG@task-depth） |
| hybrid − BM25 | nDCG **+0.0242** [+0.0017, +0.0467]；R +0.0367；Evidence Hit +0.0488；Span Recall +0.0741 |
| discovery @10 | BM25 0.6143 / dense 0.5094 / **hybrid 0.6664**；hybrid − BM25 +0.0520 [+0.0219, +0.0833] |
| docQA @5 | **BM25 0.8819** / hybrid 0.8696 / dense 0.6626；hybrid − BM25 −0.0123（CI 跨 0） |
| semantic discovery | dense 0.5085 > hybrid 0.4422 > BM25 0.3262；dense − hybrid +0.0663（CI 跨 0） |
| 结论 | hybrid 仍是默认检索器（overall/discovery/证据领先）；dev 的 docQA 优势**未复现**，按协议不改配置 |
| Phase 4 | 接入 frozen hybrid：`python scripts/query_hybrid.py --query "..." --json`；正文用 `content_store.py`；英文 test 生成评测已收尾（见下节） |

> 必读声明：Phase 2 已在同一 test split 报告过 BM25（v2 qrels），test 不是"首次使用"；
> Phase 3D 是首次在统一补判后的 test qrels 上比较三套系统。本轮无人工复核。

## Phase 4A 关键结果（本地 RAG 问答入口，详见 `reports/PHASE4A_REPORT.md`）

入口：`python scripts/ask_readme.py --question "<自然语言问题>"`（`--json` 输出完整记录）。

| 项 | 值 |
|---|---|
| 检索 | **冻结** Phase 3 hybrid（rrf_k=10 / w_bm25=1.5 / w_dense=1.0 / depth 10 / ≤3 chunks per repo），权重与池深未改 |
| 生成模型 | `Qwen/Qwen3.5-4B` @ `851bf6e8`，**bf16 无量化**，transformers + `torch 2.13.0+cu130`，greedy，`enable_thinking=false` |
| 上下文预算 | 8192 = 证据 7228 + 生成 900 + 64 余量；单段 ≤900 tokens；证据块 12（未点名仓库）/ 16（点名仓库） |
| 证据装配 | 按 `chunk_id` 批量读**全文**（400 字预览仅供预览）、正文去重、按预算整段取舍、**编号在选定后分配** |
| 引用链接 | 冻结元数据生成三态：`pinned_commit` 7,009（28.8%）/ `head_only` 17,330（71.2%）/ `missing_source`；**不给 `#L` 行号**（清洗后 README 行号会错位） |
| 链接抽查 | 12 条：`sha256` 与冻结 `readme_sha256` **12/12 一致**，引文行级覆盖 **12/12 = 1.0**；4 条 pinned 全部 `ok` |
| 四类验收 | q1 多条件发现 **部分通过** / q2 指定仓库 **通过** / q3 跨仓库比较 **部分通过** / q4 证据不足 **通过** |
| 引用有效性 | 4 例共 **0 个非法编号**、**0 处跨仓库归属冲突**；仍有 2 处“看到证据却答错”（q3 的 `Both …` 账户清单、q1 的“无需额外服务进程”） |
| 延迟（warm，冷启动不计入） | 检索 72–198 ms；TTFT 4.7–17.7 s；解码 15–20 tok/s；端到端 **18–45 s** |
| 冷启动（单独记录） | 检索器 15.1 s + 生成器 9.2 s + CUDA warm-up 16.4 s |
| 本轮修复 | `query_hybrid.py` 的 `readme_url=None`；编码器与生成器抢显存（1.1 → 15 tok/s）；点名仓库只给 3 段导致漏答；同所有者仓库混入比较上下文 |

> 三类问题已分开记录：**没检索到证据 0 例**、**检索到了但没选进上下文**（q1/q3 的 headless 段落）、
> **模型看到了却答错**（2 处）。C 类只能人工判读，见 `results/phase4a/MANUAL_REVIEW.md`。

## Phase 4B 关键结果（选段策略配对实验，详见 `reports/PHASE4B_REPORT.md`）

> **评分已修订（事后审计）**：旧报告的标注把不少题的事实写成了安装命令/版本号，与题意不符。
> 修订版把 36 题重标为 72 条可独立判分的事实，并重评 72 份原始答案，结论与数字以下表为准；
> 详见 [`reports/PHASE4B_REVISION_REPORT.md`](reports/PHASE4B_REVISION_REPORT.md) 与 `results/phase4b_revision/`。
>
> **最终英文审计（2026-12-06）**：修复盲评 A/B 双重交换与字面串假阴性后，36 题 / 72 份答案逐事实复核为
> 宏平均 v1 **0.6551** / v2 **0.6875（+3.24pp，未达 +5pp）**，默认仍 **v1**；验收 **28/28**、独立复算 **17/17**。
> 详见 [`reports/PHASE4B_FINAL_EN.md`](reports/PHASE4B_FINAL_EN.md) 与 `results/phase4b_final_en/`。
> **下表是历史修订版数字，保留对照；最终数字以本条为准。**

同一份冻结 top-10 检索、同一提示词/解码/预算（2,600 token prompt、`max_new_tokens=280`），
只比较“原版 4A 选段（v1）”与“按章节选段（v2）”，36 题 held-out dev / **72 条必答事实**：

| 指标（修订评分） | v1（4A 选段） | v2（按章节选段） | 结论 |
|---|---:|---:|---|
| **宏平均 F_ans（主指标，36 题等权）** | **0.5185** | 0.4815 | v2 **−3.7pp** |
| 微平均 F_ans（答对/事实） | 33/72 = 0.4583 | 36/72 = **0.5000** | v2 +4.2pp |
| 事实进入 prompt | 47/72 | 50/72 | +3 |
| 逐题 更好/持平/更差 | — | **9 / 19 / 8** | — |
| 跨仓库归属错误 | 2 | **0** | v2 清零 |
| 未知条件正确处理 | 0/6 | 0/6 | 都不行 |
| 端到端 P50 / P95 | 12.29 s / 18.39 s | 13.13 s / 17.75 s | 基本持平 |

分类（修订）：docqa **0.4286 → 0.5238（+9.5pp）**、comparison **0.30 → 0.40（+10pp）**、
discovery 0.5606 → 0.5455、partial **0.8333 → 0.3333（−50pp）** —— v2 的损失全部来自“能力型/部分可答”题。

- **默认配置：保留 v1**（`configs/generation_models.json::selection_strategy = "v1"`）。
  修订后 v2 的主指标反而更低，“是否切换”不再取决于 +5pp 阈值，方向本身就不支持切换。
- 旧评分下的自检值（复算通过）：宏 v1 0.5139 / v2 0.5278，微 28/58、30/58。
- 4A 修复：离线启动（断网 + 无 `HF_*` 变量可跑）、4 条审计勘误与回归（`reports/PHASE4A_ERRATA.md`）。
- 峰值显存 10.89 GB / 12.79 GB；prompt 预算因此压到 2,600 token（三次预算修改都在跑批之前，
  见 `results/phase4b/PROTOCOL_AMENDMENT_*.json`；实跑 `max_new_tokens=280` 的勘误见
  `results/phase4b_revision/PROTOCOL_ERRATUM_BUDGET.json`）。
- 中文 5 题子集单列（`results/phase4b_revision/zh_SCORES.md`）：宏 v1 **0.6167** / v2 0.4833。

## Phase 4 英文 test 生成评测（已收尾，详见 `reports/PHASE4_TEST_EN_REPORT.md`）

164 道英文 test 题，冻结配置：frozen hybrid + **v1** 选段 + `Qwen/Qwen3.5-4B@851bf6e8`
（bf16、greedy、thinking off），`prompt_budget=2600` / `max_new_tokens=280`。生成前先冻结
**318 条答案级评分要点**（164 题；87 recommendation / 65 condition / 166 fact；0 未知条件），
生成端只读 `query_id + question`。

| 指标 | 值 |
|---|---|
| 完成 | **164/164**（0 失败、0 重试、0 非法引用） |
| **macro F_ans（主）** | **0.6575** |
| 微平均 | **202/318 = 0.6352** |
| plugin_discovery | macro 0.6398；**100/168 = 59.52%**（constrained 22/61 = 36.07%） |
| documentation_qa | macro 0.6808；**102/150 = 68.00%** |
| 引用支持率 | **202/219 = 92.24%**（分母＝已表达事实） |
| 无依据/错误额外断言 | 24 条 |
| 截断（280） | 73/164 = 44.5% |
| 延迟（预热） | 生成 P50 22.3 s / P95 28.0 s；检索 0.091 s；选段 0.061 s |
| 验收 | **36/36**（`python scripts/recompute_phase4_test_en.py`，不加载模型） |

- 错误主要集中在**检索/选段层**：116 条未答对事实中 87 条（75%）是 `repo_not_retrieved` 或
  `passage_not_in_context`；生成层 12 条（10.3%）、引用不支持 17 条。
- 用户最常遇到：①“这些片段没有说明……”的检索假阴性；②正确内容没有 `[n]` 或引到兄弟仓库；
  ③ 280 token 截断（44.5% 的答案被截断，但核心事实常在截断前答出）。
- 本版含两处勘误：**E1** discovery 数字统一（100/168、22/61）；**E2** OpenPencil F1 改判为内容错误。
  详见报告 §9.1 与 `results/phase4_test_en/LEAD_AUDIT.json`。
- **状态：已收尾（closed）**；`results/phase4_test_en/CLOSEOUT.json` 记录最终数字与哈希。

## Phase 2 评测集审计（历史记录，只读）

```bash
python scripts/audit_stats.py              # 自动统计 + pooling 模拟
python scripts/build_audit_inputs.py       # 14 个审计批次
python scripts/merge_audit.py              # 合并 agent 判断（335/335）
python scripts/export_eval_review.py       # 全量导出 MD + JSONL
python scripts/make_review_template.py     # 人工复核 CSV
python scripts/verify_audit_exports.py     # 19 项独立校验
python scripts/make_audit_manifest.py      # 交付 manifest
```

| 项 | 值 |
|---|---|
| 导出 | 335 条（dev 171 / test 164），校验 19/19 通过 |
| 被标记 query | 73（21.8%），76 个 flag，62 条建议人工复核 |
| 主要问题 | `query_evidence_mismatch` 20、`answer_leakage` 18（全部在 lexical 子类）、`multi_constraint_mismatch` 13 |
| Repo 满足度 | 502 个 relevant 中 446 full / 55 partial / 1 insufficient |
| Pooling bias | 4 个 BM25 配置池并集仅 21 repo/query；单配置漏 11.6%–20.1% gold |
| Evidence 缺口 | evidence 仅覆盖 seed repo，167 个 expansion relevant repo 无 span |

**原始 eval / qrels / corpus / BM25 结果均未修改**；所有 flag 都是建议，等待人工确认。
人工修正通过 `apply_review_decisions.py` 生成新版本 `data/eval_reviewed/v2/`，不覆盖原文件。
Phase 3A 使用的就是该 v2 版本（dev 部分）。

## 关键约定

1. **原始 snapshot 只读**：所有脚本只读打开源文件；`corpus/source/` 是 pointer 而非副本。
2. **不重新分类**：记录字段原样复制，唯一例外是白名单里的 1 条显式排除（留档可逆）。
3. **确定性**：corpus/chunk 均为规范化序列化 + 内容寻址 id；同输入重复运行字节一致。
4. **test 锁定**：test set 只允许在配置确定后跑一次；Phase 3D 已按冻结协议执行并结束，
   不再重跑，也不根据 test 结果调参。
5. **流式处理**：README 正文边读边写，BM25 索引构建内存受限。
6. **不覆盖历史产物**：每个 Phase 的新文件落在各自目录；旧 qrels 与排名不改写。

## 已知限制

见各 Phase 报告末节。Phase 3D 新增：**test 上没有人工复核**（1,738 条机器判定 +
174 条双判 κ=0.8048）；docQA 的 23 条对象歧义题允许同名多实现，已单列；
**3 条 docQA 的 gold seed 三系统都没召回**；docQA 第 6–10 名判定覆盖仅 8%–37%，
所以 docQA 只用 @5；池深受三系统召回限制。Phase 4 若要提高 docQA 召回，
应先扩展池深并补判，而不是改权重或加路由。

Phase 4A 新增：

1. **链接只有 28.8% 能钉到 commit**：其余 17,330 个仓库冻结时没有 `commit_sha`，
   只能用 `/blob/HEAD` 链接 + 冻结 `readme_sha256`；这不是实现问题，是抓取阶段的数据限制。
2. **没有 `#L` 行号锚点**：语料存的是清洗后的 README（删 `<img>`、badge 行、HTML 注释），
   行号与 GitHub 原文不一致（例：`0-0-user/dsh-plan-note` 冻结 6,843 字节 vs 原文 8,771 字节），
   所以只给章节锚点，把精确位置交给引文本身。
3. **4B 的输出纪律仍不稳**：长比较题会把一个仓库的清单合并成 “Both …”。
   系统提示词已加约束，但没有根治；下一阶段需要更强模型或程序化拦截。
4. **中文查询的检索噪声**：BM25 按 CJK 单字切分，中文问题会把大量中文 README 排到前面，
   轮转选择因此浪费证据位。属检索层问题，按协议本轮不改权重。
5. **延迟偏大**：长 prompt（6–7 K tokens）TTFT 12–18 s、端到端 18–45 s；
   `flash-linear-attention` / `causal-conv1d` 在 Windows 不可装，只能走 PyTorch fallback。
   llama.cpp + GGUF（同一权重、4-bit）是下一阶段最直接的加速路径。

Phase 4B 新增：

6. **生成受显存悬崖限制**：transformers 为每个 prompt 位置物化 logits
   （`tokens × 248,320 × 2 B`），3.5 K token 时峰值已达 10.89 / 12.79 GB；
   4.7–7.2 K token 时 TTFT 从 9 s 涨到 71 s、解码从 17 掉到 3 tok/s。
   本轮被迫把实验 prompt 预算压到 2,600 token（4A 用到 6.9 K），两臂都只有 4–6 段证据。
7. **只评估了 4B 上的选段**：9B 与其他候选模型未下载、未评测，本报告不能回答“换模型能带来多少”。
8. **dev 集 40 题（36 eval + 4 debug）、全英文**，comparison/partial 为人工构造；
   差值只能作为方向性证据，未做显著性检验。
9. **事实按字面串判定**，同义改写会被判错，绝对分数偏低；两臂同尺，配对比较仍有效。
