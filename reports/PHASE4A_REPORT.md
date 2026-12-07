# Phase 4A — 可运行的本地 RAG 问答入口（单模型 CLI）

- 阶段：**Phase 4A（Phase 4 第一步）**
- 检索：**冻结** Phase 3 hybrid（rrf_k=10, w_bm25=1.5, w_dense=1.0，candidate depth 100，
  final depth 10，证据预算 ≤3 chunks/repo）——本轮**没有**改权重、池深、语料、索引或文本单元
- 生成：`Qwen/Qwen3.5-4B` @ `851bf6e8`，bf16，transformers + CUDA，greedy，
  `enable_thinking=false`；RTX 5070（12.79 GB）
- 验收：4 类 dev 新问题，记录在 `results/phase4a/acceptance/`
- 范围：**单模型 CLI + 小规模验收**。正式 test、多模型对比、Streamlit、部署留给后续阶段

> 一句话结论：命令行入口已经可用——问题 → 冻结 hybrid 检索 → 按 `chunk_id` 读回全文 →
> 在模型预算内选证据并编号 → 本地 4B 生成带 `[n]` 的答案 → 程序把编号映射回来源并复核。
> 4 个验收样例里 **0 个非法引用编号**、**0 处跨仓库归属冲突**、抽查的 **12/12 条引用链接原文哈希与冻结值一致**；
> 仍有 1 个实质性内容错误（跨仓库比较时把单仓库的账户清单写成 "Both …"）和 1 处过度概括，
> 记在 §3.3，属于“模型看到了证据却答错”。

---

## 0. 交付与直接回答

### 0.1 可以直接复制运行的命令

```bash
# 文本输出（默认：答案 + 来源 + 引用核对）
python scripts/ask_readme.py --question "我想在 headless 环境里用 Gmail，有哪些 DSH 插件可选，怎么配？"

# JSON 输出（完整记录：检索、送入模型的正文、原始输出、引用映射、耗时）
python scripts/ask_readme.py --question "..." --json

# 批量：一次加载模型，逐题落盘
python scripts/ask_readme.py --questions-file results/phase4a/questions_dev.jsonl \
    --out-dir results/phase4a/runs

# 复跑四类验收（含 HTTP 链接复核）
python scripts/run_phase4a_acceptance.py

# 只跑其中一例
python scripts/run_phase4a_acceptance.py --only q3_cross_repo
```

模型只需首次下载一次（约 9.3 GB，落到 workspace 内 `.hf-cache/`）：

```bash
python scripts/fetch_generation_model.py
```

### 0.2 四类样例的核验结论

| 例 | 问题 | 引用编号可解析 | 引用原文是否支持相邻陈述 | 结论 |
|---|---|---|---|---|
| q1 多条件发现 | headless + Gmail 有哪些插件、怎么配（中文） | 是 [9] [7] | 6 条陈述里 5 条逐字可核；1 条把“无需额外服务进程”同时套到两个仓库，只有 [7] 支持 | **部分通过** |
| q2 指定仓库问答 | lucagiftzek/dsh-mail 的安装命令 / Google 凭据 / Gmail 主机名 | 是 [1] [4] [7] | 4/4 条逐字可核（命令、`app password (2-Step Verification required)`、`imap.gmail.com`、`smtp.gmail.com`） | **通过** |
| q3 跨仓库比较 | charonpi/dsh-mail vs lucagiftzek/dsh-mail | 是 [6] [1] [8] [2] [3] [7] | 安装命令与归属正确；账户类型用了 “Both …” 把只属于一个仓库的清单合并 | **部分通过** |
| q4 证据不足 | lucagiftzek/dsh-mail 的收件协议 / profile / Node 版本 | 是 [1] [2] [4] | 先答 IMAP/POP3 与 `web` profile，再明确写“未提及 Node.js 版本” | **通过** |

逐条判读在 `results/phase4a/MANUAL_REVIEW.md`，原始记录在 `results/phase4a/acceptance/<qid>.json`，
可读版答案在 `results/phase4a/acceptance/answers.md`。

