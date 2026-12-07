# Phase 3C 定向修订 — docQA 对象身份复核、v3.1-dev 与复评

- 语料：24,339 repos，`md_cap512` 239,037 chunks，`dataset_id` `sha256:ef566c55…168c`（未改动）
- 数据：dev 171 条；父版本 **v3-dev**（保留原件），产出 **v3.1-dev**
- 三个系统：BM25 `md_cap512` k1=2.0 b=0.75 max；Dense `qwen3_emb_06b_hctx`；Hybrid RRF k=10, w_bm25=1.5, w_dense=1.0
- **排名不重跑**：全部复用 3B 冻结的 per-query 排名，只换 qrels 与 evaluator
- 判定：`deepseek-official/deepseek-flash`，12 个批次 / 48 条 query / 197 个 pair
- 本轮止于 **v3.1-dev + 复评 + test 协议草案**；test 未检索

---

## 0. 首页：三个问题的直接回答

**Q1 — 多少正例因对象错误而降级？**

**197 个全部降级（197/197）**：85 个 `relevant` 与 112 个 `partially_relevant` 全部改为 `not_relevant`。

原因不是"看起来不像"，而是逐条的**对象身份**判定：这 197 个候选**没有一个**是题目所指的插件。
独立交叉检查（不依赖 judge）的三项事实：

- **0/197** 是目标仓库本身（按构造，它们都不是 seed）；
- **只有 2/197** 的候选 README 出现了目标的完整 `owner/repo`，且两条都经单独核对后维持 not_relevant
  （一条是派生插件，一条只在对比表里提了一句，都没有记录题目所问的行为，见 §2.2）；
- **21/197** 与目标**同名不同 owner**（近重复命名），这不构成身份证据。

197 条全部 `object_match=different`、`answers=none`。

**Q2 — 修订后 docQA 的系统排序怎样？**

按 docQA 主口径 **@5**（池深 5）：

| 系统 | docQA R@5 | docQA nDCG@5 | 6–10 名判定覆盖 |
|---|---:|---:|---:|
| **frozen hybrid** | **0.9605** | **0.9158** | 0.3632 |
| BM25 | 0.9474 | 0.8924 | 0.1026 |
| Qwen3 + heading | 0.8684 | 0.7232 | 0.0500 |

**排序是 hybrid > BM25 > dense**，而且 **dense 在 docQA 上明显垫底**。
这与 v3 给出的印象（dense 在 docQA 0.7810、只比 hybrid 低 0.13）完全不同——
v3 的 docQA 数字被 197 个对象错误的候选抬高了。

**Q3 — 整体结果是否仍支持 hybrid 作默认检索器？**

**支持，而且比 v3 更清楚。** v3.1 上：

| 口径 | BM25 | dense | **hybrid** |
|---|---:|---:|---:|
| overall @10（原口径）R@10 / nDCG@10 | 0.7955 / 0.7498 | 0.7915 / 0.6462 | **0.8525 / 0.8028** |
| overall @pool-depth R@10 / nDCG@10 | 0.7896 / 0.7477 | 0.7798 / 0.6424 | **0.8408 / 0.7991** |
| discovery @10 nDCG@10 | 0.6319 | 0.5777 | **0.7057** |
| docQA @5 nDCG@5 | 0.8924 | 0.7232 | **0.9158** |

hybrid − BM25 的配对 bootstrap（@10）：nDCG@10 **+0.0531** [+0.0279, +0.0785]，
R@10 **+0.0570** [+0.0282, +0.0894]，均不含 0。

**唯一不支持的维度是 semantic discovery**（25 题）：dense 0.6259 > hybrid 0.5352 > BM25 0.3677，
但 dense − hybrid = **+0.0907，95% CI [−0.0277, +0.2087] 跨 0**。
因此这条只作为**待验证假设**记录，**不据此改默认配置**。

---

## 1. 为什么需要这一轮

Phase 3C 的 judge 卡只给了**问题 + 候选仓库 + 该仓库 README**，**没有告诉 judge 这道题问的是哪个插件**。
48 条 docQA query 里 39 条在问句中直接写了插件名，**另外 9 条没有**
（例如 "The install block for the hacker terminal theme only gives a GitHub URL…"）。

缺少目标插件时，judge 只能按**功能类别**比对：既然两份 README 都在讲"主题安装"或"浏览器模式存储"，
就都可能"回答"了问题。于是：

