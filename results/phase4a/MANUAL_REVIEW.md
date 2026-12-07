# Phase 4A 验收逐例人工复核

本文件是 `results/phase4a/acceptance/` 下四份记录的人工判读。机器只负责
“引用编号能否解析”“编号指向的段落是否被真正送进模型”“陈述里的标识符是否出现在被引段落里”；
“模型看对了段落却写错了结论”只能人工看，结论记在这里。

- 记录版本：`results/phase4a/acceptance/ACCEPTANCE.json`（2026-12-06 最后一次全量运行）
- 模型：`Qwen/Qwen3.5-4B` @ `851bf6e8`，bf16，greedy，`enable_thinking=false`
- 检索：frozen hybrid（rrf_k=10, w_bm25=1.5, w_dense=1.0，depth 10，≤3 chunks/repo）
- 判读依据：`<qid>.json` 里的 `evidence[].quote` 就是**实际送入模型**的文本；来源列给出的
  URL 就是按该 chunk 的冻结元数据生成的链接；`citation_link_check.json` 另做了 12 条 HTTP 复核。

## 总览

| 例 | 类型 | 引用编号全部可解析 | 陈述与原文一致 | 结论 |
|---|---|---|---|---|
| q1 | 多条件发现（headless + Gmail，中文） | 是（[9] [7]） | 大体一致；两处措辞过度 | **部分通过**：候选与配置步骤正确，headless 结论正确标为“证据未说明”；但把 lucagiftzek 的“无额外服务进程”写成本文有据，属过度概括 |
| q2 | 指定仓库问答（lucagiftzek/dsh-mail） | 是（[1] [4] [7]） | 一致 | **通过**：命令、凭据、`imap.gmail.com`/`smtp.gmail.com` 均可逐字核对 |
| q3 | 跨仓库比较（charonpi vs lucagiftzek，同名） | 是（[6] [1] [8] [2] [3] [7]） | 部分一致 | **部分通过**：安装命令、归属正确；账户类型用一句 “Both …” 把只属于 lucagiftzek 的列表套到两个仓库上 |
| q4 | 证据不足（协议 / profile / Node 版本） | 是（[1] [2] [4]） | 一致 | **通过**：先答 IMAP/POP3 与 web profile，再明确写“未提及 Node.js 版本” |

机器检查（`ACCEPTANCE.json.totals`）：4 例共 **0 个非法引用编号**、**0 处跨仓库归属冲突**、
**4 条 pinned 链接 HTTP 复核通过**、10 条 `head_only` 链接按设计不可核验但 sha256 与冻结值一致。

---

## q1 多条件发现

**检索（10 个 repo）**：`liceses/dsh-memes-reply` … `charonpi/dsh-mail`(7) … `lucagiftzek/dsh-mail`(9)。
前 6 名是中文 README 的无关插件（中文查询被 BM25 的 CJK 单字切分放大），两个 mail 插件分别在第 7、9 名。

**答案要点逐条核对**

| 答案陈述 | 引用 | 原文是否支持 |
|---|---|---|
| `dsh plugin --profile web add @lucagiftzek/dsh-mail` / `… github:lucagiftzek/dsh-mail` | [9] | 支持。原文代码块逐字包含两条命令 |
| 重启 `dsh web`，在 Settings → Mail 添加账号 | [9] | 支持。“# restart dsh web, then add an account in Settings, Mail” |
| 支持 Gmail app password / 自建 OAuth2 客户端 | [9] | 支持。“OAuth2 with your own client, or a Gmail app password” |
| charonpi/dsh-mail 走标准 IMAP/SMTP，不依赖厂商私有接口 | [7] | 支持（中文原文：“走的是标准 IMAP/SMTP 协议，不是某个厂商的私有接口”） |
| “两个插件均声明为纯 Host 插件或运行在 DSH host 上，**无需额外服务进程** [7][9]” | [7][9] | **部分不成立**。“不需要额外服务进程”只出现在 [7]（charonpi）；[9] 只说 “Everything runs on your DSH host”。这是一处跨段落过度概括 |

**headless 结论**：`文档未明确说明…是否支持完全无界面的 headless 环境运行`——与证据一致，
`gap_statement=true`。补充：lucagiftzek 的 README **确实**有一句 “Without a settings service
(headless, or `settings` not injected)…”，它在 25 个 chunk 中的第 15 个
（`chunk_index=14`，标题 `Accounts > DSH 0.1 and DSH 0.2`），而 q1 的轮转策略只给了
lucagiftzek 1 块（idx 0），所以模型没看到。属于下文 §“检索到了但没选进上下文”。

**判定**：部分通过。候选、命令、配置入口均正确；一处“无需额外服务进程”过度概括（[9] 不支持）。

## q2 指定仓库问答

**检索**：`lucagiftzek/dsh-mail` 第 1 名。因问题点名仓库，选择策略改为“读该 README 的全部
chunk”（16 块，6,871 prompt tokens），Accounts 表格因此进入上下文——这是本轮修复的关键。

