# Phase 4 英文全量 test 生成评测（Qwen3.5-4B / v1 / prompt 2600 / max_new 280）

- 阶段：**Phase 4 English test generation evaluation（v1 only）**
- 范围：**164 道英文 test 题**（plugin_discovery 93 + documentation_qa 71），单模型、单配置
- 系统：Phase 3 frozen hybrid 检索 + **v1 选段** + 本地 `Qwen/Qwen3.5-4B` @ `851bf6e8`，bf16、greedy、thinking off
- 预算：**prompt_budget=2600**、**max_new_tokens=280**（即 `--budget-preset phase4b`）
- 产物：`results/phase4_test_en/`；报告：本文件
- 评分身份：**模型评审**（deepseek-flash，DSH subagent）+ 机械复核；不是人工盲评
- **状态：已收尾（closed）**；本版含两处勘误（E1 discovery 数字、E2 OpenPencil 判读），见 §9.1
- 本轮**不跑** v2、9B、中文题、前端与部署；这批题已在 Phase 3D 用于检索评测，本次只冻结该系统的**生成**表现

---

## 0. 结论速览

| 项目 | 结果 |
|---|---|
| **164 题是否全部完成** | **是**。164/164 有唯一有效答案；0 失败、0 重试；中断续跑未触发 |
| **总体 F_ans（主指标）** | **macro 0.6575**；micro **202/318 = 0.6352** |
| **plugin_discovery（93 题）** | **macro 0.6398**；micro 100/168 = 0.5952 |
| **documentation_qa（71 题）** | **macro 0.6808**；micro 102/150 = 0.6800 |
| 引用支持率（分母＝已表达事实） | **202/219 = 92.24%**（discovery 100/110 = 90.9%；docQA 102/109 = 93.6%） |
| 非法引用编号 | **0**（164 题全部可通过 `citation_map` 回到本题送入模型的原文） |
| 无依据/错误额外断言 | **24 条**（12 unsupported、5 cross-repo、5 wrong capability、2 wrong command） |
| 未知条件 | **0/0**：冻结评分要点中没有“文档未说明”条件（见 §2.4），本批不适用该分母 |
| 截断（280） | **73/164 = 44.5%**；截断题 macro 0.621，未截断题 0.687 |
| **延迟（预热后，每题）** | 生成 **P50 22.3 s / P95 28.0 s**；检索 P50 0.091 s / P95 0.104 s；选段 P50 0.061 s；三段相加 P50 **22.5 s** / P95 **28.2 s** |
| 冷启动（单列） | 模型加载 13.3 s + 预热生成 16.0 s；检索首题编码器加载 15.6 s（均不计入预热 P50/P95） |
| 独立复算/验收 | **36/36 通过**；复算进程**未加载生成模型**（`model-free=True`） |
| **Phase 4 生成评测能否收尾** | **可以收尾**（限定：4B / v1 / 2600–280 / 英文 test / 模型评审）。见 §9 的边界 |

### 用户在真实使用中最容易遇到的两三类错误

1. **“检索/选段层假阴性”比生成错误更常见**：116 条未答对事实里 **87 条（75%）** 是检索层
   （`repo_not_retrieved` 33 + `passage_not_in_context` 54）。用户会看到“这些片段没有说明……”
   并得不到插件，但实际上 qrels 里存在可回答的 README。discovery 有 **10 题** top-10 里
   一个相关仓库都没有（这 10 题 macro 仅 **0.20**，其余 83 题为 0.693）；docQA 则是
   **仓库进了 top-10、但配置/安装段没被选中**（35/48 条 docQA 未答对事实属于此类）。
2. **引用纪律**：**17/219（7.8%）** 的“已表达”事实没有支持引用——正确内容落在代码块/表格里
   却没有 `[n]`，或引用了兄弟仓库的段落；另有 **24 条**额外错误断言（5 条跨仓库归属、
   5 条错误能力、2 条错误命令、12 条无依据断言）。典型：把 Pasumao 的 highlight.js 归给
   ghbhiee 的同名 workbench；把 `dsh-search-model` 的 tarball 命令当成 plugin-development 的。
3. **280-token 截断**：**44.5%** 的答案被截断，多条件 discovery 常在列举候选中途被切断；
   截断题 macro 0.621 明显低于未截断题 0.687（但核心事实往往已在截断前答出）。

---

## 1. 先冻结：配置、题目与一致性核对

### 1.1 冻结内容与哈希（`results/phase4_test_en/FREEZE.json`，`2026-12-06T13:52:57Z`）

