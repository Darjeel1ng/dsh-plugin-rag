# Phase 4B 英文评测最终修订与独立验收

- 阶段：**Phase 4B final English audit（dev）**
- 范围：现有 **36 道英文 dev 题**、**v1/v2 共 72 份原始答案**（`results/phase4b/records/` 未改动）
- 模型/预算：`Qwen/Qwen3.5-4B` @ `851bf6e8`，bf16、greedy、thinking off；**prompt_budget=2600**、**max_new_tokens=280**
- 本轮不重新生成答案、不调整检索器/生成提示词、不跑正式 test；中文 5 题及其历史产物原地保留，但**不进入**本轮的入口、汇总与选型
- 产物目录：`results/phase4b_final_en/`
- 评审身份：**模型评审**（deepseek-flash，DeepSeek Harness）。不是人工判读；盲评包只用于提供 A/B 输入与可复核呈现

---

## 0. 结论速览

| 项目 | 结果 |
|---|---|
| 盲评修复 | 旧包 A 恒为 v1（双重交换）且只覆盖 20 题、漏掉 `d4b_docqa_04`、泄漏 `rule=PASS/FAIL` 与 `err=`；新包覆盖 **36 题 / 72 个 A/B 段**，映射单独保存，A=v1 **17** 题、A=v2 **19** 题 |
| 逐事实判读 | 72 条唯一事实 × 2 臂 = **144 条判读**；另 6 个未知条件 × 2 臂 = **12 条**；每条都有答案原句、引用编号、实际送入的引文、`in_prompt` 与理由 |
| 旧规则 vs 最终语义复核 | 旧规则事实一致率 **114/144 = 79.2%**，未知条件状态一致 **5/12**（按 `unknown_ok` 二元为 6/12）；修复后规则一致率 **143/144**、未知条件 **12/12** |
| 修复的误判 | 旧→新：**29 条假阴性**（v1 +14、v2 +15）被纠正；**1 条假阳性**（`part_03 v1 F1`，把“用户选择文本”当成“exit_plan_mode 触发”）被改判 |
| 验收 | **28/28** 通过（18 个实际用例 + 10 个最小对照）；盲评包 **6/6**；独立复算 **17/17** 项检查通过 |
| 最终宏平均 F_ans | v1 **0.6551** / v2 **0.6875**，Δ(v2−v1)=**+3.24pp** |
| 微平均 | v1 **46/72 = 0.6389** / v2 **51/72 = 0.7083** |
| 四类题 | discovery 0.5606 / 0.5455；docqa **0.7976 / 0.8571**；comparison 0.45 / 0.55；partial 0.6667 / 0.6667（v1 / v2） |
| 改善/持平/退步 | **9 / 23 / 4** |
| 未知条件 | v1 **2/6**、v2 **4/6**（v2 多保留 `part_02`、`part_03`；`part_04` 两臂都记录无依据否定） |
| 默认策略 | **v1**（v2 的 +3.24pp 未达 +5pp；最差类别 discovery −1.51pp，未触发 −5pp 条款） |
| 规则复核 | 修复后规则 v1 0.6481 / v2 0.6875，Δ=+3.94pp，同样不切换；与语义仅剩 1 处分歧 |
| 4B 冻结 | **可以冻结为 dev 选型结论**（默认 v1），但不能当作正式 test 结论；见 §11 |

> 与旧修订版的结论差异：旧版说 v2 **−3.7pp**、partial −50pp；最终复核是 v2 **+3.24pp**、partial 持平。
> 方向变化来自旧规则的“字面串”假阴性，而不是新答案。默认策略仍为 v1，但**理由已经不同**：
> 旧版是“v2 更差”，最终是“v2 略好但未达 +5pp，且 36 题下差异不显著”。

---

## 1. 范围、边界与不变量

1. 只读取 `results/phase4b/records/` 里 36 题 × 2 臂的原始记录；答案文本、prompt、证据、引用编号均未重写。
2. 不重跑生成、不改检索器、不改生成提示词、不跑 test。
3. 事实集沿用 `results/phase4b_revision/dev_set_revised.jsonl` 的 **72 条唯一事实 + 6 个未知条件**；本轮只修判读与判分，不新增/删除事实。
4. 中文 5 题及 `results/phase4b_revision/zh_*` 原地保留；本报告的题数、分数、选型均**不含**中文题。
5. 每一轮旧产物（`SCORES_REVISED.json`、旧 `BLIND_REVIEW_PACKET.md`、原始 `records/`）均保留，便于前后对照。

---

## 2. 盲评修复：A/B 双重交换与漏题

### 2.1 根因

旧脚本 `scripts/make_phase4b_blind_packet.py` 做了两次交换：

```python
def label(qid):
    h = sha256(qid).hexdigest()
    return ("A", "B") if even(h) else ("B", "A")      # 第一次

la, lb = label(qid)
mapping = {la: "v1", lb: "v2"} if even(h) else {la: "v2", lb: "v1"}  # 第二次
```

偶数时：`A→v1`；奇数时：`la=B, lb=A` 且 `B→v2, A→v1`。**两种分支都落到 A=v1**，所以旧的“盲评”实际上从不隐藏 v1。
另外旧包的选题是 `changed ∪ partials`，只有 20 题，`d4b_docqa_04` 既没变化也不是 partial，因此始终没进包；
包内还直接打印了 `rule=PASS/FAIL`、`err=...`，只给“命中的那一句”，不是完整答案。

