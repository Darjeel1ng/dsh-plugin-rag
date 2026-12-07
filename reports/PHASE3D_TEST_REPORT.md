# Phase 3D — 最终 test 协议、164 条盲判与三系统统一复评

- 阶段：**Phase 3 收尾（Phase 3D）**
- test qrels：`dsh-readme-eval/v4-test`，sha256 `0a75d35feef69e1b21dde507836e33c78fd8bfaeba512ffd51cc9054bbbf77fb`
- 协议：`reports/PHASE3D_PROTOCOL.md`（`117f5f35…b16dea`），配置 `configs/phase3d_test.json`（`6dbcb38e…f45a01`），两者均在**任何 test 检索之前**冻结
- 语料：frozen Tier A **24,339 repos / 239,037 chunks**（`md_cap512`），`dataset_id` `sha256:ef566c55…168c`
- test：**164 条 query**（discovery 93 / docQA 71；semantic discovery 25）
- 判定：`deepseek-flash`，96 批 / 1,738 个新增 pair；10% 双判 κ **0.8048**；12 个分歧全部裁决
- 复算：主表 18/18 项独立复算通过（`results/phase3d_test/RECOMPUTE_CHECK.json`）

> **必须声明的前置事实**：Phase 2 已经在**同一个 test split** 上报告过 BM25
> （R@10 0.865 / MRR 0.796 / nDCG@10 0.787，基于 v2 qrels）。test 不是"从未使用"。
> 本轮是**三套冻结系统第一次在统一补判后的 test qrels 上比较**；test 未用于任何调参。
> 本轮**没有人工复核**，所有判定都是机器判定。

---

## 0. 首页：四个问题的直接回答

### Q1 在 164 条 test 上，hybrid 相对 BM25 的排序和证据覆盖优势有多大？

**排序优势小但为正，证据覆盖优势更大且明确。**

| 指标（overall，主深度） | BM25 | frozen hybrid | hybrid − BM25（95% CI） |
|---|---:|---:|---|
| strict nDCG@task-depth | 0.7302 | **0.7543** | **+0.0242** [+0.0017, +0.0467] |
| strict Recall@task-depth | 0.7709 | **0.8076** | **+0.0367** [+0.0081, +0.0666] |
| MRR | 0.7847 | **0.8026** | +0.0179 [−0.0153, +0.0530] |
| Evidence Hit@task-depth | 0.8659 | **0.9146** | **+0.0488** [+0.0122, +0.0854] |
| Span Recall@task-depth | 0.5615 | **0.6357** | **+0.0741** [+0.0437, +0.1061] |

- 排序：nDCG 的 +0.0242（约 +3.3% 相对）CI 下界仅 +0.0017，**刚好不跨 0**；
  Recall 与证据指标更稳。MRR 的 CI 跨 0。
- 分任务看，优势全部来自 discovery：discovery nDCG@10 **+0.0520** [+0.0219, +0.0833]；
  docQA nDCG@5 **−0.0123** [−0.0434, +0.0176]，BM25 点估计更高但差异不显著。
- 证据覆盖：hybrid 在 overall 和 docQA 上都明显更好（docQA：Evidence Hit 0.9155 vs 0.8592，
  Span Recall 0.8126 vs 0.7576）。

### Q2 插件发现和指定插件文档问答分别由哪个系统表现最好？语义发现子集的证据有多确定？

| 子任务 | 最好系统（主指标） | 数字 |
|---|---|---|
| 插件发现 discovery@10 | **frozen hybrid** | nDCG@10 **0.6664**（BM25 0.6143 / dense 0.5094） |
| 指定插件 docQA@5 | **BM25（点估计）**，与 hybrid 统计上并列 | nDCG@5 **0.8819**（hybrid 0.8696；Δ(hybrid−BM25)=−0.0123，CI [−0.0434, +0.0176] 跨 0） |
| docQA 证据覆盖（补充） | **frozen hybrid** | Evidence Hit 0.9155 / Span Recall 0.8126（BM25 0.8592 / 0.7576） |
| semantic discovery@10 | **dense**（方向一致，但不确定） | nDCG@10 dense 0.5085 > hybrid 0.4422；dense − hybrid **+0.0663** [−0.0583, +0.1839]，**CI 跨 0**（25 条） |

- docQA 的差别集中在**对象有歧义**的 23 条：BM25 0.7383 vs hybrid 0.6949；
  对象明确的 48 条上两者几乎相同（0.9506 vs 0.9532，CI 跨 0）。
- semantic discovery 的 dense 优势是**方向重复但样本不足**：dev 上 +0.0907
  [−0.0277, +0.2087]，test 上 +0.0663 [−0.0583, +0.1839]。两次都跨 0，
  因此只记为待验证假设，不作路由。