| 项 | 路径 | sha256（前 12） |
|---|---|---|
| 题目文件 | `data/eval_reviewed/v4_test/eval_test.jsonl` | `0a75d35feef6` |
| 题目清单 | `data/eval_reviewed/v4_test/EVAL_MANIFEST_V4_TEST.json` | `f81e3c3bd1ce` |
| 语料 | `data/processed/tier_a_corpus.jsonl` | `ef566c55ae1a` |
| chunk | `data/chunks/md_cap512.jsonl.gz` | `1b39ca6aab1b` |
| 内容库 | `data/index/content.sqlite` | `a18df59e66f2` |
| hybrid 配置 | `configs/hybrid_experiments.json` | `8c2ec6f9aaab` |
| hybrid 选型 | `results/phase3b/HYBRID_SELECTION.json` | `92c92203325b` |
| 系统提示词 | `scripts/raglib.py::SYSTEM_PROMPT` | `fe5d2f68b905` |
| 评分要点（生成前冻结） | `results/phase4_test_en/RUBRIC_FROZEN.jsonl` | `e93e385ed43f` |
| 生成端唯一输入 | `results/phase4_test_en/inputs/questions.jsonl` | `0faef0cc5c50` |

- `dataset_id = sha256:ef566c55…168c`，与 `EVAL_MANIFEST_V4_TEST.json` 的 `164` 条记录、
  以及 Phase 3D `PROTOCOL_FREEZE.json` 的语料/chunk/内容库哈希逐项一致（0 mismatch）。
- 固定参数：`rrf_k=10`、`w_bm25=1.5`、`w_dense=1.0`、candidate depth 100、final depth 10、
  每仓库 ≤3 段；选段 `v1` + named-repo expansion；`prompt_budget=2600`、`max_new_tokens=280`、
  `max_chunk_tokens=900`、`max_blocks=12`、`max_blocks_named=16`。
- 模型：`Qwen/Qwen3.5-4B`、revision `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`、
  bf16、`do_sample=false`、`enable_thinking=false`；RTX 5070，torch 2.13.0+cu130。

### 1.2 题目清单核对

`FREEZE.json::inventory`：164 条、164 个唯一 `query_id`、`plugin_discovery=93`、
`documentation_qa=71`、非英文题 0 条；与 `EVAL_MANIFEST_V4_TEST.json` 的 sha256/条数一致。
复算脚本每次都会重新核对（`inputs_questions_164`、`categories_93_71`、`records_ids_exactly_eval_ids`）。

### 1.3 普通 CLI 与批处理同配置（`CONFIG_PARITY.json`）

生成 test 之前，用 3 道英文 dev 题（`d4b_disc_01`、`d4b_docqa_01`、`d4b_cmp_01`）各跑两遍：
普通入口 `python scripts/ask_readme.py --budget-preset phase4b --selection-strategy v1`
和批处理 `python scripts/run_phase4_test_en.py --phase both`。逐项完全一致：

| 检查 | 三题结果 |
|---|---|
| top-10 仓库与分数 | 一致 |
| 证据块、编号、quote | 一致 |
| prompt messages 与 token 数 | 一致 |
| budget（2600/280/900/12/16/2944） | 一致 |
| **生成答案文本** | **逐字节一致** |
| 模型/revision/dtype/thinking | 一致 |

`all_ok=true`。贪心解码下答案文本一致，说明两条路径没有配置差异。

### 1.4 检索缓存一致性（`RETRIEVAL_VERIFICATION.json`）

生成端**没有复用** Phase 3D 的检索缓存，而是用同一个 `HybridSearcher` 重新检索 164 题
（正常查询入口）。与 Phase 3D 冻结的 hybrid 排名逐题比对：**164/164 top-10 顺序完全一致**，
`rrf_k/weights/depth/evidence_budget` 全部一致。因此“缓存可复用”这一前提已被验证，
但记录里保存的是实时结果，证据文本来自实时选段。

### 1.5 评分要点在生成前冻结（`RUBRIC_FREEZE.json`，`2026-12-06T14:12:21Z`）

- `answers_present_before_freeze=0`；首个生成记录 `run.started_at=14:12:55Z`，晚于冻结时间。
- 每条生成记录都带 `config.rubric_sha256=e93e385e…`，与冻结文件哈希一致；
  复算逐题复核（`rubric_frozen_before_answers`、`rubric_freeze_timestamp_before_generation`、
  `records_carry_frozen_rubric_hash`）。
- 生成端只读 `inputs/questions.jsonl`（只有 `query_id` 和 `question` 两个字段，
  `questions_input_is_answer_blind` 检查通过），不读评分要点、qrels 或标注。

---

## 2. 答案级评分要点（318 条必答事实）

### 2.1 结构

`RUBRIC_FROZEN.jsonl` 每题一条：题目、`gold_repos`、`acceptable_repos`、`facts[]`、
`discovery`（候选与条件）、`unknowns[]`。每条事实含：

- `asks`：用户实际问的子问题；
- `repo`：所属 owner/repo（discovery 推荐事实为 `any_acceptable`）；
- `support[]`：`chunk_id` + **逐字**支持原文（机械校验：必须是冻结 chunk 的字面子串）；
- `needles`：定位答案句的关键词；
- `accept_note`：语义判定口径（允许同义改写、必须精确的键名/命令/数字、明确不接受的写法）。

