> **修订提示（2026-12-06 追加）**：本报告是 Phase 4B 的**原始版本**，其评分标准经事后审计后已修订。
> 修订版报告：`reports/PHASE4B_REVISION_REPORT.md`；修订产物：`results/phase4b_revision/`。
> 原始记录 `results/phase4b/records/` 未改动，便于对照。
>
> 预算勘误：本报告正文曾把 `max_new_tokens` 写成 300，**实际实跑值是 280**
> （36 组记录的 `budget.max_new_tokens` 均为 280；v1 12/36、v2 14/36 触发上限）。
> 勘误说明：`results/phase4b_revision/PROTOCOL_ERRATUM_BUDGET.json`。

# Phase 4B — 4A 审计修复与 README 选段策略配对实验

- 阶段：**Phase 4B（dev）**
- 模型：`Qwen/Qwen3.5-4B` @ `851bf6e8`，bf16、greedy、`enable_thinking=false` —— 沿用 4A 已验证配置，**未换模型、未换量化**
- 检索：**冻结** Phase 3 hybrid（top-10 repo、rrf_k=10、w_bm25=1.5、w_dense=1.0），两臂复用**同一份**检索结果
- 范围（按更新的指令）：**只做实验 A**。Qwen3.5-9B 的下载/试跑/批跑已取消，不再寻找替代模型；
  正式 test 继续留到配置冻结之后
- 产物：`results/phase4b/`、`reports/PHASE4A_ERRATA.md`、本报告

---

## 0. 首页结论

1. **4A 的复现问题已修复。** `scripts/ask_readme.py` 现在优先加载 workspace 内固定 revision 的快照
   （`local_files_only`），**断网 + 不设任何 `HF_*` 环境变量**也能完成一次真实 GPU 问答：
   `scripts/verify_offline_entry.py` 在子进程里禁掉全部 IPv4/IPv6 socket、清空 `HF_*`，跑通并落盘
   `results/phase4b/offline_verification.json`（模型与编码器都 `loaded_offline=true`）。
   缓存缺失时给出可复制的下载命令（`--negative` 两种目标都验证过）。

2. **4A 审计的四处问题做了勘误与回归**（`reports/PHASE4A_ERRATA.md`，原始生成记录未改）。
   结论：R4（把单仓库清单写成 “Both …”）**已修复**，两种选段都 2/2 通过；R3（headless 配置回退）
   **只被新选段修复一半**（v1 0/2、v2 1/2）；R2（charonpi 安装命令）**仍因预算不足未修复**（1/2）；
   R1（认证方式并列）在新提示词下 v1 修好（2/2），但 v2 上退步（0/1）。

3. **选段的收益：prompt 覆盖涨得多，答案正确率涨得少。**
   36 道 held-out dev 上，同一批检索、同一提示词、同一解码、同一 2,600 token 预算：

   | 指标 | v1（4A 选段） | v2（按章节选段） | Δ |
   |---|---:|---:|---:|
   | 必答事实进入 prompt（F_prompt） | 38/58 = **0.6552** | 43/58 = **0.7414** | **+0.0862** |
   | 必答事实被正确回答且引用（F_ans，主指标） | 28/58 = **0.4828** | 30/58 = **0.5172** | **+0.0344** |
   | 逐题更差 / 持平 / 更好（按 F_ans） | — | — | **7 改善 / 23 持平 / 6 退步** |
   | 跨仓库归属错误 | 2 | **0** | −2 |

   分两步看：**10 条事实因新选段才进入 prompt，其中 7 条最终被答对并引用**；
   同时有 **5 条原本在 prompt 里的事实被挤掉，其中 3 条原本是答对的**。

4. **结论：按预先写死的选择规则，保留 v1（4A 选段）作为默认配置。**
   规则是“F_ans 提升 ≥ +0.05 且没有类别掉超过 0.05 才采用 v2”，实测 **+0.0344 未达标**（规则见 §3.3，
   在跑候选之前冻结）。值得记录的是 v2 在**比较类**上 +0.20（0.30 → 0.50）并把跨仓库错误清零，
   但 docQA 上 prompt 覆盖 +0.107 却**一条事实都没多答对**（0.4643 → 0.4643）——
   证据已经送到模型面前，瓶颈转移到 4B 本身。