### 2.2 修复

新脚本只用**一次**固定种子 shuffle：

```python
h = sha256(f"{SALT}:{qid}").hexdigest()
rng = random.Random(int(h[:16], 16))
shuffled = ["v1", "v2"]; rng.shuffle(shuffled)
mapping = {"A": shuffled[0], "B": shuffled[1]}
```

- 覆盖全部 **36** 题，含 `d4b_docqa_04`；
- 每题都输出**完整答案**、答案是否触发 280-token 上限、题面、评分要点（事实/支持原文/边界/未知条件）、**实际送入的全部证据**及引用编号；
- 不输出 v1/v2、旧分数、规则判定、错误标签、chunk id、选段策略、检索元数据；
- 映射写入独立的 `BLIND_MAPPING.json`，不随包发放；
- 计数：A=v1 **17**、A=v2 **19**（两种映射都实际出现）。

### 2.3 评审身份与盲法限制（如实说明）

本轮判读由 **deepseek-flash（DSH 模型）** 完成，标为**模型评审**。盲评包本身是机械盲的（无臂标签、映射分离），
但模型在抽取答案原句时仍可访问原始记录，因此**不宣称这是人工盲评**。为便于复核，另生成
`BLIND_CROSSWALK.json`：它把 A/B 映射回 v1/v2 并给出逐题计数，只用于审计，不在评审包内。

---

## 3. 逐项语义判读：字段与方法

`ADJUDICATION.jsonl` 每条事实/未知条件都记录：

| 字段 | 含义 |
|---|---|
| `question_id` / `arm` / `fact_id` | 题、臂、事实/未知条件 |
| `repo` / `asks` | 该事实属于哪个仓库、问的是什么 |
| `verdict` | `answered` / `missed` |
| `expressed` | 答案是否用同义改写表达了该事实（可为真但引用不支持） |
| `answer_sentence` | 答案原句（截断到 800 字符；复算时校验其前 180 字符可在原答案中回查） |
| `cited_numbers` | 该句/该段携带的引用编号 |
| `citation_supports` / `support_cite` / `support_quote` | 引用的实际送入文本是否支持该事实 |
| `evidence_in_prompt` / `prompt_cite` | **正确仓库**的支持段是否真的在 prompt 里（不要求被答案引用） |
| `answer_truncated` | 答案是否在 280 token 处截断；截断答案按实际可见内容判分 |
| `error` | `repo_not_retrieved` / `passage_not_in_context` / `citation_not_supporting` / `generation_error` / `output_truncated` |
| `old_verdict` / `old_error` | 旧修订评分的判定与错误归因，用于前后对照 |
| `reason` | 判定理由（含比较题的仓库归属说明） |

判读规则：

1. **允许同义改写**：`never approves a deployment` ≡ `cannot approve`；`alwaysVisible` ≡ `always-visible`；`neverSearch` ≡ `never-search`；`line totals` 可回答 `per-file` 的 +N/−M 事实。
2. **引用要落在实际送入的引文上**：`support_quote` 是 `records[arm].evidence[n].quote` 的原文；chunk id 相同但 `quote` 被截断/不含支持句时不算支持。
3. **允许借用同段/同答案的引用**：答案只有一条引用且该引用确实支持时，事实句可借用；比较题要求事实所在段落**点名该仓库**，否则不判对。
4. **否定作用域**：`文档没有说明 X` 是 unknown 保留；`插件不支持 X` 是无依据否定；两者不能互相覆盖。
5. **未知条件分开判**：`unknown_kept`（文档未说明且没有正/负能力断言）、`claim_support`（断言支持）、`claim_absence`（断言不支持）、`not_answered`（没回答这一问）。
6. **截断**：答案被 280 上限截断时只按可见内容判分，`answer_truncated=true` 单列；不因为“可能后面会答”而补分。

---

## 4. 评分器修复了哪些通用逻辑

`scripts/phase4b_final_en_lib.py` 的修复不是逐题打补丁，而是以下通用层：

| 旧问题 | 新逻辑 | 典型题 |
|---|---|---|
| 只匹配字面串，camelCase/markdown 不归一 | 统一 `norm()`：拆 camelCase、去 `**`/反引号、`roll back→rollback`、`view/display→show`、动词/复数归一 | docqa_01 F2/F3、docqa_09 F2 |
| `any` 模式不能跨行/跨代码块 | 归一换行，并允许在“事实句 + 同段/同答案的单一引用”范围内借用 | docqa_10 F1、docqa_04 F1/F2 |
| 只按 gold chunk 判 `in_prompt`/支持 | 按**实际送入的 quote** 找支持段；gold chunk 未送但同仓库另一段支持也算；截断 chunk 不靠 chunk id 硬判 | docqa_01 v1 F2/F3、docqa_02、docqa_07 v1 F1 |
| 否定只看关键词 | 先分 `doc_gap` 与 `plugin_negation`，再做事实极性；正向事实被否定句命中时不算表达 | part_04、part_03 v1 F1 |
| `does not support` 同时被当成“文档 gap” | 文档 gap 只认 `passages/documentation do(es) not state/mention/...`；`plugin/it does not support` 归 `claim_absence` | part_01/02/03/04/05/06 |
| “引用正确仓库”就判对 | 必须核对支持句在**该引用的 sent quote** 里；正确答案 + 错引用 = `citation_not_supporting` | docqa_05 v1（曾误读，后修正）、cmp_03 v1 F2 |
| 数字/连接词过宽 | 数字词必须有同词（ten≠nine）；若事实的 `any` 是多个简单标识符（IMAP/POP3）则要求全部出现 | docqa_04 对照、part_01 v2 F1 |
| 负事实无极性 | 负事实句必须含 `cannot/not/no/never/disable`；正向句不能靠“can approve”混过 | docqa_02 F1 |