### Q3 dev 上选择 hybrid 作为默认检索器的结论，在 test 上得到什么程度的支持？

**部分支持：overall、discovery 和证据覆盖支持；docQA 不支持"hybrid 最好"。**

| 口径 | dev（v3.1，171 条） | test（v4-test，164 条） |
|---|---|---|
| overall @pool strict nDCG | hybrid 0.7991 vs BM25 0.7477（**+0.0514**） | hybrid 0.7543 vs BM25 0.7302（**+0.0242**） |
| discovery nDCG@10 | 0.7057 vs 0.6319（+0.0738） | 0.6664 vs 0.6143（+0.0520） |
| docQA nDCG@5 | 0.9158 vs 0.8924（**+0.0234**） | 0.8696 vs 0.8819（**−0.0123**） |
| Evidence Hit@10 / @depth | 0.9240 vs 0.8655（+0.0585） | 0.9146 vs 0.8659（+0.0488） |
| Span Recall@10 / @depth | 0.6328 vs 0.5377（+0.0951） | 0.6357 vs 0.5615（+0.0741） |

**结论**：hybrid 仍应作为**冻结默认检索器**——它在 overall、discovery、证据覆盖上仍领先，
只是幅度约为 dev 的一半；但 **"docQA 上 hybrid > BM25" 没有复现**。

**能从具体题目和 README 验证的解释**（详见 §10）：

1. **test docQA 的对象歧义比例高**：71 条里 23 条（32%）的题面只给包名、不给 owner，
   而冻结语料里同名实现很多（`dsh-purge` 13 个、`dsh-plugin-market` 29 个、
   `dsh-worktree` 7 个、`dsh-free-web-search` 5 个、`dsh-supervisor` 3 个……）。
   这类题上 BM25 的**精确包名匹配**很强，hybrid 的 dense 一侧会把语义相近的兄弟包排上来。
2. **三例可逐题核对**（排名来自落盘文件）：
   - `q-technical_power_user-026`（dsh-free-web-search）：BM25 把 `natgurlain/dsh-free-web-search`
     排第 1、`sjlgg/dsh-free-web-search` 排第 4（两个都是正例）；hybrid 把
     `Jfreey/dsh-searxng-search` 提到第 1（BM25 第 2），`natgurlain` 降到第 2、`sjlgg`
     被挤出前 5；同题的 searxng 类仓库在 dense 上也排得很高，RRF 因此把它们顶上来。
     nDCG@5：BM25 0.8772 vs hybrid 0.3869。
   - `q-plugin_developer-035`（dsh-plugin-market）：BM25 把正例 `Lawrenoug/dsh-plugin-market`
     排第 5；hybrid 前 5 没有它（被通用 toolkit 与另一个同名市场仓库占位），nDCG 0.3869 → 0。
   - `q-security_privacy-031`（dsh-model-sync）：BM25 把正例 `jiay98528-dev/dsh-model-sync`
     排第 1（nDCG 1.0）；hybrid 排第 2（nDCG 0.6309），dense 把另一个同名 `dsh-model-sync` 排上来。
3. **3 条 docQA 的 gold seed 三个系统都没召回（连 top-10 都没有）**：
   `q-devops_infra-031 → LanJinGod/dsh-purge`、`q-vague_requirement-023 → mcxianyujun/dsh-web-search-anysearch`、
   `q-windows_desktop-031 → w2112515/dsh-plugin-development`。这是所有系统共同的上限损失，
   也说明同名/近名仓库的拥挤程度。
4. **docQA 证据覆盖反而是 hybrid 更好**：说明 hybrid 往往"召回了正确文档的段落"，
   但把另一个正例排在更前面，因此 nDCG/MRR 略低而 Evidence Hit / Span Recall 更高。

### Q4 Phase 4 应接入哪个冻结检索配置，如何调用现有查询入口取得可引用的 README 正文？

**接入 frozen hybrid（唯一默认配置，不新增路由）**：

- `rrf_k=10`，`w_bm25=1.5`，`w_dense=1.0`，candidate depth 100，最终返回 10 个 repo；
- BM25 `md_cap512` k1=2.0 b=0.75 max；dense `qwen3_emb_06b_hctx`；
- 配置哈希：`configs/hybrid_experiments.json` `8c2ec6f9…0e6`；
  选择记录 `results/phase3b/HYBRID_SELECTION.json` `92c92203…fea`。

调用（`--json` 直接给出可引用的 chunk）：

```bash
python scripts/query_hybrid.py --query "<用户问题>" --json
```

返回每个 repo 的 `rank / rrf_score / ranks / found_by`，以及 `evidence[]`：
`chunk_id / heading_path / chunk_preview / readme_url`。要拿**完整可引用正文**：