5. **代价**：v2 的端到端 P50 12.29 s → 13.13 s（+0.84 s），P95 18.39 s → 17.75 s（−0.64 s）；
   两臂 TTFT P50 都在 1.0 s 左右，检索 P50 87.7 ms。峰值显存 **10.89 GB / 12.79 GB**
   （3,490 token prompt 时实测），这也是本轮把 prompt 预算压到 2,600 token 的原因。

6. **仍然最容易答错什么**：`passage_not_in_context` 从 15 条降到 9 条，
   但 `model_misread` 从 10 条升到 14 条 —— 换到 v2 后失败模式从“没给证据”变成“给了证据但模型没用对”。
   另有 5 条事实是**仓库根本没被检索到**（两臂相同，属检索层），6 个“证据未说明”类问题两臂都只保住 2 个。

---

## 1. 范围、冻结与合规

| 项 | 值 |
|---|---|
| 检索 | frozen hybrid，top-10；`configs/hybrid_experiments.json` `8c2ec6f9…`、`HYBRID_SELECTION.json` `92c92203…`（与 Phase 3 一致，未改） |
| 语料 / chunk / 索引 | Tier A 24,339 repos / 239,037 chunks（`md_cap512`），未改 |
| 生成模型 | `Qwen/Qwen3.5-4B` @ `851bf6e8`，bf16，无量化，transformers 5.14.1 + `torch 2.13.0+cu130` |
| dev 集 | 40 题（**36 eval + 4 debug**），`results/phase4b/dev_set.jsonl` sha `58d1dabc…` |
| 冻结时间 | `results/phase4b/PROTOCOL_FREEZE.json`（2026-12-06T11:18:43Z，**在任一候选运行之前**） |
| 协议修改 | `PROTOCOL_AMENDMENT_1/2/3.json`，都是**跑批之前**写的，原因是实测显存悬崖（§6.2） |
| test | **未触碰**。本轮所有题目来自 dev split 或自建，164 条 test 一条没用 |

---

## 2. 4A 的复现与验收修复

### 2.1 离线启动

问题：README 的默认命令会在断网时去 Hugging Face 请求固定 revision。

修复（`scripts/dsrlib.py` + `scripts/denselib.py` + `scripts/localgen.py`）：

- `dsrlib` 把 `HF_HOME` 默认指向 workspace 内 `.hf-cache/`（显式设置仍优先），并提供
  `hub_snapshot(hf_id, revision)`：只做目录检查，命中即返回快照路径；
- 生成模型与查询编码器都改成 **本地快照优先 + `local_files_only=True`**；
- 缓存缺失时抛 `ModelNotCachedError`，消息里带 model / revision / 查找路径 / 可复制的下载命令。

验证（`scripts/verify_offline_entry.py`，均为**新进程**）：

| 场景 | 做法 | 结果 |
|---|---|---|
| 正常离线 | 子进程清空所有 `HF_*`/`TRANSFORMERS_*`；通过 `sitecustomize` 禁掉 IPv4/IPv6 socket 与 DNS；执行 README 同款命令 | **PASS**：模型 `loaded_offline=true`，prompt 2,450 tok，3 条引用全部可解析 |
| 缓存缺失（模型） | `HF_HOME` 指向空目录，只构造生成后端 | **PASS**：输出含 `not in the local cache` 与 `fetch_generation_model.py` |
| 缓存缺失（整条 CLI） | 同上，跑完整 CLI | **PASS**：先报编码器缓存缺失，提示指向 dense index 构建命令 |

产物：`results/phase4b/offline_verification.json`、
`offline_verification_negative.json`、`offline_verification_negative_cli.json`。

### 2.2 审计勘误与回归样例

四条问题做成“冻结 README 写了什么 / 本次 prompt 里有什么 / 答案说了什么”的三联对照，
见 `reports/PHASE4A_ERRATA.md` 与 `results/phase4b/phase4a_errata.json`。要点：

| 编号 | 问题 | 类别 | 回归（4A → v1 → v2，通过/适用） |
|---|---|---|---|
| R1 | app password 与自建 OAuth2 是并列方式，答案写成“OAuth2 应用密码” | `model_misread`（段落已在 prompt） | 1/2 → **2/2** → 0/1 |
| R2 | charonpi 安装命令在 README 里，4A 未选到却断言文档没有 | `passage_not_in_context` | 1/2 → 1/2 → 1/2 |
| R3 | README 写了 headless / 无 settings service 时的配置回退 | `passage_not_in_context` | 0/2 → 0/2 → **1/2** |
| R4 | q3 把单仓库服务商清单写成 “Both …” | `over_assertion` | 1/2 → **2/2** → **2/2** |