| 数量 | 值 |
|---|---|
| 题数 | 164（93/71） |
| 必答事实 | **318**（discovery 168 / docQA 150） |
| 类型 | `recommendation` 87、`condition` 65、`fact` 166 |
| 每题事实数 | 1 条 44 题、2 条 87 题、3 条 32 题、4 条 1 题（均值 1.94） |
| discovery 可接受候选 | 414 条（relevant / partially_relevant / unlisted） |
| 未知条件 | **0** |

### 2.2 docQA 的写法

按题面拆子问题（安装前提、tag、配置键与默认值、命令与行为、限制、故障原因与修复分别计分）。
例如 `q-advanced_dsh_user-022`：F1 = DSH 是否要先装、是否必须全局（接受 `pnpm dlx` 这条替代）；
F2 = `latest` vs `next`（必须说 `latest` 是当前通道、`next` 不是）。
每条事实都锚定一个 owner/repo 和 1–2 条逐字引文。

### 2.3 discovery 的写法

- **F1（recommendation）**：至少点名一个可接受候选，并把用户要的能力归给它；
  `acceptable_candidates` 预先列出所有可接受仓库（含 partially_relevant 与少数 unlisted）。
- **condition**：只为题面明确、且证据可查的必要条件单列（平台、token/私有、限流、
  UNC/零拷贝、Node 版本等），最多 3 条；不做“泛化加分”。
- 每题都写明 `candidate_verification`：**qrels 未列出但可能满足条件的候选**如何核验——
  必须由“实际送入模型的那段原文”同时证明能力与条件，仓库名相似或标签相同不算。

### 2.4 为什么未知条件是 0

这批 164 题在冻结标注里都是可回答的（`validation_status=accepted`，且 qrels 保证每条正例
有证据段）：评分要点逐题核对后，没有“题面问了、README 明确没有”的子问题。
因此本批 **未知条件分母为 0**，不能据此评价“保留未知”的能力。
补充观察（不进入 F_ans）：**34/164 题的答案**含“passages do not state…”式表述，其中
**3 题是错误的 gap 声明**（`q-beginner-012`、`q-technical_power_user-035`、`q-windows_desktop-014`，
明明有支持段或可回答内容却说没有）；另有 **11 题**所有事实都答对了却仍附带 gap 声明（过度保守）。

---

## 3. 跑完 164 题

### 3.1 流程与记录

- 检索与生成分阶段：`--phase retrieve` 先跑冻结 hybrid（164/164，独立缓存），
  `--phase generate` 再单独加载 4B 生成，避免两者争显存。
- 每题完成即原子落盘到 `results/phase4_test_en/records/<query_id>.json`；
  断点续跑会跳过 `status=="ok"` 的记录，保留首次成功结果。
- 每题记录包含：`query_id`、原始 question、仓库排名（rank/repo/rrf_score/found_by/
  evidence_chunk_ids）、**实际送入 prompt 的证据与编号**（`evidence[]` 的 `cite`+`quote`）、
  原始答案（`generation.raw_text`）、`answer`、**引用映射**（`citation_map` 1..N）、
  实际 budget、prompt/completion token、`finish_reason`、分阶段耗时、`attempts`、
  `config`（eval/corpus/chunk/store/hybrid/selection/prompt/code 哈希与 v1/2600/280）。

### 3.2 运行结果

| 项 | 值 |
|---|---|
| 完成 | **164/164**，`status=ok` 且答案非空 |
| 失败 | **0** |
| 重试 | **0**（所有题首次尝试成功，`attempts` 长度均为 1） |
| 截断（finish_reason=length） | **73/164 = 44.5%** |
| prompt tokens | median 2506.5，P95 2594，max 2600（全部 ≤2600） |
| completion tokens | median 268，P95 280 |
| 送入段数 | 4–7 段为主（2 段 5 题、3 段 3 题、4 段 42、5 段 82、6 段 29、7 段 3） |
| 运行窗口 | `14:12:55Z` → `15:07:41Z`（约 54.8 分钟，3.0 题/分钟） |

280 token 上限属于有效的截断答案：按可见内容评分，不因为“可能后面会答”而补分。

---

## 4. 逐题评分方法

### 4.1 事实级判读（每事实一行，`ADJUDICATION.jsonl`）

对 318 条事实逐条记录：`expressed`（答案是否用同义改写正确表达）、
`answer_sentence`（答案原句，机械校验可在答案中回查）、`cited_numbers`、
`citation_supports`（该句实际引用的段落是否支持）、`cited_excerpt`（被引段落中的逐字支持片段，
机械回查）、`support_in_prompt`/`prompt_cite`（正确仓库的支持段是否真的进了 prompt）、
`verdict`（`answered = expressed ∧ citation_supports`）、`error`、`reason`。
discovery 推荐事实另记 `candidate_repo`。