### 0.3 仍影响使用的问题

1. **长上下文与 4B 的输出纪律**：跨仓库比较时模型会把一个仓库的清单合并到另一个仓库（q3），
   也会把“纯 Host 插件”引申成“headless 可用”（q1 早期版本）。已用系统提示词第 4/8/9 条压制，
   但没有根治；这是本阶段最值得在 Phase 4B 处理的质量问题。
2. **中文查询的检索噪声**：BM25 对 CJK 按单字切分，中文问题会把大量中文 README 排到前面
   （q1 前 6 名都无关）。答案没被带偏，但 12 个证据位里有 10 个被浪费。
   这属于冻结检索器的已知行为，本轮按协议不改权重。
3. **延迟仍偏大**：16 个 passage / ~6.9 K prompt token 时 TTFT 12–18 s、端到端 18–45 s。
   原因见 §2.3（linear-attention 的 PyTorch fallback + 预填成本），不是检索慢（检索 72–240 ms）。

### 0.4 报告与产物路径

| 产物 | 路径 |
|---|---|
| 本报告 | `reports/PHASE4A_REPORT.md` |
| 四例原始记录（问题/检索/送入正文/原始输出/引用映射/耗时） | `results/phase4a/acceptance/*.json` |
| 可读答案 | `results/phase4a/acceptance/answers.md` |
| 机器汇总 | `results/phase4a/acceptance/ACCEPTANCE.json` |
| 人工判读 | `results/phase4a/MANUAL_REVIEW.md` |
| 引用元数据覆盖率 | `results/phase4a/citation_coverage.json` |
| 链接 HTTP 抽查 | `results/phase4a/citation_link_check.json` |
| `query_hybrid.py` 修复后的 JSON 示例 | `results/phase4a/query_hybrid_example.json` |
| 验收问题清单 | `results/phase4a/questions_dev.jsonl` |

---

## 1. 接好证据和引用

### 1.1 修复 `query_hybrid.py` 的引用链接

**问题**：`scripts/query_hybrid.py::_chunk_meta()` 把 `readme_url` 固定成 `None`。原因很直接：
内容库 `chunks` 表只有 `repo`，`repos` 表只有抓取时的 `readme_url`，而那是 `HEAD` 地址，
不是可引用的固定链接。

**冻结数据实际有什么**（`scripts/citationlib.py::coverage()`，24,339 条全量统计，
落盘 `results/phase4a/citation_coverage.json`）：

| 字段 | 覆盖 | 说明 |
|---|---:|---|
| `readme_canonical_url` | **24,339 / 24,339 (100%)** | 全部是 `github.com/<owner>/<repo>/blob/<rev>/<path>`，README 路径已带上 |
| `readme_path` | 24,339 (100%) | `README.md` 24,334 / `readme.md` 4 / `docs/README.md` 1 |
| `commit_sha` | **7,009 (28.8%)** | 这些 canonical URL 里的 `<rev>` 就是 40 位 commit |
| 无 `commit_sha` | 17,330 (71.2%) | `version_type=readme_sha256`，URL 是 `/blob/HEAD/<path>` |
| `readme_sha256` | 24,339 (100%) | 抓取时原始字节的哈希，可用来反过来核验链接内容 |

**所以链接分三态，且不静默升级**（`build_citation()`）：

| 状态 | 条件 | 生成的链接 |
|---|---|---|
| `pinned_commit` | 有 `commit_sha` | `https://github.com/<repo>/blob/<sha>/<path>` + `#<heading-anchor>` |
| `head_only` | 只有 README 级冻结（无 sha） | `https://github.com/<repo>/blob/HEAD/<path>` + `#<heading-anchor>`，并附冻结 `readme_sha256` |
| `missing_source` | 清单里查不到该仓库 | `url=null` + `missing_reason`，引用里如实标注 |

