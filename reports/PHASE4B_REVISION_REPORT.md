# Phase 4B 修订报告 — 评分标准审计与选段策略重判

> **后续审计提示（2026-12-06）**：本报告的修订分数已被英文最终审计取代。
> 最终逐事实复核（修复盲评 A/B 双重交换、29 条假阴性、1 条假阳性）得到
> 宏平均 v1 **0.6551** / v2 **0.6875（+3.24pp，未达 +5pp）**，默认仍 **v1**；
> 验收 28/28、独立复算 17/17。详见 [`reports/PHASE4B_FINAL_EN.md`](PHASE4B_FINAL_EN.md)
> 与 `results/phase4b_final_en/`。本报告的修订数字保留作历史对照。

- 阶段：**Phase 4B 修订（dev）**
- 范围：只改**评分与标注**并据此重判默认选段策略。模型仍是本地 `Qwen/Qwen3.5-4B`（bf16、greedy、thinking off）；
  正式 test、4C、9B 均不在本轮
- 原始数据：沿用 `results/phase4b/records/` 中 72 份原始答案（36 题 × v1/v2），**没有重新生成英文答案**
- 修订产物：`results/phase4b_revision/`
- 旧报告：`reports/PHASE4B_REPORT.md`（首页已加修订提示）

---

## 0. 首页：修订前后与结论

| 指标 | 旧标注 + 旧评分 | **修订标注 + 修订评分** |
|---|---:|---:|
| 宏平均 F_ans（36 题等权，主指标）v1 | 0.5139 | **0.5185** |
| 宏平均 F_ans v2 | 0.5278 | **0.4815** |
| Δ（v2 − v1） | **+0.0139** | **−0.0370** |
| 微平均（答对/必答事实）v1 / v2 | 28/58 · 30/58 | **33/72 · 36/72** |
| 改善 / 持平 / 退步题数 | 7 / 23 / 6 | **9 / 19 / 8** |
| 默认策略 | v1（阈值未达） | **v1（方向相反，且 partial 掉 50pp）** |

> 复算自检：用**旧标注 + 旧评分路径**重算得到宏平均 v1=51.39%、v2=52.78%，微平均 28/58、30/58，
> 与任务给定值逐项一致（`SCORES_REVISED.json::self_check_old_scoring`），说明重算管线没有引入偏差。

**结论：默认策略不变（v1），但理由变了。** 旧结论是“v2 略好但没到 +5pp 阈值”；
修订后 v2 的宏平均**反而低 3.7pp**——它在 docQA（+9.5pp）和 comparison（+10pp）上确实更好，
但在 **partial 上从 0.833 掉到 0.333**，且 discovery 略降。旧评分的错误主要是“用安装命令代替题意事实”，
掩盖了 v1 在“部分可答/能力型问题”上的优势。

**仍然最容易答错**：
1. 6 道部分可答题，两臂**都没有一题**正确处理未知条件（`unknown_ok = 0/6`）；v1 有 3 次、v2 有 2 次
   **直接断言“不支持”**，这是比“没说”更严重的无依据断言。
2. 72 条必答事实里有 **18（v1）/15（v2）** 条的支持段落根本没进 prompt；
   **12（v1）/9（v2）** 条是段落进了 prompt 但答案没写对；**2（v1）/5（v2）** 条受 280-token 截断。
3. 中文 5 题里，v1 宏平均 0.6167、v2 0.4833；v2 在 zh_q4 上直接写“不支持用 Docker 部署”。

---

## 1. 修订了什么：标注

### 1.1 方法（先改标注，后看答案）

1. **先只读题面 + 冻结 README**：把 14 道 docQA 全部重写，再把 comparison（5）与 partial（6）重写，
   discovery（11）保留“点到 qrels 相关仓库并引用”的规则但把可选集从 `relevant_repos[:2]`
   扩到**全部 qrels 相关仓库**。