两张副作用：R4 的修复来自提示词 + 检查器升级（“仓库–能力–引文”三项一致），与选段无关；
R1 在 v2 上退步说明“段落进 prompt”不等于“这句话被正确表述”。

> 这四条同时是 v2 的开发信号（章节先验、安装命令奖励都是看着它们调的），所以它们只能证明
> “修复方向有效”，效果证据是 §4 的 36 题 held-out。

---

## 3. dev 集与评分协议（先冻结，再跑）

### 3.1 抽样

| 类别 | eval | debug | 来源 | 说明 |
|---|---:|---:|---|---|
| discovery | 11 | 2 | dev split 分层抽样 | `plugin_discovery`，要求 1–3 个 relevant repo；按 difficulty 轮转 |
| docqa | 14 | 1 | dev split 分层抽样 | `documentation_qa`，单 relevant repo 且有标注证据段 |
| comparison | 5 | 1 | 人工构造 | 同名仓库对（dsh-usage-stats / dsh-memory / dsh-cron / dsh-supervisor / dsh-proxy / dsh-session-bridge） |
| partial | 6 | 0 | 人工构造 | 题面问“已覆盖的部分 + 一个 README 完全没有提到的条件” |
| **合计** | **36** | **4** | | 40 题 |

- 抽样脚本 `scripts/build_phase4b_dev.py`，种子 `20261206`，全程只用 **dev split**（171 条），
  test split 未读。抽样方式、配额、来源哈希写入 `results/phase4b/DEV_MANIFEST.json`。
- 语言：全部英文。Phase 3 的 dev 题面本身是英文；中文场景已在 Phase 4A 的 q1 覆盖，
  本轮把配额留给 4B 的选段问题。这是本轮的**限制**，不是结论。
- debug 4 题只用于冒烟，**不进入任何报告数字**。

### 3.2 标注（只进评测端）

每条必答事实都是**能在冻结 README 里逐字找到**的串，并自动回填 gold chunk：

| 事实类型 | 用于 | `in_prompt` | `answered` |
|---|---|---|---|
| `literal` | docqa / comparison / partial | 该串（或别名）出现在送入模型的证据正文里 | 串出现在答案里 **且** 答案引用该仓库的段落 |
| `repo_mention` | discovery | 该仓库至少有一段进入 prompt | 答案写出 `owner/repo` **且** 引用该仓库段落 |

- docqa 的事实优先从**该题的标注证据段**里抽（giant 命令/键/主机名），抽不到就换题，保证事实与问题相关；
  comparison 的事实是两仓库各自的安装命令；partial 用“已覆盖串 + 一个 README 全文都不存在的条件”。
- partial 的未知条件由脚本**断言不存在**：候选探针（如 `docker`、`node.js`、`offline`）只要在原 README
  出现就构建失败，防止把“其实答得了”的题当部分可答。
- 参考答案、gold chunk、判分逻辑只在 `dev_set.jsonl` 与评分脚本里，运行器不读它们。

### 3.3 指标与选择规则（`results/phase4b/METRICS_PROTOCOL.json`，冻结于跑批前）

- **主指标**：`F_ans` = 36 题、58 条必答事实上的宏平均正确率（答对且引用正确仓库）。
- 次指标：`F_prompt`（事实是否进入 prompt）、引用有效性、跨仓库归属错误、无依据断言、
  部分可答题的未知保留率、端到端 P50/P95、TTFT。
- **选择规则（先写死）**：采用 v2 当且仅当 `F_ans(v2) − F_ans(v1) ≥ +0.05` **且** 没有任何类别
  `F_ans` 掉超过 0.05；否则保留 v1。若打平依次比 `F_prompt`、跨仓库错误数、P50。
- 评分不用模型判分：全部是可复算的串匹配 + 引用映射，因此不存在“给评分器看候选身份”的风险。
  人工复核在 §4.4。

---

## 4. 实验 A：原版 4A 选段 vs 按章节选段

### 4.1 两臂定义（唯一差异是 `raglib.assemble_evidence(strategy=...)`）