评分口径沿用 4B 最终英文语义判读：允许同义改写（`unable to`≈`never`、camelCase≈空格、
`line totals` 可回答逐文件 `+N/−M`），但键名、命令、数字、tag 必须精确；
**正确事实 + 错误引用 = `citation_not_supporting`**；截断只按可见内容判。

### 4.2 评审执行与机械复核

- 14 个批次、每批 12 题以内，由 **deepseek-flash（DSH subagent）** 逐题读“题目+完整答案+
  实际送入的段落+评分要点”后判定；每批判读都用 `--draft-validate` 过机械校验。
- 机械层强制：原句必须能在答案中逐字回查；`cited_excerpt` 必须能在**被引用段落**中逐字回查，
  否则把 `citation_supports` 降级（本轮 **1 条**真实降级：
  `q-security_privacy-006 F2` 的引用落在非可接受仓库上）。
- 负责人复核：抽查全部 116 条未答对事实、15 条“理由含让步措辞”的通过项（其中 1 条经回查改判为
  未表达，现存 14 条）、全部 24 条额外断言，回查实际引文；据此做 **1 条 lead override**
  （`q-devops_infra-011 F2`：答案只说 “local capture”，
  没有 localhost/127.0.0.1 服务地址，按 `accept_note` 的“两半都要在”改为未表达），
  并给该题补 1 条 `alice/…` 错误 owner 的额外断言。override 记录在 `LEAD_AUDIT.json`
  与本报告 §6.4。
- 规则与语义分歧全部保留依据：**1 条**机械降级（`q-security_privacy-006 F2`）、
  **1 条** lead override、**2 条**引用编号校正（`q-technical_power_user-014 F2` 的回算，
  `q-technical_power_user-025 F1` 的代码块后单列 `[2][3]` 归位）；后两条不改变方向性结论。
- **勘误 E2（本轮新增，见 §9.1）**：复核 `q-advanced_dsh_user-022 F1` 后，把“必须全局安装 DSH”
  从“内容正确但无引用”改判为**内容错误**（README 明确给出 `pnpm dlx` 替代，rubric 也排除
  “只能全局安装”）。该事实仍未得分，但错误归因从 `citation_not_supporting` 变为
  `generation_error`；更正写在 `adjudication_drafts/batch_01.json` 与 `LEAD_AUDIT.json`，
  重跑 `build_adjudication.py` 后仍生效。

### 4.3 指标定义

- **F_ans（主）**：每题先算 `答对且有引用支持的事实数 / 必答事实数`，再对 **164 题等权**取平均。
- **事实微平均**：`Σ答对 / Σ必答 = 202/318`。
- **引用支持率**：`expressed ∧ citation_supports` / `expressed` = **202/219**；
  分母明确是“已表达事实”，不是全部事实。
- 另报：非法引用、无依据断言、未知条件（本批 0/0）、截断数、错误归因。
- **F_ans 不要求“gold 段进了 prompt”**：有 **19/202** 条答对事实的 gold 引文并没有进 prompt，
  模型用了送入的其他段落答对——这两件事分开统计。

---

## 5. 结果

### 5.1 总表

| 指标 | 值 |
|---|---|
| **macro F_ans（主）** | **0.6575** |
| 事实微平均 | **202/318 = 0.6352** |
| discovery macro / micro | **0.6398** / 100/168 = 0.5952 |
| docQA macro / micro | **0.6808** / 102/150 = 0.6800 |
| 事实进入 prompt（gold 支持段） | 206/318 = 64.8% |
| 已表达事实 | 219/318 = 68.9% |
| 引用支持率 | 202/219 = 92.24% |
| 非法引用 | 0 题 0 个编号 |
| 无依据/错误额外断言 | 24 条 |
| 截断 | 73/164 = 44.5% |

### 5.2 分类与子类

| 类别 | 题 | 事实 | macro F_ans | micro F_ans |
|---|---:|---:|---:|---:|
| plugin_discovery | 93 | 168 | 0.6398 | 0.5952 |
| documentation_qa | 71 | 150 | 0.6808 | 0.6800 |

| 子类 | 题 | 答对/事实 | micro |
|---|---:|---:|---:|
| discovery/semantic | 25 | 21/34 | 0.6176 |
| discovery/technical_capability | 25 | 29/38 | 0.7632 |
| discovery/constrained | 24 | 22/61 | **0.3607** |
| discovery/lexical | 19 | 28/35 | 0.8000 |
| docQA/installation | 9 | 15/20 | 0.7500 |
| docQA/capabilities | 9 | 12/19 | 0.6316 |
| docQA/commands | 9 | 7/19 | **0.3684** |
| docQA/usage | 9 | 17/19 | 0.8947 |
| docQA/limitations | 9 | 14/17 | 0.8235 |
| docQA/troubleshooting | 9 | 11/18 | 0.6111 |
| docQA/configuration | 9 | 13/19 | 0.6842 |
| docQA/options | 8 | 13/19 | 0.6842 |