```bash
python scripts/content_store.py --repo <owner/name>          # 整篇冻结 README
python scripts/content_store.py --chunk <chunk_id> --json    # 指定 chunk 的正文与 heading
```

正文与冻结语料逐字节一致；Phase 3C 测得的"问题 → 可引用证据正文"端到端延迟为
P50 105.4 ms / P95 118.9 ms（`results/phase3c/query_entry_latency.json`）。
**Phase 4 不根据 test 结果改权重、加路由或改池深**；docQA 上 BM25 的点估计领先
记录为已知限制，而不是切换默认配置的理由。

---

## 1. 冻结顺序与合规

1. **协议与配置先冻结**：`reports/PHASE3D_PROTOCOL.md` + `configs/phase3d_test.json`，
   `results/phase3d_test/PROTOCOL_FREEZE.json` 记录时间、哈希与"尚无任何 test 检索产物"的检查
   （`frozen_at 2026-12-06T06:21:39Z`）。
2. 检索前登记 docQA 对象范围（`data/phase3d_test/object_scope/`，含 `FREEZE.json`）。
3. dev 校准通过后才开始 test 盲判。
4. 三套系统只跑一次；排名保存并校验 13/13 后才开始盲判。
5. 盲判、双判、裁决、qrels、评分按顺序执行；**在 κ 通过前没有计算任何系统成绩**。
6. 所有偏离/实现细节（状态字段大小写归一、一个 dense 查询候选深度 85）记录在
   `results/phase3d_test/PROTOCOL_DEVIATIONS.md`。

**没有做的调整**：k1/b、模型、chunking、池深、RRF k、权重、证据预算、指标口径、
样本或显著性方法全部按冻结值执行。

---

## 2. 数据、系统与检索

| 项 | 值 |
|---|---|
| test queries | 164（discovery 93 / docQA 71；semantic 25） |
| corpus | 24,339 repos；239,037 chunks（`md_cap512`） |
| BM25 | k1=2.0，b=0.75，`max` 聚合，index `4d33f1b3…155c` |
| dense | Qwen3-Embedding-0.6B + heading，dim 1024，index `4262f666…0dd` |
| hybrid | repo 级 weighted RRF，k=10，w_bm25=1.5，w_dense=1.0 |
| 证据预算 | 每 repo ≤3 chunks，两路 chunk 排名去重取并集 |
| 排名文件 | `results/phase3d_test/rankings/{bm25,dense,hybrid}_test_per_query.jsonl` |

**排名校验 13/13 通过**（`RANKING_VALIDATION.json`）：164×3 齐全、每题 10 个唯一 repo、
深排名分数单调、hybrid 从两路 100 深排名**独立重算**逐字节一致、每个 evidence chunk 在
冻结 content store 中存在且属于所归属的 repo、query 文本未被修改。

> 实现说明：`candidate_depth=100` 是上界。`q-devops_infra-031` 的 dense top-300 chunk
> 只落在 85 个 repo 上，因此该 query 的 dense 深排名是 85 个 repo；hybrid 使用实际可用的
> 85 路候选。这不是配置改动，已记入 deviations。

---

## 3. docQA 对象范围（检索前登记）

- 输入只有题面 + 冻结语料；**没有使用 seed、标签、排名或分数**。
- 解析方法：显式 `owner/repo` → 归一化 basename → README package 名/文档标题；
  恰好 1 个 repo 才是 `identified`，0 或 ≥2 个是 `ambiguous`。
- 结果：**48 identified / 23 ambiguous（全部为同名冲突）**。
- 典型冲突：`dsh-purge` 13 个 repo、`dsh-plugin-market` 29、`dsh-worktree` 7、
  `dsh-free-web-search` 5、`dsh-supervisor` 3、`dsh-model-sync` 4、`dsh-whale-pet` 11……
- 71/71 的 seed 都落在解析出的匹配集合内（仅事后诊断，不参与分类）。

**dev 校准（19/19 通过，`results/phase3d_test/CALIBRATION.json`）**：

| 校准题 | 结果 |
|---|---|
| `q-beginner-023`（dsh-dual-browser） | 目标插件 relevant；`Shad0wwa1ker/dsh-browser-mode`、`wqty123/dsh-browser` 均 not_relevant，理由分别是 `browser-source.json` / 另一个包 `dsh-builtin-browser`，都不能回答 `plugin-data/dsh-browser/settings.json` |
| `q-devops_infra-030`（dsh-plugin-store，无 owner） | 两个同名不同 owner 的仓库被判 relevant，`object.scope=ambiguous`，因为题面没有 owner，且它们的 README 确实回答了 Store tab 的出现方式与位置 |

**判定后物体审计**：48 条 identified 题上，盲判给出 4 个"非唯一对象"的正例；
按同一 rubric 对 4 个 pair 做**独立盲审**（`data/phase3d_test/object_audit/`）：