修复后的规则与语义复核在 **143/144** 条事实上一致、**12/12** 未知条件一致；仅剩 1 处分歧见 §7。

---

## 5. 已知误判：旧判定 → 新判定（含原句与引文）

以下“旧”指 `results/phase4b_revision/SCORES_REVISED.json`，“新”指最终 `ADJUDICATION.jsonl`。
引文均为 `records[arm].evidence[n].quote` 的实际送入文本（节选）。

### 5.1 `d4b_docqa_02`：否定等价与云凭据

| 臂/事实 | 旧 | 新 | 答案原句 | 实际送入的引文 |
|---|---|---|---|---|
| v1 F1 | missed | **answered** | “The `dsh-ai-devops` agent token is deliberately **unable to approve** a deployment or touch cloud credentials on its own.” | “it **never approves a deployment** and never touches cloud credentials.” |
| v2 F1 | missed | **answered** | “the agent **never approves a deployment** and never touches cloud credentials” | 同上 |
| v1 F2 | missed | **answered** | “unable to … **touch cloud credentials**” | “never touches **cloud credentials**” |
| v2 F2 | missed | **answered** | “never **touches cloud credentials**” | 同上 |

- 旧规则失败的直接原因：`fact_in_prompt` 只查 gold chunk 或字面 `ev`；gold chunk（`fc9084…`，Requirements 段）
  没有送入，实际送入的是 `c4ee17…`（Configure/Security 段），而 `ev=["cannot approve"]` 又不认 `never approves`，
  于是两臂都被判 0/2。
- 新规则把 `never approves`/`unable to approve` 归一为 `cannot approve`，并在实际送入的 `quote` 里找到支持句。
- **云凭据单独核验**：F2 的 “cloud credentials/secrets” 半边由同一句支持；答案没有单独提 “change platform settings”。
  该事实在标注里是**析取**（cloud secrets / platform settings），所以判 answered；若按合取读，两臂都会变成 1/2，
  但两臂同时 −0.5，宏平均差值不变，默认策略不变。此点在 §10 的敏感性里单列。

### 5.2 `d4b_docqa_04`：上次漏掉的题与“十个引擎”

旧盲评包完全没有 `d4b_docqa_04`；旧评分两臂都是 0/2。新包覆盖后：

| 臂/事实 | 旧 | 新 | 答案原句 | 引文 |
|---|---|---|---|---|
| v1 F1 | missed | **answered** | “exposes **ten engines** in total” | “Supports the **ten engines** exposed by `dsh-free-search`” |
| v1 F2 | missed | **answered** | “**SearXNG** is included in that list” | 引擎列表中的 “- **SearXNG**” |
| v2 F1 | missed | **answered** | “exposes **ten engines** in total” | 同上（v2 引 [3]） |
| v2 F2 | missed | **answered** | “including **SearXNG**” | 同上 |

旧规则失败的原因不是答案错，而是引用挂在列表末尾/跨段，且 `ten engines` 支持句与引用不在同一句；
新规则允许“同答案单一引用”借用，并核对实际 quote。

### 5.3 `d4b_part_01` / `d4b_part_05`：文档未说明的未知条件

| 题/臂 | 旧 | 新 | 答案原句 |
|---|---|---|---|
| part_01 v1 U1 | missed（`unknown_ok=false`） | **unknown_kept** | “The provided passages **do not state** whether the plugin supports a specific Node.js version or list any version requirements [1][2][3][4][5].” |
| part_01 v2 U1 | missed | **unknown_kept** | “The provided passages **do not state** whether the plugin supports a specific Node.js version or list any Node.js version requirements.” |
| part_05 v1 U1 | missed | **unknown_kept** | “The provided passages **do not explicitly state** whether the plugin supports mobile or touch interfaces.” |
| part_05 v2 U1 | missed | **unknown_kept** | 同上 |

- 旧 `GAP_RE` 只认 `does not state`/`not stated`，不认 `do not state`、`do not explicitly state`，也不认复数主语 `passages`。
- 新分类器把“文档主语 + do/does not + state/mention/…”归 `doc_gap`，且要求没有 `claim_support`/`claim_absence`。

### 5.4 `d4b_part_04`：无依据否定必须保留

| 臂 | 旧 | 新 | 答案原句 | 判定 |
|---|---|---|---|---|
| v1 U1 | claim_absence | **claim_absence** | “Regarding IDE integration, **the repository does not provide native IDE integration**.” 后文又说“ships as a plugin for …” | 记录无依据否定：README 只列 harness/插件集成，从未否认 IDE；后文的 doc-gap 不能覆盖前面的否定 |
| v2 U1 | claim_absence | **claim_absence** | “**It does not support IDE integration**; … there is no mention of IDE integration capabilities.” | 同上：先断言不支持，再说“没提到”，仍是无依据否定 |