最弱的是 **constrained discovery（0.361）** 与 **docQA/commands（0.368）**：
前者要求多个条件同时满足，后者要求精确命令/子命令——这两处也正是检索选段与引用纪律最吃紧的地方。

### 5.3 逐题分布

- 满分（f_ans=1.0）：**92 题**；零分：**40 题**；部分：**32 题**。
- 40 道零分题的归因：**29 题纯检索层**（14 题 `repo_not_retrieved`、13 题
  `passage_not_in_context`、2 题两者都有）、**2 题纯引用层**、**2 题纯生成错误**、
  **7 题混合**。即 40 个零分里有 29 个（72.5%）在检索/选段阶段已经注定。
- 完整逐题分子/分母见 `results/phase4_test_en/SCORES.md`；
  零分题清单与归因见 §6.3。

---

## 6. 错误分析

### 6.1 错误归因（116 条未答对事实）

| 错误 | 事实 | 含义 |
|---|---:|---|
| `passage_not_in_context` | **54** | 仓库进了 top-10，但支持段没被 v1 选进 prompt |
| `repo_not_retrieved` | **33** | 相关仓库根本没进 top-10 |
| `citation_not_supporting` | **17** | 答案表达了事实，引用不支持（其中 11 条的 gold 段其实在 prompt 里） |
| `generation_error` | **12** | 支持段在 prompt 里，答案没表达对（含 E2 的 OpenPencil F1 内容错误） |
| `output_truncated` | 0 | 截断单列（73 题）；本轮没有“确定因截断而丢事实”的归因 |

按类型：discovery 68 条未答对（`repo_not_retrieved` 30、`passage_not_in_context` 19、
`citation_not_supporting` 10、`generation_error` 9）；docQA 48 条
（`passage_not_in_context` 35、`citation_not_supporting` 7、`repo_not_retrieved` 3、`generation_error` 3）。

**分层结论**：**75% 的失败在检索/选段层**，生成层只占 10.3%（12/116）。
当 top-10 里有相关仓库时，discovery macro 0.693、docQA 0.691；没有时分别降到 0.20 和 0.00。

### 6.2 典型失败案例

| 题 | 现象 | 归因 |
|---|---|---|
| `q-plugin_developer-021` | 3/3 事实全对：Node 18 前提、Python/akshare 只影响两个工具、用 commit 固定安装；3 条 gold 段都进了 prompt，每句都有 `[n]` | 成功样例（citation_supports 全通过） |
| `q-advanced_dsh_user-018` | 2/2：“unmanaged/portable 子命令”和“`method --output scan.json` 展示扫描方式”各带 `[1]` | 成功样例（53 token 答完） |
| `q-advanced_dsh_user-002` | 要“截图区域直接进输入框”，答案说没有任何片段提供，实际有 4 个可接受插件 | 相关仓库全部没召回（`repo_not_retrieved`） |
| `q-security_privacy-031` | 同名 `dsh-model-sync` 进了 top-4，但送的是各仓库 preamble，`profile`/`pollMs` 配置段没进 prompt；答案答“未提及” | 选段失败（`passage_not_in_context`，3 条事实） |
| `q-advanced_dsh_user-022` | F1 内容错误：答“必须全局安装 DSH”，忽略 README 的 `pnpm dlx` 替代（rubric 明确排除“只能全局安装”）；F2 正确区分 `latest`/`next`，但两问都没有 `[n]` | F1 `generation_error` + F2 `citation_not_supporting`（E2 后） |
| `q-beginner-012` | 答案凭空写出 `alice/dsh-kb` / `alice/dsh-foo`（系统提示词里的示例 owner），并把 PDF 能力归给它 | 生成错误 + 错误 owner |
| `q-windows_desktop-030` | 把同名 Pasumao workbench 的 highlight.js 能力归给 ghbhiee | 跨仓库归属（额外断言） |
| `q-windows_desktop-031` | 用 `dsh-search-model` 的 tarball 命令回答 plugin-development 的安装 | 错误命令 |
| `q-beginner-004` | 280 token 截断在列举插件中途，但核心两问已在截断前答出 | 截断（按可见内容判，事实计入） |

### 6.3 零分题（40）

按主因分组（完整列表与每题分子/分母见 `SCORES.md`）：

- **纯检索层（29 题）**：
  - 相关仓库未召回（14 题）：`q-advanced_dsh_user-002/003/005/011`、`q-beginner-013`、
    `q-devops_infra-015`、`q-plugin_developer-005/014`、`q-security_privacy-005/015`、
    `q-technical_power_user-001`、`q-vague_requirement-001/002/023`；
  - 选段未进 prompt（13 题）：`q-beginner-031/032`、`q-devops_infra-035`、
    `q-plugin_developer-030`、`q-security_privacy-023/031`、`q-technical_power_user-030`、
    `q-vague_requirement-025/030/031/032`、`q-web_profile-028`、`q-windows_desktop-030`；
  - 两者都有（2 题）：`q-advanced_dsh_user-013`、`q-vague_requirement-012`。