| pair | 旧标签 | 新标签 | 依据 |
|---|---|---|---|
| `huachabobo/dsh-balance-badge` | relevant | **not_relevant** | 题面写的是 `dsh-plugin-balance-badge`（reg4916 的包名）；候选是另一个包 `dsh-balance-badge` |
| `scientificmaniac/dsh-ssh-vault` | partially_relevant | **not_relevant** | 候选是 `dsh-ssh-vault`，只在兼容段落提到目标，未记录所问行为 |
| `Ericwong5021/deepseek-plugin-store` | partially_relevant | partially_relevant | 目录条目**明确记录**了 Agent Plaza 的 API 行为（target_behaviour） |
| `LeslieWylie/dsh-ops-kit` | relevant | relevant | legacy README 标记 archived 并明确指向 `dsh-ops-kit`（official migration） |

审计改变 2 个标签，均记录在 `data/eval_reviewed/v4_test/docqa_object_audit.json` 与
qrels 的 `docqa_object_audit` source 中。

---

## 4. 候选池

| 项 | 值 |
|---|---:|
| pooled pairs | **2,424**（discovery 1,749 / docQA 675） |
| inherited judgments | 686（618 / 68） |
| new to judge | **1,738**（1,131 / 607） |
| distinct repos | 1,964 |
| seed pairs in pool | 146 |
| if docQA depth 10 | +858 new pairs（未建，仅报告） |

`found_by` 分布：bm25+hybrid 823、dense 883、bm25 256、bm25+dense+hybrid 206、
dense+hybrid 196、hybrid 60。

**池外既有标签全部保留**：37 个继承 pair 不在池内——19 个正例（18 seeds + 1 expansion：
`lsnnn123/dsh-screenshot-win`）、17 个负例、1 个 ambiguous。19 个正例逐条列在
`results/phase3d_test/pool/out_of_pool_inherited.jsonl`。

其中 **3 条 docQA 的 gold seed 三系统都没进 top-10**：
`q-devops_infra-031`、`q-vague_requirement-023`、`q-windows_desktop-031`
（见 §0 Q3）。这是所有系统共同的上限损失。

池校验 9/9 通过（唯一性、深度、状态、盲判视图不含溯源、证据 chunk 可定位等）。

---

## 5. 继承表（严格 test filter + v2 修订）

| 输入 | 数量 | 说明 |
|---|---:|---|
| v2 test qrels 标签 | 301 | relevant 227 / partial 12 / ambiguous 62 |
| v2 显式修订（test） | 14 条记录 | 12 partial、1 missing_relevant_repo、1 incorrect_relevance |
| Phase 2 expansion（test） | **558** | 421 not_relevant / 73 relevant / 64 ambiguous —— **与任务给定数字逐项对账通过** |
| 去重后最终继承 | **723** | 见下 |

最终来源：`qrels_v2_label` 301、`phase2_expansion_v1` 421、`qrels_v2_revision` 1
（`q-devops_infra-011__1azybug/…`，expansion 的 ambiguous 被 v2 修订改为 not_relevant）。

覆盖（expansion → final）共 10 个：8 个 relevant→partial、1 个 ambiguous→partial、
1 个 ambiguous→not_relevant。
最终继承标签：relevant 227 / partial 12 / not_relevant 422 / ambiguous 62。

**docQA 旧标签与冻结对象规则的冲突：0**。71 条 docQA 继承正例全部是各自 seed repo；
48 条 identified 题的 seed 就是唯一对象，23 条 ambiguous 题的 seed 是合理解释之一。
因此本轮无需对继承 docQA 正例做降级复核（若按 test 题面强判，这 23 条本身就不是"唯一对象"，
已单列在 §3）。

---

## 6. 盲判（1,738 个新增 pair）

| 项 | 值 |
|---|---:|
| batches | 96（≤24 cards，按 query 分组） |
| records | 1,738（唯一 pair_id） |
| 标签 | not_relevant 1,338 / partial 246 / relevant 132 / ambiguous 22 |
| 执行失败（NEEDS_RETRY） | **0** |
| 证据不足（INSUFFICIENT_EVIDENCE） | **19**（记为 ambiguous，单列） |
| 真实负例 | 1,338 |
| 引文 | **664 条，664 条全部通过**（README + 声明 chunk 双重校验） |
| 正例 | 378，全部有至少 1 条可定位引文 |
| context | excerpt 1,494 / full_readme 243 / chunk 1 |
| 分任务 | discovery 1,131 / docQA 607 |

- 盲判卡只含题面、repo 描述/语言/heading、README 摘录、被池召回的段落和读全文命令；
  `found_by / ranks / scores / seed / 历史标签` 全部不在卡上（导出检查 0 泄漏）。