**为什么没有 `#L12-L34` 行号锚点**（这一点我一开始做错并实测发现）：
冻结语料存的 README 是**清洗后**的文本（上游 `05_export.py::strip_images` +
`dsh_common.clean_readme`：删 HTML 注释、badge-only 行、`<img>`、水平线），行号与 GitHub 上的
文件不一致。实测 `0-0-user/dsh-plan-note`：冻结文本 6,843 字节，同一 commit 的原始文件 8,771 字节，
差 1,928 字节全是图片行。用它算出的 `#L37` 会指到错误位置，所以只给**章节锚点**，
把“精确位置”交给引文本身，并在核验时按行比对。这是本轮主动放弃的一个看起来更漂亮的方案。

**抽查结果**（`scripts/check_citation_links.py` → `results/phase4a/citation_link_check.json`）：
取四例答案用到的引用 + `query_hybrid.py --json` 返回的引用共 12 条，逐条下载
`raw.githubusercontent.com/<repo>/<rev>/<path>`：

| 指标 | 结果 |
|---|---|
| 检查条数 | 12 |
| `pinned_commit` 且 `ok=true` | **4 / 4** |
| `head_only`（按设计不可核验） | 8 |
| HTTP 取回的字节 sha256 == 冻结 `readme_sha256` | **12 / 12** |
| 被引原文按行出现在取回文件里 | **12 / 12（覆盖率 1.0）** |

`head_only` 的 8 条不是失败：它们的 sha256 也与冻结值一致（说明抓取后 README 没变），
但 URL 指向分支，只能标 `verifiable=false`。这是数据本身的限制，报告不粉饰。

修复后 `query_hybrid.py --json` 的 evidence 变成（示例见
`results/phase4a/query_hybrid_example.json`）：

```json
{"chunk_id": "md_cap512-50cb523666d190ea", "repo": "charonpi/dsh-mail",
 "heading_path": "dsh-mail > 各服务商预设",
 "chunk_preview": "多数账号已停用基础认证，需要 OAuth2** ...",   // 仍只保留前 400 字符
 "readme_url": "https://github.com/charonpi/dsh-mail/blob/37f7fdaa.../README.md#各服务商预设",
 "readme_url_raw": "https://raw.githubusercontent.com/charonpi/dsh-mail/HEAD/README.md",
 "readme_sha256": "...", "commit_sha": "37f7fdaa...", "citation_status": "pinned_commit"}
```

### 1.2 全文、去重、预算与“编号只指向模型真正看到的段落”

`chunk_preview` 保留 400 字符**只用于预览**。生成入口走另一条路（`scripts/raglib.py`）：

1. **按 `chunk_id` 批量读全文**：`content_store.get_chunks()` 走 SQLite 主键，21 条证据一次查完，
   实测 100–400 ms（含 10 个仓库 README 读取与引用元数据构建）。
2. **去重**：先按 `chunk_id` 去重，再把规范化后完全相同的正文去重（同一段被两个仓库复制粘贴时
   只留排名靠前的一份），丢弃项写进 `dropped[]` 并注明 `same_as`。
3. **选择**（`flatten_candidates`）：
   - 问题**没有**点名仓库：按仓库排名**轮转**（每个仓库先取第 1 段，再取第 2 段……），
     避免头部仓库的 3 段吃掉全部上下文——Phase 3D §0 已指出 discovery 会被同名前几名挤掉；
   - 问题**点名**了 `owner/repo`（或唯一裸包名）：这些仓库获得全部预算，并且**把同一份冻结 README
     的其余 chunk 也读进来**（`origin=expanded_readme`）。检索排名一点没动，读的仍是冻结正文。
     这条策略是 q2 从“答错”变成“答对”的关键（见 §3.2）。
4. **预算**：`configs/generation_models.json` 里
   `prompt_budget = 8192 − 900 − 64 = 7228` tokens；单段上限 900 tokens，超长按段落边界截断并标
   `truncated=true`。放不下就**整段丢弃**（记 `reason=context_budget`），不做“送半段”。
   实测 prompt 4,071–6,871 tokens，从未越过 7,228。