- **纯引用层（2 题）**：`q-troubleshooting-003`（推荐对但 clean-start 引用不支持）、
  `q-vague_requirement-020`（`defaultProvider` 配置键没有送到/引用支持）。
- **纯生成错误（2 题）**：`q-devops_infra-006`、`q-vague_requirement-009`。
- **混合（7 题）**：`q-advanced_dsh_user-022`（F2 引用不支持 + F1 内容错误）、
  `q-beginner-012`、`q-technical_power_user-013`、`q-technical_power_user-014`、
  `q-vague_requirement-014`、`q-vague_requirement-026`、`q-windows_desktop-031`。

### 6.4 额外错误断言（24）

| 类型 | 数量 | 例子 |
|---|---:|---|
| `unsupported_assertion` | 12（含 1 条 lead override 追加） | `q-vague_requirement-001` 说“没有仓库能固定文本”，而它引用的正是该插件；`q-windows_desktop-028` 说发帖/回复需要注册，与引文相反；`q-devops_infra-011` 的 `alice/dsh-plugin-wremote` 是提示词示例 owner |
| `cross_repo_attribution` | 5 | `q-technical_power_user-013` 把 JamesYasR 的 rate-control 归给 pengpenglele；`q-windows_desktop-030` 的 highlight.js |
| `wrong_capability` | 5 | `q-technical_power_user-035` 说配置卡需要 `im` profile（实际是 web）；`q-windows_desktop-028` 的注册要求 |
| `wrong_command` | 2 | `q-troubleshooting-012` 编造 `dsh plugin --profile web add liell/...`；`q-windows_desktop-031` 用错 tarball |

### 6.5 截断与“gap 声明”

- 73 题截断；截断题 macro **0.621**，未截断 **0.687**；截断题的 280 token 里
  经常先答完核心再列举候选，因此截断不等于失败。
- 34 题（34/164）的答案含 gap 声明；其中 **3 题是错误 gap**（有证据却说没有），
  **11 题**全部事实答对却仍附 gap 声明——这两类会给用户“系统在推脱”的观感，
  值得在下一轮 prompt/预算里修。

---

## 7. 延迟

| 阶段 | n | P50 | P95 |
|---|---:|---:|---:|
| 生成（预热后） | 164 | **22.29 s** | **28.00 s** |
| 检索（暖，排除首题编码器加载） | 163 | 0.091 s | 0.104 s |
| 选段/拼 prompt | 164 | 0.061 s | 0.085 s |
| 三段相加（分阶段相加，非墙钟） | 163 | **22.48 s** | **28.17 s** |

- **冷启动单列**：模型加载 **13.26 s** + 预热生成 **15.98 s**；检索首题还要付编码器懒加载
  **15.63 s**，均**不计入**上表 P50/P95。
- 生成解码吞吐中位数 **11.7 tok/s**（P95 17.2），包含长 prompt 预填的影响；
  `generation_ms` 含 TTFT（中位约 1.0 s）。
- **注意**：检索在独立 retrieve 阶段计时、生成在 generate 阶段计时，
  `end_to_end_sum` 是三段时间相加，不是一次墙钟测量；单进程 CLI 的墙钟会不同。

---

## 8. 独立复算与验收

`results/phase4_test_en/RECOMPUTE.json`：**36/36 检查通过**，复算进程 **model-free=True**
（未 import transformers/torch）。复算只读：`inputs/questions.jsonl`、`records/*.json`、
`RUBRIC_FROZEN.jsonl`、`ADJUDICATION.jsonl`、`FREEZE.json`、`RUBRIC_FREEZE.json`、`CONFIG_PARITY.json`；
不读报告里的任何汇总数字。

检查覆盖：

1. 164 个题号与冻结清单完全一致、唯一；93/71 分类；每题恰一份记录；
2. 每题实际配置 = **v1 / 2600 / 280 / bf16 / greedy / thinking off / 固定 revision**；
3. prompt tokens 全部 ≤2600 且与记录一致；`citation_map` 覆盖每个送入段；
4. 答案中所有 `[n]` 都落在本题送入段范围内（**0 非法**）；
5. 318 条事实判读与评分要点一一对应；原句、`cited_excerpt` 可回查；
   `verdict = expressed ∧ citation_supports`；错误标签合法；
6. 失败 0、重试 0、截断 73、分母对账（202+116=318）；
7. 评分要点哈希 = 冻结哈希；冻结时间早于首个生成记录；
8. 与存储总表逐项一致（`stored_scores_match_recompute`）。

一条命令的实跑结果见 §11。

---

## 9. Phase 4 生成评测能否收尾

**可以收尾**，但结论的适用范围要写清楚：