- 失败处理：没有失败批次需要重试；19 条证据不足是**真实标签**（ambiguous），不是执行失败。
- **证据补标**：75 个无 span 的继承正例全部补到可定位引文，完成率 **75/75 = 100%**
  （`data/phase3d_test/backfill/`）。

---

## 7. 10% 双判、一致性与裁决

- 抽样：174 / 1,738 = **10.01%**，按 `sha256(pair_id + phase3d-recheck-2026-12-06)` 排序取前 174。
- 第二次判定看不到第一次的标签与理由；卡片一致。
- **四分类 Cohen's κ = 0.8048**（阈值 0.60 → **pass**），原始一致率 **0.9310**，
  期望一致率 0.6467。

| 第一判 \ 第二判 | relevant | partial | not_rel | ambiguous |
|---|---:|---:|---:|---:|
| relevant | **14** | 0 | 0 | 0 |
| partial | 0 | **15** | 2 | 0 |
| not_rel | 0 | 5 | **132** | 4 |
| ambiguous | 0 | 0 | 1 | **1** |

按类一致率：relevant 1.0000、partial 0.6818、not_rel 0.9167、ambiguous 0.1667
（ambiguous 只有 2 个样本，不作强解释）。

**12 个分歧全部交第三位裁决者**（看题面 + 冻结 README + 两个标签，不看理由）：最终
4 partial / 5 not_relevant / 3 ambiguous / 0 relevant；裁决结果以 `source=adjudication`
写入 qrels。没有触发 rubric 复核或全量重判。

---

## 8. 最终 test qrels（v4-test）

| 项 | 值 |
|---|---:|
| queries | 164 |
| judged pairs | **2,461**（继承 723 + 新增 1,738） |
| strict relevant | **358** |
| partially_relevant | **259** |
| ambiguous（不进分母） | **86** |
| not_relevant | **1,758** |
| evidence spans | **1,054** |
| 正例缺可定位证据 | **0** |
| qrels sha256 | `0a75d35f…f77fb` |
| judged table sha256 | `53089e77…b46de` |

- 来源：`phase2_expansion_v1` 421、`qrels_v2_label` 301、`qrels_v2_revision` 1、
  `phase3d_blind_judgment` 1,722、`adjudication` 12、`docqa_object_audit` 4。
- 新增正例 378（372 blind + 4 adjudication + 2 audit）；审计降级的 2 条引文已从正例
  证据集合移出并保留在 `evidence_changes_v4_test.jsonl`。
- v2 的 266 条 span 全部保留；其中 265 条解析出 chunk_id，1 条无法定位到单一 chunk
  （仍保留文本与仓库，已记录；其正例另有可定位 span）。
- qrels 验收 **15/15 通过**：164 query、id/文本/seed 与 v2 一致、池内 pair 全有状态、
  无重复、继承 723、新增 1,738、裁决/审计已应用、池外正例保留、正例有证据、哈希已保存。

---

## 9. 统一评测结果

### 9.1 主表（overall，按任务深度）

| 系统 | n | strict R@depth | MRR | strict nDCG@depth | graded nDCG@depth | lenient nDCG@10 | Evidence Hit@depth | Span Recall@depth |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 164 | 0.7709 | 0.7847 | 0.7302 | 0.7048 | 0.6657 | 0.8659 | 0.5615 |
| Qwen3 dense | 164 | 0.6626 | 0.5845 | 0.5757 | 0.6269 | 0.6670 | 0.7927 | 0.5775 |
| **frozen hybrid** | 164 | **0.8076** | **0.8026** | **0.7543** | **0.7421** | **0.7159** | **0.9146** | **0.6357** |

`unjudged@depth = 0`：池就是按这三个系统的任务深度建立的，**这是定义使然，不是判定完整性的证据**。
统一 @10 的 unjudged@10 为 BM25 0.1988 / dense 0.1945 / hybrid 0.1372。

### 9.2 分任务

**discovery @10（93 条）**

| 系统 | R@10 | MRR | nDCG@10 | graded | Evidence Hit@10 | Span Recall@10 |
|---|---:|---:|---:|---:|---:|---:|
| BM25 | 0.6640 | 0.7060 | 0.6143 | 0.5687 | 0.8710 | 0.4118 |
| dense | 0.6212 | 0.5286 | 0.5094 | 0.5926 | 0.8710 | 0.5520 |
| **hybrid** | **0.7286** | **0.7496** | **0.6664** | **0.6431** | **0.9140** | 0.5006 |

**docQA @5（71 条）**