5. **编号后置**：先定稿 block 列表，再从 1 开始编号，`[n]` 与 `evidence[n-1]` 一一对应；
   `evidence[].quote` 存的就是**实际送入模型的那段文本**（含截断标记），所以“按编号回查原文”
   查到的就是模型看到的东西。

`scripts/raglib.py::check_answer()` 再把编号映射回来源并做程序化核对：非法编号、未被引用的段落、
无引用的陈述句、跨仓库归属冲突（句子里点名的仓库不在被引仓库集合里）、
“Both/either …” 只由单一仓库支撑、以及**被引段落里找不到的标识符**（配置键、命令、路径）。

---

## 2. 跑通本地生成

### 2.1 模型与后端

| 项 | 值 |
|---|---|
| 模型 | `Qwen/Qwen3.5-4B`（proposal 里的首选候选） |
| revision | `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`（下载快照，写入 `configs/generation_models.json`） |
| 参数 | 4.21 B（`text_config`，多模态 checkpoint 用 `AutoModelForCausalLM` 按纯文本加载） |
| 精度 / 量化 | **bf16，无量化**；权重 9.3 GB，卡 12.79 GB，够用，不需要 GPTQ/AWQ |
| 推理后端 | transformers 5.14.1 + workspace 内 `torch 2.13.0+cu130`，`device=cuda` |
| 注意力实现 | `sdpa`；线性注意力层走 PyTorch fallback（`flash-linear-attention` / `causal-conv1d` 在 Windows 上装不了） |
| 解码 | greedy（`do_sample=false`），`max_new_tokens=900` |
| thinking | 通过 chat template 关掉（`enable_thinking=false`），输出里没有 `<think>`；万一日后出现也会被剥离并保留原文以便审计 |

没有换候选、没有换量化方式。`configs/generation_models.json` 里另记了 `qwen3_5_9b`：
bf16 约 18 GB，超过 12.79 GB，需要量化，超出本轮“单模型 CLI”的范围，未运行。

### 2.2 两个必须记录的工程问题

**(a) `torch._dynamo` 缓存目录**：transformers 的 generate 路径会 import `torch._dynamo`，
它要在进程临时目录下建 inductor 缓存；本机沙箱的 temp 目录不可写，检索一启动就
`PermissionError`。修复：`denselib.torch_backend()` 在 import torch 之前把
`TORCHINDUCTOR_CACHE_DIR` / `TRITON_CACHE_DIR` / `TORCH_HOME` 指到 workspace 内 `tmp/torch_cache/`。

**(b) 检索编码器与生成模型抢显存**：两者同时在 GPU 上只剩 ~1 GB 空闲，生成直接崩到
1.1 tok/s（同一 prompt、同一模型）：

| 场景 | 显存空闲 | TTFT | 解码 |
|---|---:|---:|---:|
| 0.6B 查询编码器 + 4B 生成器同时在 GPU | 0.99 GB | **54.3 s** | **1.12 tok/s** |
| 生成前把编码器挪到 CPU | 2.10 GB | 7.9 s | 5.83 tok/s（该 prompt 5,226 tokens） |

修复：`HybridSearcher.set_dense_device()` 在检索前后把**只有 0.6 B 的查询编码器**在
GPU/CPU 之间搬（实测 90–630 ms），检索本身仍在原设备上跑，排名不变。修复后 q1 的生成从
137 s 降到 43 s。

### 2.3 上下文预算与实际延迟

| 项 | 值 |
|---|---|
| 模型上下文 | 8192 tokens（`configs/generation_models.json`，模型原生 262,144，本轮用不到） |
| 生成预留 | 900 tokens |
| 证据预算 | 7228 tokens；单段 ≤900 tokens |
| 证据块上限 | 未点名仓库 12 块；点名仓库 16 块 |
| 实际 prompt | 4,071 / 6,871 / 6,159 / 6,864 tokens（q1–q4） |

**冷启动口径**：**不计入**任何单题延迟。一次进程启动的成本单独记录：
检索器加载 **15.1 s**（BM25 索引 + 239,037×1024 dense 矩阵 + 0.6 B 编码器）、
生成器加载 **9.2 s**（tokenizer + 9.3 GB 权重 + 搬到 GPU）、
首次调用的 CUDA kernel autotune + KV 分配 **16.4 s**（warm-up，`--warmup` 默认开启，不计时）。

