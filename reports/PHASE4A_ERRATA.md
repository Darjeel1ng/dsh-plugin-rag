# Phase 4A 审计勘误（保留原始记录）

本文件修正 Phase 4A 报告与验收记录中被审计指出的四处问题。**4A 的生成记录一字未改**：
`results/phase4a/acceptance/*.json` 仍是当时的原文，这里只做三方对照，并给出 4B 的回归结果。

三列一律来自文件，不来自记忆：

- **冻结 README 写了什么** —— `data/index/content.sqlite` 里的冻结 chunk 原文（附 chunk_id）
- **本次 prompt 里有什么** —— `results/phase4a/acceptance/*.json::evidence[].quote`（4A 实际送入模型的文本）
- **答案说了什么** —— 同文件 `generation.text`

证据表由 `scripts/build_phase4a_errata.py` 生成，落盘 `results/phase4b/phase4a_errata.json`。

---

## R1 Gmail 应用密码与自建客户端 OAuth2 是并列的两种方式

| | 内容 |
|---|---|
| **冻结 README** | `lucagiftzek/dsh-mail`，chunk `md_cap512-7579794561f92aaa`（`dsh-mail` 段）：<br>“Gmail or Microsoft 365 / Outlook.com (**OAuth2 with your own client, or a Gmail app password**)” |
| **本次 prompt** | **在**：4A q1 的第 [9] 块就是该 chunk（`prompt_had.chunk_in_prompt = true`） |
| **4A 答案** | “该插件明确支持 Gmail 账号，且**通过 OAuth2 方式连接（需使用 Gmail 应用密码或自建客户端）**[9]” |
| **判定** | 误读。原文是“OAuth2（自建客户端）**或** app password”两个并列选项，答案把 app password 归进了 OAuth2 |
| **类别** | `model_misread` —— 段落已在上下文里 |

## R2 charonpi/dsh-mail 的安装命令在 README 里，4A 却断言文档没提供

| | 内容 |
|---|---|
| **冻结 README** | `charonpi/dsh-mail`，chunk `md_cap512-c204613e6a8ebd6a`（`安装 > 命令行 dsh web 用户`）：<br>```dsh plugin --profile web add github:charonpi/dsh-mail``` |
| **本次 prompt** | **不在**：q1 只给了 charonpi 的第 1 块（`dsh-mail` 开头），`prompt_had.chunk_in_prompt = false` |
| **4A 答案** | “文档未提供具体的命令行安装指令或配置界面入口，仅说明支持标准协议 [7]” |
| **判定** | 上下文缺失导致的过度断言。正确说法只能是“当前证据未包含安装段”，不能说文档没有 |
| **类别** | `passage_not_in_context`（结论层面升级成 `over_assertion`） |

## R3 README 写了 headless / 未注入 settings service 时的配置回退

| | 内容 |
|---|---|
| **冻结 README** | `lucagiftzek/dsh-mail`，chunk `md_cap512-dbe96d8275971bcd`（第 15/25 块，`Accounts > DSH 0.1 and DSH 0.2`）：<br>“**Without a settings service (headless, or `settings` not injected)**, the plugin reads the row config, the old section and `~/.dsh/mail/settings.json`.” |
| **本次 prompt** | **不在**：4A 只给了该仓库第 1 块（轮转策略 1 块/仓库） |
| **4A 答案** | “文档未明确说明其是否支持完全无界面的 headless 环境运行” |
| **判定** | 部分可答被当成完全不可答。这段能回答**配置读取回退**；但“端到端无界面安装/认证是否可行”仍需各自证据 —— 两件事不能混为一谈 |
| **类别** | `passage_not_in_context` |

## R4 q3 把只属于一个仓库的服务商清单写成两个仓库都支持

| | 内容 |
|---|---|
| **冻结 README（正面）** | `lucagiftzek/dsh-mail`，chunk `md_cap512-`…（`What is in version 0.2` 段，含 “Tzekos Mail (webmail agent API…)” 与 Lettermint / Resend / AgentMail 列表） |
| **冻结 README（反面）** | `charonpi/dsh-mail` 的开头段列的是 QQ / 腾讯企业邮 / 163 / 126 / Gmail / Outlook / iCloud / Yahoo / Zoho / Fastmail + 任意自建 IMAP/SMTP；**没有** Tzekos / Lettermint / SendGrid / AgentMail / POP3 |
| **本次 prompt** | 两仓库都在：q3 的 16 块里同时有 lucagiftzek 与 charonpi 的段落 |
| **4A 答案** | “**Both repositories support** … Tzekos Mail, Lettermint, Resend, Twilio SendGrid, and AgentMail [2][3][7]” |
| **判定** | 过度断言。句子里引了两个仓库的段落，并不等于**清单里的每一项**都得到两个仓库支持；必须逐项比对“仓库 × 能力 × 引文” |
| **类别** | `over_assertion` |

> 这一条同时暴露了检查器的不足：原先只看“同一句是否引了两个仓库”会判通过。
> 4B 改为在 “both/either” 之后 600 字符窗口内查找只属于单一仓库的能力词，
> 并对每条陈述要求“仓库–能力–引文”三者一致。

---

## 回归结果（4A 原始 → 新 v1 → 新 v2）

`scripts/run_phase4b_regressions.py` 用 q1/q3 两个问题在三种条件下复跑同一套检查
（`results/phase4b/regressions.json`）。检查只在**适用**时有意义，因此给的是 `通过/适用`：

| 检查 | 4A 原始 | 新 v1（4A 选段 + 新提示词/检查） | 新 v2（按章节选段） |
|---|---|---|---|
| R1 认证是并列选项 | 1/2 | **2/2** | 0/1（另 1 例答案未涉及认证） |
| R2 给出 charonpi 安装命令 | 1/2 | 1/2 | 1/2 |
| R3 headless 配置回退 | 0/2 | 0/2 | **1/2** |
| R4 不把单仓库清单写成 Both | 1/2 | **2/2** | **2/2** |

结论：

1. **R4 已修复**，且是通用的：提示词第 9 条 + 检查器升级后，两种选段都不再出现 “Both … Tzekos”。
2. **R3 只被 v2 部分修复**：按章节选段能把第 15 块的 headless 段落找回来（q1/v2 的答案确实引用了
   `~/.dsh/mail/settings.json`），但 v1 在 3.8 K 预算下仍选不到。R3 属于选段问题，不是提示词问题。
3. **R2 仍未修复**：在 3.8–3.9 K 的 prompt 里，charonpi 的安装命令块排不进预算。
   q1/v2 的答案改成了列举配置细节，仍然没有那条命令。这是**预算约束**，不是策略错误。
4. **R1 在 v2 上反而退步**（0/1）：q1/v2 的答案转向 settings/文件路径，没有再写认证方式。
   也就是说，“段落进 prompt” 并不自动等于 “这一句被正确表述”。
5. **这三条回归样例本身是 4B 选段策略的开发信号**（v2 的章节先验与安装命令奖励正是看着它们调的）。
   因此它们只能说明“修复方向有效”，不能当作效果证据；效果证据是下面 36 题 held-out dev。

原始文件：`results/phase4b/phase4a_errata.json`（三方对照）、
`results/phase4b/regressions.json`（复跑）、`results/phase4a/acceptance/`（未被改写的 4A 记录）。
