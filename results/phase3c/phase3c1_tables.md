# Phase 3C 定向修订 — 生成表

数据：`data/eval_reviewed/v3_1/`、`results/phase3c/*`。dev 171 条，冻结排名未重跑检索。

## 1. 197 条 docQA 复核的标签转移

| 旧标签（v3） | 新标签（v3.1） | 数量 |
|---|---|---|
| partially_relevant | not_relevant | 112 |
| relevant | not_relevant | 85 |

合计改动 **197** / 未改动 **0**；对象判定 {'different': 197}；答案完整度 {'none': 197}；引文 229 通过 / 0 失败。

## 2. 逐条复核记录（按 query 汇总）

| query | 复核 pair 数 | object=same | object=different | object=unclear |
|---|---|---|---|---|
| q-advanced_dsh_user-021 | 2 | 0 | 2 | 0 |
| q-advanced_dsh_user-023 | 5 | 0 | 5 | 0 |
| q-advanced_dsh_user-025 | 3 | 0 | 3 | 0 |
| q-advanced_dsh_user-027 | 7 | 0 | 7 | 0 |
| q-advanced_dsh_user-028 | 1 | 0 | 1 | 0 |
| q-advanced_dsh_user-030 | 1 | 0 | 1 | 0 |
| q-advanced_dsh_user-032 | 3 | 0 | 3 | 0 |
| q-beginner-023 | 2 | 0 | 2 | 0 |
| q-beginner-025 | 7 | 0 | 7 | 0 |
| q-beginner-027 | 8 | 0 | 8 | 0 |
| q-beginner-030 | 5 | 0 | 5 | 0 |
| q-beginner-034 | 6 | 0 | 6 | 0 |
| q-beginner-035 | 1 | 0 | 1 | 0 |
| q-devops_infra-021 | 2 | 0 | 2 | 0 |
| q-devops_infra-025 | 7 | 0 | 7 | 0 |
| q-devops_infra-027 | 5 | 0 | 5 | 0 |
| q-devops_infra-028 | 6 | 0 | 6 | 0 |
| q-devops_infra-030 | 2 | 0 | 2 | 0 |
| q-security_privacy-025 | 2 | 0 | 2 | 0 |
| q-security_privacy-028 | 5 | 0 | 5 | 0 |
| q-security_privacy-029 | 6 | 0 | 6 | 0 |
| q-security_privacy-030 | 9 | 0 | 9 | 0 |
| q-security_privacy-032 | 1 | 0 | 1 | 0 |
| q-security_privacy-034 | 7 | 0 | 7 | 0 |
| q-security_privacy-035 | 5 | 0 | 5 | 0 |
| q-technical_power_user-022 | 1 | 0 | 1 | 0 |
| q-technical_power_user-027 | 7 | 0 | 7 | 0 |
| q-technical_power_user-029 | 5 | 0 | 5 | 0 |
| q-technical_power_user-031 | 2 | 0 | 2 | 0 |
| q-technical_power_user-032 | 2 | 0 | 2 | 0 |
| q-technical_power_user-033 | 4 | 0 | 4 | 0 |
| q-troubleshooting-026 | 2 | 0 | 2 | 0 |
| q-troubleshooting-027 | 6 | 0 | 6 | 0 |
| q-troubleshooting-028 | 5 | 0 | 5 | 0 |
| q-vague_requirement-022 | 2 | 0 | 2 | 0 |
| q-vague_requirement-027 | 3 | 0 | 3 | 0 |
| q-vague_requirement-029 | 3 | 0 | 3 | 0 |
| q-web_profile-022 | 3 | 0 | 3 | 0 |
| q-web_profile-024 | 2 | 0 | 2 | 0 |
| q-web_profile-026 | 7 | 0 | 7 | 0 |
| q-web_profile-027 | 6 | 0 | 6 | 0 |
| q-web_profile-030 | 6 | 0 | 6 | 0 |
| q-web_profile-031 | 7 | 0 | 7 | 0 |
| q-web_profile-033 | 2 | 0 | 2 | 0 |
| q-windows_desktop-024 | 1 | 0 | 1 | 0 |
| q-windows_desktop-026 | 5 | 0 | 5 | 0 |
| q-windows_desktop-032 | 3 | 0 | 3 | 0 |
| q-windows_desktop-034 | 5 | 0 | 5 | 0 |