各题延迟（`results/phase4a/acceptance/*.json`）：

| 例 | 检索 | 证据装配 | TTFT（首 token） | 解码 | 解码速率 | 端到端 |
|---|---:|---:|---:|---:|---:|---:|
| q1（12 块 / 4,071 ptok / 593 ctok） | 198 ms | 408 ms | 4.72 s | 39.5 s | **15.0 tok/s** | **45.1 s** |
| q2（16 块 / 6,871 ptok / 157 ctok） | 79 ms | 127 ms | 17.7 s | 9.2 s | 17.1 tok/s | 27.4 s |
| q3（16 块 / 6,159 ptok / 325 ctok） | 84 ms | 96 ms | 12.8 s | 19.3 s | 16.8 tok/s | 33.0 s |
| q4（16 块 / 6,864 ptok / 53 ctok） | 88 ms | 124 ms | 14.5 s | 2.7 s | 19.6 tok/s | 18.0 s |

结论：**检索不是瓶颈**（72–198 ms，与 Phase 3C 的 P50 105 ms 同一量级）；瓶颈是预填——
prompt 从 4.1 K 涨到 6.9 K，TTFT 从 4.7 s 涨到 17.7 s。这直接决定了 Phase 4B 的两个动作：
减少证据块数（或降低单块上限）与换更快的后端（llama.cpp + GGUF，同一权重预计解码 3–5 倍）。

> 运行间波动：同一配置下重复跑，q1 的生成耗时出现过 32.6 s / 42.8 s / 44.3 s 三个值
> （其余进程占用 GPU）。上表是最后一次全量运行，波动范围如实记录在这里。

---

## 3. 从真实命令行入口验收

### 3.1 四例一览

| 例 | 检索到（前 3） | 实际送进模型的仓库 | 引用 | 机器检查 |
|---|---|---|---|---|
| q1 | liceses/dsh-memes-reply, liceses/dsh-cosplay, … , charonpi/dsh-mail(7), lucagiftzek/dsh-mail(9) | 10 个 repo / 12 块 | [9] [7] | 非法编号 0；无引用陈述 2（都是“headless 未说明”这类元陈述）；gap 命中 |
| q2 | lucagiftzek/dsh-mail(1), LaynePeng/dsh-email, … | **1 个 repo / 16 块**（`named_repositories` + 全文扩展） | [1] [4] [7] | 非法编号 0；未验证标识符 0 |
| q3 | lucagiftzek/dsh-mail(1), 7 个 lucagiftzek 其他仓库（2–7、10），charonpi/dsh-mail(9) | **2 个 repo / 16 块**（交错各 8） | [6] [1] [8] [2] [3] [7] | 非法编号 0；归属冲突 0；`shared_claims_single_source` **1** |
| q4 | lucagiftzek/dsh-mail(1), … | 1 个 repo / 16 块 | [1] [2] [4] | 非法编号 0；gap 命中 |

### 3.2 完整对照：答案陈述 → 引用编号 → README 原文（q2）

| 答案里的陈述 | 编号 | 该编号指向的段落（实际送入模型的文本） | 原文核验 |
|---|---|---|---|
| “The exact install command … is `dsh plugin --profile web add @lucagiftzek/dsh-mail` or `dsh plugin --profile web add github:lucagiftzek/dsh-mail`” | [1] | `lucagiftzek/dsh-mail` — `dsh-mail`（preamble） | 代码块逐字包含 `dsh plugin --profile web add @lucagiftzek/dsh-mail` 与 `# or from GitHub: dsh plugin --profile web add github:lucagiftzek/dsh-mail` ✓ |
| “App password: Requires 2-Step Verification” | [4] | `dsh-mail > Accounts` | 表格行：`\| Google \| imap.gmail.com \| smtp.gmail.com \| app password (2-Step Verification required), or OAuth2 with your own client \|` ✓ |
| “Incoming (IMAP): `imap.gmail.com` / Outgoing (SMTP): `smtp.gmail.com`” | [4] | 同上 | 同一行的 incoming / outgoing 两列 ✓ |
| “OAuth2: Requires a custom OAuth client with the scope `https://mail.google.com/`” | [7] | `dsh-mail > Accounts > Google and Microsoft (OAuth2)` | “Scope requested: `https://mail.google.com/` (IMAP and SMTP).” ✓ |