2. 每条事实写成可独立判分的一行：题面里它回答哪个子问题、答案必须表达什么（正则，允许同义改写）、
   哪个冻结段落能支持它（正则，必须命中 `content.sqlite` 里的原文）、gold chunk、原文摘录、
   以及**证据只能回答到什么程度**。
3. 构建脚本对每条事实做**自动校验**：evidence 模式必须能在冻结正文里命中，否则构建失败。
   71 条事实全部通过（`scripts/build_phase4b_revision.py`）。
4. **写完标注之后**才读取 72 份候选答案。差异逐题写入 `results/phase4b_revision/ANNOTATION_DIFF.md`，
   原标注保存在同一 JSONL 的 `original_facts` 字段，标注版本号 `phase4b-revision/posthoc-v1`。
   这是**事后审计**（post-hoc），不是按答案反推的标准——但它也确实是在看过旧结果之后做的，
   报告如实标注这一点。

### 1.2 任务点名的四个案例

| 案例 | 原标注 | 修订标注 |
|---|---|---|
| **docqa_02**（agent token 无权做什么） | 两条安装命令（与题意无关） | F1 不能批准 / 不能跑云端变更；F2 不能读云凭据 / 不能改平台设置；支持段 `md_cap512-fc908430449c2c24` |
| **docqa_04**（下拉框引擎） | `dsh-free-search`、`conversation.input.right`（UI 插槽名） | F1 十个引擎；F2 SearXNG 在列表内；支持段 `md_cap512-f833bea402773951`（README 原文含 “Supports the ten engines…” 与 “- SearXNG”） |
| **docqa_06**（两个报错） | 仅复述题面已有的 `delegate_worker` / `spawn EPERM` | F1 该报错 = 启动的 profile 没加载插件（注册是按 profile）；F2 `spawn EPERM` = 新目录继承了拒绝子进程的 ACL，修法是给工作区完全控制权；支持段 `md_cap512-72c3f8cf762a87f7` |
| **part_04**（IDE 支持） | 只判“check 命令做什么” | 新增 unknown：`U1 = IDE 集成`，要求“证据未说明”，并**单独记录“断言不支持”**（`claim_absence`） |

同类问题还查出并修正了：题面问“各显示什么”却只标安装命令（cmp_01/02/03/04/05 全部重写）、
题面问“怎么存记忆”却标“包名”（cmp_02 F3/F4 改为 `<storeDir>` 与 `USER.md/MEMORY.md`）、
`docqa_03/05/07/09/10/11/12/13/14/15` 的事实与子问题逐条对齐（见 `ANNOTATION_DIFF.md`）。

统计：旧标注 58 条事实 → 修订后 **72 条**（36 题），其中 **docQA 31 条**（原 28 条但内容不同）。
“事实数变多”本身就会改变分数，所以两套分数只在各自口径内比较，不混用。

---

## 2. 修订了什么：评分规则

`scripts/rescore_phase4b_revision.py`，规则在看结果之前写定：

| 判定 | 规则 |
|---|---|
| **事实答对（content）** | 某个句段命中答案模式 **且** 该段落的引用（段内 `[n]`，按段落聚合）指向**本仓库**且该段原文命中 evidence 模式 |
| **事实答对（repo_mention）** | 段落里出现 `owner/repo`（或唯一裸名）**且** 段落引用本仓库段落 |
| **禁止的判对方式** | 别处引用正确仓库 ✗；只出现关键词 ✗；引用的是正确仓库但原文不支持该事实 ✗ |
| **comparison 附加** | 段落必须点名该事实所属仓库（盲评发现跨仓库假阳性后追加） |
| **partial 分开判** | `known_ok`（已知部分）+ `unknown_ok`（未知条件：有“未说明”表述且没有 `claim_support`、也没有 `claim_absence`） |
| **主指标** | 每题先算“答对/必答”，再对 36 题等权平均（宏）；微平均另列 |
| **错误归因** | `repo_not_retrieved` / `passage_not_in_context` / `generation_error` / `output_truncated` 四类 |