197 条记录覆盖 48 条 query。

## 3. 回归检查案例

**q-beginner-023** — The dsh-dual-browser plugin can run hidden or visible — where is that mode stored, and does it remember my choice after I restart the Harness?

| 候选 repo | object | answers | 新标签 | 对象证据（README 摘录） |
|---|---|---|---|---|
| Shad0wwa1ker/dsh-browser-mode | different | none | not_relevant | DeepSeek Harness（DSH）插件包：新增一个「浏览器操作」会话模式，浏览器来源可在运行时切换（默认 Edge），其它会话在用户明确同意前无法打开浏览器。 |
| wqty123/dsh-browser | different | none | not_relevant | 让 DSH 在内置浏览器、桌面侧栏或本机 Chrome、Edge 中打开网页、读取内容、填写表单和下载文件。 |

**q-advanced_dsh_user-021** — The install block for the hacker terminal theme only gives a GitHub URL — does the package register its own patch entry, and do I need to restart `dsh web` or is reloading the page enough?

| 候选 repo | object | answers | 新标签 | 对象证据（README 摘录） |
|---|---|---|---|---|
| 10086ggqq/dsh_theme_terraria | different | none | not_relevant | # dsh_theme_terraria

> 把 DeepSeek Harness 的 Web UI 换成一整块泰拉瑞亚（Terraria）像素世界——向导陪你写代码。 |
| chengwill45-bot/dsh-hacker-terminal-theme | different | none | not_relevant | # DSH Hacker Terminal Theme

A standalone hacker-terminal theme plugin for the DeepSeek Harness Web UI. |

目标插件分别是 `SiliconSailor/dsh-dual-browser` 与 `XiaoluoFoxington/dsh-theme-hacker-terminal`；两份期望证据分别是 `plugin-data/dsh-browser/settings.json` 与目标主题自身的安装/重载说明。

## 4. 证据与 heading 变更

- evidence 变更记录 **387** 条（降级 pair 的旧引文移出指标集合、保留在审计记录）
- heading 修正 **6** 处：保留集内 4 处、仅审计记录 2 处
- v2 时代无 chunk_id 的 evidence 通过正文索引补全 **262** 条，其 `readme_section` 保持原样不改写

| query | chunk_id | 原 heading（错误） | 修正后 |
|---|---|---|---|
| q-security_privacy-016 | `md_cap512-9f0b6295f6c138dd` | English > Installation and quick start > Standalone CLI | English > Dynamic Analysis (Phase B) > Lockfile dependency intelligence > Bun |
| q-security_privacy-034 | `md_cap512-b6d3bafbc9a79766` | dsh-mem > Concurrency | dsh-mem > How it compares to a claude-mem adapter |
| q-technical_power_user-003 | `md_cap512-0e56f1ba6b001873` | dsh-copy-image > English > Known limitations | dsh-copy-image > English > Fixed in 0.2.0 |
| q-technical_power_user-005 | `md_cap512-52cc4fc54015811e` | dsh-compaction-manager > How compaction runs | dsh-compaction-manager > Install |
| q-technical_power_user-027 | `md_cap512-2c487cc185545863` | 安装 | 能力 |
| q-windows_desktop-007 | `md_cap512-c94c0879f8616cf1` | dsh-plugin-health > When DSH will not start at all | dsh-plugin-health > What 3.x promises |

## 5. v3 vs v3.1 复评（同一批冻结排名）

**v3-dev** — strict relevant 466, partial 489, judged 2532

| system | R@10 | MRR | nDCG@10 | graded nDCG@10 | lenient R@10 | evidence hit@10 | span recall@10 | full evidence@10 | unjudged@10 | docQA nDCG@5 |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | 0.7502 | 0.8269 | 0.7247 | 0.6415 | 0.5339 | 0.9181 | 0.4519 | 0.1988 | 0.1994 | 0.8308 |
| Qwen3 + heading | 0.7835 | 0.6924 | 0.6681 | 0.7184 | 0.8054 | 0.9532 | 0.6369 | 0.2398 | 0.2111 | 0.7825 |
| frozen hybrid | 0.8307 | 0.8797 | 0.7964 | 0.7328 | 0.6618 | 0.9708 | 0.5794 | 0.2398 | 0.1415 | 0.8781 |