- `q-beginner-023` 问的是 `dsh-dual-browser` 的模式存在哪里，
  却被 `Shad0wwa1ker/dsh-browser-mode`（另一个插件）和 `wqty123/dsh-browser`（另一个包）判为正例；
- `q-advanced_dsh_user-021` 问的是 hacker terminal 主题的安装/重载，
  却被 `10086ggqq/dsh_theme_terraria`（一个 Terraria 主题）判为 relevant。

**这就是 197 个误标的来源：不是 judge 读错了文档，而是任务信息不完整 + 规则缺少对象身份这一层。**

### 1.1 修订后的规则（冻结于 `configs/phase3c1_revision_prompt.md`）

先判**对象身份**，再判**答案完整度**：

| 步骤 | 判定 | 允许的证据 |
|---|---|---|
| 1 | 问题是否指向某个具体插件 | 点名、包名、主题，或上下文明确指向已安装插件 |
| 2 | 候选文档是否**描述目标插件** | 同一包；可验证别名；官方迁移；**明确记录目标插件行为**的其他文档 |
| 3 | 文档能否回答被问的细节（路径/配置键/命令/重启条件/版本限制） | 逐字引文 + chunk_id + heading |
| 4 | 定标签 | 同对象+完整→relevant；同对象+部分→partial；**不同对象且未描述目标→not_relevant**；身份或关键事实无法确认→ambiguous |

**明确不足以确认身份**：仓库名相似、同属一个功能类别、实现相近。
**开放式问题（确实在找某类能力）仍允许多个实现成为正例**——见 §2.4 的对照实验。

---

## 2. 197 条复核结果

### 2.1 总览

| 项 | 值 |
|---|---:|
| 复核 pair | **197**（85 relevant + 112 partial） |
| 覆盖 query | 48 |
| 批次 | 12（每批 4 条 query、按 query 分组，便于横向比较哪个候选才是目标插件） |
| `object_match=different` | **197** |
| `answers=none` | **197** |
| 标签改动 | **197**（85 relevant→not_relevant，112 partial→not_relevant） |
| 未改动 | 0 |
| 引文校验 | 229 条引文全部通过，0 失败 |

### 2.2 独立交叉检查（不依赖 judge）

对 197 个 pair 做三项客观核对：

1. **是否为目标仓库本身**：0/197（它们按构造都不是 seed）。
2. **README 是否出现目标的完整 `owner/repo`**：**2/197**。这两条逐条核对如下——
   它们确实提到了目标，但都没有记录题目所问的行为，因此维持 `not_relevant`：

   | query | 候选 | 提及性质 | 为什么仍判 not_relevant |
   |---|---|---|---|
   | `q-security_privacy-028` | `xchannel1987/dsh-power-xc` | **派生**：README 写"本插件基于 dsh-power-button 开发，在其基础上进行了改进和优化" | 它描述的是**自己**的功能；题目问"除了侧边栏按钮，dsh-power-button 还有什么会触发重启、如何阻止模型擅自重启"，派生插件的 README 既没列目标的其他触发点，也没写抑制方法 → `answers=none` |
   | `q-security_privacy-028` | `BrainZombie/dsh-restart-win` | **对比表一行**：`keyiadiannao/dsh-power-button \| Sidebar power button + its own restart engine \| Different shape` | 只有一行"形状不同"的对比，不构成对目标行为的记录 |

   记录：`data/phase3c/revision/edge_cases.json`。
3. **是否为近似克隆**：比较候选与目标 README 的相似度，**116/197 ≥ 0.80**（中位 0.843）。
   这些是**近重复兄弟**（同一功能被多次重新实现/重新发布），不是目标本身。

第三项检查了 judge 最容易出错的情形，逐一核对身份证据后确认它们确实是**不同包**，例如：

| 候选 | 目标 | judge 记录的对象证据 |
|---|---|---|
| `liutingqiu/dsh-purge` | `CallMeGuLab/dsh-purge-safe` | README 明写 *"Independent community build — not the official dsh-purge repository and not a GitHub fork."* |
| `vibeinging/dsh-tool-search` | `Anionex/dsh-tool-search` | 自己的包是 `@deepseek-ai/dsh-tool-search`，从 `github:dsh-external/dsh-tool-search` 安装 |
| `mostkia/dsh-launcher` | `keyiadiannao/dsh-power-button` | 自己的包是 `@mostkia/dsh-launcher` |
| `flykit-cc/dsh-claude-live` | `Plaaasma/dsh-subagent-claude-live` | 自己的包是 `dsh-claude-live`，只提供 `claude_live` 一个工具 |