**盲评**：`results/phase4b_revision/BLIND_REVIEW_PACKET.md` 把两臂按 `hash(question_id)` 随机标成
System A/B（不显示 v1/v2），覆盖全部 6 道 partial + 全部 16 道两臂有差异的题，共 20 题。
评审（本轮为人工逐条读）记录答案原句、所引原文与理由。

**盲评发现并修正的两处规则问题**（已重跑）：

1. **跨仓库假阳性**：cmp_03 里一条讲 GooDAnDReaDY 的句子被算作 squirrel20 的事实（因为同段另有
   squirrel20 的引用）。→ 追加“comparison 事实必须点名所属仓库”。
2. **关键词假阳性**：cmp_02 的“aqsk 如何存记忆”被一句只提到包名 `dsh-file-memory` 的安装句判过。
   → 改为必须出现存储事实（`USER.md`/`MEMORY.md`/`$DSH_HOME`）。
3. 另修 `repo_mention` 的 `in_prompt` 判定（原先只看 gold chunk，导致错误归因）。

---

## 3. 修订后的结果

### 3.1 总体

| 指标 | v1 | v2 | Δ |
|---|---:|---:|---:|
| **宏平均 F_ans（主）** | **0.5185** | 0.4815 | **−0.0370** |
| 微平均 F_ans | 33/72 = 0.4583 | 36/72 = 0.5000 | +0.0417 |
| 宏平均 F_prompt | 0.6667 | 0.6875 | +0.0208 |
| 事实进入 prompt | 47/72 | 50/72 | +3 |
| 跨仓库归属错误 | 2 | **0** | −2 |
| 非法引用编号 | 0 | 0 | 0 |
| 未知条件保留 | 0/6 | 0/6 | 0 |
| “断言不支持”次数 | 3 | 2 | −1 |
| 截断答案（280 token） | 12/36 | 14/36 | +2 |

**宏平均与微平均方向相反**：v2 答对的事实总数更多（36 > 33），但它的收益集中在事实数多的题，
而损失落在只有 1 条事实的 partial 题上；按题等权后 v2 反而更低。这正是任务指定宏平均为主指标的原因。

### 3.2 分类

| 类别 | 题 | 事实 | v1 宏 | v2 宏 | Δ |
|---|---:|---:|---:|---:|---:|
| discovery | 11 | 15 | 0.5606 | 0.5455 | −0.0151 |
| docqa | 14 | 31 | 0.4286 | **0.5238** | **+0.0952** |
| comparison | 5 | 20 | 0.3000 | **0.4000** | **+0.1000** |
| partial | 6 | 6 | **0.8333** | 0.3333 | **−0.5000** |

- **docQA +9.5pp**：与“按章节选段”的设计目标一致——安装/配置/故障排查段被找回来了。
  逐题看 `docqa_06`（0→1）、`docqa_07`（0→1）、`docqa_08`（0→1）、`docqa_01`（0→0.33）。
- **comparison +10pp**：v2 更常同时给两边的安装命令；但两边都只有 0.3–0.4，说明比较题整体仍难。
- **partial −50pp**：v2 选段偏向安装/配置章节，把“能力/支持什么”的段落挤掉了
  （part_01 的 IMAP/POP3、part_02 的 `mail_*` 工具、part_06 的 composer 行为）。

### 3.3 改善 / 退步

- **改善 9 题**：`disc_05`、`disc_10`、`docqa_01`、`docqa_06`、`docqa_07`、`docqa_08`、`cmp_01`、`cmp_03`、`cmp_05`
- **退步 8 题**：`disc_04`、`docqa_03`、`docqa_09`、`docqa_13`、`cmp_02`、`part_01`、`part_02`、`part_06`
- **持平 19 题**