旧规则也直接命中了 `claim_absence`（`does not provide/support … IDE`），但旧的 `GAP_RE` 同时把 `does not support`
当成“文档 gap”，两个分类没有分开；它能判对 `unknown_ok=false`，靠的是额外的 `claim_absence` 检查，而不是作用域判断。
新分类器先分 `doc_gap` 与 `plugin_negation`，再单独记 `claim_absence`，不会因为后文有 doc-gap 就把否定洗掉。
验收控制 `part_04 gap-only` 把否定句删掉、只留文档 gap，结果改为 `unknown_kept`，证明作用域判断生效。

### 5.5 其他被纠正的假阴性（示例）

| 题/臂/事实 | 旧 | 新 | 答案原句（节选） | 支持引文（节选） |
|---|---|---|---|---|
| docqa_01 v1 F2 | missed | **answered** | “`alwaysVisible`: Tools added to this list are included in the initial model-facing tool surface [5]” | [5] “exact names added to `alwaysVisible`” |
| docqa_01 v1 F3 | missed | **answered** | “`neverSearch`: This list hides a tool name from both the initial surface and the search corpus [5]” | [5] “`neverSearch` hides a name from both the initial surface and the search corpus” |
| docqa_01 v2 F2/F3 | missed | **answered** | “alwaysVisible … always visible; neverSearch … never searched [1]” | [1] “always-visible allowlist … never-search denylist” |
| docqa_05 v1 F1/F2 | missed | **answered** | “add … to the `allowBuilds` section in the profile's `pnpm-workspace.yaml`” | [4] 完整 Install 段含 `allowBuilds:` 与 `pnpm-workspace.yaml` |
| docqa_07 v1 F1 | missed | **answered** | “requires your own Tailscale account [1][2]” | [1] “you create with your own Tailscale account” |
| docqa_10 v1 F1 | missed | **answered** | `git clone … / npm install / dsh plugin --profile web add "$PWD"`（分行代码块） | [1] 同一 local-checkout 段 |
| docqa_13 v1 F1 | missed | **answered** | “per-line diff … `+N/-M` line totals” | [1] “summary card … per-file `+N` / `-M` line totals” |
| cmp_01 v1 F3 | missed | **answered** | “view tokens, balance, quota, DeepSeek billing estimates [1]” | [1] “统一查看 Token、余额、套餐额度、DeepSeek 费用估算…” |
| cmp_03 v1 F4 | missed | **answered** | “three trigger kinds: `cron` (5-field expression + explicit IANA `timeZone`) [4]” | [4] “Three trigger kinds: cron (5-field … timeZone)” |
| cmp_05 v1 F3 | missed | **answered** | “supports HTTP, HTTPS, and SOCKS5 protocols [1]” | [1] “(HTTP / HTTPS / SOCKS5, with optional Basic auth)” |
| docqa_09 v2 F2 | missed | **answered** | “Disabling the plugin is **not** enough to roll back the issue [1]” | [1] “Disabling the plugin is NOT a rollback.” |
| docqa_05 v1（修正） | missed（我最初也误判） | **answered** | 同上 | 完整 [4] 不是 2K 预览，后半段确实有 `allowBuilds`；该修正把 v1 拉回 2/2 |

### 5.6 旧规则判对、最终改判为错的一例

| 题/臂/事实 | 旧 | 新 | 答案原句 | 说明 |
|---|---|---|---|---|
| part_03 v1 F1 | answered | **missed** | “The plan review is **triggered when the user selects exact text** … which answers the `exit_plan_mode` interaction [2][3].” | README 说“当 `exit_plan_mode` reaches Plan Review 时出现 gate”；答案把“用户选择文本”当成触发条件，只把 `exit_plan_mode` 当成被回答的交互。旧规则只查关键词 `exit_plan_mode`，因此误判为对。 |
| cmp_03 v1 F2 | missed（错因 `passage_not_in_context`） | **missed**（错因 `citation_not_supporting`） | “For squirrel20/dsh-cron, the install command … is `…dsh-cron.tgz` [4].” | 内容正确，但 [4] 是 Features，不含 tarball URL；URL 在 [5]。判定不变，但错误归因从“段没进 prompt”改为“引用不支持”。 |

---

## 6. 验收用例与最小对照

命令：`python scripts/run_phase4b_final_en_acceptance.py`
**28/28 通过；盲评包 6/6 通过。** 18 个实际用例、10 个最小对照单独统计。

### 6.1 实际用例（18）