| 系统 | R@5 | MRR | nDCG@5 | graded | Evidence Hit@5 | Span Recall@5 |
|---|---:|---:|---:|---:|---:|---:|
| **BM25** | 0.9108 | **0.8878** | **0.8819** | **0.8830** | 0.8592 | 0.7576 |
| dense | 0.7169 | 0.6577 | 0.6626 | 0.6717 | 0.6901 | 0.6110 |
| hybrid | **0.9110** | 0.8721 | 0.8696 | 0.8716 | **0.9155** | **0.8126** |

docQA 对象分层（@5）：

| 系统 | 对象明确 n=48 nDCG / R@5 | 对象有歧义 n=23 nDCG / R@5 |
|---|---|---|
| BM25 | 0.9506 / 0.9792 | **0.7383 / 0.7681** |
| dense | 0.7699 / 0.8333 | 0.4387 / 0.4739 |
| hybrid | **0.9532 / 1.0000** | 0.6949 / 0.7254 |

docQA 逐题 win/tie/loss（hybrid vs BM25）：**7 / 55 / 9**；
discovery：**34 / 42 / 17**。

### 9.3 semantic discovery（25 条，@10）

| 系统 | nDCG@10 | R@10 | Evidence Hit@10 | Span Recall@10 |
|---|---:|---:|---:|---:|
| BM25 | 0.3262 | 0.3762 | 0.72 | 0.2065 |
| **dense** | **0.5085** | **0.6907** | **0.96** | **0.6679** |
| hybrid | 0.4422 | 0.4575 | 0.88 | 0.3665 |

### 9.4 hybrid − BM25 配对 bootstrap

| 口径 | 指标 | Δ | 95% CI | P(Δ>0) |
|---|---|---:|---|---:|
| overall（主深度） | strict nDCG | +0.0242 | [+0.0017, +0.0467] | 0.9832 |
| overall（主深度） | strict Recall | +0.0367 | [+0.0081, +0.0666] | 0.9936 |
| overall（主深度） | MRR | +0.0179 | [−0.0153, +0.0530] | 0.8482 |
| overall（主深度） | Evidence Hit | +0.0488 | [+0.0122, +0.0854] | 0.9953 |
| overall（主深度） | Span Recall | +0.0741 | [+0.0437, +0.1061] | 1.0000 |
| discovery | nDCG@10 | +0.0520 | [+0.0219, +0.0833] | 1.0000 |
| docQA | nDCG@5 | −0.0123 | [−0.0434, +0.0176] | 0.2049 |
| semantic discovery | dense − hybrid nDCG@10 | +0.0663 | [−0.0583, +0.1839] | 0.8500 |

10,000 次配对重采样，seed 20261205，95% 百分位 CI。

### 9.5 辅助：统一 @10（与旧报告衔接，不用于主结论）

| 系统 | R@10 | MRR | nDCG@10 | graded | Evidence Hit@10 | Span Recall@10 | unjudged@10 | docQA 6–10 判定覆盖 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 0.7731 | 0.7853 | 0.7299 | 0.7035 | 0.872 | 0.5628 | 0.1988 | 29/355 = 8.17% |
| dense | 0.6954 | 0.5887 | 0.5847 | 0.6351 | 0.811 | 0.5969 | 0.1945 | 36/355 = 10.14% |
| hybrid | **0.8309** | **0.8043** | **0.7613** | **0.7496** | **0.9207** | **0.6616** | **0.1372** | 130/355 = 36.62% |

hybrid − BM25 @10：nDCG **+0.0314** [+0.0102, +0.0532]，R@10 +0.0578 [+0.0310, +0.0878]，
Span Recall +0.0987 [+0.0697, +0.1300]。

> docQA 第 6–10 名只有 8%–37% 被判定过，因此 **docQA 的 @10 数字不可用于跨系统比较**；
> 主表严格用 @5。

---

## 10. dev 与 test 的差异：为什么 hybrid 的优势缩小、docQA 反转

| 项 | dev v3.1 | test v4-test | 变化 |
|---|---:|---:|---|
| queries | 171 | 164 | — |
| strict relevant pairs | 381 | 358 | — |
| hybrid − BM25 overall nDCG | +0.0514 | **+0.0242** | 约减半，仍显著 |
| hybrid − BM25 discovery | +0.0738 | +0.0520 | 缩小，仍显著 |
| hybrid − BM25 docQA | +0.0234 | **−0.0123** | 反转（不显著） |
| hybrid − BM25 Evidence Hit | +0.0585 | +0.0488 | 接近 |
| hybrid − BM25 Span Recall | +0.0951 | +0.0741 | 缩小 |

**解释**（全部可由落盘排名与 README 复核）：

1. **test docQA 的同名冲突更集中**：23/71 题只有裸包名。精确包名是 BM25 的强项；
   hybrid 的 dense 一侧会把"同类但不同包"的仓库排上来。逐题看：
   `q-technical_power_user-026`（dsh-free-web-search）BM25 两个正例 rank 1/4，hybrid rank 2/缺失；
   `q-plugin_developer-035`（dsh-plugin-market，29 个同名）BM25 正例 rank 5，hybrid 前 5 无正例；
   `q-security_privacy-031`（dsh-model-sync）BM25 rank 1，hybrid rank 2。