> 这条边界必须写清楚：**README 高度相似的兄弟包仍是"不同对象"**。
> 如果项目以后决定"字节级相同的克隆也算同一对象"，这 116 个可能重新成为正例——
> 本轮按任务给定的身份规则（同一包 / 可验证别名 / 官方迁移 / 明确记录目标行为）执行，
> 这个敏感性在 §6 记为需要在 test 前定稿的规则。

### 2.3 回归检查案例

**`q-beginner-023`** — "The dsh-dual-browser plugin can run hidden or visible — where is that mode stored,
and does it remember my choice after I restart the Harness?"（目标：`SiliconSailor/dsh-dual-browser`）

| 候选 | 判定 | 依据 |
|---|---|---|
| `Shad0wwa1ker/dsh-browser-mode` | different → not_relevant | 它的 README 讲的是另一个插件：新增"浏览器操作"会话模式、浏览器来源可在运行时切换（默认 Edge），存储的是**浏览器来源**而不是 dual-browser 的显示模式；全文未提 `dsh-dual-browser` |
| `wqty123/dsh-browser` | different → not_relevant | 包名是 `dsh-builtin-browser`，48 个浏览器工具 + 桌面侧栏桥接，未提目标插件 |

**结论**：能回答原问题（`plugin-data/dsh-browser/settings.json`）的只有目标插件
`SiliconSailor/dsh-dual-browser` 自己的文档；`dsh-browser-mode` 记录的是 `browser-source.json`，
是**另一份配置**，不能回答"dsh-dual-browser 的模式存在哪里"。

**`q-advanced_dsh_user-021`** — "The install block for the hacker terminal theme only gives a GitHub URL —
does the package register its own patch entry, and do I need to restart `dsh web` or is reloading the page enough?"
（目标：`XiaoluoFoxington/dsh-theme-hacker-terminal`）

| 候选 | 判定 | 依据 |
|---|---|---|
| `10086ggqq/dsh_theme_terraria` | different → not_relevant | README 是泰拉瑞亚像素主题（包 `dsh-theme-terraria`），与 hacker terminal 主题的注册/重载行为无关，全文未提目标 |
| `chengwill45-bot/dsh-hacker-terminal-theme` | different → not_relevant | 名字相似，但它的包是 `dsh-client-ui-skin-hacker-terminal`，是**另一个** hacker-terminal 主题实现，不是目标包 |

**结论**：Terraria 主题文档**不能**证明目标主题的行为；名字相近的 `chengwill45-bot` 版本也不是同一包。
两条都应判 not_relevant。

### 2.4 开放式问题对照实验（验证规则的另一半）

规则要求：**没有限定插件、确实在找某类能力的问题，仍允许多个实现成为正例**。
用 3 条开放式 discovery 问题做对照（不进 v3.1，只验证规则）：

| query | 候选数 | 最终正例 | 结果 |
|---|---:|---:|---|
| `q-advanced_dsh_user-001`（"sidebar 被项目文件夹淹没…"） | 13 | **5** | 多实现保留 |
| `q-beginner-002`（"界面太冷清，想要一个会动的小生物…"） | 13 | **5** | 多实现保留 |
| `q-advanced_dsh_user-010`（technical_capability） | 7 | **7** | 多实现保留 |

**3/3 全部保留了 ≥2 个正例**。也就是说：docQA 的 197 条全降级不是"规则过严"，
而是那批候选**确实都指向了目标插件以外的对象**；同一套 rubric 在开放式问题上仍然允许多个实现同时成立。

对照记录：`data/phase3c/revision/control/open_ended.json` 与 `.../out/open_ended.jsonl`。

### 2.5 全部 197 条记录

逐条记录在 `results/phase3c/revision/out/*.jsonl`，字段包括
`pair_id / query_id / question_scope / object_match / object_evidence / answers / label / rationale / evidence`。
汇总表见 `results/phase3c/phase3c1_tables.md` §1–§3。

标签转移：

| 旧标签（v3） | 新标签（v3.1） | 数量 |
|---|---|---:|
| relevant | not_relevant | 85 |
| partially_relevant | not_relevant | 112 |

---

## 3. v3.1-dev 的生成

从**完整 v3-dev** 派生（v3 未修改，sha 保留在 manifest 的 `parent` 字段；
v3.1-dev 的 `eval_dev.jsonl` sha256 为 `c86b4151ad91ea096b57971e158e635769b2b40c497f35f1e86795cc6546f8a5`）。