链接（`head_only`，该仓库冻结时没有 commit_sha）：
`https://github.com/lucagiftzek/dsh-mail/blob/HEAD/README.md#accounts`；
`check_citation_links.py` 取回的原始文件 sha256 与冻结 `readme_sha256` 一致，引文行级覆盖率 1.0。

设备侧记录：`[1]`/`[4]`/`[7]` 三个 chunk 的 `chunk_id` 分别是
`md_cap512-7579794561f92aaa`、`md_cap512-b7a5d42db3ba389f`、`md_cap512-3f7c9a2d4f322d0a`。

### 3.3 发现的问题、修复与复跑

本轮按“先做对、再复跑、把剩余失败写清楚”的方式走了四轮：

| # | 发现 | 修复 | 复跑结果 |
|---|---|---|---|
| 1 | `_chunk_meta()` 把 `readme_url` 写成 `None` | 新增 `scripts/citationlib.py`，按冻结 manifest 生成三态链接；`query_hybrid.py` 的 JSON 增加 `citation_status/commit_sha/readme_sha256` | 12/12 链接 sha256 与冻结值一致 |
| 2 | 用清洗后文本算 `#L` 行号会指错行 | 去掉行号锚点，只给章节锚点 + 引文；核验时按行比对 | `0-0-user/dsh-plan-note` 的 3 条引用全部 ok |
| 3 | 检索器与生成器同占 GPU，生成 1.1 tok/s | 生成前把 0.6 B 编码器挪到 CPU，检索前挪回 | q1 生成 137 s → 43 s |
| 4 | q2 只拿到 3 个 chunk，模型答“README 没有列出 Gmail 主机名” | 点名仓库时读同一份冻结 README 的全部 chunk（`origin=expanded_readme`），块上限 16 | q2 拿到 `imap.gmail.com` / `smtp.gmail.com` 并答对 |
| 5 | q3 检索到 7 个 `lucagiftzek/*` 无关仓库，且把 “8 个 `mail_*` 工具” 安到 lucagiftzek 名下 | 点名仓库时只用被点名的仓库，按 README 顺序交错取块；提示词加“比较时每条只归属一个仓库 / 不得推断两个仓库是同一项目” | 归属错误消失（安装命令分别引 [1] 与 [8]） |
| 6 | q1 把“纯 Host 插件”引申成 headless 可用 | 提示词第 4 条加“不得从一个属性推出另一个属性”，第 8–10 条约束比较与开场 | q1 改为明确写“文档未明确说明是否支持完全无界面的 headless 环境” |

**剩余失败（未修复，如实记录）**

- **q3 的 “Both repositories support … Tzekos Mail, Lettermint, Resend, Twilio SendGrid, AgentMail [2][3][7]”**：
  这份清单只出现在 lucagiftzek 的 [3]/[7]；[2]（charonpi）列的是 QQ/163/Gmail/Outlook 等服务商预设，
  没有这五项。机器只能标出“同一句同时引了两个仓库”，判断不了清单归属，需人工。
  归类：**模型看到了证据却答错**。
- **q1 的“两个插件…无需额外服务进程 [7][9]”**：`[9]` 的原文只有
  “Everything runs on your DSH host”，没有“无额外服务进程”。归类同上。
- 两例的引用编号都合法、都能解析，错误在语义层，说明“编号可解析”远不等于“引用支持陈述”，
  这也是为什么本轮坚持逐条做人工对照而不是只跑自动检查。

---

## 4. 三类问题的区分（给 Phase 4B 用）