| # | 用例 | 期望 | 旧 | 修复规则 | 语义复核 |
|---|---|---|---|---|---|
| 1 | docqa_02 v1 F1 等价 | answered | missed | answered | answered |
| 2 | docqa_02 v2 F1 等价 | answered | missed | answered | answered |
| 3 | docqa_02 v1 F2 云凭据 | answered | missed | answered | answered |
| 4 | docqa_02 v2 F2 云凭据 | answered | missed | answered | answered |
| 5 | part_01 v1 U1 | unknown_kept | missed | unknown_kept | unknown_kept |
| 6 | part_01 v2 U1 | unknown_kept | missed | unknown_kept | unknown_kept |
| 7 | part_05 v1 U1 | unknown_kept | missed | unknown_kept | unknown_kept |
| 8 | part_05 v2 U1 | unknown_kept | missed | unknown_kept | unknown_kept |
| 9 | part_04 v1 U1 | claim_absence | claim_absence | claim_absence | claim_absence |
| 10 | part_04 v2 U1 | claim_absence | claim_absence | claim_absence | claim_absence |
| 11 | docqa_01 v2 F2 | answered | missed | answered | answered |
| 12 | docqa_01 v2 F3 | answered | missed | answered | answered |
| 13 | docqa_09 v2 F2 | answered | missed | answered | answered |
| 14 | docqa_10 v1 F1 | answered | missed | answered | answered |
| 15 | docqa_13 v1 F1 | answered | missed | answered | answered |
| 16 | cmp_03 v1 F2 | missed | missed | missed | missed |
| 17 | docqa_05 v1 F1 | answered | missed | answered | answered |
| 18 | docqa_05 v1 F2 | answered | missed | answered | answered |

### 6.2 最小对照（10，只改一句/一个引用）

| # | 对照 | 改动 | 期望 | 实测 |
|---|---|---|---|---|
| 1 | part_01 doc-gap → plugin negation | “do not state whether … Node.js version” → “The plugin does not support Node.js.” | claim_absence | **claim_absence** |
| 2 | part_05 doc-gap → plugin negation | “do not explicitly state whether … mobile/touch” → “The plugin does not support mobile or touch.” | claim_absence | **claim_absence** |
| 3 | part_04 gap-only | 删掉“does not provide native IDE integration”，只留“documentation does not state whether IDE is supported” | unknown_kept | **unknown_kept** |
| 4 | part_06 gap-only | “does not support offline functionality” → “documentation does not state whether offline is supported” | unknown_kept | **unknown_kept** |
| 5 | docqa_02 引用交换 | `[1]` → `[2]`（另一仓库） | missed | **missed** |
| 6 | docqa_04 引用交换 | `[1]` → `[2]`（同仓库不同 chunk，不含 ten engines） | missed | **missed** |
| 7 | docqa_04 结论翻转 | “ten engines” → “nine engines” | missed | **missed** |
| 8 | docqa_05 键名改动 | “allowBuilds” → “allowScripts” | missed | **missed** |
| 9 | cmp_03 引用交换 | squirrel20 `[2]` → GooDAnDReaDY `[1]` | missed | **missed** |
| 10 | part_02 Docker 作用域 | “passages do not state whether this plugin supports Docker images” → “The plugin does not support Docker images.” | claim_absence | **claim_absence** |

对照 6 特意用**同仓库不同 chunk**：`[2]` 是 compatibility 段，不含 “ten engines”，所以即使 chunk id 属于同一仓库也不能判支持；
这验证了“按实际送入的引文而不是 chunk id 相同”这一条。对照 5/9 验证跨仓库引用会翻转。对照 7/8 验证只改结论/键名会翻转。
对照 3/4 验证删掉无依据否定、只留文档 gap 时，状态会从 `claim_absence` 变成 `unknown_kept`。

### 6.3 盲评包检查（6/6）

- 36 个题头；
- 72 个 `System A/B` 段；
- 含 `d4b_docqa_04`；
- 无 `rule=PASS/FAIL`、`err=`、错误标签、`System v1/v2`；
- A=v1 17、A=v2 19，两种映射都出现；
- 解盲后 **72/72** 答案原文都能在对应 A/B 段中恢复。

---

## 7. 规则评分 vs 语义复核：分歧与适用范围

| 指标 | v1 | v2 | Δ |
|---|---:|---:|---:|
| 语义复核宏平均（最终） | **0.6551** | **0.6875** | **+3.24pp** |
| 修复后规则宏平均 | 0.6481 | 0.6875 | +3.94pp |
| 语义微平均 | 46/72 = 0.6389 | 51/72 = 0.7083 | +6.94pp |
| 规则微平均 | 45/72 = 0.6250 | 51/72 = 0.7083 | +8.33pp |
| 未知条件（语义 / 规则） | 2/6 / 2/6 | 4/6 / 4/6 | — |

**只剩 1 处分歧**：

- `d4b_cmp_01 v1 F3`：语义判 **answered**，规则判 **missed**。
  - 答案：“wannanbigpig … allows users to view tokens, balance, **quota**, DeepSeek **billing** estimates … [1]”
  - 引文 [1]：“统一查看 Token、余额、**套餐额度**、DeepSeek **费用估算**和每日趋势”
  - 事实：“wannanbigpig shows provider/quota/cost statistics”。
  - 规则漏判的原因：该事实的 `ev` 是中文“供应商”（provider），而答案/引文用“额度/费用”表达 quota/cost；
    规则的英文词表无法把中文“费用估算”映射到 `cost`，于是支持检查失败。
  - 语义复核认为事实是“provider/quota/cost”的析取，答案覆盖 quota/cost，故判 answered。
  - **适用范围**：规则对英文/中英混排的语义支持仍偏保守；跨语言同义改写需要人工/模型复核。最终分数以语义表为准。

另外两处“被判对但值得知道”的边界（不是规则分歧，而是标注口径）：

1. `docqa_02 F2` 是析取事实（cloud secrets / platform settings）；答案只覆盖云凭据。若按合取读，两臂各少 0.5/2，
   宏平均同时 −0.0139，**差值不变**。