| 项 | v3 | v3.1 |
|---|---:|---:|
| strict relevant pair | 466 | **381** |
| partially_relevant pair | 489 | **377** |
| ambiguous pair | 87 | 87 |
| 已判 pair | 2,532 | 2,532 |
| evidence span | 1,788 | **1,401** |
| 正例缺可定位证据 | 0 | **0** |

### 3.1 证据处理

- **降级的 197 个 pair，其原引文全部保留在审计记录中**
  （`evidence_changes_v31.jsonl`，字段含 quote / chunk_id / heading / 降级原因），
  同时**从 query 的 `evidence` 数组移出**，因此不再计入 Evidence Hit / Span Recall / Full Evidence 的分母。
- **保留的正例全部有可定位证据**：既有 chunk_id + heading，也有逐字引文。
  为此把 **262 条 v2 时代没有 chunk_id 的 evidence** 通过冻结 SQLite 索引补上了 chunk_id；
  这些 span 的 `readme_section` **保持原样不改写**（那是人工撰写的短节名）。

### 3.2 验收发现的 6 处 heading 不一致

全部修正（4 处在保留集内，2 处所在 pair 被降级后只存在于审计记录）：

| query | chunk_id | 原 heading | 修正后 |
|---|---|---|---|
| `q-security_privacy-016` | `md_cap512-9f0b6295f6c138dd` | `English > Installation and quick start > Standalone CLI` | `English > Dynamic Analysis (Phase B) > Lockfile dependency intelligence > Bun` |
| `q-security_privacy-034` | `md_cap512-b6d3bafbc9a79766` | `dsh-mem > Concurrency` | `dsh-mem > How it compares to a claude-mem adapter` |
| `q-technical_power_user-003` | `md_cap512-0e56f1ba6b001873` | `dsh-copy-image > English > Known limitations` | `dsh-copy-image > English > Fixed in 0.2.0` |
| `q-technical_power_user-005` | `md_cap512-52cc4fc54015811e` | `dsh-compaction-manager > How compaction runs` | `dsh-compaction-manager > Install` |
| `q-technical_power_user-027` | `md_cap512-2c487cc185545863` | `安装` | `能力` |
| `q-windows_desktop-007` | `md_cap512-c94c0879f8616cf1` | `dsh-plugin-health > When DSH will not start at all` | `dsh-plugin-health > What 3.x promises` |

### 3.3 验收（9/9 通过）

| 检查 | 结果 |
|---|---|
| 171 条 query 齐全 | PASS |
| 除被复核的 pair 外 v3 的 relevant 全部保留 | PASS |
| 目标 pair 恰为 197 | PASS |
| 197 个 pair 各有且仅有一次最终裁决 | PASS |
| 无重复裁决 | PASS |
| 标签合法 | PASS |
| 引文全部验证 | PASS |
| 保留正例均有可定位证据 | PASS |
| Phase 3C 证据的 heading 与冻结 chunk 一致 | PASS |

---

## 4. 复评（同一批冻结排名）

### 4.1 两种口径

- **overall @10**：所有 query 按实际输出的 top-10 计分（3A/3B/3C 原口径），便于与历史比较。
- **overall @pool-depth**：discovery 按 10、docQA 按 5，即每条 query 用其成池深度计分。

两者定义不同，不可混用。docQA 主报 **@5**、discovery 主报 **@10**。

> `@pool-depth` 的 `unjudged@10` **恒为 0**，因为池就是按这三个系统的输出深度建立的。
> 这是定义使然，**不是"判定完整"的证据**。

### 4.2 主表

**v3（对照）**

| 系统 | @ | R@10 | MRR | nDCG@10 | graded | lenient R@10 | evHit@10 | spanR@10 | full@10 | unjudged |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | @10 | 0.7502 | 0.8269 | 0.7247 | 0.6415 | 0.5339 | 0.9181 | 0.4519 | 0.1988 | 0.1994 |
| dense | @10 | 0.7835 | 0.6924 | 0.6681 | 0.7184 | 0.8054 | 0.9532 | 0.6369 | 0.2398 | 0.2111 |
| hybrid | @10 | 0.8307 | 0.8797 | 0.7964 | 0.7328 | 0.6618 | 0.9708 | 0.5794 | 0.2398 | 0.1415 |
| BM25 | @pool | 0.7352 | 0.8269 | 0.7162 | 0.6305 | 0.5106 | 0.9181 | 0.4323 | 0.1930 | 0 |
| dense | @pool | 0.7749 | 0.6924 | 0.6639 | 0.7128 | 0.7938 | 0.9532 | 0.6262 | 0.2281 | 0 |
| hybrid | @pool | 0.7933 | 0.8797 | 0.7780 | 0.7095 | 0.6117 | 0.9708 | 0.5404 | 0.2164 | 0 |