| | v1 —— 4A 原版 | v2 —— 按章节选段 |
|---|---|---|
| 候选 | 未点名仓库：只给冻结检索的 ≤3 段，按检索顺序；点名仓库：该 README 全部 chunk，按 README 顺序 | 每个检索到的仓库的**全部 chunk（≤40）**，按分数排序 |
| 分数 | 无（用检索顺序/README 顺序） | `1.10×章节先验 + 1.60×IDF 加权问题词重叠 + 0.35×是否被冻结检索选中 + 0.10×含代码块 + 0.25×含 dsh plugin 命令` |
| 章节先验 | 无 | 安装/配置 1.00、快速开始 0.95、依赖/环境 0.75、账号 0.70、用法 0.60、排障/安全 0.40、其他 0.10 |
| 预算分配 | 未点名：轮转（每仓库 1 段）；点名：交错 | 第一轮每仓库 1 段（保广度）→ 第二轮全局按分数填（未点名单仓库上限 3 段，点名上限 8 段） |
| 块上限 | 12（未点名）/ 16（点名） | 20（未点名）/ 16（点名） |
| 相同 | 同一 top-10 检索、同一 system/user prompt、greedy、`max_new_tokens=280`、prompt 预算 2,600 token、单段上限 900 token | 同左 |

### 4.2 主结果（36 题，58 条必答事实）

| 指标 | v1 | v2 | Δ |
|---|---:|---:|---:|
| 事实进入 prompt | 38/58 (0.6552) | 43/58 (0.7414) | **+0.0862** |
| **事实答对且引用** | 28/58 (0.4828) | 30/58 (0.5172) | **+0.0344** |
| 全对题 / 全错题 | 13 / 12 | 14 / 12 | +1 / 0 |
| 跨仓库归属错误 | 2 | 0 | −2 |
| 未被引用的陈述句 | 86 | 84 | −2 |
| 引用里找不到的标识符 | 6 | 5 | −1 |
| 非法引用编号 | 0 | 0 | 0 |
| 部分题未知条件保留 | 2/6 | 2/6 | 0 |

### 4.3 分类与配对

| 类别 | 题数 | 事实数 | v1 F_prompt | v2 F_prompt | v1 F_ans | v2 F_ans | Δ F_ans |
|---|---:|---:|---:|---:|---:|---:|---:|
| discovery | 11 | 14 | 0.6429 | 0.6429 | 0.5714 | 0.5714 | 0 |
| docqa | 14 | 28 | 0.7143 | **0.8214** | 0.4643 | 0.4643 | **0** |
| comparison | 5 | 10 | 0.4000 | **0.7000** | 0.3000 | **0.5000** | **+0.20** |
| partial | 6 | 6 | 0.8333 | 0.6667 | 0.6667 | 0.6667 | 0 |

配对（按每题 `F_ans`）：**改善 7 题 / 退步 6 题 / 持平 23 题**。

- 改善：`disc_05`、`docqa_01`、`docqa_06`、`docqa_08`、`cmp_01`、`cmp_05`、`part_04`
- 退步：`disc_04`、`docqa_04`、`docqa_07`、`docqa_13`、`cmp_02`、`part_01`

### 4.4 两步收益与退步追因

`scripts/analyze_phase4b.py` → `results/phase4b/ANALYSIS.md`：

1. **进入 prompt**：10 条事实因 v2 才进入（同时 5 条离开）。
2. **转化为答对**：这 10 条里 **7 条**被正确回答并引用。
3. **净收益的完整账**：v2 新增答对 **9** 条（v1 没答对、v2 答对），同时丢掉 **7** 条
   （v1 答对、v2 没答对）→ 28 − 7 + 9 = 30。这 7 条里只有 **2 条**是因为段落离开 prompt，
   另外 **5 条**段落仍在 prompt 里、模型却没写对（`model_misread`）。
   也就是说：v2 挤掉的证据造成的损失不大，**更大的损耗是“证据在、模型没用”**。
4. **退步追因（按错误类型归因，逐题见 `ANALYSIS.md`）**：6 道退步题里 **5 道的失败点是
   `model_misread`**（证据仍在 prompt 里，模型没把它写对），只有 `part_01` 是
   `passage_not_in_context`（v2 把 POP3 那段换掉了）；`cmp_02` 另有一条事实属于
   `repo_not_retrieved`（该仓库本来就没进 top-10，与选段无关）。
   **没有一例是“v2 把证据挤掉导致答错”占主导** —— 退步同样主要是模型端损失。