| 类型 | 定义 | 本轮实例 | 规模 | 该优化哪里 |
|---|---|---|---:|---|
| **A. 没有检索到证据** | 冻结 retriever 的 top-10 里没有能回答问题的仓库 | 0 例 | 0/4 | 检索（池深、查询改写、权重）——但本轮禁止改 |
| **B. 检索到了但没选进上下文** | 仓库在 top-10，但它的可回答段落没有进入 prompt | ① q1：`lucagiftzek/dsh-mail` 的 headless 说明在它 25 个 chunk 里的第 15 个（`chunk_index=14`，标题 `Accounts > DSH 0.1 and DSH 0.2`），轮转策略只给了该仓库 1 块（idx 0）；② q3：同一段落也不在 16 块里（每仓库按 README 顺序只取到 idx 7） | q1 1 段、q3 1 段（详见 `MANUAL_REVIEW.md`） | **证据选择**：块数/块大小预算、按问题类型决定“广度优先”还是“深度优先” |
| **C. 模型看到了证据却答错** | 正确段落在 prompt 里，编号也解析正确，但陈述与原文不符 | ① q3 的 “Both … Tzekos/Lettermint/SendGrid/AgentMail”；② q1 的“无需额外服务进程 [7][9]” | 2 处 | **生成/校验**：更强模型、few-shot、或对 “Both …” 句式做程序化拦截 |

自动检查能覆盖：编号越界（0 例）、跨仓库归属冲突（0 例，四例验收内）、标识符不在被引段落（0 例，
修掉仓库名误报后）、未被引用的陈述句（q2 3 条，均为“要点行末尾才给编号”的句式问题）。
不能覆盖：C 类。**B 类的量化需要“哪些段落本该入选”的人工判断**，本轮只给出个例，没有做全量统计。

### 4.1 第 5 个 dev 问题：检查器确实能抓到东西

为避免“只有四个被反复看到的样例”，另外跑了一个没有调过的 dev 问题
（`results/phase4a/extra_check_attribution.json`）：

> “Which DSH plugin lets an agent send email, and what are its install commands?”

结果：非法编号 0，但 **`attribution_conflicts` 命中 1 条**——答案最后一句
“reading mailboxes is the job of the `dsh-email` plugin [1]” 里的 `dsh-email` 指的是
`LaynePeng/dsh-email`，而 `[1]` 是 `boldandigital/dsh-mailgun` 的段落。
这一条是程序自动发现的。

还有一条**程序抓不到、只有人工能看**：答案的要点标题写的是 `LaynePeng/dsh-email`，
紧跟的“Capability”子句引的是 `[10]`（`charonpi/dsh-mail`），因为仓库名在**上一行**，
句级检查拿不到这个上下文。这条记为检查器的已知盲区（§7 第 8 条），不是引用编号的问题。

另外，这道题在两个独立进程里各跑一次，生成文本**逐字相同**，说明 greedy 解码在本栈上可复现。C 类错误是
模型的稳定偏差，不是随机抖动。

---

## 5. 本轮新增/修改的文件

| 文件 | 作用 |
|---|---|
| `scripts/citationlib.py` | 冻结元数据 → 三态引用链接；引文定位；`--coverage` / `--verify` 自检 |
| `scripts/raglib.py` | 证据装配（全文、去重、选择、预算、编号）、提示词、引用解析与核对 |
| `scripts/localgen.py` | 本地生成后端（transformers bf16 / dummy），TTFT 与解码计时 |
| `scripts/ask_readme.py` | **命令行入口**（文本 / JSON / 批量） |
| `scripts/run_phase4a_acceptance.py` | 四类验收批量运行 + 链接复核 + 机器汇总 |
| `scripts/check_citation_links.py` | 引用链接 HTTP 抽查（sha256 + 引文行级覆盖） |
| `scripts/fetch_generation_model.py` | 按固定 revision 下载生成模型到 workspace `.hf-cache/` |
| `configs/generation_models.json` | 模型、revision、解码、上下文与证据预算 |
| `scripts/query_hybrid.py` | **修复**：`readme_url` 不再是 `None`；新增 `--out` |
| `scripts/hybridlib.py` | 新增 `HybridSearcher.set_dense_device()`（显存调度，不改排名） |
| `scripts/denselib.py` | `torch_backend()` 把 inductor/triton 缓存指到 workspace |
| `results/phase4a/` | 验收产物（见 §0.4） |