**v3.1（修订后）**

| 系统 | @ | R@10 | MRR | nDCG@10 | graded | lenient R@10 | evHit@10 | spanR@10 | full@10 | unjudged |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | @10 | 0.7955 | 0.8037 | 0.7498 | 0.6836 | 0.6289 | 0.8713 | 0.5435 | 0.4035 | 0.1994 |
| dense | @10 | 0.7915 | 0.6386 | 0.6462 | 0.6954 | 0.8302 | 0.8889 | 0.6697 | 0.3977 | 0.2111 |
| **hybrid** | @10 | **0.8525** | **0.8505** | **0.8028** | **0.7523** | 0.7199 | **0.9298** | **0.6387** | **0.4386** | **0.1415** |
| BM25 | @pool | 0.7896 | 0.8027 | 0.7477 | 0.6816 | 0.6230 | 0.8655 | 0.5377 | 0.3977 | 0 |
| dense | @pool | 0.7798 | 0.6370 | 0.6424 | 0.6917 | 0.8185 | 0.8772 | 0.6580 | 0.3860 | 0 |
| hybrid | @pool | 0.8408 | 0.8490 | 0.7991 | 0.7486 | 0.7082 | 0.9240 | 0.6328 | 0.4327 | 0 |

**读法**：

- **BM25 的 R@10 从 0.7502 跳到 0.7955**（@10），因为 197 个只有 dense/hybrid 召回的假正例被移除，
  分母收缩；dense 基本不动（0.7835 → 0.7915）。
- **hybrid 仍是三项第一**（R@10、nDCG@10、graded、evidence）。
- **dense 的 lenient R@10 最高（0.8302）**：它把大量 partial 排在前面；
  但 strict 指标上不去，说明它的 top-10 里"部分相关"多而"完全相关"少。
- **evidence 指标：`full_evidence@10` 从 0.20 跳到 0.40**。这不是系统变好，
  而是 **span 分母从 1,788 缩到 1,401**（移除了 197 个对象错误 pair 的证据），
  "全部 span 都被覆盖"变容易了。跨版本比较 evidence 指标必须同时看 span 数。

### 4.3 分组（v3.1）

| 系统 | discovery nDCG@10 | discovery R@10 | semantic nDCG@10 | **docQA nDCG@5** | **docQA R@5** | docQA 6–10 覆盖 |
|---|---:|---:|---:|---:|---:|---:|
| BM25 | 0.6319 | 0.6634 | 0.3677 | 0.8924 | 0.9474 | 0.1026 |
| dense | 0.5777 | **0.7089** | **0.6259** | 0.7232 | 0.8684 | 0.0500 |
| hybrid | **0.7057** | 0.7450 | 0.5352 | **0.9158** | **0.9605** | 0.3632 |

- **discovery**：hybrid 最好；dense 的 R@10（0.7089）高于 BM25（0.6634），但 nDCG 低于 BM25——
  dense 把相关仓库排得更靠后。
- **docQA**：hybrid > BM25 ≫ dense。
- **semantic discovery**：dense 最好，但见 §5.2 的显著性说明。
- docQA 的 6–10 名覆盖率只有 5%–36%，**因此 docQA 的 @10 数字不可用于跨系统比较**。

### 4.4 hybrid − BM25 配对 bootstrap（10,000 次）

| qrels:口径 | metric | Δ | 95% CI | P(Δ>0) |
|---|---|---:|---|---:|
| v3 @10 | nDCG@10 | +0.0716 | [+0.0480, +0.0960] | 1.0000 |
| v3 @10 | R@10 | +0.0805 | [+0.0512, +0.1130] | 1.0000 |
| **v3.1 @10** | **nDCG@10** | **+0.0531** | **[+0.0279, +0.0785]** | 0.9999 |
| **v3.1 @10** | **R@10** | **+0.0570** | **[+0.0282, +0.0894]** | 0.9997 |
| v3.1 @10 | MRR | +0.0468 | [+0.0138, +0.0799] | 0.9976 |
| v3.1 @10 | evidence hit@10 | +0.0585 | [+0.0175, +0.1053] | 0.9978 |
| v3.1 @10 | span recall@10 | +0.0951 | [+0.0631, +0.1281] | 1.0000 |
| v3.1 @pool | nDCG@10 | +0.0514 | [+0.0261, +0.0766] | 0.9999 |
| v3.1 @pool | R@10 | +0.0512 | [+0.0246, +0.0818] | 0.9996 |