2. **3 条 docQA 的 seed 连 top-10 都没被召回**（§4），三系统同为 0；这些题不制造系统差异，
   但压低了 docQA 的绝对分数。
3. **hybrid 的 docQA 证据覆盖仍更好**：nDCG 略低而 Evidence Hit/Span Recall 明显高，
   说明差别主要在"多个正例的先后顺序"，不在"有没有找到可引用的段落"。
4. **dev 的 docQA 正例大多围绕目标插件自身**（3C 复核后 381 个 strict 正例），
   而 test 的 docQA 候选池包含更多同名实现；dev 上的 +0.0234 不能直接外推到这种分布。

因此：**dev 选 hybrid 作为默认检索器的结论在 test 上仍成立（overall/discovery/证据），
但"docQA 上 hybrid 优于 BM25"这一条不成立**。按冻结协议，默认配置不变。

---

## 11. Phase 4 接入（冻结配置，不调参）

- **检索配置**：frozen hybrid，`rrf_k=10`，`w_bm25=1.5`，`w_dense=1.0`，
  candidate depth 100，final depth 10，证据预算 3 chunks/repo。
- **查询入口**：`python scripts/query_hybrid.py --query "<question>" --json`。
- **可引用正文**：`python scripts/content_store.py --repo <owner/name>` 或
  `--chunk <chunk_id> --json`；chunk_id/heading 已随查询结果返回。
- **不要**在 Phase 4 依据本报告切换 docQA 到 BM25：test 上 docQA 的差异不显著
  （CI 跨 0），且协议禁止根据 test 结果加路由。若未来要做 docQA 专用路由，
  必须在新的 dev 上预注册并用独立 test 验证。
- **已知限制**：同名包（dsh-purge/dsh-plugin-market 等）会稀释检索；3 条 docQA seed
  未被召回；docQA 6–10 名基本未判。Phase 4 若要提高 docQA 召回，应先扩展池深并补判，
  而不是改权重。

---

## 12. 验收、复算与可复现性

- **主表独立复算 18/18 通过**（`results/phase3d_test/RECOMPUTE_CHECK.json`）：
  从落盘排名 + qrels 重算 strict nDCG/Recall/MRR，核对 164 条样本、93/71 深度分布、
  strict 分母、hybrid−BM25 bootstrap 的 Δ 与 95% CI（误差 ≤1e-4）。
- **qrels 验收 15/15**，哈希在评分前写入 manifest。
- **排名校验 13/13**；**池校验 9/9**；**校准 19/19**。
- 全部脚本、配置、输入、输出哈希写入 `results/phase3d_test/PHASE3D_ARTIFACTS.json`；
  `scripts/verify_manifest.py` 可逐项复核。

---

## 13. 已知限制

1. **无人工复核**：1,738 条判定与 12 条裁决全部是 `deepseek-flash`；10% 双判 κ=0.8048
   是机器间一致性，不等于人工正确率。
2. **对象歧义的处理**：23 条 docQA 允许"合理解释"，这会引入多个同名实现同时为正例；
   已单列并单独报告对象明确子集。反向风险是 48 条 identified 题上仍有 4 个正例需要
   审计，其中 2 个被降级——说明 rubric 执行并非完美。
3. **池偏差**：池只含三个系统召回的 repo；完全未被召回的 gold 不可见。19 个池外正例
   已保留，但 3 个 docQA seed 的缺失说明这是真实上限。
4. **docQA @10 不可用**：6–10 名判定覆盖 8%–37%，所以主表用 @5；@10 只作辅助。
5. **unjudged@depth=0 是定义使然**，不能当作"判定完整"的证据；@10 的 unjudged
   （0.137–0.199）才反映未判槽位。
6. **MRR 的 hybrid 优势不显著**（CI 跨 0），报告不把它当作结论。
7. **同名包问题**是 test 的主要误差源，也是 Phase 4 最值得优先处理的数据问题
   （扩展候选池/加深 docQA 池），而不是检索权重问题。

---

## 14. 复现命令