1. **可以冻结的结论**：在 **英文 test、Qwen3.5-4B、v1、prompt 2600 / max_new 280、greedy、
   thinking off、模型评审** 这套配置下，164 题全部完成，macro F_ans **0.6575**、
   微平均 **202/318**；discovery 0.6398、docQA 0.6808；引用支持率 92.2%、非法引用 0。
   失败与重试都是 0，复算 36/36 通过，产物可重跑。**本评测已于本轮收尾（closed）**。
2. **不能由本轮推出的结论**：不能外推到 v2、9B、中文题、其他预算/解码、其他语料版本；
   不能把“模型评审”当成人工盲评；不能拿 0.6575 与 Phase 4B dev 的 0.6551 直接比
   （题集、预算相同但题目不同，且 dev 是 36 题）。
3. **值得下一轮优先修的三件事**（按影响排序）：
   （a）检索/选段——75% 的失败在此，尤其是 constrained discovery 与 docQA 的配置/命令段；
   （b）引用纪律——17 条表达但无支持引用、24 条额外断言，先在 prompt/后处理上约束代码块引用；
   （c）280 token 截断——44.5% 的答案被截断，多条件题的“先答核心再列举”策略应显式化。
4. **不建议现在做的事**：不要用本轮结果去选 v1/v2（本轮只跑 v1）；不要把 0/0 的未知条件
   写成“未知条件表现好/差”；不要在 test 上再调检索或提示词后复用同一批题宣称提升。

### 9.1 本版勘误（E1 / E2）

勘误来源：`results/phase4_test_en/LEAD_AUDIT.json::errata`；E2 的判读更正在
`results/phase4_test_en/adjudication_drafts/batch_01.json`，且 `build_adjudication.py` 会把
`LEAD_AUDIT.json` 的 `after_state` 叠加到评审草稿上——即使草稿被重新生成，重跑构建脚本仍会恢复
更正（已用“回退草稿”做过回归验证）。

**E1 — discovery 数字统一（只改报告，不改判读）**

| 指标 | 更正前 | 更正后 |
|---|---|---|
| plugin_discovery micro | 101/168 = 60.12% | **100/168 = 59.52%** |
| discovery/constrained micro | 23/61 = 37.70% | **22/61 = 36.07%** |
| 原因 | 报告沿用了 `q-devops_infra-011 F2` override 之前的旧数字 | 以 `ADJUDICATION.jsonl` 复算为准 |

**E2 — OpenPencil `q-advanced_dsh_user-022` F1（改判读并重建派生表）**

| 项 | 更正前 | 更正后 |
|---|---|---|
| F1 expressed | true（“内容正确、只是无引用”） | **false（内容错误）** |
| F1 citation_supports | false | false |
| F1 verdict / error | missed / `citation_not_supporting` | **missed / `generation_error`** |
| 依据 | — | 答案说 “Yes, you need DSH installed globally”；README 明确给出 `pnpm dlx` 替代；rubric 的 `accept_note` 排除“只能全局安装” |
| F2 | expressed=true，citation_supports=false | 不变（内容正确、缺引用） |

E2 的派生影响（与逐事实复算一致）：

| 指标 | 更正前 | 更正后 |
|---|---|---|
| 已表达事实 | 220/318 | **219/318** |
| 引用支持率 | 202/220 = 91.82% | **202/219 = 92.24%** |
| `citation_not_supporting` | 18 | **17** |
| `generation_error` | 11 | **12** |
| docQA 引用支持率 | 102/110 = 92.73% | **102/109 = 93.58%** |
| 零分组（检索/引用/生成/混合） | 29 / 3 / 2 / 6 | **29 / 2 / 2 / 7**（OpenPencil 转入混合） |
| macro / micro / 满分·部分·零分 | 0.6575 / 202/318 / 92·32·40 | **不变** |

---

## 10. 产物清单