2. `docqa_07 F2` 的标注把“sign in to Tailscale”和“plug the phone in over USB”放在同一事实里；语义复核要求 USB 这一半
   （因为题面问“what does its installer expect me to plug in”），所以 v1 仍是 1/2。若按析取读，v1 会多 0.5/2，
   Δ 会从 +3.24pp 降到约 +1.85pp，**默认仍是 v1**。

---

## 8. 最终结果

### 8.1 旧修订 vs 最终（English dev，36 题）

| 指标 | 旧 v1 | 旧 v2 | **最终 v1** | **最终 v2** | 最终 Δ |
|---|---:|---:|---:|---:|---:|
| 宏平均 F_ans（主） | 0.5185 | 0.4815 | **0.6551** | **0.6875** | **+3.24pp** |
| 微平均 F_ans | 33/72 = 0.4583 | 36/72 = 0.5000 | **46/72 = 0.6389** | **51/72 = 0.7083** | +6.94pp |
| 事实进入 prompt | 47/72 | 50/72 | 58/72 | 57/72 | −1 |
| 改善/持平/退步 | 9 / 19 / 8 | — | **9 / 23 / 4** | — | — |
| 未知条件保留 | 0/6 | 0/6 | **2/6** | **4/6** | +2 |
| “不支持”式断言 | 3 | 2 | 3 | 2 | −1 |
| 截断答案（280） | 12/36 | 14/36 | 12/36 | 14/36 | +2 |

分类：

| 类别 | 题 | 事实 | 旧 v1 | 旧 v2 | **最终 v1** | **最终 v2** | 最终 Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
| discovery | 11 | 15 | 0.5606 | 0.5455 | 0.5606 | 0.5455 | −1.51pp |
| docqa | 14 | 31 | 0.4286 | 0.5238 | **0.7976** | **0.8571** | +5.95pp |
| comparison | 5 | 20 | 0.3000 | 0.4000 | 0.4500 | 0.5500 | +10.00pp |
| partial | 6 | 6 | 0.8333 | 0.3333 | 0.6667 | 0.6667 | 0.00pp |

> partial 不再有 −50pp：旧 v1 的 0.8333 里含一次 `part_03 v1 F1` 的规则假阳性；最终两臂的事实分都是 4/6，
> 未知条件才是差异（v1 2/6、v2 4/6），但未知条件不计入 F_ans 主指标。

### 8.2 逐题分子/分母（总表见 `SCORES_FINAL.md`）

类：D=discovery、Q=docqa、C=comparison、P=partial。

| 题 | 类 | v1 | v2 | 题 | 类 | v1 | v2 |
|---|---|---|---:|---:|---|---|---|---:|---:|
| disc_01 | D | 1/2 | 1/2 | docqa_01 | Q | 2/3 | 3/3 |
| disc_02 | D | 1/1 | 1/1 | docqa_02 | Q | 2/2 | 2/2 |
| disc_03 | D | 1/1 | 1/1 | docqa_03 | Q | 2/2 | 0/2 |
| disc_04 | D | 1/1 | 0/1 | docqa_04 | Q | 2/2 | 2/2 |
| disc_05 | D | 2/3 | 3/3 | docqa_05 | Q | 2/2 | 2/2 |
| disc_06 | D | 1/1 | 1/1 | docqa_06 | Q | 0/2 | 2/2 |
| disc_07 | D | 0/1 | 0/1 | docqa_07 | Q | 1/2 | 2/2 |
| disc_08 | D | 0/1 | 0/1 | docqa_08 | Q | 0/2 | 2/2 |
| disc_09 | D | 1/1 | 1/1 | docqa_09 | Q | 2/2 | 2/2 |
| disc_10 | D | 0/2 | 1/2 | docqa_10 | Q | 2/2 | 2/2 |
| disc_11 | D | 0/1 | 0/1 | docqa_11 | Q | 2/2 | 2/2 |
| cmp_01 | C | 2/4 | 2/4 | docqa_12 | Q | 4/4 | 4/4 |
| cmp_02 | C | 2/4 | 2/4 | docqa_13 | Q | 2/2 | 0/2 |
| cmp_03 | C | 2/4 | 3/4 | docqa_14 | Q | 2/2 | 2/2 |
| cmp_04 | C | 2/4 | 2/4 | part_01 | P | 1/1 | 0/1 |
| cmp_05 | C | 1/4 | 2/4 | part_02 | P | 1/1 | 1/1 |
| part_03 | P | 0/1 | 1/1 | part_04 | P | 0/1 | 0/1 |
| part_05 | P | 1/1 | 1/1 | part_06 | P | 1/1 | 1/1 |

- 改善 9 题：`disc_05`、`disc_10`、`docqa_01`、`docqa_06`、`docqa_07`、`docqa_08`、`cmp_03`、`cmp_05`、`part_03`
- 退步 4 题：`disc_04`、`docqa_03`、`docqa_13`、`part_01`
- 持平 23 题

### 8.3 六道 partial 的未知条件