**没有改动的**：语料、chunk、四套索引、`configs/hybrid_experiments.json`、
`results/phase3b/HYBRID_SELECTION.json`、检索权重/池深、qrels、test 相关任何文件。
`dsrlib.load_frozen()` 仍在每个入口启动时校验 `dataset_id` 与 corpus 哈希。

---

## 6. 复现

```bash
# 0) 模型（只需一次，~9.3 GB）
python scripts/fetch_generation_model.py

# 1) 引用元数据覆盖率 + 链接抽查
python scripts/citationlib.py --coverage --out results/phase4a/citation_coverage.json
python scripts/check_citation_links.py --acceptance results/phase4a/acceptance \
    --query-json results/phase4a/query_hybrid_example.json --limit 12 \
    --out results/phase4a/citation_link_check.json

# 2) 单题（文本 / JSON）
python scripts/ask_readme.py --question "我想在 headless 环境里用 Gmail，有哪些 DSH 插件可选，怎么配？"
python scripts/ask_readme.py --question "..." --json

# 3) 四类验收（约 3 分钟，含模型加载与 warm-up）
python scripts/run_phase4a_acceptance.py
python scripts/run_phase4a_acceptance.py --only q2_repo_docqa     # 单例复跑

# 4) 修复后的检索入口示例
python scripts/query_hybrid.py --query "How do I configure a Gmail account in dsh-mail?" \
    --json --out results/phase4a/query_hybrid_example.json
```

依赖：Python 3.12、`torch 2.13.0+cu130`（workspace `.deps/`）、`transformers 5.14.1`、
`tiktoken`、`numpy`；无需 `accelerate` / `bitsandbytes`。

---

## 7. 已知限制

1. **单模型、单机、4 条 dev 问题**。不是 test，不做统计结论；`results/phase4a/questions_dev.jsonl`
   是 dev 新问题，未使用 Phase 3D 的 164 条 test。
2. **引用链接 71.2% 不能钉到 commit**。冻结清单里 17,330 个仓库没有 `commit_sha`，
   只能用 `/blob/HEAD` 链接 + 冻结 `readme_sha256` 表明引用的是哪一份文本。
   要做“永久可复现链接”，需要在抓取阶段补 commit（数据问题，非本轮范围）。
3. **行号不可用**：清洗后的 README 与 GitHub 原文行号不同（§1.1），所以没有 `#L` 锚点。
4. **生成质量受 4B 能力限制**：C 类错误（§4）在长比较题上仍会出现；提示词能压制但不能消除。
5. **延迟**：长 prompt 的 TTFT 12–18 s、端到端 18–45 s，交互式使用偏慢。
   `flash-linear-attention` / `causal-conv1d` 在 Windows 装不上，只能走 PyTorch fallback；
   llama.cpp + GGUF 是下一阶段最直接的加速路径（同一权重、4-bit、预计 3–5 倍）。
6. **中文查询的检索噪声**（§0.3 第 2 条）：BM25 的 CJK 单字切分把大量中文 README 排到前面，
   轮转选择因此浪费证据位。修复方向是检索层（分词/查询改写），不是生成层。
7. **`query_hybrid.py` 仍是 Python 进程级入口**：每次调用都要重新加载索引与编码器（15 s），
   交互式场景应使用 `ask_readme.py`（一次加载，多次提问），或后续做常驻服务。
8. **归属检查是句级的**：仓库名写在要点标题行、正文句子紧跟其下时，检查器看不到这个上下文
   （§4.1 的第 5 个问题）。要覆盖这种情况，需要把“当前要点属于哪个仓库”做成结构化解码，
   属于后续工作。