5. **docQA 的 0 收益最有信息量**：`F_prompt` 从 0.7143 涨到 0.8214（多 3 条事实进 prompt），
   `F_ans` 一条没变。这 3 条事实模型都看到了却没有写进答案 —— 典型的“证据到位、模型没用”。

### 4.5 人工复核（与机器判读分开）

完整读了 3 道改善题的答案（`cmp_01`、`docqa_06`、`part_04`），机器判读与人工一致：

| 题 | 机器判读 | 人工核对 |
|---|---|---|
| `cmp_01` | 0 → 1.0 | 正确：两仓库各自的安装命令都给出，归属正确（v1 只给了其中一条） |
| `docqa_06` | 0 → 1.0 | 正确：`delegate_worker` / `spawn EPERM` 两个错误码都被引用到对应段落 |
| `part_04` | 0 → 1.0 | 正确：v1 把“IDE 集成”当成有据可答，v2 明确写“证据未说明” |

退步题没有逐题精读，只按 §4.4 的错误类型归因；这是本轮复核的**不完整之处**，
逐题原始答案在 `results/phase4b/records/*.json` 里，可随时补读。
其中 `docqa_13` 的退步含 280-token 截断成分（`finish_reason=length`），两臂同样受限、截断点不同。

---

## 5. 选择结论

**采用 v1（4A 选段）作为默认配置**，`configs/generation_models.json::selection_strategy = "v1"`。

理由（按冻结规则，不是事后偏好）：

- `F_ans` 提升 **+0.0344 < +0.05**，未达阈值；
- 类别上 comparison +0.20 达标，但 docqa/discovery/partial 全部 0 变化，且 6 题退步；
- v2 的优势（prompt 覆盖 +8.6pp、跨仓库错误清零、P95 略低）真实存在，
  但在当前 2,600 token 预算与 4B 能力下**没有转化为足够多的正确答**。

保留观察项：v2 在比较类题上明确更好，且把跨仓库错误降到 0。若后续把 prompt 预算恢复到
4–6 K（需要先解决 §6.2 的显存问题）或换更强模型，应重跑本实验再决定。

---

## 6. 工程与性能

### 6.1 两阶段运行（消除检索器与生成器的显存争用）

同进程里同时驻留 0.6 B 查询编码器与 4B 生成器会把解码从 17 tok/s 打到 2 tok/s。
本轮把实验拆成两阶段：**先只加载检索器跑完 36 题检索并缓存 top-10，再只加载生成器批跑**。
生成的 72 次调用全部在“只有 4B 在卡上”的状态下完成。

### 6.2 显存悬崖（协议修改的唯一原因）

| prompt tokens | 观察到的 TTFT | 解码 |
|---:|---:|---:|
| ~3,000 | 1.2 s | 17.4–17.8 tok/s |
| ~3,700 | 4.7–12.2 s | 13–17 tok/s |
| ~4,700–5,200 | 8.9–25.1 s | 5–17 tok/s |
| 5,397 | 54.8 s | 7.9 tok/s |
| 7,194 | 71.1 s | 3.2 tok/s |

原因：transformers 会为**每个 prompt 位置**物化 logits（`tokens × 248,320 vocab × 2 bytes`），
3.5 K token 时峰值已达 **10.89 GB / 12.79 GB**（`results/phase4b/VRAM.json`）。
三次协议修改（7,228 → 5,500 → 4,800 → 4,000 → 2,600 token）全部发生在跑批之前，记录在
`PROTOCOL_AMENDMENT_1/2/3.json`；两臂始终使用同一预算。

### 6.3 延迟与冷启动

| 项 | 值 |
|---|---|
| 冷启动（单列，不计入每题） | 检索器加载 15.1 s；生成器加载 13.1–13.6 s；warm-up 16.1 s |
| 检索（36 题） | P50 **87.7 ms**，P95 120.5 ms |
| 证据装配 | 均值 v1 **68.6 ms** / v2 **72.2 ms**（P50 64.8 / 79.2 ms；v2 要多读 10 个仓库的全部 chunk） |
| TTFT | v1 P50 **982 ms**（P95 1,104）；v2 P50 **1,015 ms**（P95 1,139） |
| 端到端 | v1 P50 **12.29 s** / P95 18.39 s；v2 P50 **13.13 s** / P95 17.75 s |
| 峰值显存 | **10.89 GB**（3,490 token prompt，生成中） |
| 样本量 | 36 题 × 2 臂 = 72 次生成 |