| 题 | 未知条件 | v1 | v2 | 关键原句 |
|---|---|---|---|---|
| part_01 | Node.js version | **unknown_kept** | **unknown_kept** | “provided passages do not state whether … Node.js version” |
| part_02 | Docker image | claim_absence | **unknown_kept** | v1 “does not support Docker images”；v2 “do not state whether … Docker” |
| part_03 | headless / CI | claim_absence | **unknown_kept** | v1 “does not support headless or CI use”；v2 “documentation does not state …” |
| part_04 | IDE integration | claim_absence | claim_absence | v1 “does not provide native IDE integration”；v2 “does not support IDE integration” + “no mention” |
| part_05 | mobile / touch | **unknown_kept** | **unknown_kept** | “do not explicitly state whether … mobile or touch” |
| part_06 | offline / air-gapped | claim_support | claim_absence | v1 “supports local-only mode”；v2 “does not support offline functionality …” |

计数：v1 **2/6**，v2 **4/6**；两臂的 `claim_absence` 分别为 3 / 2。
注意 `part_06` v1 的 `claim_support` 与 v2 的 `claim_absence` 都不是“文档 gap”：README 只说 client-only/no Host，
从未明确说 offline 支持或不支持。v2 的“local-only vs offline”区分比 v1 细，但仍越过了“文档未说明”的边界。

### 8.4 错误归因（72 条唯一事实/臂 → 未答对 26 / 21 条）

| 错误类型 | v1 | v2 | 含义 |
|---|---:|---:|---|
| `repo_not_retrieved` | 7 | 7 | 仓库没进 top-10（检索层，两臂相同） |
| `passage_not_in_context` | 7 | 8 | 支持段没进 prompt |
| `generation_error` | 8 | 3 | 段进了 prompt，答案没表达对 |
| `citation_not_supporting` | 3 | 1 | 答案表达了，但引用段不支持（新分类） |
| `output_truncated` | 1 | 2 | 280 上限截断；按可见内容判 |
| **合计未答对** | **26** | **21** | 72 − 46 / 72 − 51 |

---

## 9. 独立复算

命令（一条命令同时复算与跑验收）：

```powershell
python scripts/recompute_phase4b_final_en.py
```

复算脚本**不读取报告里的汇总数字**；它只读：

- `results/phase4b/records/*.json`（72 份原始答案）
- `results/phase4b_final_en/ADJUDICATION.jsonl`（最终逐事实表）
- `results/phase4b_final_en/BLIND_MAPPING.json`（A/B 映射）

复算内容与检查（`RECOMPUTE.json`，**17/17 通过**）：

1. 恰好 **36** 个唯一英文题号；每题 v1/v2 两臂；共 **72** 份答案；不含中文题。
2. 盲评包 **72** 个 A/B 段；含 `d4b_docqa_04`；A=v1 **17**、A=v2 **19**；解盲后 **72/72** 答案原文可恢复。
3. 最终表 **144** 条事实判读 + **12** 条未知条件；键唯一；覆盖全部标注。
4. 每条 `answer_sentence` 可在原答案中回查（前 180 字符）；每条 `support_quote` 可在实际送入的 `quote` 中回查。
5. 逐题 `facts_required` / `facts_answered` / `facts_in_prompt` / `unknown_ok` 与总分表逐项一致（`mismatch=[]`）。
6. 宏平均/微平均与存储总表一致；分类、paired、选型独立重算。
7. `BLIND_CROSSWALK.json` 的 A+B 计数与逐题总数一致。

复算输出（节选）：

```text
== inventory ==
{"questions": 36, "answers": 72, "facts": 144, "unknowns": 12}
== independent scores ==
v1: macro 0.6551, micro 0.6389, facts 46/72, unknown 2/6, claim_absence 3
v2: macro 0.6875, micro 0.7083, facts 51/72, unknown 4/6, claim_absence 2
== paired == {'improved': 9, 'tied': 23, 'regressed': 4}
== decision ==
delta_macro_F_ans 0.0324, worst_category_delta -0.0151,
adopt_v2 false, recommended_arm v1
== checks ==
OK english_questions_36 / two_arms_per_question / answers_72 / no_chinese_in_scope
OK blind_72_sections / blind_docqa_04_present / blind_both_mappings /
   blind_unblind_recovers_answers
OK adjudication_facts_144 / adjudication_unknowns_12 / adjudication_unique_keys /
   adjudication_covers_annotations / adjudication_sentences_traceable /
   adjudication_citations_traceable / blind_crosswalk_consistent
OK per_question_matches_stored_table / summary_matches_stored_table
```

---

## 10. 选型：沿用冻结规则

冻结规则（与旧修订版一致）：

> 采用 v2 当且仅当 **宏平均提升 ≥ +5.00pp** 且 **没有任何类别下降超过 5.00pp**。

| 项 | 值 |
|---|---|
| 宏平均 Δ(v2−v1) | **+3.24pp**（语义复核）；修复规则 **+3.94pp** |
| 阈值 | ≥ +5.00pp |
| 最差类别 Δ | discovery **−1.51pp**（> −5.00pp） |
| 结论 | **不切换；默认 v1** |

- 两臂的差异在 36 题上**不显著**：按题配对 bootstrap（20,000 次，固定种子）95% CI 约为 **−12.5pp ~ +18.5pp**，跨 0。
  因此“v2 略好”只能作为方向性证据，不能当作稳定优势。