```bash
# 0) 协议冻结（已在 2026-12-06T06:21:39Z 执行）
python scripts/phase3d_freeze.py --verify

# 1) 检索前：docQA 对象范围 + dev 校准
python scripts/phase3d_object_scope.py --build
python scripts/phase3d_calibrate.py --build
python scripts/phase3d_calibrate.py --ingest data/phase3d_test/calibration/out.jsonl

# 2) 三套系统检索 + 排名校验
python scripts/phase3d_retrieve.py --build-cache
python scripts/phase3d_retrieve.py --rankings
python scripts/phase3d_retrieve.py --verify

# 3) 继承表 + 候选池
python scripts/phase3d_inherit.py --build
python scripts/phase3d_inherit.py --verify
python scripts/phase3d_pool.py --build
python scripts/phase3d_pool.py --verify

# 4) 盲判批次 / 任务卡（判定由 96 个批次产出，输出在 data/phase3d_test/out/）
python scripts/phase3d_batches.py --build
python scripts/phase3d_tasks.py --build --per-task 2
python scripts/phase3d_ingest.py --ingest
python scripts/phase3d_ingest.py --summary

# 5) 双判 + κ + 裁决 + 证据补标
python scripts/phase3d_recheck.py --build
python scripts/phase3d_recheck.py --ingest
python scripts/phase3d_recheck.py --agreement
python scripts/phase3d_recheck.py --build-adjudication
python scripts/phase3d_recheck.py --ingest-adjudication
python scripts/phase3d_backfill.py --build
python scripts/phase3d_backfill.py --ingest

# 6) 最终 qrels + 评测 + 表 + 独立复算
python scripts/phase3d_build_qrels.py
python scripts/phase3d_build_qrels.py --verify
python scripts/phase3d_evaluate.py
python scripts/phase3d_tables.py
python scripts/phase3d_recompute.py

# 7) manifest（报告定稿后）
python scripts/make_phase3d_manifest.py
python scripts/verify_manifest.py results/phase3d_test/PHASE3D_ARTIFACTS.json --out results/phase3d_test/PHASE3D_MANIFEST_VERIFICATION.json
```

---

## 15. 交付物

| 产物 | 路径 |
|---|---|
| 最终协议 / 配置 / 冻结记录 | `reports/PHASE3D_PROTOCOL.md`、`configs/phase3d_test.json`、`results/phase3d_test/PROTOCOL_FREEZE.json` |
| 对象范围 / 校准 / 冻结 | `data/phase3d_test/object_scope/`、`data/phase3d_test/calibration/`、`results/phase3d_test/CALIBRATION.json` |
| 三套逐题排名 + 校验 | `results/phase3d_test/rankings/`（sha 见 `RANKINGS_MANIFEST.json`） |
| 候选池 + 溯源 | `results/phase3d_test/pool/`（manifest、blind view） |
| 继承表 + 对账 | `data/phase3d_test/inheritance/` |
| 盲判 / 复判 / 裁决 / 补标 | `data/phase3d_test/{out,recheck,adjudication,backfill}/` |
| test qrels + 证据 | `data/eval_reviewed/v4_test/`（`EVAL_MANIFEST_V4_TEST.json`） |
| 逐题指标 / 汇总表 | `results/phase3d_test/per_query_*.jsonl`、`phase3d_tables.md/json` |
| 主评测 / bootstrap / 复算 | `results/phase3d_test/phase3d_evaluation.json`、`RECOMPUTE_CHECK.json` |
| manifest | `results/phase3d_test/PHASE3D_ARTIFACTS.json` |
| 本报告 | `reports/PHASE3D_TEST_REPORT.md` |

### 关键哈希

| 对象 | sha256 |
|---|---|
| 协议 | `117f5f353b7b0283d705d42001960b136ed25df95b5b2680f86c878d71b16dea` |
| 配置 | `6dbcb38e4bbdf7c85ff015d91150b8a701ae0a3ee6f158e73a7b2f2137f45a01` |
| test qrels | `0a75d35feef69e1b21dde507836e33c78fd8bfaeba512ffd51cc9054bbbf77fb` |
| judged pairs | `53089e77fa26e4279c3b3f14a883e898ee2b64162098d622762b6dd15dfb46de` |
| BM25 ranking | `b79c9c1d6a8d5ed5ef604b62781cf8e5fc44945ad44f99efb3e54df633d30bc0` |
| dense ranking | `2b4bb66b084247b0c5d0c4e9885adc047e31e2699cef22f2910760795803e9b9` |
| hybrid ranking | `4d2cbe3cbb6a3216f3825f16e597542e6012a78573dcf0e5edf5c4b03290bd7d` |
| evaluation | `3edcb360a41cba9902cbdf61a66c0405b4650f561662e41ab3d10980d1b421ea` |

---

## 16. Phase 3 状态

Phase 3D 完成了冻结协议、164 条 test 的三系统检索、2,424 个候选 pair 的补判与继承、
1,738 条盲判 + 174 条双判 + 12 条裁决 + 75 条证据补标、v4-test qrels、
统一复评与独立复算。**Phase 3 到此结束**；test 不再重跑，权重/池深/路由不再改动。
Phase 4 的接入配置与调用方式见 §11。