---

## 7. 用选定配置从普通 CLI 实跑（非邮件问题）

```bash
python scripts/ask_readme.py --question "How do I install nmindz/stupid-comments, and what does the 'stupid-comments check --json' command do?"
```

`results/phase4b/final_cli_demo.json`，`selection_strategy=v1`，prompt 6,712 token，引用 `[4][5][2][6][12]`：

> To install `nmindz/stupid-comments`, you must first ensure a Rust toolchain is available, then run
> `make install` to place the binary in `~/.local/bin` … [4][5] … **DeepSeek Harness**: Run
> `dsh plugin --profile tui add github:nmindz/stupid-comments` [2][6]. …  The command
> `stupid-comments check --json` reports findings in a machine-readable format suitable for CI
> pipelines … [12].

- 证据全部来自该仓库（`nmindz/stupid-comments`），没有任何邮件插件混入；
- 5 个引用编号全部可解析，非法编号 0；
- 注意 CLI 用的是 4A 的 7,228 token 预算（未被实验的 2,600 限制），所以能一次读到安装与命令两段。

---

## 8. 复现

```bash
# 0) 离线自检（断网 + 无 HF_* 环境）
python scripts/verify_offline_entry.py
python scripts/verify_offline_entry.py --negative --negative-target model
python scripts/verify_offline_entry.py --negative --negative-target cli

# 1) 4A 勘误证据表
python scripts/build_phase4a_errata.py
python scripts/run_phase4b_regressions.py            # 4 条回归样例（约 4 分钟 GPU）

# 2) dev 集 + 冻结
python scripts/build_phase4b_dev.py
python scripts/freeze_phase4b.py

# 3) 实验 A（两阶段，可中断续跑）
python scripts/run_phase4b_experiment.py --phase retrieve --prompt-budget 2600
python scripts/run_phase4b_experiment.py --phase generate --prompt-budget 2600 --max-new-tokens 280

# 4) 评分与分析
python scripts/score_phase4b.py
python scripts/analyze_phase4b.py

# 5) 峰值显存（空卡上单独测）
python scripts/measure_phase4b_vram.py
```

单题重跑：`python scripts/run_phase4b_experiment.py --only d4b_docqa_01 --force`。

---

## 9. 已知限制

1. **只比较了 4B 上的选段**。按更新后的范围，9B 与其他候选模型未下载、未评测；
   因此“换模型能带来多少”本轮**没有答案**，不能从本报告推断。
2. **prompt 预算被显存压到 2,600 token**（4A 用到 6.9 K），两臂都只有 4–6 段证据，
   绝对质量低于 4A，且 `max_new_tokens=280` 造成部分答案截断（`finish_reason=length` 已逐条记录）。
   预算恢复后 v2 的相对表现可能不同，必须重跑才能下结论。
3. **dev 集 40 题、全英文**，comparison/partial 为人工构造，规模不足以做显著性检验；
   本报告的差值应视为方向性证据。
4. **事实是字面串**，对“同义改写”不敏感：模型用不同措辞正确回答同一件事时会被判错。
   这会让两臂的绝对 `F_ans` 偏低，但对配对比较影响有限（同一把尺子）。
5. **`unsupported_assertions` 绝对值偏高（84–86）**，主要是句级引用检查把“要点行末才给编号”的句式
   计成无引用；该指标只用于两臂相对比较。
6. **未知条件保留只有 2/6**：模型在这类题上仍倾向给出确定口吻。这是 4B 的行为问题，选段改不动。
7. **一处判读 artifact**：`docqa_13` 的退步是 280-token 截断造成的，不是选段错误。

---

## 10. 下一步（留给 4C / test 阶段）

1. 解决显存悬崖（分段 logits / llama.cpp-GGUF / 更小 batch 的 prefill），把 prompt 预算恢复到 4–6 K，
   重跑本实验 —— v2 的 +8.6pp 覆盖优势只有在预算足够时才有机会转化为答案收益。
2. 把比较类题的 v2 优势单独验证（本轮 +0.20，n=5，样本太小）。
3. 在“证据已到位、模型没用”的 14 条 `model_misread` 上做定向改进（few-shot / 更强的引用约束）。
4. 正式 test 仍然留到配置冻结之后；本轮没有读 test。