| 产物 | 路径 | 说明 |
|---|---|---|
| 配置冻结 | `results/phase4_test_en/FREEZE.json` | 题目/语料/索引/检索/模型/预算/代码哈希 |
| 评分要点冻结 | `results/phase4_test_en/RUBRIC_FREEZE.json` | 318 事实、0 未知、哈希、生成前 0 答案 |
| **评分要点** | `results/phase4_test_en/RUBRIC_FROZEN.jsonl` | 164 题逐事实口径与逐字引文 |
| 生成端输入 | `results/phase4_test_en/inputs/questions.jsonl` | 仅 `query_id`+`question` |
| 检索缓存 | `results/phase4_test_en/retrieval/*.json` | 164 题 top-10 与证据块 |
| **逐题记录** | `results/phase4_test_en/records/*.json` | 164 份，含 prompt/证据/答案/引用/预算/耗时 |
| 机械表 | `results/phase4_test_en/MECHANICAL.jsonl` | 每题事实的 in-prompt/候选句 |
| 评审包 | `results/phase4_test_en/review_packets/*.md` | 164 份逐题判读材料 |
| 评审草稿 | `results/phase4_test_en/adjudication_drafts/batch_*.json` | 14 批模型评审原始判定 |
| **逐事实判读** | `results/phase4_test_en/ADJUDICATION.jsonl` | 318 行，含原句/引文/裁决/理由 |
| 判读汇总 | `results/phase4_test_en/ADJUDICATION_SUMMARY.json` | 逐题分子分母、额外断言、机械降级/引用调整 |
| 分数 | `results/phase4_test_en/SCORES.json` / `SCORES.md` | 总表 + 逐题表 |
| 独立复算 | `results/phase4_test_en/RECOMPUTE.json` | 36 项检查 + 独立数字 |
| 验收 | `results/phase4_test_en/ACCEPTANCE.json` | 36/36 |
| 实际运行日志 | `results/phase4_test_en/ACCEPTANCE_RUN.log` | §11 的原始输出 |
| 负责人复核：全部未答对事实 | `results/phase4_test_en/AUDIT_MISSED_FACTS.txt` | 116 条逐条原句/理由/归因 |
| 负责人复核：让步通过的通过项 | `results/phase4_test_en/AUDIT_LENIENT_PASSES.txt` | 15 条回查（1 条改判，现存 14 条） |
| 负责人裁决记录 | `results/phase4_test_en/LEAD_AUDIT.json` | E1/E2 勘误、1 条 override、1 条机械降级、2 条引用校正 |
| 收尾标记 | `results/phase4_test_en/CLOSEOUT.json` | Phase 4 英文生成评测 closed 状态、最终数字与哈希 |
| 同配置证明 | `results/phase4_test_en/CONFIG_PARITY.json` | CLI vs 批处理 3 题逐字节一致 |
| 检索一致性 | `results/phase4_test_en/RETRIEVAL_VERIFICATION.json` | 164/164 与 Phase 3D 排名一致 |
| 本报告 | `reports/PHASE4_TEST_EN_REPORT.md` | 本文件 |

---

## 11. 复现：一条命令 + 实际运行结果

```powershell
cd dsh-readme-rag
python scripts/recompute_phase4_test_en.py
```

最后一次实际运行（退出码 **0**，完整日志 `results/phase4_test_en/ACCEPTANCE_RUN.log`）：

```text
== independent recompute ==
{
 "questions": 164,
 "facts": 318,
 "macro_f_ans": 0.65752,
 "micro_f_ans": 0.63522,
 "categories": {
  "plugin_discovery": 0.639785,
  "documentation_qa": 0.680751
 },
 "unknown": "0/0",
 "truncated": 73,
 "illegal_citation_questions": 0
}

== acceptance ==
OK   inputs_questions_164
OK   inputs_questions_unique
OK   inputs_questions_match_eval_text
OK   records_164
OK   records_ids_exactly_eval_ids
OK   categories_93_71
OK   records_have_no_gold_fields
OK   questions_input_is_answer_blind
OK   every_question_has_one_record
OK   rubric_164
OK   rubric_ids_exactly_eval_ids
OK   rubric_hash_matches_rubric_freeze
OK   config_freeze_written_before_rubric
OK   rubric_frozen_before_answers
OK   rubric_freeze_timestamp_before_generation
OK   every_record_ok_with_answer
OK   no_failed_questions
OK   per_question_config_v1_2600_280
OK   records_carry_frozen_rubric_hash
OK   records_carry_eval_hash
OK   records_questions_hash
OK   prompt_tokens_within_2600
OK   generation_fields_consistent
OK   citation_map_covers_every_block
OK   no_illegal_citation_numbers
OK   adjudication_one_row_per_fact
OK   adjudication_one_row_per_unknown
OK   adjudication_keys_unique
OK   adjudication_covers_rubric
OK   adjudication_sentences_traceable
OK   adjudication_support_excerpts_traceable
OK   adjudication_verdicts_consistent
OK   adjudication_error_labels_valid
OK   adjudication_no_problems
OK   denominators_reconcile
OK   stored_scores_match_recompute

36/36 checks passed; model-free=True
```

生成与评审的完整重跑（可选，需要 GPU）：

```powershell
python scripts/freeze_phase4_test_en.py --check
python scripts/phase4_test_en_parity.py                     # CLI vs 批处理
python scripts/phase4_test_en_verify_retrieval.py           # 与 Phase 3D 排名一致
python scripts/freeze_rubric_test_en.py                     # 评分要点已在生成前冻结
python scripts/run_phase4_test_en.py --phase retrieve
python scripts/run_phase4_test_en.py --phase generate
python scripts/phase4_test_en_adjudicate_prepare.py
# 评审草稿由 14 个 adjudication 批次产出后：
python scripts/build_adjudication.py
python scripts/recompute_phase4_test_en.py
python scripts/export_phase4_test_en_audit.py            # 由最终判读重出复核证据文件
python scripts/check_phase4_test_en_report_numbers.py   # 报告/README 数字 vs SCORES.json
python scripts/mark_phase4_test_en_closed.py            # 写 CLOSEOUT.json（收尾）
```