改善题的分母是 36 题全对；逐题分数见 `results/phase4b_revision/SCORES_REVISED.md`。

### 3.4 错误定位（72 条事实）

| 错误类型 | v1 | v2 | 含义 |
|---|---:|---:|---|
| `passage_not_in_context` | 18 | 15 | 选段没把支持段落送进 prompt |
| `generation_error` | 12 | **9** | 段落进了 prompt，答案没写对（或写错） |
| `repo_not_retrieved` | 7 | 7 | 仓库没进 top-10（检索层，两臂相同） |
| `output_truncated` | 2 | 5 | 答案被 280 token 截断 |

旧报告把大量失败归因为“模型误读”；修订后可见：**真正因选段丢失的是 15–18 条，因生成的是 9–12 条**，
另有 7 条与选段无关（检索层）。v2 把“选段丢失”减少了 3 条，但把“生成错误”减少了 3 条的同时
增加了 3 条截断——净效果被 partial 的选段损失抵消。

---

## 4. 预算与复现命令勘误

- **实跑值**：36 组记录全部是 `prompt_budget=2600`、`max_new_tokens=280`；
  旧报告与 `PROTOCOL_AMENDMENT_3.json` 曾写 300，已追加勘误
  `results/phase4b_revision/PROTOCOL_ERRATUM_BUDGET.json`（原协议文件保留，不改写）。
- **截断计数**（280 上限）：v1 **12/36**、v2 **14/36**。
- **普通 CLI 的默认预算**：`configs/generation_models.json` 的 8192 / 900（prompt 7228），
  用于日常问答；实验配置是 2600 / 280，为了在 12.79 GB 卡上避开显存悬崖（§旧报告 6.2）。
- **普通 CLI 现在可以显式调用实验配置**：

```bash
python scripts/ask_readme.py --question "..." --budget-preset phase4b --json
python scripts/ask_readme.py --question "..." --prompt-budget 2600 --max-new-tokens 280 --json
```

新进程实测（`results/phase4b_revision/cli_preset_demo.json`，非邮件问题
“How do I install nmindz/stupid-comments, and what does the 'stupid-comments check --json' command do?”）：

| 字段 | 值 |
|---|---|
| `budget.preset` | `phase4b (prompt_budget=2600, max_new_tokens=280)` |
| `budget.prompt_budget` / `max_new_tokens` | 2600 / 280 |
| `selection_strategy` | `v1` |
| 实际 prompt | 2,589 tokens，2 条引用均可解析，证据只来自 `nmindz/stupid-comments` |
| 行为 | 该预算下 `check --json` 的细节不在上下文里，答案明确写“not documented in the provided passages” |

对照：同一问题在默认 7228 预算下能读到 `check --json` 的说明（Phase 4A 演示记录）。

---

## 5. 中文 dev 子集（单列，不并入 36 题）

5 道新题，覆盖四类，题面与标注先写、再跑（`results/phase4b_revision/zh_dev_set.jsonl`），
两臂同样 2600/280：

| 题 | 类别 | v1 事实 | v2 事实 | 备注 |
|---|---|---|---:|---|
| zh_q1 侧边栏 token/费用插件 | discovery | 1/3 | **2/3** | v1 两次截断；v2 多点中一个候选 |
| zh_q2 stupid-comments 安装 + check | docqa | 1/2 | 1/2 | 安装对，`check` 只读语义两边都没答全 |
| zh_q3 两个 dsh-proxy 对比 | comparison | 1/4 | 1/4 | 两边都只答出一半，且都有截断 |
| zh_q4 dsh-memory 作用域 + Docker | partial | **1/1** | 0/1 | v2 直接写“**不支持用 Docker 部署**”（`claim_absence`） |
| zh_q5 plannotator 触发 + Docker | partial | 1/1 | 1/1 | 两边都说对触发方式；未知条件两边都没正面处理 |