**hybrid 的优势从 +0.0716 缩到 +0.0531，但仍然显著**（CI 不含 0）。
缩小的原因是 BM25 在 docQA 上被错误标注压低过，修正后回升。

### 4.5 v3 → v3.1 得分变化最大的 query（hybrid @10）

| query | subtype | relevant 数 | partial 数 | nDCG v3 | nDCG v3.1 | Δ |
|---|---|---|---:|---:|---:|---:|---:|
| `q-vague_requirement-022` | configuration | 2→1 | 1→0 | 0.8503 | 0.3869 | −0.4635 |
| `q-technical_power_user-029` | limitations | 5→1 | 1→0 | 0.8841 | 0.4307 | −0.4534 |
| `q-security_privacy-032` | troubleshooting | 2→1 | 0→0 | 1.0000 | 0.6309 | −0.3691 |
| `q-devops_infra-030` | commands | 3→0 | 0→0 | 0.3172 | 0.0000 | −0.3172 |
| `q-web_profile-026` | usage | 6→2 | 2→0 | 0.6156 | 0.3010 | −0.3146 |
| `q-vague_requirement-029` | limitations | 2→1 | 2→1 | 0.6131 | 1.0000 | +0.3869 |
| `q-beginner-030` | commands | 4→2 | 2→1 | 0.6367 | 1.0000 | +0.3633 |
| `q-technical_power_user-027` | capabilities | 7→4 | 1→1 | 0.6453 | 1.0000 | +0.3547 |

**涨分不是系统变好**：当一条 query 只剩 1 个正确正例、而 hybrid 正好把它排在第 1 位时，
nDCG 从"2 个正例里命中 1 个"变成"1 个正例里命中 1 个"，于是从 0.61 跳到 1.00。
这是**分母修正**，不是检索改进。

### 4.6 unjudged 的界定

v3.1 的 `unjudged@10`（@10 口径）：BM25 0.1994、dense 0.2111、hybrid 0.1415——与 v3 相同，
因为 v3.1 没有新增未被判定的 pair（只改了标签）。
hybrid 最低，说明它最少把未判过的仓库排进 top-10。

---

## 5. 对 PHASE3C_REPORT.md 两处结论的修正

两处修正已就地写入 `reports/PHASE3C_REPORT.md`，并标注「修订记录」，原文保留。

### 5.1 `q-technical_power_user-029`

**原文**："relevant 数 1 → 2；3A 里 dense 独有命中的 `chr003/dsh-subagent-model-picker` 在 v3 被确认 relevant"。

**事实**：

- `chr003/dsh-subagent-model-picker` **在 v2 就已经是 relevant**（v2 该题 `relevant_repos` 里只有它），
  不是 v3 新确认的；
- v2→v3 的相关仓库数是 **1 → 5**（另加 1 个 partial）；
- 新增的 4 个 relevant 全是 docQA 候选，在 v3.1 复核中**全部降为 not_relevant**。

**正确的解释**：v3 的 +0.453 涨分来自 **hybrid 把这 4 个对象错误的候选排在前面并被错误计分**。
v3.1 复评后该题只剩 1 个正例：

| 版本 | relevant 数 | hybrid nDCG@10 | BM25 nDCG@10 |
|---|---:|---:|---:|
| v2 | 1 | 0.4307 | 0.0000 |
| v3 | 5 (+1 partial) | 0.8841 | 0.5912 |
| **v3.1** | **1** | **0.4307** | **0.0000** |

v3.1 完全回到 v2 的数值——证明 v3 的"涨分"是误标制造的，不是检索改进。

### 5.2 semantic discovery 的路由结论

**原文**："必须加一条路由规则：semantic discovery 类查询应由 dense 承担（0.626 vs 0.535）"。

**事实**：25 条 semantic discovery 上 dense 相对 hybrid 的 nDCG@10 平均差是 **+0.0907**，
配对 bootstrap（10,000 次）95% CI **[−0.0277, +0.2087]，跨 0**（P(Δ>0)=0.936）。