| 答案陈述 | 引用 | 原文 |
|---|---|---|
| `dsh plugin --profile web add @lucagiftzek/dsh-mail` 或 `… github:lucagiftzek/dsh-mail` | [1] | 代码块：“dsh plugin --profile web add @lucagiftzek/dsh-mail” / “# or from GitHub: dsh plugin --profile web add github:lucagiftzek/dsh-mail” |
| App password 需要 2-Step Verification | [4] | 表格行：“\| Google \| imap.gmail.com \| smtp.gmail.com \| app password (2-Step Verification required), or OAuth2 with your own client \|” |
| IMAP 主机 `imap.gmail.com`，SMTP 主机 `smtp.gmail.com` | [4] | 同上行前两列 |
| OAuth2 需要自建 OAuth client，scope 为 `https://mail.google.com/` | [7] | “Scope requested: `https://mail.google.com/` (IMAP and SMTP).” |

**判定**：通过。四条陈述都能在对应编号的原文里逐字找到；链接为 `head_only`（该仓库冻结时没有
commit_sha），`citation_link_check.json` 显示原始文件 sha256 与冻结值一致、引文 100% 出现在文件里。

## q3 跨仓库比较

**检索**：10 个 repo 里有 7 个是 `lucagiftzek/*` 的其他插件（“More plugins by the same author”），
原因是查询里出现了所有者名。修复后选择策略只保留被点名的两个仓库，按 README 顺序交错各取 8 块。

| 答案陈述 | 引用 | 原文是否支持 |
|---|---|---|
| lucagiftzek 安装命令 `dsh plugin --profile web add github:lucagiftzek/dsh-mail` | [1] | 支持 |
| charonpi 安装命令 `dsh plugin --profile web add github:charonpi/dsh-mail`，desktop profile 只能走 GUI | [8]/[6] | 支持（[8] 命令行用户段，[6] 安装段的 desktop 说明） |
| “Both repositories support … Tzekos Mail, Lettermint, Resend, Twilio SendGrid, AgentMail [2][3][7]” | [2][3][7] | **不成立**。这份清单来自 lucagiftzek 的 [3]/[7]；[2]（charonpi 开头）列的是 QQ/163/Gmail/Outlook 等服务商预设，没有 Tzekos/Lettermint/SendGrid/AgentMail |
| headless：[2] 说 charonpi 是纯 Host 插件、无需额外进程；[1] 说 lucagiftzek 全部跑在 DSH host 上 | [2][1] | 支持引用本身，但把“纯 Host 插件”读成“headless 更确定”是引申 |
| “the provided passages do not explicitly use the term headless” | — | 对上下文而言成立；对语料而言不成立（lucagiftzek 另有 headless 段落未入上下文） |

机器把第 3 条标成 `shared_claims_single_source`（“Both …” 句式）。它没有触发
`attribution_conflicts`，因为该句确实同时引了两个仓库的段落——错误在“把一个仓库的清单安到两个仓库上”，
属于**模型看到了证据却答错**这一类。

**判定**：部分通过。安装命令与仓库归属正确（A 的安装步骤没有落到 B 名下），但账户类型被过度合并。

## q4 证据不足

| 答案陈述 | 引用 | 原文 |
|---|---|---|
| 支持 IMAP 和 POP3 收件协议 | [1] | “IMAP, POP3, SMTP and OAuth2 accounts.” |
| 装到 `web` profile | [1] | “dsh plugin --profile web add @lucagiftzek/dsh-mail” |
| “提供的文档中未提及所需的 Node.js 版本” | [2][4] | 16 块上下文（整篇 README 的 16 个 chunk）里确实没有 Node 版本要求；`gap_statement=true` |

**判定**：通过。答案短、先答有据部分、再点名缺失项，没有编造版本号。

---

## 跨例观察

1. **引用编号从不越界**：4 例 0 个非法编号。编号在证据选定后才分配，模型只看到 `[1]…[N]`，
   `check_answer` 再把它们映射回 chunk 与 URL。
2. **“Both …” 是最容易出错的句式**：2,000 余字里只出现一次，且正好是唯一的实质性错误。
   机器只能提示“同一句同时引了两个仓库”，无法判断清单归属，仍需人工看。
3. **同名仓库不再互相串**：q3 的两条安装命令分别引到 [1] 和 [8]，没有出现“A 的步骤出现在 B 名下”。
4. **点名仓库的上下文深度是决定性的**：q2 第一版只给 3 个 chunk（冻结证据预算），模型因此答
   “README 没有列出 Gmail 主机名”；把同一 README 的其余 chunk 补进上下文后，表格进入 prompt，
   答案立刻正确。这是本轮最重要的修复。

## 补充：第 5 个 dev 问题（不在四类验收内）

`results/phase4a/extra_check_attribution.json`：

> “Which DSH plugin lets an agent send email, and what are its install commands?”

- 非法引用编号 **0**。
- 程序抓到 **1 条跨仓库归属冲突**：末句 “reading mailboxes is the job of the `dsh-email` plugin [1]”
  的 `dsh-email` 指 `LaynePeng/dsh-email`，`[1]` 却是 `boldandigital/dsh-mailgun` 的段落。
- 程序抓不到、人工能看到 1 条：要点标题是 `LaynePeng/dsh-email`，紧随的 “Capability” 子句引 `[10]`
  （`charonpi/dsh-mail`）。仓库名在上一行，句级检查拿不到这个上下文（报告 §7 第 8 条）。
- 同一 prompt 在两个独立进程各跑一次，生成文本逐字相同 → greedy 可复现，C 类错误是稳定偏差。