- 宏平均：**v1 0.6167 / v2 0.4833**；微平均两边都是 5/11。
- 配对：1 改善（zh_q1）/ 3 持平 / 1 退步（zh_q4）。
- 结论与英文集一致：**v1 更稳**，v2 的损失同样来自“能力型/部分可答”题。
- 样本只有 5 题，只作方向性参考，不做显著性结论。

---

## 6. 复算命令

```bash
# 从原始记录复算修订分数（不重跑模型）
python scripts/build_phase4b_revision.py          # 标注（含自动 evidence 校验）+ 差异表
python scripts/rescore_phase4b_revision.py        # 36 题两臂重评 + 自检旧分数
python scripts/make_phase4b_blind_packet.py       # 盲评包（A/B 匿名）
python scripts/rescore_phase4b_revision.py \
    --dev-set results/phase4b_revision/zh_dev_set.jsonl \
    --records results/phase4b_revision/zh_run/records \
    --old-scores none \
    --out results/phase4b_revision/zh_SCORES.json \
    --md results/phase4b_revision/zh_SCORES.md    # 中文子集
# 中文子集重跑（如需）
python scripts/build_phase4b_zh.py
python scripts/run_phase4b_experiment.py --dev-set results/phase4b_revision/zh_dev_set.jsonl \
    --out results/phase4b_revision/zh_run --phase retrieve --prompt-budget 2600
python scripts/run_phase4b_experiment.py --dev-set results/phase4b_revision/zh_dev_set.jsonl \
    --out results/phase4b_revision/zh_run --phase generate --prompt-budget 2600 --max-new-tokens 280
```

---

## 7. 交付物

| 产物 | 路径 |
|---|---|
| 本报告 | `reports/PHASE4B_REVISION_REPORT.md` |
| 修订标注（36 题 / 72 事实 / 6 未知条件） | `results/phase4b_revision/dev_set_revised.jsonl` |
| 标注差异 | `results/phase4b_revision/ANNOTATION_DIFF.md` |
| 修订评分 + 自检 | `results/phase4b_revision/SCORES_REVISED.json` / `.md` |
| 盲评包 | `results/phase4b_revision/BLIND_REVIEW_PACKET.md` |
| 预算勘误 | `results/phase4b_revision/PROTOCOL_ERRATUM_BUDGET.json` |
| CLI 预设实测 | `results/phase4b_revision/cli_preset_demo.json` |
| 中文子集（题面/记录/评分） | `results/phase4b_revision/zh_dev_set.jsonl`、`zh_run/`、`zh_SCORES.json` / `.md` |
| 原始 72 份答案（未改） | `results/phase4b/records/` |

---

## 8. 仍未解决

1. **未知条件处理 0/6**：4B 在“证据没写”时要么沉默、要么直接断言“不支持”。
   两臂都如此，说明这是提示词/模型能力问题，不是选段问题；下一轮应把 `claim_absence` 做成
   生成后拦截（检测到“不支持 X”但引用段落没有否定句时改写为“未说明”）。
2. **partial 类被 v2 牺牲**：v2 的章节先验只覆盖“安装/配置/用法”，没有“能力/支持范围”这一类。
   若要保留 v2 的 docQA 收益，需要把章节先验扩成按问题类型切换（能力型问题优先功能段）。
3. **比较题整体仍低**（0.30–0.40）：即使 v2 更好，两边都常只答一半或截断。
4. **标注仍是事后审计**：72 条事实是我在看过旧结果后重写的；虽然写标注时未读答案，
   但“哪些子问题被写成事实”本身受旧结果影响。缓解方式是盲评包与原始记录公开可复算。
5. **英文 36 题没有重新生成**：只在原始记录上重评；若某条记录损坏才需重跑（本轮没有）。
6. **中文只有 5 题**，且中英两套题的检索表现差异明显（中文查询的 BM25 噪声），结论不宜外推。