**修正为待验证假设**：25 条 query 的样本量不足以支撑路由决策；而且 v3.1 显示
**dense 在 docQA 上明显最差**（0.7232 vs 0.8924 / 0.9158），任何路由都必须按 query 类型细分。
**当前默认配置仍保留冻结 hybrid。**

---

## 6. 最终 test 协议草案（本轮只交付草案，不执行）

### 6.1 范围与前置

| 项 | 规定 |
|---|---|
| 数据 | frozen Tier A 24,339 repos，`md_cap512` 239,037 chunks，`dataset_id` `sha256:ef566c55…168c` |
| split | test **164 条 query**（v2 文件，未修改） |
| 系统 | 三个，全部冻结：BM25 `md_cap512` k1=2.0 b=0.75 max；Dense `qwen3_emb_06b_hctx`；Hybrid RRF k=10, w_bm25=1.5, w_dense=1.0 |
| 已用信息 | **Phase 2 已在 test 上报过 BM25 test 结果**（R@10 0.865 / MRR 0.796 / nDCG@10 0.787）。test 不是"第一次使用"，报告中必须声明这一点，且**不得再用 test 做任何调参** |
| 本轮状态 | 草案。不检索、不判定、不产出 test 指标 |

### 6.2 池深与主指标

| 任务 | 池深 | 主指标 | 次指标 |
|---|---|---|---|
| discovery | **10** | repo-level strict nDCG@10 | R@1/5/10、MRR、graded nDCG@10、evidence hit@10、span recall@10、unjudged@10 |
| docQA | **5** | repo-level strict **nDCG@5** | R@1/5、MRR@5、graded nDCG@5、evidence hit@5、span recall@5、unjudged@5 |

**docQA 不报 @10**：dev 上 6–10 名覆盖率只有 5%–36%，@10 会把未判定槽位当负例。
若 test 要报 @10，必须先把池加深到 10 并补判（额外成本需单列）。

**overall** 同时报两种口径：`overall@10`（原口径）与 `overall@pool-depth`（discovery 10 / docQA 5），
并在表头注明二者定义不同。

### 6.3 docQA 对象判定规则（定稿）

1. **先判对象身份**：读取题面，判断是否指向某个具体插件；若未点名，使用该题的 seed repo 作为目标插件，
   并在卡片上显式标注 `target_plugin`（**这一点是 3C 的教训：不提供目标插件必然产生对象误判**）。
2. **身份成立的证据**（任一条）：同一包（npm 包名相同 / 仓库身份相同）；可验证别名；
   官方迁移或继任者明确承接目标行为；文档**明确记录目标插件的行为**。
3. **不成立**：仓库名相似、同属一个功能类别、实现相近、README 高度相似的兄弟包（含明确声明
   "不是官方仓库/不是 fork" 的社区重打包）。
4. **再判答案完整度**：同对象 + 完整 → relevant；同对象 + 部分 → partially_relevant；
   不同对象且未描述目标 → **not_relevant**；身份或关键事实确实无法确认 → ambiguous（须写明缺什么）。
5. **开放式问题例外**：确实在找某类能力、未指向具体插件的问题，允许多个实现成为正例。
6. **回归样例**：`q-beginner-023`（dsh-dual-browser 的 `settings.json` vs dsh-browser-mode 的
   `browser-source.json`）与 `q-advanced_dsh_user-021`（Terraria 主题不能证明 hacker terminal 主题）
   在 test 判定前作为 rubric 校准样例重跑一次。

**待定稿的边界（必须在本轮报告后被确认，再进 test）**：

- **克隆边界**：dev 上 116/197 的候选 README 与目标 ≥0.80 相似。当前规则判为"不同对象"。
  若改为"字节级克隆算同对象"，需在 test 前明确**相似度阈值**与**判定方式**（谁判、怎么复核）。
- **partial 边界**：dev 双判的 37 个分歧里 31 个与 partial 有关。需要把
  "核心能力已证实 + 缺一条非决定性约束 → partial"与"缺决定性约束 → not_relevant"写成可执行判据。

### 6.4 已有标签的继承与检查

| 类别 | 处理 |
|---|---|
| test 的 164 条 query 与 v2 标签 | 全部继承，**不得删改** |
| Phase 2 expansion 的 810 条历史判定（含 not_relevant） | 全部继承为已判 pair，来源标注 `phase2_expansion_v1` |
| v2 显式修订（`review_changeset`） | 优先级高于历史判定 |
| 池外标签 | 全部继承；**必须逐条核对“未进池的既有 relevant pair”仍在**（dev 上是 16 个，其中 14 seed） |
| 继承正例缺证据 | 补证据，单列完成率（dev 上 266/266 = 100%） |
| 判定前检查 | 171/164 条 query 齐全；每条 query 的 relevant 数、partial 数、ambiguous 数与父版本逐项对账；引文 100% 可定位 |