**v3.1-dev** — strict relevant 381, partial 377, judged 2532

| system | R@10 | MRR | nDCG@10 | graded nDCG@10 | lenient R@10 | evidence hit@10 | span recall@10 | full evidence@10 | unjudged@10 | docQA nDCG@5 |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | 0.7955 | 0.8037 | 0.7498 | 0.6836 | 0.6289 | 0.8713 | 0.5435 | 0.4035 | 0.1994 | 0.8924 |
| Qwen3 + heading | 0.7915 | 0.6386 | 0.6462 | 0.6954 | 0.8302 | 0.8889 | 0.6697 | 0.3977 | 0.2111 | 0.7232 |
| frozen hybrid | 0.8525 | 0.8505 | 0.8028 | 0.7523 | 0.7199 | 0.9298 | 0.6387 | 0.4386 | 0.1415 | 0.9158 |

## 6. 两种口径：overall@10 与 overall@pool-depth

`overall@10` = 所有 query 都按实际输出的 top-10 计分（3A/3B/3C 原口径）；`overall@pool-depth` = discovery 按 10、docQA 按 5 计分（每条 query 用其成池深度）。两者定义不同，不可混用。

| qrels | 口径 | system | R@10 | nDCG@10 | MRR | spanR@10 | unjudged@10 |
|---|---|---|---|---|---|---|---|
| v3 | @10 | BM25 | 0.7502 | 0.7247 | 0.8269 | 0.4519 | 0.1994 |
| v3 | @10 | Qwen3 + heading | 0.7835 | 0.6681 | 0.6924 | 0.6369 | 0.2111 |
| v3 | @10 | frozen hybrid | 0.8307 | 0.7964 | 0.8797 | 0.5794 | 0.1415 |
| v3 | @pool-depth | BM25 | 0.7352 | 0.7162 | 0.8269 | 0.4323 | 0.0000 |
| v3 | @pool-depth | Qwen3 + heading | 0.7749 | 0.6639 | 0.6924 | 0.6262 | 0.0000 |
| v3 | @pool-depth | frozen hybrid | 0.7933 | 0.7780 | 0.8797 | 0.5404 | 0.0000 |
| v3_1 | @10 | BM25 | 0.7955 | 0.7498 | 0.8037 | 0.5435 | 0.1994 |
| v3_1 | @10 | Qwen3 + heading | 0.7915 | 0.6462 | 0.6386 | 0.6697 | 0.2111 |
| v3_1 | @10 | frozen hybrid | 0.8525 | 0.8028 | 0.8505 | 0.6387 | 0.1415 |
| v3_1 | @pool-depth | BM25 | 0.7896 | 0.7477 | 0.8027 | 0.5377 | 0.0000 |
| v3_1 | @pool-depth | Qwen3 + heading | 0.7798 | 0.6424 | 0.6370 | 0.6580 | 0.0000 |
| v3_1 | @pool-depth | frozen hybrid | 0.8408 | 0.7991 | 0.8490 | 0.6328 | 0.0000 |

注：`@pool-depth` 的 unjudged@10 恒为 0，因为池就是按这三个系统的输出深度建立的——这是定义使然，不是「判定完整」的证据。

## 7. 分组结果（v3.1，按各任务主口径）

discovery 取 @10，docQA 取 @5（docQA 池深为 5）。

| system | discovery nDCG@10 | discovery R@10 | semantic nDCG@10 | docQA nDCG@5 | docQA R@5 | docQA 6–10 判定覆盖 |
|---|---|---|---|---|---|---|
| BM25 | 0.6319 | 0.6634 | 0.3677 | 0.8924 | 0.9474 | 0.1026 |
| Qwen3 + heading | 0.5777 | 0.7089 | 0.6259 | 0.7232 | 0.8684 | 0.0500 |
| frozen hybrid | 0.7057 | 0.7450 | 0.5352 | 0.9158 | 0.9605 | 0.3632 |