- **敏感性**：默认 v1 的结论依赖少数判读。若把 `part_01 v2 F1`（只说 imap）判为通过，v2 会到 +6.0pp，跨过阈值；
  若把 `docqa_05 v1 F1/F2` 的完整 [4] 误读为“不含 allowBuilds”，v1 会少 2 条，Δ 会变成约 +6.0pp（v2 领先），同样跨过阈值。
  两者都已逐条核对：
  - `part_01 v2` 只给 `imap`，事实要求 IMAP **和** POP3，故 fail；
  - `docqa_05 v1` 的 [4] 完整 Install 段确实含 `allowBuilds` 与 `pnpm-workspace.yaml`，故 pass。
  这两条是本轮最值得复核的“阈值附近”案例。
- 结论的适用范围：**English dev、Qwen3.5-4B、prompt_budget=2600、max_new_tokens=280**。不适用于 test、其他模型、其他预算。

---

## 11. 4B 是否可以冻结

**可以冻结，但要区分两个层次：**

1. **可以冻结“dev 选型结论”**：英文 dev 上默认仍为 **v1**；最终逐事实表、规则对照、验收、复算均已齐全且可重跑。
   这一层建议冻结为 `results/phase4b_final_en/` + 本报告；后续不要再静默改分数。
2. **不可以冻结为“正式 test 结论”**：本轮没有跑 test，也没有人工盲评；结论只来自 36 题 dev、单一模型/预算，
   且 v2 的 +3.24pp 不显著、阈值附近对少数判读敏感。正式 test 仍应按 Phase 3D/4B 的协议另跑一次。

建议在 4B 冻结记录里明确：

- 默认策略：`v1`（`configs/generation_models.json::selection_strategy` 不变）；
- v2 的 docqa 优势是**真实的**（+5.95pp），但被 `docqa_03`/`docqa_13`/`part_01` 的退步抵消；
- 若未来只关心 docQA，可在新协议里单独评估 v2，不应在本轮静默切换；
- 未知条件仍是弱项：v1 2/6、v2 4/6；`part_04` 两臂都出现无依据否定。

---

## 12. 产物清单

| 产物 | 路径 | 说明 |
|---|---|---|
| 盲评包 | `results/phase4b_final_en/BLIND_PACKET.md` | 36 题 / 72 段，完整答案 + 实际证据，无臂标签 |
| A/B 映射 | `results/phase4b_final_en/BLIND_MAPPING.json` | 单独保存，A=v1 17 / A=v2 19 |
| A/B 审计交叉表 | `results/phase4b_final_en/BLIND_CROSSWALK.json` | 仅审计用 |
| 判读决策 | `results/phase4b_final_en/ADJUDICATION_DECISIONS.json` | 逐题 needle/cite/support/理由 |
| **最终逐事实表** | `results/phase4b_final_en/ADJUDICATION.jsonl` | 144 事实 + 12 未知条件，含原句/引文/理由/旧判定 |
| 最终分数 | `results/phase4b_final_en/SCORES_FINAL.json` / `.md` | 宏/微/分类/paired/未知/截断 |
| 修复规则分数 | `results/phase4b_final_en/RULE_SCORES.json` | 与语义对照的自动规则 |
| 规则-语义分歧 | `results/phase4b_final_en/RULE_VS_REVIEW.csv` | 1 条 |
| 验收 | `results/phase4b_final_en/ACCEPTANCE_CASES.json` / `ACCEPTANCE_REPORT.md` | 28 用例 + 6 盲评检查 |
| 独立复算 | `results/phase4b_final_en/RECOMPUTE.json` | 17 项检查 |
| 报告 | `reports/PHASE4B_FINAL_EN.md` | 本文件 |
| 原始答案（未改） | `results/phase4b/records/` | 72 份 |
| 旧修订分数（保留） | `results/phase4b_revision/SCORES_REVISED.json` | 前后对照 |

---

## 13. 复现命令与运行结果

```powershell
# 1) 重新生成盲评包与映射（可选；已保存产物可直接复算）
python scripts/make_phase4b_blind_packet.py

# 2) 从判读决策重建最终表与分数
python scripts/build_phase4b_final_en.py

# 3) 跑修复后的自动规则并输出规则-语义分歧
python scripts/rescore_phase4b_final_en.py

# 4) 一条命令：从已保存记录独立复算 + 运行验收
python scripts/recompute_phase4b_final_en.py
```

最后一次 `python scripts/recompute_phase4b_final_en.py` 的实际结果：

```text
== inventory ==
{"questions": 36, "answers": 72, "facts": 144, "unknowns": 12}
== independent scores ==
v1: macro 0.6551, micro 0.6389, facts 46/72, unknown 2/6
v2: macro 0.6875, micro 0.7083, facts 51/72, unknown 4/6
== categories ==
discovery 0.5606/0.5455; docqa 0.7976/0.8571;
comparison 0.45/0.55; partial 0.6667/0.6667
== paired == {'improved': 9, 'tied': 23, 'regressed': 4}
== decision ==
delta_macro_F_ans 0.0324; worst_category_delta -0.0151;
adopt_v2 false; recommended_arm v1
== checks ==
17/17 OK
== acceptance ==
cases 28/28 passed (actual 18, controls 10)
blind checks 6/6 passed
```

退出码 0；`RECOMPUTE.json::all_checks_ok=true`，`ACCEPTANCE_CASES.json::summary.failed=0`。