### 6.5 独立复判与分歧裁决

| 项 | 规定 |
|---|---|
| 抽样 | 新增 pair 的 **10%**，按 `sha256(pair_id + seed)` 排序取前 10% |
| 独立性 | 第二次判定的 judge **看不到第一次的标签与理由**，卡片与第一次完全一致 |
| 指标 | 四分类 Cohen's κ、原始一致率、按类一致率、分歧类型分布 |
| 阈值 | κ ≥ 0.60 通过；0.45 ≤ κ < 0.60 触发 rubric 复核并按修订后的规则重判受影响样本；κ < 0.45 全量重判 |
| 裁决 | 所有分歧交第三位 judge，看两个标签但不看理由，自主重判；裁决结果记 `source=adjudication` |
| 记录 | 主判、复判、裁决分别落盘；报告中明确区分机器判定与人工复核（本轮与 3C 均**无人工复核**） |

### 6.6 产出

`data/eval_reviewed/v4_test/`（test 版 qrels + judged pairs + evidence 变更）、
`results/phase3d_test/`（三系统逐题与汇总、bootstrap、复判与裁决记录）、
`reports/PHASE3D_TEST_REPORT.md`、manifest 与复现命令。
**test 只跑一次**，跑完即冻结。

---

## 7. 交付物与复现

### 7.1 产物

| 产物 | 路径 |
|---|---|
| v3.1-dev qrels | `data/eval_reviewed/v3_1/eval_dev.jsonl` |
| v3.1 已判 pair | `data/eval_reviewed/v3_1/judged_pairs_v31.jsonl` |
| 197 条复核记录 | `data/phase3c/revision/out/*.jsonl` |
| 标签转移清单 | `data/eval_reviewed/v3_1/label_transitions_v31.jsonl` |
| 证据变更清单 | `data/eval_reviewed/v3_1/evidence_changes_v31.jsonl` |
| v3.1 manifest / 变更说明 | `data/eval_reviewed/v3_1/EVAL_MANIFEST_V31.json`、`V31_CHANGES.md` |
| 复评结果 | `results/phase3c/evaluation_v31.json` + `per_query_{v3,v3_1}_{at10,pool}_{bm25,dense,hybrid}.jsonl` |
| 汇总表 | `results/phase3c/phase3c1_tables.md` / `.json` |
| 本轮报告 | `reports/PHASE3C_REVISION_REPORT.md` |

### 7.2 复现

```bash
# 1) 构建复核批次（48 query / 197 pair，按 query 分组）
python scripts/phase3c1_prepare.py --build

# 2) 复核由 workflow 编排（12 批，每批 4 条 query）；判定写入
#    data/phase3c/revision/out/*.jsonl

# 3) 生成 v3.1-dev（含 6 处 heading 修正与证据处理，9/9 验收）
python scripts/phase3c1_build.py

# 4) 复评 v3 vs v3.1（同一批冻结排名，两种口径）
python scripts/phase3c1_evaluate.py

# 5) 表与报告
python scripts/make_phase3c1_tables.py
```

---

## 8. 已知限制

1. **197/197 全部降级是规则执行的结果，不是标注噪声**：0/197 候选提到目标插件，身份证据充分。
   但如果项目改用"克隆也算同对象"的规则，其中 116 个（README ≥0.80 相似）可能重新成为正例——
   这是本轮最需要在 test 前定稿的边界。
2. **只复核了 docQA 的 197 个新增正例**，没有复核：
   - docQA 的 421 个新增 `not_relevant`（本轮规则下它们只会更负，风险低但不为零）；
   - discovery 的新增判定（discovery 允许多实现，对象规则不适用）；
   - v2 时代已有的 docQA 标签。
3. **判定仍由机器完成**：12 批复核、197 条裁决全部是 `deepseek-flash`，
   本轮**没有**对复核结果做二次独立判定（3C 的 10% 双判只覆盖 3C 主判）。
4. **v3.1 的 strict relevant 381 < v3 的 466**，跨版本比较分母不同；
   本报告所有 v2/v3/v3.1 对比都同时给出分母。
5. **test 协议草案中的克隆边界与 partial 边界尚未定稿**，这是进入 test 的前置条件。