## 8. hybrid − BM25 配对 bootstrap（10,000 次）

| qrels:口径 | metric | Δ | 95% CI | P(Δ>0) |
|---|---|---|---|---|
| v3:at10 | ndcg@10 | +0.0716 | [+0.0480, +0.0960] | 1.0000 |
| v3:at10 | recall@10 | +0.0805 | [+0.0512, +0.1130] | 1.0000 |
| v3:at10 | mrr | +0.0529 | [+0.0211, +0.0848] | 0.9994 |
| v3:at10 | evidence_hit@10 | +0.0526 | [+0.0175, +0.0936] | 0.9987 |
| v3:at10 | span_recall@10 | +0.1275 | [+0.1017, +0.1558] | 1.0000 |
| v3:pool | ndcg@10 | +0.0618 | [+0.0379, +0.0866] | 1.0000 |
| v3:pool | recall@10 | +0.0581 | [+0.0286, +0.0901] | 1.0000 |
| v3:pool | mrr | +0.0529 | [+0.0211, +0.0848] | 0.9994 |
| v3:pool | evidence_hit@10 | +0.0526 | [+0.0175, +0.0936] | 0.9987 |
| v3:pool | span_recall@10 | +0.1082 | [+0.0828, +0.1348] | 1.0000 |
| v3_1:at10 | ndcg@10 | +0.0531 | [+0.0279, +0.0785] | 1.0000 |
| v3_1:at10 | recall@10 | +0.0570 | [+0.0282, +0.0894] | 1.0000 |
| v3_1:at10 | mrr | +0.0468 | [+0.0138, +0.0799] | 0.9976 |
| v3_1:at10 | evidence_hit@10 | +0.0585 | [+0.0175, +0.1053] | 0.9978 |
| v3_1:at10 | span_recall@10 | +0.0951 | [+0.0631, +0.1281] | 1.0000 |
| v3_1:pool | ndcg@10 | +0.0514 | [+0.0261, +0.0766] | 1.0000 |
| v3_1:pool | recall@10 | +0.0512 | [+0.0246, +0.0818] | 1.0000 |
| v3_1:pool | mrr | +0.0463 | [+0.0131, +0.0791] | 0.9974 |
| v3_1:pool | evidence_hit@10 | +0.0585 | [+0.0175, +0.1053] | 0.9978 |
| v3_1:pool | span_recall@10 | +0.0951 | [+0.0631, +0.1281] | 1.0000 |

## 9. v3 → v3.1 得分变化最大的 query（hybrid @10）

| query | subtype | relevant 数 | partial 数 | nDCG v3 | nDCG v3.1 | Δ |
|---|---|---|---|---|---|---|
| q-vague_requirement-022 | configuration | 2→1 | 1→0 | 0.8503 | 0.3869 | -0.4635 |
| q-technical_power_user-029 | limitations | 5→1 | 1→0 | 0.8841 | 0.4307 | -0.4534 |
| q-security_privacy-032 | troubleshooting | 2→1 | 0→0 | 1.0000 | 0.6309 | -0.3691 |
| q-devops_infra-030 | commands | 3→1 | 0→0 | 0.3172 | 0.0000 | -0.3172 |
| q-web_profile-026 | usage | 6→1 | 2→0 | 0.6156 | 0.3010 | -0.3146 |
| q-troubleshooting-028 | capabilities | 5→1 | 1→0 | 0.8297 | 0.6309 | -0.1988 |
| q-vague_requirement-029 | limitations | 2→1 | 2→0 | 0.6131 | 1.0000 | +0.3869 |
| q-vague_requirement-027 | capabilities | 2→1 | 2→0 | 0.6131 | 1.0000 | +0.3869 |
| q-beginner-030 | commands | 4→1 | 2→0 | 0.6367 | 1.0000 | +0.3633 |
| q-technical_power_user-027 | capabilities | 7→1 | 1→0 | 0.6453 | 1.0000 | +0.3547 |
| q-devops_infra-025 | usage | 7→1 | 1→0 | 0.7900 | 1.0000 | +0.2100 |
| q-security_privacy-025 | usage | 2→1 | 1→0 | 0.7904 | 1.0000 | +0.2096 |

