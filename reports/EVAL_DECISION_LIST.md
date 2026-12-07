# 待裁决清单（99 项）

- dataset_id: `sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`
- 原文引用均来自冻结 README；复核时逐条校验能否在本地文本中找到
- 状态：✅ 已确认（3）· ⏸ 待定（7）· 🔎 本轮已复核（89）

| 状态 | 数量 |
|---|---:|
| ✅ 已确认 | 3 |
| ⏸ 待定 | 7 |
| 🔎 已复核 | 89 |

**本轮 89 项复核建议分布**

| 处理动作 | 数量 |
|---|---:|
| 保持+记录说明 (`keep_with_note`) | 20 |
| 部分满足 (`partially_relevant`) | 18 |
| 建议补引文 (`add_evidence`) | 18 |
| 相关（保持） (`keep_relevant`) | 15 |
| 证据不足 (`incomplete_evidence`) | 12 |
| 建议加入 (`add_relevant`) | 3 |
| 不相关 (`remove_relevant`) | 3 |
| **合计** | **89** |

已确认的 3 项（保持原裁决）：`remove_relevant`×2、`keep_relevant`×1


## ① 多项要求未全部满足

### `q-advanced_dsh_user-004` · dev · plugin_discovery/semantic

**题目：** The group chats I already live in should be able to reach an agent running on my own Windows machine, with the messaging stack provisioned for me instead of me wiring it together by hand.

**要求：** reach the agent from group chats; agent on a local Windows machine; messaging stack provisioned, not hand-wired

- **`D001` · `Alphainfix/wechat-clawbot`** — ✅ 已确认 · 旧建议 `partially_relevant` → 最终裁决 `incorrect_relevance` (`remove_relevant`)
  - 审计观察：Query asks group chats, yet wechat-clawbot's Limitations says 'No group chats' and dsh-telegram-duty's FAQ says it ignores groups; two of three relevant repos cannot do the primary need.
  - 原文：No group chats. [wechat-clawbot > Limitations]
  - 出处：https://github.com/Alphainfix/wechat-clawbot/blob/dbe77afd7eaf51934ea91295942aa11b7c5b9781/README.md
  - 建议理由：审计判定 partial：Expansion reason shows a plugin-managed WeChat bridge to local DSH, but the README Limitations says 'No group chats', which is the query's primary requirement.
  - 裁决依据：群聊是本题核心要求；README Limitations 明确写 "No group chats."，该仓库无法满足主需求，判定为不相关。 | 依据原文: No group chats.

- **`D002` · `luzhengyangtx/dsh-telegram-duty`** — ✅ 已确认 · 旧建议 `partially_relevant` → 最终裁决 `incorrect_relevance` (`remove_relevant`)
  - 审计观察：Telegram bridge that long-polls a whitelisted chat id and wakes local DSH, but its FAQ says it will not answer messages in groups.
  - 原文：🔐 **Whitelist** — only your own chat id is served; other senders are logged and ignored. [dsh-telegram-duty > Features]
  - 出处：https://github.com/luzhengyangtx/dsh-telegram-duty/blob/HEAD/README.md
  - 建议理由：审计判定 partial：Telegram bridge that long-polls a whitelisted chat id and wakes local DSH, but its FAQ says it will not answer messages in groups.
  - 裁决依据：群聊是本题核心要求；README FAQ 直接回答 "Will the bot answer messages in groups? No — the whitelist only serves your own chat id; everything else is logged and ignored."，判定为不相关。 | 依据原文: Will the bot answer messages in groups? No — the whitelist only serves your own chat id; everything else is logged and ignored.

### `q-advanced_dsh_user-009` · dev · plugin_discovery/technical_capability

**题目：** I want to register my own right-sidebar tab type through `ctx.sidebarRightTabs` and the keyed `sidebar.right.pane.tab` seat, and keep the iframe inside it alive when I switch to another tab and back.

**要求：** register a right-sidebar tab type via ctx.sidebarRightTabs; body in the keyed sidebar.right.pane.tab seat; iframe survives switching to another tab and back

- **`D003` · `ApeInCodeMountain/llm-wiki-sidebar`** — ⏸ 待定 · 动作 `incomplete_evidence` · decision `—`
  - 审计观察：Reason shows ctx.sidebarRightTabs registration and the keyed seat, but the tab renders markdown, not a persistent iframe.
  - 原文：**📚 LLM Wiki sidebar tab** — sectioned page catalog (entities / concepts / comparisons / queries), search by slug/title/tag, quality markers (`conf: low`, `contested`), one-click open as a file resource, a refresh button, and the page-refresh shortcut bound to the product command. [llm-wiki-sidebar > Features]
  - 出处：https://github.com/ApeInCodeMountain/llm-wiki-sidebar/blob/4aeb61c16cff8717d1810402f238f6d556bcff9c/README.md
  - 建议理由：冻结 README 证据不足：全文无 iframe、无 keepMounted、无 tab 切换后持续运行的表述；缺少「面板承载 iframe 且切换后仍存活」的直接证据。

- **`D004` · `SyaJask/dsh-2sidebar`** — ⏸ 待定 · 动作 `incomplete_evidence` · decision `—`
  - 审计观察：Registers a tab type and the keyed seats; its README keeps tree state only while the tab is mounted, so nothing survives a tab switch.
  - 原文：`cordis.patch.yml` inserts one profile row; `keepMounted: true` keeps the body alive across tab switches, so the tree state survives. [dsh-2sidebar > How it works]
  - 出处：https://github.com/SyaJask/dsh-2sidebar/blob/HEAD/README.md
  - 建议理由：冻结 README 证据不足：`keepMounted: true` 只说明 body 跨 tab 保持挂载、tree 状态存活；缺少「面板承载的是 iframe」这一条。

- **`D005` · `Wilyte/dsh-codegraph-search`** — ⏸ 待定 · 动作 `incomplete_evidence` · decision `—`
  - 审计观察：Registration and keyed seat are shown; no evidence of an iframe kept alive across sibling tabs.
  - 原文：Switching tabs no longer re-runs the search: results, scroll position and expansion state are preserved. [dsh-codegraph-search > English > Usage]
  - 出处：https://github.com/Wilyte/dsh-codegraph-search/blob/HEAD/README.md
  - 建议理由：冻结 README 证据不足：只有状态恢复（结果/滚动位置/展开状态）；缺少 iframe 或 body 跨 tab 保持挂载的说明。

- **`D006` · `ice-ai-lab/dsh-plugin-pi-ui`** — ⏸ 待定 · 动作 `incomplete_evidence` · decision `—`
  - 审计观察：Takes over the files kind via ctx.sidebarRightTabs and supplies the keyed body; iframe persistence is not shown.
  - 原文：`ctx.sidebarRightTabs.register(...)` claims the shipped file view's kind — the `files` kind — at `extension` priority, the band a type from outside the product may use to take a builtin kind over, and the keyed `sidebar.right.pane.tab` seat supplies the body under this type's own id. [dsh-plugin-pi-ui > Understand the implementation > The explorer as a right-column tab type]
  - 出处：https://github.com/ice-ai-lab/dsh-plugin-pi-ui/blob/HEAD/README.md
  - 建议理由：冻结 README 证据不足：全文无 iframe / keepMounted；持久化仅涉及内存中的设置与几何值。

- **`D007` · `jimorsm/dsh-browser-view`** — ⏸ 待定 · 动作 `incomplete_evidence` · decision `—`
  - 审计观察：Registers a tab and renders live browser content into the keyed seat, but tab-switch persistence is not stated.
  - 原文：| Seat | Kind | What lands there | | --- | --- | --- | | `sidebar.right.pane.tab` | keyed, session | the tab body | | `sidebar.right.pane.tab.title` | keyed, session | the chip text and glyph | [dsh-browser-view · Live Browser View for DeepSeek Harness (DSH) > Interface seats]
  - 出处：https://github.com/jimorsm/dsh-browser-view/blob/HEAD/README.md
  - 建议理由：冻结 README 证据不足：`keepMounted` 的语境是切换 chips（像素/DOM/捕获通道），不是 tab 切换；缺少 tab 切换后 iframe 持续运行的说明。

- **`D008` · `wyzh0117/dsh-notebook`** — ⏸ 待定 · 动作 `incomplete_evidence` · decision `—`
  - 审计观察：Same two-phase registration shown; no evidence the iframe survives a tab switch.
  - 原文：1. the tab **body** into the keyed slot `sidebar.right.pane.tab`, under `key: 'dsh-notebook'`; 2. the tab **type** into `ctx.sidebarRightTabs.register({ id: 'dsh-notebook', kind: 'dsh-notebook', priority: 'extension', title, guide: [{ id, order: 60, title, description, icon }] })`. [dsh-notebook > Compatibility > Where the page lives — the official right sidebar]
  - 出处：https://github.com/wyzh0117/dsh-notebook/blob/HEAD/README.md
  - 建议理由：冻结 README 证据不足：全文无 iframe / keepMounted；另有「每个 session 只有一个 surface」的限制，未说明跨 tab 保持。

### `q-beginner-004` · test · plugin_discovery/semantic

**题目：** I have a Postgres database and would rather ask questions about it in ordinary chat. Can the assistant learn my tables and try a change on a separate branch so the real data stays untouched?

**要求：** Postgres database; ask questions in ordinary chat; learn/understand my tables; try a change on a separate branch; keep the real data untouched

- **`D009` · `czNail/Stellane`** — ✅ 已确认 · 旧建议 `keep_relevant` → 最终裁决 `accept` (`keep_relevant`)
  - 审计观察：Quoted text covers chat Q&A and table understanding only; Postgres and the separate-branch, source-untouched experiment are the query anchors and are not in the excerpt.
  - 原文：With Neon branching or Stello, the Agent can try alternative changes on separate database branches, compare their results and keep the source unchanged through Stellane. [Stellane]
  - 出处：https://github.com/czNail/Stellane/blob/HEAD/README.md
  - 建议理由：审计判 partial，但选出的原文显示该仓库满足要求；建议人工确认维持 relevant（Quoted text covers chat Q&A and table understanding only; Postgres and the separate-branch, source-untouched experiment are the query anchors and are not in the excerpt.）
  - 裁决依据：README 开头即覆盖 Postgres、普通聊天、理解表关系，并说明可借 Neon 或 Stello 在独立分支尝试修改且保持源数据不变；保留相关。 | 依据原文: Stellane is a DeepSeek Harness plugin for asking questions and testing ideas in ordinary chat. / **A Postgres connection is enough to start.** Analysis and memory do not require Docker, Stello or a Neon API key. / With Neon branching o

### `q-beginner-014` · dev · plugin_discovery/constrained

**题目：** I'd like to run this on my own small server with no account and no cloud sync, keeping my wallet addresses local. Can I still see on-chain and exchange holdings in one dashboard?

**要求：** self-hosted on my own small server; no account; no cloud sync; wallet addresses stay local; on-chain and exchange holdings in one dashboard

- **`D010` · `0xRabit/dsh-crypto-portfolio`** — ⏸ 待定 · 动作 `incomplete_evidence` · decision `—`
  - 审计观察：The only quoted text is the repo's secrets disclaimer (no keys, wallets or balances committed); it does not show the self-hosted dashboard or the on-chain plus exchange aggregation the query asks for.
  - 原文：A free, 100% self-hosted [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (DSH) plugin that unifies your **on-chain and CEX assets** into one self-contained web dashboard. [dsh-crypto-portfolio]
  - 出处：https://github.com/0xRabit/dsh-crypto-portfolio/blob/df20e858920f9ccaab83e0a6aa40af78ef5ebce7/README.md
  - 建议理由：冻结 README 证据不足：自托管与链上/CEX 统一展示有原文支持；缺少「无需注册账户」「不做云同步」两条明文。地址外发有明确证据（DeBank/BlockCypher/Koios/RPC/CEX API）。

### `q-beginner-016` · dev · plugin_discovery/lexical

**题目：** Where does `web.searchProvider` actually get set, and which keys does the inserted search-provider row take — `apiKeyEnv`, `baseURL`, `searchDepth`?

**要求：** where web.searchProvider gets set; keys accepted by the inserted search-provider row (apiKeyEnv, baseURL, searchDepth)

- **`D011` · `Jyjays/dsh-websearch-custom`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：Where `web.searchProvider` is set and which keys the inserted search-provider row takes
  - 其他条件：apiKeyEnv | baseURL | searchDepth
  - 审计观察：Documents pointing the web row at a custom searchProvider and mounting the provider row; it does not give the row's key list.
  - 原文：point the `web` row at it: [Configure] (supports) || | `providerId` | `custom-openai` | Stable provider id selected by `web.searchProvider`. | [Configure] (supports) || | `apiKeyEnv` | unset | Credential reference or fallback environment variable. | [Configure] (supports) || | `baseURL` | unset (required) | OpenAI-compatible API base, without `/responses`. | [Configure] (supports)
  - 出处：https://github.com/Jyjays/dsh-websearch-custom/blob/HEAD/README.md
  - 建议理由：The Configure section points the `web` row at the provider and the field table lists apiKeyEnv and baseURL; searchDepth is not a field here.

- **`D012` · `brilliant751/dsh-web-search-litellm`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：Where `web.searchProvider` is set and which keys the inserted search-provider row takes
  - 其他条件：apiKeyEnv | baseURL | searchDepth
  - 审计观察：Lists provider-row keys including baseURL and apiKeyEnv (plus searchToolName) but does not show where web.searchProvider is set.
  - 原文：The bundle declares `dsh.bundle.patch`, so `dsh plugin add` appends it to `dsh.profile.bundles`, which registers the `litellm` provider and selects it as the active search backend. [Install] (supports) || To switch back to the shipped DeepSeek provider, override `web.searchProvider` back to `deepseek-official` (or uninstall this bundle). [Configuration] (supports) || | `apiKeyEnv` | `DEEPSEEK_API_KEY` | Credential reference, resolved per search through `ctx.credentials` (the Models page writes i
  - 出处：https://github.com/brilliant751/dsh-web-search-litellm/blob/c0cd80363659e73856a1f99257f92580503d0b07/README.md
  - 建议理由：Bundle patch selects the provider and the config table gives the row's keys including apiKeyEnv and baseURL; searchDepth is not documented.

- **`D013` · `cxykyw/dsh-web-search-tavily`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：Where `web.searchProvider` is set and which keys the inserted search-provider row takes
  - 其他条件：apiKeyEnv | baseURL | searchDepth
  - 审计观察：The Install sentence shows web.searchProvider set to tavily, but the quoted Options excerpt exposes only apiKeyEnv, not baseURL or searchDepth.
  - 原文：the provider row is inserted **and** `web.searchProvider` is set to `tavily` for you [Install] (supports) || | `apiKeyEnv` | `TAVILY_API_KEY` | Credential reference / environment variable name to resolve the key from. | [Options] (supports) || | `baseURL` | `https://api.tavily.com` | Tavily API base URL (point it at a proxy if you need one). | [Options] (supports) || | `searchDepth` | `basic` | `basic` (fast, 1 credit) or `advanced` (deeper crawl, more credits). | [Options] (supports)
  - 出处：https://github.com/cxykyw/dsh-web-search-tavily/blob/8e4ba095ab1b2ffea6edc80127513bf5195e216b/README.md
  - 建议理由：Install states `web.searchProvider` is set to tavily and the Options table documents apiKeyEnv, baseURL and searchDepth.

- **`D014` · `softspark/dsh-web-search-searxng`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：Where `web.searchProvider` is set and which keys the inserted search-provider row takes
  - 其他条件：apiKeyEnv | baseURL | searchDepth
  - 审计观察：Explains that the web seam resolves searchProvider and gives the patch row that moves the selection; no provider-row keys.
  - 原文：The `web` seam resolves `searchProvider` at call time, and a configured id that is registered always wins [What the bundle does to the harness] (supports) || The `patch:` row is what moves the selection. [What the bundle does to the harness] (supports) || | `baseURL` | **required** | Absolute URL of the instance, without `/search`. No default: a guess would send queries somewhere you did not choose. | [Configuration] (supports) || No API key, no vendor account, and nothing for this plugin to sto
  - 出处：https://github.com/softspark/dsh-web-search-searxng/blob/HEAD/README.md
  - 建议理由：Selection is explained, but the plugin reads no credential and lists no searchDepth option, so only baseURL of the three queried keys applies.

### `q-beginner-017` · dev · plugin_discovery/lexical

**题目：** What replaces the stock model menu with a vertical list and an animated Three.js particle control, and what happens in a browser missing CSS `color-mix()` or `:has()`?

**要求：** vertical model menu replacing the stock one; animated Three.js particle control; behavior in a browser without CSS color-mix() or :has()

- **`D015` · `AprilCrystal/dsh-client-ui-gpt-helper`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：Plugin replacing the stock model menu with a vertical list and an animated Three.js particle control
  - 其他条件：Three.js particle implementation | behavior in a browser missing CSS `color-mix()` or `:has()`
  - 审计观察：Replaces the composer model menu with a provider-grouped list plus an animated particle slider, but the particle control is not Three.js.
  - 原文：It **replaces** the shipped composer control rather than sitting beside it, and it reuses that control's data layer, so the `/model` command and the next request stay in sync. [What it does] (supports) || *Particle trail* — 42 deterministic particles in a trail element sized to `--value`, so they are clipped to the filled pill. 18 of them are streaks. [The control] (supports) || Every particle carries **two** complete geometries: the drifting trail and the in-place tremble shown at the top level
  - 出处：https://github.com/AprilCrystal/dsh-client-ui-gpt-helper/blob/bc18b1a14422f08ea36f7b0f57cf26da07807af0/README.md
  - 建议理由：Stock control is replaced and particles animate, but the truncated excerpt names neither Three.js nor a color-mix()/:has() fallback, so both are unstated.

- **`D016` · `jiaoTaiLang404/dsh-model-ocean-selector`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：Plugin replacing the stock model menu with a vertical list and an animated Three.js particle control
  - 其他条件：behavior in a browser missing CSS `color-mix()` or `:has()`
  - 审计观察：The excerpt shows provider-grouped vertical rows and the color-mix()/:has() requirement; the Three.js particle streams are described elsewhere in the README, not in the quoted text.
  - 原文：A DeepSeek Harness Web UI plugin that replaces the stock compact model menu with a vertical model list and an animated reasoning-effort control. [DSH Model Ocean Selector] (supports) || Renders three independently seeded Three.js square-particle streams from right to left. [Features] (supports) || The animation requires a modern browser with CSS `color-mix()` and `:has()` support for the full presentation. [Compatibility and limitations] (supports) || WebGL is optional. If initialization fails, 
  - 出处：https://github.com/jiaoTaiLang404/dsh-model-ocean-selector/blob/HEAD/README.md
  - 建议理由：README states the vertical list replacing the stock menu, the Three.js particle streams, and the color-mix()/:has() requirement for full presentation.

### `q-devops_infra-001` · dev · plugin_discovery/semantic

**题目：** I switch branches a lot while an agent is working in the same repo and I keep losing track. I'd like the branch, the dirty-file counts, how far ahead or behind upstream I am and the short commit hash sitting right next to where I type, with the commit opening on the remote.

**要求：** current branch; dirty-file counts; ahead/behind upstream; short commit hash next to where I type; clicking the commit opens it on the remote; visible while an agent works in the same repo

- **`D017` · `Athosoo/dsh-git-graph-sidebar`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：Branch, dirty-file counts and ahead/behind shown next to where I type
  - 其他条件：short commit hash next to where I type | visible while an agent works in the same repo | clicking the commit opens it on the remote
  - 审计观察：Labeled relevant, yet its composer chip hides on active sessions, the status data lives in a sidebar tab, and the commit card copies the SHA instead of opening the remote.
  - 原文：Each entry carries its current branch, short head, dirty-file count and conflict count. [What it does > Repository graph tab (better-sidebar)] (supports) || one `git for-each-ref` per repository returns the branch time, the upstream and the ahead/behind distance in one call [What it does > Repository graph tab (better-sidebar)] (supports) || Branch operations run in the host process; the chip hides itself on active sessions. [What it does > Branch chip (composer)] (refutes) || Click a row to pin
  - 出处：https://github.com/Athosoo/dsh-git-graph-sidebar/blob/d1b6a914efc298bc5e64e6c46e98803dfefa8bf5/README.md
  - 建议理由：Status data exists in the sidebar tab, but the composer chip hides on active sessions and clicking a row only pins the detail card.

- **`D018` · `Weidows/dsh-git`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：Branch, dirty-file counts and ahead/behind shown next to where I type
  - 其他条件：short commit hash next to where I type | clicking the commit opens it on the remote | visible while an agent works in the same repo
  - 审计观察：Composer chip shows repo, branch, ahead/behind and a dirty dot (no counts); the short hash appears only in the panel history and nothing opens the commit on the remote.
  - 原文：It shows the repository name, the current branch, ahead/behind markers, and a dirty dot. [What it adds] (supports) || **Top-left**: staged and unstaged files, laid out as the repository's own folder tree (collapsible folders with file counts, not a flat list). [What it adds] (refutes) || with `short hash · author · age` underneath [What it adds] (refutes) || expandable rows that list the files of the commit, and a right-click menu (copy hash, `reset --soft/mixed/hard`, `revert`) [What it adds] (
  - 出处：https://github.com/Weidows/dsh-git/blob/HEAD/README.md
  - 建议理由：Composer pill shows repository, branch, ahead/behind and only a dirty dot; the short hash and commit actions live in the Git panel.

### `q-plugin_developer-002` · test · plugin_discovery/semantic

**题目：** Long transcripts become impossible to re-read. I want a find bar over the conversation that jumps me to the matching turn with the hit highlighted, and the usual keyboard shortcut should open it.

**要求：** find bar over the conversation; jumps to the matching turn with the hit highlighted; the usual keyboard shortcut opens it

- **`D019` · `Timur-Ziyangareev/find-in-chat`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：find bar over the conversation that jumps to the matching turn with the hit highlighted
  - 其他条件：find bar over the conversation (met) | jump to the matching turn with the hit highlighted (met) | the usual keyboard shortcut opens it (not met)
  - 审计观察：Labeled relevant although the query requires the usual shortcut to open the find bar; the README states it deliberately has no global keyboard shortcut.
  - 原文：A search control in the conversation header. [Find in Chat (DeepSeek Harness plugin)] (supports) || Picking a result pages the history to that Turn, scrolls to the message, and marks the exact text. [Find in Chat (DeepSeek Harness plugin)] (supports) || No global keyboard shortcut: the control is the way in, so it never competes with the built-in Session search shortcut. [Features] (refutes)
  - 出处：https://github.com/Timur-Ziyangareev/find-in-chat/blob/HEAD/README.md
  - 建议理由：Search, jump and highlight present; README explicitly states no global keyboard shortcut, so that condition fails.

### `q-plugin_developer-011` · dev · plugin_discovery/constrained

**题目：** Windows 11 x64 workstation, the harness runs out of a low-integrity workspace, and I need the agent to see and drive the real desktop - but every action has to sit behind an approval that fails closed and a takeover mask I can cancel.

**要求：** Windows 11 x64 workstation; harness runs from a low-integrity workspace; agent sees and drives the real desktop; approval gate that fails closed; cancellable takeover mask

- **`D020` · `Iroul1212/DSH-Computer-Use`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：agent drives the real Windows desktop behind a fail-closed approval and a cancellable mask
  - 其他条件：Windows 11 x64 (met) | agent sees and drives the real desktop (met) | cancellable takeover mask (not met: overlay is click-through) | approval that fails closed (unstated)
  - 审计观察：Windows + approval met, but a click-through overlay + Esc switch is not a cancellable takeover mask, and the low-integrity-workspace case is unaddressed - the gaps that kept xiangwriter ambiguous.
  - 原文：let the agent see the real screen and drive the real mouse/keyboard on Windows, with a visible overlay and an Esc kill switch [dsh-computer-use] (supports) || Windows 10 / 11 (x64) [dsh-computer-use] (supports) || a click-through overlay draws a border and a pill while mutating actions run [Why it looks like this] (refutes) || `requireApproval` can route each mutation through the DSH approval service [Why it looks like this] (unclear)
  - 出处：https://github.com/Iroul1212/DSH-Computer-Use/blob/HEAD/README.md
  - 建议理由：Windows desktop control and Esc cancel met; overlay is explicitly click-through, not a takeover mask; fail-closed/integrity unstated.

### `q-plugin_developer-031` · dev · documentation_qa/commands

**题目：** I want to drive dsh-model-deploy from CI: which subcommands cover model inspection, probing the machine, a local benchmark and a benchmark on a remote host?

**要求：** drive the plugin from CI; subcommand for model inspection; subcommand for probing the machine; local benchmark; remote-host benchmark

- **`D021` · `ethanrise/dsh-model-deploy`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：Which CLI subcommands cover model inspection, machine probe, local benchmark and remote-host benchmark
  - 其他条件：subcommand for model inspection | subcommand for probing the machine | local benchmark | remote-host benchmark | drive from CI via the standalone CLI
  - 审计观察：Quote is a remote-bench example lead-in plus remote prerequisites; no inspect/env/bench subcommand appears in the supplied evidence.
  - 原文：dsh-model-deploy inspect model.onnx [CLI] (supports) || dsh-model-deploy env [CLI] (supports) || dsh-model-deploy bench model.onnx --runs 100 [CLI] (supports) || dsh-model-deploy remote-bench orin-dev model.onnx --runs 100 [CLI] (supports) || Standalone CLI (optional) [Install] (supports)
  - 出处：https://github.com/ethanrise/dsh-model-deploy/blob/7cc8f37503ca947887035f473363788ec1f7a10d/README.md
  - 建议理由：CLI section names inspect, env, bench and remote-bench; the pip-installed standalone CLI is scriptable for CI. Recorded quote missed them.

### `q-security_privacy-031` · test · documentation_qa/options

**题目：** What do the `profile` and `pollMs` settings control in dsh-model-sync, and how low can the poll interval go?

**要求：** what the profile setting controls; what pollMs controls; lowest allowed poll interval

- **`D022` · `jiay98528-dev/dsh-model-sync`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：What the profile and pollMs settings control in dsh-model-sync and how low the poll interval can go
  - 其他条件：what the profile setting controls | what pollMs controls | lowest allowed poll interval
  - 审计观察：Quoted Config row documents pollMs (default 60000, minimum 5000) only; what profile controls, the first half of the question, is absent from the supplied evidence.
  - 原文：| `profile` | `web` | Which `$DSH_HOME/profiles/<name>` to read and write | [Config] (supports) || | `pollMs` | `60000` | Poll interval parameter, minimum `5000`. Pages currently refresh quota every 60 seconds | [Config] (supports)
  - 出处：https://github.com/jiay98528-dev/dsh-model-sync/blob/HEAD/README.md
  - 建议理由：Config table defines both fields and gives the 5000 ms floor, so every part of the options question is answered explicitly.

### `q-technical_power_user-003` · dev · plugin_discovery/semantic

**题目：** When an image shows up in the chat, I want to drop the original file straight back into the message box, or save a byte-identical copy, without re-uploading anything.

**要求：** an image shows up in the chat; drop the original back into the message box; or save a byte-identical copy; no re-upload

- **`D023` · `xiciyang/dsh-visual-memory`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：Get the original image back into the composer, or save a byte-identical copy, without re-uploading
  - 其他条件：image already in the chat: only implied by visual_remember(path) | composer insert: not documented anywhere | byte-identical save: only the gallery raw endpoint serves the original | no re-upload: supported
  - 审计观察：Stores screenshots verbatim by content hash and recalls them by sha256/turn; that is hash-addressed recall, not a composer insert or a save-a-copy action taken from the chat.
  - 原文：Web seam: `GET /_dsh/visual-memory/gallery` renders the memory (thumbnails, attention ledger, indexed text, hashes); `/_dsh/visual-memory/raw?id=VM-…` serves the exact stored original, and `&v=<variant>` serves one overlay or comparison sheet that the record itself lists. [dsh-visual-memory > Tools] (unclear) || | keep a screenshot byte-identical | `visual_remember` (verbatim, content-addressed) | base64 inside a text-memory entry | [dsh-visual-memory > 30-second decision] (supports) || // 2. la
  - 出处：https://github.com/xiciyang/dsh-visual-memory/blob/HEAD/README.md
  - 建议理由：Verbatim storage and recall without re-upload are explicit, but no composer insert or save-a-copy action is documented; the raw route is a gallery read.

### `q-technical_power_user-007` · dev · plugin_discovery/technical_capability

**题目：** Which layer can render agent-authored HTML in the conversation but keeps each document in an opaque origin without allow-same-origin, gated per document by an HMAC capability token?

**要求：** render agent-authored HTML in the conversation; opaque origin with no allow-same-origin; per-document HMAC capability-token gate

- **`D024` · `Weihong-Liu/dsh-html-live-preview`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：Render agent-authored HTML in-chat in an opaque origin, gated per document by an HMAC capability token
  - 其他条件：in-chat HTML render: supported | opaque origin, no allow-same-origin: supported | per-document HMAC capability-token gate: not documented | the only 'tokens' mentioned are the host receipt strings
  - 审计观察：Meets the opaque-origin iframe part, but nothing shows the per-document HMAC capability-token gate the query requires; labeled relevant on two of three constraints.
  - 原文：The model calls one tool, and the HTML it writes is rendered in the chat as it streams — not as a code block, and not in a side panel. [dsh-html-live-preview > intro] (supports) || **Sandbox.** `sandbox="allow-scripts"` with no `allow-same-origin`, so the frame is an opaque origin. [dsh-html-live-preview > How it works] (supports) || **Host half** ([index.js](index.js)) validates the call, caps the snippet at 256 KiB, and returns a receipt of a few tokens. [dsh-html-live-preview > How it works] 
  - 出处：https://github.com/Weihong-Liu/dsh-html-live-preview/blob/HEAD/README.md
  - 建议理由：In-chat render and the opaque-origin sandbox are explicit; nothing in the README mentions a per-document HMAC capability token, and nothing rules one out.

- **`D025` · `aur3l14no/dsh-html-render`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：Render agent-authored HTML in-chat in an opaque origin, gated per document by an HMAC capability token
  - 其他条件：in-chat page render: supported | opaque origin, no allow-same-origin: supported | per-document HMAC capability-token gate: not documented
  - 审计观察：srcdoc iframe with allow-scripts and no allow-same-origin covers the sandbox constraint, but no capability-token gate is evidenced, so the label covers only part of the query.
  - 原文：Lets agents in [DSH](https://www.npmjs.com/package/@deepseek-ai/dsh) answer with a page: a chart, table, diagram or mockup shown right in the chat. [DSH HTML Render > intro] (supports) || The page runs in a `srcdoc` iframe with `sandbox="allow-scripts allow-forms"` and no `allow-same-origin`, so it has an opaque origin. [DSH HTML Render > Security] (supports)
  - 出处：https://github.com/aur3l14no/dsh-html-render/blob/902d9ffc18028d1a2c7e1414b8e82281e57c386e/README.md
  - 建议理由：Page-in-chat and the opaque-origin srcdoc sandbox are explicit, but the README never mentions an HMAC capability token or any per-document gate.

### `q-technical_power_user-013` · test · plugin_discovery/constrained

**题目：** Windows 10 desktop profile, Node 20 only, and I want a native toast in the corner whenever an approval prompt or a finished run needs me, with per-event delays I can tune and no external service.

**要求：** Windows 10; desktop profile; Node 20; native corner toast; notify on approval prompt or finished run; tunable per-event delays; no external service

- **`D026` · `FlyGame91/dsh-helper`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：Native Windows corner toast on approval or finished run, with tunable per-event delays
  - 其他条件：native Windows toast: supported | approval + completion events: supported | Node 20: supported (Node.js ≥ 20) | Windows 10: only generic Windows | desktop profile: never stated (install targets the web profile) | tunable per-event delays: not documented; fixed 60 s dedupe
  - 审计观察：Only per-type toggles/switches (FlyGame91, nishit130) or position/duration (ltao0829) are documented, not the tunable per-event delays the query requires; 3 of 5 relevant repos miss it.
  - 原文：**🔔 Task notifications** — a native Windows toast when the agent goes idle (task complete), hits an error, is about to ask you a question, or a tool needs permission approval. [dsh-helper > Features] (supports) || | `notifyOnComplete` | `true` | Notify when a session finishes (deduped to once per 60 s per session). | [dsh-helper > Configuration] (unclear) || **Prerequisites**: DSH `0.1.2-rc.1+` with the `web` profile already initialized (run `dsh web` at least once), Node.js ≥ 20, pnpm ≥ 10. [ds
  - 出处：https://github.com/FlyGame91/dsh-helper/blob/HEAD/README.md
  - 建议理由：Both toast events and Node ≥ 20 are explicit; no per-event delay key exists in the config table and desktop-profile support is never stated.

- **`D027` · `ltao0829/dsh-task-notify`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：Native corner toast on approval or finished run, with tunable per-event delays, on Node 20
  - 其他条件：approval/review + turn completion: supported | corner toast: supported (any of the four screen corners) | desktop profile: supported | no external service: supported | Node 20: refuted, README requires Node >=22.0.0 | tunable per-event delays: only toast duration documented
  - 审计观察：Approval/review-needed and turn completion with corner toast plus OS notification, but the config documented is per-event triggers and toast position/duration, not delays.
  - 原文：- **Review needed** — fires when a running task waits for approval, plan review, or a question answer. [dsh-task-notify > Features] (supports) || | Toast position | Bottom right | any of the four screen corners | [dsh-task-notify > Configuration > Sound, toasts, and quiet hours] (supports) || | **Node.js** | `>=22.0.0` (CI runs Node 22 and 24; the shipped desktop runtime embeds Node 24) | [dsh-task-notify > Requirements] (refutes) || | Duration (seconds) | 5 | 3–15 seconds before a toast auto-di
  - 出处：https://github.com/ltao0829/dsh-task-notify/blob/HEAD/README.md
  - 建议理由：Corner toast with review-needed and turn-completion triggers is explicit, but the README pins Node.js `>=22.0.0`, so a Node 20-only host is excluded.

- **`D028` · `nishit130/dsh-notification`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：Native Windows corner toast on approval or finished run, with tunable per-event delays
  - 其他条件：approval + finished events: supported | native PowerShell toast on Windows: supported | Node 20: not stated anywhere | Windows 10: only generic Windows | desktop profile: install documents only --profile web | tunable per-event delays: not documented; only minTurnDurationMs
  - 审计观察：Native PowerShell toast on both events with per-event switches, but no tunable per-event delays; desktop profile and Node 20 are not stated.
  - 原文：| **Agent finished** | `agent/status` flips `running → idle`, and the turn ran ≥ `minTurnDurationMs` | on | [dsh-notification > What it does] (supports) || | **Approval needed** | `approval/request` waterfall (observe-only; always delegates with `next()`) | on | [dsh-notification > What it does] (supports) || PowerShell toast (Windows). [dsh-notification > What it does] (supports) || | `minTurnDurationMs` | number | `5000` | Skip notifications for quick turns | [dsh-notification > Configuration]
  - 出处：https://github.com/nishit130/dsh-notification/blob/HEAD/README.md
  - 建议理由：Both events and the Windows PowerShell toast are explicit, but no per-event delay setting is documented and neither Node 20 nor a desktop profile is mentioned.

### `q-technical_power_user-014` · test · plugin_discovery/constrained

**题目：** I want to reach my local harness from my phone while I am on cellular, with a password and paired devices in front of it, and the harness must not already be listening on 0.0.0.0 when it starts.

**要求：** reach the local harness from a phone on cellular; password authentication; paired devices; harness must not be listening on 0.0.0.0 at startup

- **`D029` · `aliezsq/dsh-aug-remote`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：Reach the local harness from a phone on cellular behind a password and paired devices, bind loopback only
  - 其他条件：cellular reach: supported (mobile-data self-check via reverse proxy) | paired devices: supported (10-minute single-use pairing codes) | loopback only: supported (gateway on 127.0.0.1:3088) | password gate: not documented
  - 审计观察：Phone PWA with pairing codes and revocable paired devices plus a loopback-only gateway; no password gate is documented.
  - 原文：**Self-check**: from **mobile data** (not home Wi-Fi), open `https://your-domain/lan-gate/admin` — the correct result is a **403**. [dsh-aug-remote > Setting up public access (host)] (supports) || On the phone, open your HTTPS domain and enter the code on the pairing page. Once paired you land in DSH; identity lives in a long-lived cookie. [dsh-aug-remote > Setting up public access (host)] (supports) || The gateway listens on `127.0.0.1:3088` only; a reverse proxy (nginx, Caddy, Cloudflare Tunne
  - 出处：https://github.com/aliezsq/dsh-aug-remote/blob/4b88b99b3d01da25e951e7d4b10b7c5996cfad4d/README.md
  - 建议理由：Mobile-data access, pairing codes and a loopback-only gateway are explicit; no sentence documents a password gate, so the decisive condition is unstated.

- **`D030` · `sunrulin123/dsh-community-web-ui`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：Reach the local harness from a phone on cellular behind a password and paired devices, bind loopback only
  - 其他条件：cellular reach: supported (Cloudflare quick tunnel, no rebinding) | paired devices: supported (QR pairing, device roster) | loopback default bind: supported | password gate: refuted, pairing tokens are the access control
  - 审计观察：QR pairing covers paired devices, but no password gate is documented; aliezsq/dsh-aug-remote is likewise pairing-code-only, so 2 of 3 relevant repos miss the password requirement.
  - 原文：Access is guarded by expiring pairing tokens and revocable sessions. [DSH Community Web UI > intro] (refutes) || Pairing is this plugin's access control for the `/remote` channel; direct `/api` on a LAN-exposed bind is governed by the harness fence + browser auth (see Security model). [DSH Community Web UI > What it does] (refutes) || The plugin runs its own Cloudflare quick tunnel (`cloudflared` ships with the package), feeds the minted public URL into the QR base and the pairing fence dynamica
  - 出处：https://github.com/sunrulin123/dsh-community-web-ui/blob/HEAD/README.md
  - 建议理由：Phone access, pairing and a loopback-default bind are supported, but the README calls pairing the access control, contradicting the password requirement.

### `q-troubleshooting-005` · test · plugin_discovery/semantic

**题目：** When everything starts failing I can't tell whether I broke my prompts or the service is down. A small always-visible signal in the corner, plus a loud cue the moment the overall state flips, would settle it.

**要求：** tell whether my own prompts broke or the service is down; a small always-visible status signal in the corner; a loud cue the moment the overall state flips

- **`D031` · `realcloudblue/dsh-deepseek-status-monitor`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：an always-visible corner status signal plus a loud cue when the overall state flips
  - 其他条件：tell whether my own prompts broke or the service is down
  - 审计观察：Quoted pill gives seven service states with a colour-coded signal light, so the always-visible status half is met; the loud cue on a state flip is not in the quoted evidence.
  - 原文：A floating service-health bar in the top-right corner of the DeepSeek Harness (DSH) Web UI. [DeepSeek Status Monitor (dsh-deepseek-status-monitor)] (supports) || **Status pill**: Seven states at a glance — operational, degraded, partial outage, major outage, maintenance, unknown, and checking — each with a color-coded signal light. [DeepSeek Status Monitor (dsh-deepseek-status-monitor) > Features] (supports) || **Full-screen triple flash**: When the overall state crosses between normal and an in
  - 出处：https://github.com/realcloudblue/dsh-deepseek-status-monitor/blob/HEAD/README.md
  - 建议理由：Corner pill shows seven service states and stays on screen, and the triple flash fires on state flips, so both asks are supported.

### `q-troubleshooting-011` · test · plugin_discovery/constrained

**题目：** I want a still image or a looping video sitting behind translucent panels in the chat UI, but I'm limited to the web profile, my host build is a 0.2.2 release candidate, and there's no compiler installed on this machine.

**要求：** a still image or looping video behind translucent panels in the chat UI; web profile only; host build is a 0.2.2 release candidate; no compiler installed, so no build step

- **`D032` · `whiskypr1est/dsh-bg-image`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：a still image or looping video behind translucent panels in the chat UI
  - 其他条件：web profile only | host build is a 0.2.2 release candidate | no compiler installed, so no build step
  - 审计观察：Four constraints, but the reason shows only the wallpaper/frosted-panel surface: web-profile support, the 0.2.2-rc pin and a no-build install are unevidenced, so one requirement is covered.
  - 原文：Chat background plugin for the DeepSeek Harness Web GUI: a full-page wallpaper layer, translucent frosted (glassmorphism) panels with readability masks, and a feature-owned settings section persisted in the browser's localStorage. [dsh-bg-image — chat background plugin for DeepSeek Harness] (supports) || pnpm exec tsc -b packages/client/bg-image/tsconfig.json [dsh-bg-image — chat background plugin for DeepSeek Harness > Installation] (refutes) || Building outside a harness checkout is not suppor
  - 出处：https://github.com/whiskypr1est/dsh-bg-image/blob/HEAD/README.md
  - 建议理由：Wallpaper and frost cover the core, but install needs a harness checkout plus tsc/bundle builds, so no-compiler fails; 0.2.2-rc support is unstated.

### `q-troubleshooting-026` · dev · documentation_qa/usage

**题目：** With dsh-premium-themes installed, how do I switch to one of the imported palettes, and can I drop the palette row again afterwards without uninstalling the package?

**要求：** switch to one of the imported palettes; drop the palette row again afterwards without uninstalling the package

- **`D033` · `xiaoyanzi191/dsh-premium-themes`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：Switch to an imported palette, then drop the palette row without uninstalling
  - 其他条件：no package uninstall needed
  - 审计观察：Quoted hot-plug text answers the removal half (remove the row or set disabled: true, and the active palette falls back); nothing quoted shows how to switch to an imported palette.
  - 原文：Imported palettes persist in the plugin's own settings namespace (machine ids
derive from the name; non-latin names get a generated id), appear as chips next
to the built-ins, and can be deleted from the dialog (removing the active one
restores the base preference). [Custom palette import] (supports) || remove the row (or add `disabled: true`) — the next refresh drops the row and
any active palette falls back to the base preference. [Install (hot-plug)] (supports)
  - 出处：https://github.com/xiaoyanzi191/dsh-premium-themes/blob/HEAD/README.md
  - 建议理由：Imported palettes appear as chips beside the built-ins in the Palette row, and removing the patch row drops the palette row without uninstalling; both asks met.

### `q-vague_requirement-014` · test · plugin_discovery/constrained

**题目：** I want to reach the web UI on my Linux box from my phone over the public internet. I already have Node 22.13 and pnpm, and I'd rather one command set up nginx and the certificates for me.

**要求：** Linux host; reach the web UI from a phone over the public internet; work with the installed Node 22.13 and pnpm; one command sets up nginx; certificates set up for me

- **`D034` · `hxy91819/dsh-auth`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：Reach the DSH web UI on a Linux box from a phone over the public internet
  - 其他条件：one command sets up nginx | works with the installed Node 22.13
  - 审计观察：Labeled relevant but uses a managed Caddy, removed the Nginx flags and needs Node 24.7+, while the query asks for nginx and states Node 22.13.
  - 原文：`--server-name` accepts either a DNS name or a public literal IP address. [Plugin pre-install is not enabled authentication] (supports) || Automatic TLS is the HTTPS default. [Plugin pre-install is not enabled authentication] (supports) || Normal deployment requires Linux x64 or ARM64, systemd, Node.js 24.7 or newer, and DSH Web 0.2.0-rc.2. [Plugin pre-install is not enabled authentication] (refutes) || Removed without aliases: `--nginx`, `--authorize-nginx-install`, `--user-id`, `--username`, `
  - 出处：https://github.com/hxy91819/dsh-auth/blob/HEAD/README.md
  - 建议理由：Public-IP access with automatic TLS on Linux is supported, but nginx flags are removed and Node 24.7+ is required, so nginx and Node 22.13 fail.

- **`D035` · `sorsama/deepseek-harness-relay`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：Reach the DSH web UI on a Linux box from a phone over the public internet
  - 其他条件：one command sets up nginx | works with the installed Node 22.13 (not stated anywhere)
  - 审计观察：Relay gets a phone in over HTTPS with its own or self-signed certificate, but it is a standalone relay rather than the requested one-command nginx plus Certbot setup.
  - 原文：It puts HTTPS, a password, and device pairing in front of the harness, so you can reach it from another device on your network, or from anywhere if you forward a port. [dsh-relay] (supports) || The full harness web UI, unchanged, with a small **Relay** link in the corner when the page is served through the relay. [What you get] (supports) || Don't point Tailscale Funnel, Tailscale Serve, nginx, or Caddy at `127.0.0.1:3443`. Those proxies connect from loopback, and the relay treats loopback as yo
  - 出处：https://github.com/sorsama/deepseek-harness-relay/blob/HEAD/README.md
  - 建议理由：Phone access to the full web UI is supported, but the README forbids pointing nginx at the relay, so the nginx ask fails; Node 22.13 is unstated.

### `q-web_profile-006` · dev · plugin_discovery/technical_capability

**题目：** I want a sidebar view that aggregates my own local session logs by provider and model, with cache-hit rates and charts, plus a JSON endpoint I can poll from a script.

**要求：** sidebar view; aggregate my own local session logs; break down by provider and model; cache-hit rates and charts; JSON endpoint pollable from a script

- **`D036` · `LaoYueHanNi/dsh-token-usage`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：Sidebar dashboard over own local session logs, split by provider and model, with cache-hit rates and charts
  - 其他条件：sidebar view: supported | aggregate local session logs: supported | provider and model breakdown: supported | cache-hit rates and charts: supported | JSON endpoint pollable from a script: not documented anywhere in the full README
  - 审计观察：Sidebar Token Usage dashboard with provider/model boards, cache-hit rate and trend charts, but no JSON/HTTP endpoint for script polling is documented.
  - 原文：The sidebar's **Token Usage** entry opens a full-width dashboard — summary cards (with cost), a trend chart, and five detail boards (projects / sessions, models / providers, runtime overhead) [dsh-token-usage > intro] (supports) || listing each provider route key's usage — display name · relative bar · total tokens · cache hit rate · billed cost [dsh-token-usage > Features] (supports) || **History backfill**: the first startup syncs requests that happened before installation (idempotent); unread
  - 出处：https://github.com/LaoYueHanNi/dsh-token-usage/blob/HEAD/README.md
  - 建议理由：Sidebar, provider/model boards, cache-hit rate and trend chart are explicit; no HTTP/JSON endpoint is documented and nothing denies one, so it stays unresolved.

- **`D037` · `PolinniZhong/dsh-personal-center`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：Local session-log stats by provider and model with cache-hit rates, as a sidebar view with a scriptable JSON endpoint
  - 其他条件：aggregate local session logs: supported | provider/model breakdown with cache-hit rate: supported | sidebar view: refuted — the panel is a Settings section | JSON endpoint: refuted — usage export (JSON/CSV) is planned, not shipped
  - 审计观察：Both expansions miss an explicit ask: Personal Center is a Settings section, not a sidebar view, and LaoYueHanNi documents no pollable JSON endpoint.
  - 原文：Data source: aggregates local session logs (session.v4 / session.v3 / legacy) in real time — numbers only, never reads content. [dsh-personal-center > Features > Token Usage] (supports) || **Per-provider breakdown**: grouped by provider with subtotals plus per-model detail (tokens, requests, **cache-hit rate**, cost) [dsh-personal-center > Features > Token Usage] (supports) || Adds a **Personal Center** section to Settings, with three tabs: [dsh-personal-center > intro] (refutes) || **Planned (n
  - 出处：https://github.com/PolinniZhong/dsh-personal-center/blob/HEAD/README.md
  - 建议理由：Local log stats with per-provider/model cache-hit rates are documented, but the panel lives in Settings and JSON/CSV export is still only planned.

### `q-web_profile-010` · dev · plugin_discovery/technical_capability

**题目：** Clicking a mesh file in the workspace should render it in an interactive 3D viewport in the sidebar, report volume and watertightness, and let me move the byte route.

**要求：** clicking a mesh file in the workspace opens a preview; interactive 3D viewport in the sidebar; report volume and watertightness; a mesh route I can move/configure

- **`D038` · `439436269-ctrl/dsh-preview-stl`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：Click an STL in Workspace files, 3D preview in the sidebar, volume/watertightness, route I can move
  - 其他条件：routePath is configurable but must stay under /api
  - 审计观察：Quoted Configuration row covers only routePath (must stay under /api); the sidebar viewport plus volume/watertightness rest on the validator's claim, not on the record's evidence.
  - 原文：Registers a document-preview renderer for `.stl` files, so clicking one in **Workspace files** opens it in the right Sidebar. [dsh-preview-stl > What it does] (supports) || Preview **STL** meshes inside [DeepSeek Harness](https://github.com/deepseek-ai): the right-Sidebar document preview renders the triangles in an interactive 3D viewport and reports the numbers that matter for 3D printing — size, volume, surface area and watertightness. [dsh-preview-stl] (supports) || | `routePath` | `/api/pre
  - 出处：https://github.com/439436269-ctrl/dsh-preview-stl/blob/b1eb81546c905999268e4683daec0a98a6b3b2ad/README.md
  - 建议理由：All four requirements explicit: Workspace-files click opens the sidebar viewport, volume and watertightness reported, routePath moves the byte route.

- **`D039` · `H-h-Hh/dsh-stl-viewer`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：Click a mesh, get a sidebar 3D viewport, and see volume plus watertightness numbers
  - 其他条件：a mesh route that can be moved/configured is not documented | recorded quote does not appear in the supplied README
  - 审计观察：Reason gives a 3D side-card viewer with volume, surface area and watertightness, but nothing about a movable or configurable mesh route.
  - 原文：An **STL / STEP 3D preview** for the [DeepSeek Harness](https://github.com/deepseek-ai/dsh) side card. [dsh-stl-viewer] (supports) || Click any `.stl`, `.step`, `.stp`, `.iges`, `.igs` or `.brep` in the [dsh-better-sidebar](https://github.com/H-h-Hh/dsh-better-sidebar) file tree and the file renders in place, with the controls of a normal 3D viewer. [dsh-stl-viewer] (supports) || with the model's volume, surface area and watertightness in the bottom-left corner [dsh-stl-viewer] (supports) || reg
  - 出处：https://github.com/H-h-Hh/dsh-stl-viewer/blob/HEAD/README.md
  - 建议理由：Sidebar 3D card, volume and watertightness are explicit; no configurable route path is stated anywhere in the excerpt.

### `q-web_profile-012` · test · plugin_discovery/constrained

**题目：** On Windows 11 I want native balloon popups when a session is created, starts, finishes or errors, including headless runs from outside the GUI, but only for two workspace prefixes I name.

**要求：** Windows 11 host; native balloon popups; session created/started/finished/errored events; headless runs from outside the GUI; only two workspace prefixes I name

- **`D040` · `hsiu1214/dsh-a2a-notify`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：Native Windows balloon popups on session created/started/finished/errored, including headless runs
  - 其他条件：strictly only the two workspace prefixes I name
  - 审计观察：Quoted Install confirms Windows 10/11 balloons (PowerShell 5.1 + WinForms) and Configuration keeps external runs loud; the two-prefix gate and the created/started events are not supported by the quotes.
  - 原文：A [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (DSH) host plugin that raises **real Windows balloon notifications** when a session is created, starts running, finishes, or errors — **across every workspace**, including sessions created by headless runs, CLI one-shots, and external dispatchers (A2A). [dsh-a2a-notify] (supports) || Windows 10/11 only (the dispatcher needs PowerShell 5.1 + WinForms, both inbox). [dsh-a2a-notify > Install] (supports) || `notifyWorkspaces` sile
  - 出处：https://github.com/hsiu1214/dsh-a2a-notify/blob/HEAD/README.md
  - 建议理由：Balloons, Win10/11, four lifecycle events and headless runs are explicit; the cwd-prefix gate leaks because unknown-cwd sessions always notify.

### `q-web_profile-017` · dev · plugin_discovery/lexical

**题目：** I need a schedule written as a six-field Cron expression, a when_idle mode that defers outside Beijing peak hours, and an HTTP POST that only accepts an X-DSH-Scheduled-Tasks header.

**要求：** six-field Cron expression schedule; when_idle mode deferring outside Beijing peak hours; HTTP POST that only accepts the X-DSH-Scheduled-Tasks header

- **`D041` · `Sev7een/dsh-plugin-automations`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：Six-field Cron schedule, when_idle deferral outside Beijing peaks, POST gated by X-DSH-Scheduled-Tasks
  - 其他条件：POST also enforces JSON validation, size limits and same-origin checks
  - 审计观察：Quoted Features give six-field Cron plus when_idle deferral outside Beijing 09:00-12:00/14:00-18:00; the X-DSH-Scheduled-Tasks gate appears only in the validator's reason, not in the quoted snippets.
  - 原文：Two schedule types: **once** and standard six-field **Cron** expressions. Cron is evaluated in the host's local timezone. [dsh-plugin-automations > Features] (supports) || `when_idle` runs outside Beijing peak hours (`09:00-12:00` and `14:00-18:00`) and automatically defers to the next valley window. [dsh-plugin-automations > Features] (supports) || - `X-DSH-Scheduled-Tasks: 1` [dsh-plugin-automations > HTTP API] (supports) || Strict JSON API validation, request-size limits, same-origin checks, 
  - 出处：https://github.com/Sev7een/dsh-plugin-automations/blob/HEAD/README.md
  - 建议理由：Six-field Cron, when_idle Beijing-peak deferral and the X-DSH-Scheduled-Tasks mutation header are each explicit; label stands.

### `q-web_profile-020` · test · plugin_discovery/lexical

**题目：** What is node scripts/build.mjs for versus scripts/build-node.mjs, and do I have to restart dsh web after touching anything under server/*.py?

**要求：** what node scripts/build.mjs is for; what scripts/build-node.mjs is for; whether dsh web must restart after touching server/*.py

- **`D042` · `lucagiftzek/dsh-artifacts`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：What build.mjs and build-node.mjs each do, and whether server/*.py edits restart dsh web
  - 其他条件：server/*.py restarts the reverse proxy, not dsh web
  - 审计观察：Quote covers build.mjs (client, ESBUILD_MAIN, hot-reloaded by the GUI) and the start of the server sentence; build-node.mjs never appears and the restart answer is cut off.
  - 原文：Client: node scripts/build.mjs (ESBUILD_MAIN=<sibling esbuild>); hot-reloaded by the GUI. [dsh-artifacts 2 > Install / operate] (supports) || Node half (template engine + agent tools): node scripts/build-node.mjs (src/*.ts → lib/, committed); type check with tsc -p tsconfig.json. Loads at the next dsh web start. [dsh-artifacts 2 > Install / operate] (supports) || Changes to server/*.py need restart that proxy (seconds; dsh-web is untouched). [dsh-artifacts 2 > Install / operate] (supports)
  - 出处：https://github.com/lucagiftzek/dsh-artifacts/blob/HEAD/README.md
  - 建议理由：README separates the client build from the node-half build and says server/*.py restarts the proxy while dsh web is untouched.

### `q-web_profile-022` · dev · documentation_qa/installation

**题目：** No npm account here. Can I install dsh-obsidian-bridge straight from GitHub, and what goes in cordis.patch.yml afterwards?

**要求：** no npm account; install straight from GitHub; what goes in cordis.patch.yml afterwards

- **`D043` · `AIMarshallLee/dsh-obsidian-bridge`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：Install from GitHub with no npm account, then fill in cordis.patch.yml
  - 其他条件：documented install command names github:Daseanle, not this fork's owner
  - 审计观察：Quoted Option A allows a GitHub install with no npm account, but the command names github:Daseanle/... rather than this repo, and the cordis.patch.yml quote stops at the lead-in colon.
  - 原文：**Option A: From GitHub (recommended — no npm account needed)** [dsh-obsidian-bridge > Install into DSH] (supports) || dsh plugin --profile web add github:Daseanle/dsh-obsidian-bridge [dsh-obsidian-bridge > Install into DSH] (unclear) || Create or edit `cordis.patch.yml` in your DSH config directory: [dsh-obsidian-bridge > Configuration] (supports) || vaultPath: /path/to/your/vault [dsh-obsidian-bridge > Configuration] (supports)
  - 出处：https://github.com/AIMarshallLee/dsh-obsidian-bridge/blob/41681423b54b5b6b05d486b8c3a3584821a59884/README.md
  - 建议理由：GitHub option explicitly needs no npm account and the cordis.patch.yml block is shown; the command's owner string is a doc defect.

### `q-windows_desktop-005` · test · plugin_discovery/semantic

**题目：** I want to jump back to a prompt from twenty turns ago, fix the wording, and let the agent answer again, with the files from that point restored too.

**要求：** jump back to a prompt about twenty turns ago; edit its wording; let the agent answer again; restore the files from that point

- **`D044` · `Tinger-X/dsh-session-enhance`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：jump back to an old turn, edit the wording, and let the agent answer again
  - 其他条件：files from that turn restored (file rollback)
  - 审计观察：Labeled relevant for edit-and-regenerate, but the query also requires restoring files from that point; the README lists file rollback only under Roadmap, so one explicit requirement is unimplemented.
  - 原文：**Edit & regenerate** — open any of your previous messages, change it, and let DSH continue from the new wording. [Features > Conversation tree] (supports) || hover a dot to inspect a turn, click it to jump there [Features > Conversation tree] (supports) || Conversation rollback that rewinds files changed mid-turn. [Roadmap] (refutes)
  - 出处：https://github.com/Tinger-X/dsh-session-enhance/blob/HEAD/README.md
  - 建议理由：Edit-and-regenerate and jumping to a turn are documented; rewinding files appears only as a Roadmap idea, so that requirement is unimplemented.

### `q-windows_desktop-009` · test · plugin_discovery/technical_capability

**题目：** I want a file browser in the harness web UI that can also read extra absolute folders outside the current workspace, with writes and uploads staying off until I enable them.

**要求：** file browser in the harness web UI; read extra absolute folders outside the workspace; writes and uploads off until enabled

- **`D045` · `lihongxu0221/dsh-workspace-ui`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：web-UI browser that also reads extra absolute folders outside the workspace
  - 其他条件：writes and uploads that can be enabled on demand
  - 审计观察：A workspace/session sidebar that persists extra source folders for workspace reads; it has no file-tree browser or upload UI, and writes stay inside the primary folder unless policy allows more.
  - 原文：- Project editor with title, primary folder, extra source folders, set-as-primary, and reveal. [Workspace UI > Integrated features] (supports) || Reads may use all of them [Workspace UI > Source folders on a host without the folder API] (supports) || writes stay inside the primary folder unless the file policy above allows more. [Workspace UI > Source folders on a host without the folder API] (refutes)
  - 出处：https://github.com/lihongxu0221/dsh-workspace-ui/blob/HEAD/README.md
  - 建议理由：Extra source folders are readable, but writes stay inside the primary folder and no file-tree or upload UI is documented, so opt-in writes fail.

### `q-windows_desktop-014` · test · plugin_discovery/constrained

**题目：** On Windows I want several candidate patches generated and filtered by my tests before I apply one, but only in a clean git checkout - nothing dirty, no submodules, and no assumption that this isolates anything.

**要求：** Windows; several candidate patches generated; filtered by my tests; clean git checkout (nothing dirty, no submodules); no assumption that it isolates anything

- **`D046` · `Web0926/dsh-llm-verifier`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：several candidate patches generated and filtered by my tests before applying one
  - 其他条件：Windows | clean checkout: nothing dirty, no submodules | no assumption that it isolates anything
  - 审计观察：Query requires Windows, but the seed README says 'No Windows support' and lists Platforms 'macOS and Linux'; the patch-generation half matches, the platform constraint does not.
  - 原文：It runs **3 or 5 independent coding candidates** in detached Git worktrees, validates every candidate against project tests [dsh-llm-verifier] (supports) || It rejects submodules, sparse checkouts, linked worktrees, and uncommitted changes. [Security boundaries] (supports) || the current public version is **not a container boundary** [Security boundaries] (supports) || No Windows support. [Current limitations] (refutes)
  - 出处：https://github.com/Web0926/dsh-llm-verifier/blob/HEAD/README.md
  - 建议理由：Candidates are generated, test-filtered, and confined to a clean checkout with no isolation claim, but the plugin explicitly does not support Windows.

### `q-windows_desktop-030` · test · documentation_qa/limitations

**题目：** What should I expect from dsh-plugin-workbench's editor - long file handling, syntax highlighting, and whether a save can overwrite changes made elsewhere?

**要求：** long file handling; syntax highlighting in the editor; whether a save can overwrite changes made elsewhere

- **`D047` · `ghbhiee/dsh-plugin-workbench`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：What to expect from the editor: long file handling, syntax highlighting, and save-overwrite behaviour
  - 其他条件：long file handling | syntax highlighting in the editor | save overwriting changes made elsewhere
  - 审计观察：Known limitations covers the textarea editor, no syntax highlighting and the 2 000-line preview window, but its 'a save overwrites whatever is on disk' conflicts with the Surface note that a stale write is refused with 409 stale_version.
  - 原文：**Long files are windowed.** The preview lays out the first 2 000 lines and says so [dsh-plugin-workbench > Known limitations] (supports) || No syntax highlighting while editing [dsh-plugin-workbench > Known limitations] (supports) || A save cannot clobber someone else's. [dsh-plugin-workbench > Surface] (supports) || no conflict detection: a save overwrites whatever is on disk [dsh-plugin-workbench > Known limitations] (refutes)
  - 出处：https://github.com/ghbhiee/dsh-plugin-workbench/blob/HEAD/README.md
  - 建议理由：Long-file windowing and no syntax highlighting are explicit, but Known limitations says a save overwrites the disk, contradicting the 409 stale_version claim


## ② 可能漏掉正确插件

### `q-advanced_dsh_user-002` · test · plugin_discovery/semantic

**题目：** Half the time I want to show the agent something small that is on my screen, and saving a file first is a waste of a step. I'd like to grab a region and have it show up in the message I'm already writing.

**要求：** capture a screen region; insert it into the message being written; no intermediate file save

- **`D048` · `lsnnn123/dsh-screenshot-win`** — 🔎 已复核 · 动作 `add_relevant` · decision `—`
  - 核心需求：grab a screen region and have it appear in the message already being written, without a save step
  - 其他条件：region capture: 框选区域 / mode=region | shot inserted as image attachment into the current session input box | PNG also auto-written to the workspace, but no manual save step is required | Windows only; the query names no OS
  - 审计观察：Query names no OS while the only relevant repo is macOS-only; this valid Windows plugin adds a composer camera button whose region shot lands as an attachment in the current input box.
  - 原文：**GUI 按钮** —— 输入框左侧工具栏上的相机图标，点开后可选「框选区域 / 整个屏幕 / 指定某个窗口」。截图会作为一张普通的图片附件插入当前会话的输入框（你可以直接发送），同时 PNG 落盘到会话工作区。 [dsh-screenshot-win] (supports) || | `mode` | `region`（默认，屏幕上框选）/ `screen`（整屏）/ `window`（指定窗口） | [使用] (supports)
  - 出处：https://github.com/lsnnn123/dsh-screenshot-win/blob/HEAD/README.md
  - 建议理由：Region capture and composer attachment are explicit; the PNG auto-saved to the workspace is a byproduct, not a user step.

### `q-devops_infra-012` · dev · plugin_discovery/constrained

**题目：** Locked-down server: no Python available, outbound HTTPS only through an HTTP(S) proxy, and the bot must answer nobody at all until my numeric user id is on an allowlist. I still want to drive and attach to live sessions from chat.

**要求：** no Python on the server; outbound HTTPS only through an HTTP(S) proxy; numeric user-id allowlist; answers nobody until listed; attach to and drive live sessions from chat

- **`D049` · `hi-wenw/dsh-telegram-channel`** — 🔎 已复核 · 动作 `add_relevant` · decision `—`
  - 核心需求：no-Python server behind an HTTPS proxy, numeric-only allowlist, attach/drive live sessions from chat
  - 其他条件：no Python on the server | outbound HTTPS through an HTTP(S) proxy | numeric user-id allowlist; answers nobody until listed | attach to and drive live sessions from chat
  - 审计观察：Seed's upstream (tier A in corpus): 'No Python required', numeric allowlist 'empty = nobody', HTTP(S)_PROXY, /sessions attach - fits all four constraints but is absent from relevant_repos.
  - 原文：- **No Python required** [English > Prerequisites] (supports) || - Optional HTTP(S)_PROXY if Telegram API is blocked [English > Prerequisites] (supports) || 白名单；都空 = 谁都不能用 [配置] (supports) || Desktop/Web is the source of truth; the phone **attaches** (no parallel hidden agent). [What this is] (supports)
  - 出处：https://github.com/hi-wenw/dsh-telegram-channel/blob/HEAD/README.md
  - 建议理由：All four constraints documented explicitly: no Python, proxy support, empty allowlist means nobody, phone attaches to live sessions.

### `q-plugin_developer-006` · dev · plugin_discovery/technical_capability

**题目：** My MCP servers dump every tool schema into the context window at session start and the token bill is brutal. I want each server to advertise only its name and a short description, with the full schema fetched when the model actually goes to use it.

**要求：** MCP tool schemas must not be resident in context at session start; each server advertises only its name plus a short description; full tool schema fetched only when the model actually uses the tool

- **`D050` · `MikotoMyWife/dsh-mcp-loader`** — 🔎 已复核 · 动作 `add_relevant` · decision `—`
  - 核心需求：MCP servers advertise only a loader name plus description; real schemas load on demand
  - 其他条件：tool schemas not resident in context at session start | each server advertises only its name plus a short description | full tool schema fetched only when the model uses the tool
  - 审计观察：Corpus repo absent from relevant_repos: one loader tool per MCP server (mcp_<server> plus a per-server description) and real schemas enter context only after the loader is called.
  - 原文：each multi-tool MCP server is represented by **one loader tool** (default `mcp_<server>`), and a server's real tools enter the model context only after the loader is called [dsh-mcp-loader] (supports) || With many MCP servers installed, this removes the fixed cost of every tool schema being present in every request [dsh-mcp-loader] (supports) || Startup registers only loaders (no process spawned). [Registration model] (supports) || Loader description body: what it can do + when to use it [Config
  - 出处：https://github.com/MikotoMyWife/dsh-mcp-loader/blob/HEAD/README.md
  - 建议理由：One loader per server with a short description; real tool schemas enter context only after the loader is called.


## ③ 引用段落答不全问题

### `q-advanced_dsh_user-003` · test · plugin_discovery/semantic

**题目：** I have a screen recording of a UI bug sitting in a folder, and I want to watch it beside the conversation while I explain what goes wrong, with the clip's real resolution and frame count visible.

**要求：** play a local screen recording; beside the conversation in the sidebar; show real resolution; show exact frame count

- **`D051` · `XIANGDEEN/dsh-sidebar-video-player`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：watch a local recording beside the chat with its real resolution and exact frame count visible
  - 其他条件：right-Sidebar tab; needs an open Session
  - 审计观察：Quoted line only confirms local video playback; it never shows the resolution or exact frame count that the query asks for and the validator asserts as telemetry.
  - 原文：Open it once and you can play a local video beside the conversation while reading its
resolution, exact frame count, average frame rate, per-track bitrate, codec profile/level,
buffer health and dropped frames — numbers a plain `<video>` element does not expose. [DSH Sidebar Video Player] (supports) || Play a local video by picker or drag-and-drop, or load an HTTP(S) video URL. [Features] (supports) || rotation, exact frame count, average FPS, per-track bitrate, bit depth, duration; [Features] (
  - 出处：https://github.com/XIANGDEEN/dsh-sidebar-video-player/blob/HEAD/README.md
  - 建议理由：The recorded sentence itself names local video, beside the conversation, resolution and exact frame count, so no evidence gap exists.

### `q-advanced_dsh_user-022` · test · documentation_qa/installation

**题目：** Do I need DSH installed globally before adding DSH OpenPencil to a profile, and should I install from the `latest` tag or the older `next` one?

**要求：** DSH installed globally before adding the plugin; install from latest vs older next

- **`D052` · `dsh-external/dsh-openpencil`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：whether DSH must be installed globally first, and whether to install from latest or next
  - 其他条件：global npm install, or the pnpm dlx alternative | latest is the active channel; next is not
  - 审计观察：Quote answers only latest vs next; the global-install half of the query is unsupported by the excerpt, and the validator supplies 'globally or via pnpm dlx' from elsewhere.
  - 原文：DSH is a separate package. Install it once if you do not already have it: [Install into DSH] (supports) || Releases use the npm `latest` tag; install from `latest` to receive the current version. The older `next` tag is not the active release channel. [Install into DSH] (supports) || Prefer not to install DSH globally? Run the same two steps through `pnpm dlx`: [Install into DSH] (supports)
  - 出处：https://github.com/dsh-external/dsh-openpencil/blob/56650083e8b1ea01c625b73a4a5c15b98ef53965/README.md
  - 建议理由：The recorded quote is only the dlx lead-in; the same section says DSH is installed once and that latest, not next, is the release channel.

### `q-beginner-004` · test · plugin_discovery/semantic

**题目：** I have a Postgres database and would rather ask questions about it in ordinary chat. Can the assistant learn my tables and try a change on a separate branch so the real data stays untouched?

**要求：** Postgres database; ask questions in ordinary chat; learn/understand my tables; try a change on a separate branch; keep the real data untouched

- **`D053` · `czNail/Stellane`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：ask Postgres questions in ordinary chat and test a change on a separate branch, source untouched
  - 其他条件：isolated write experiments require a Neon/Stello branching provider | source connections are read-only; writes only on plugin-created branches
  - 审计观察：Query hinges on Postgres and branch experiments that keep real data untouched; the excerpt cuts the intro before the 'Neon branching or Stello ... separate database branches' sentence.
  - 原文：**Understand your Postgres data. Explore different paths. Keep the evidence for every result.** [Stellane] (supports) || Stellane is a DeepSeek Harness plugin for asking questions and testing ideas in ordinary chat. It helps the Agent understand tables, remember verified relationships and revisit them when data changes. [Stellane] (supports) || With Neon branching or Stello, the Agent can try alternative changes on separate database branches, compare their results and keep the source unchanged t
  - 出处：https://github.com/czNail/Stellane/blob/HEAD/README.md
  - 建议理由：The recorded quote covers branch trials only; the intro sentence supplies Postgres, ordinary chat and table understanding, so it should be added.

### `q-beginner-014` · dev · plugin_discovery/constrained

**题目：** I'd like to run this on my own small server with no account and no cloud sync, keeping my wallet addresses local. Can I still see on-chain and exchange holdings in one dashboard?

**要求：** self-hosted on my own small server; no account; no cloud sync; wallet addresses stay local; on-chain and exchange holdings in one dashboard

- **`D054` · `0xRabit/dsh-crypto-portfolio`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：Run on my own server, keep wallet addresses local, see on-chain plus exchange holdings in one dashboard
  - 其他条件：no account required | no cloud sync
  - 审计观察：Query asks for self-hosting with on-chain plus exchange holdings in one dashboard; the only quoted excerpt is a privacy note that no keys, wallets or balances are committed.
  - 原文：A free, 100% self-hosted [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (DSH) plugin that unifies your **on-chain and CEX assets** into one self-contained web dashboard. [dsh-crypto-portfolio] (supports) || The API binds to `127.0.0.1` and masks API keys in its responses [What it does] (supports) || All private configs live in git-ignored local `profiles/`. [Privacy (important)] (supports) || EVM uses DeBank with two providers: paid `debank-pro` (badged "PAID", with a regist
  - 出处：https://github.com/0xRabit/dsh-crypto-portfolio/blob/df20e858920f9ccaab83e0a6aa40af78ef5ebce7/README.md
  - 建议理由：Self-hosting, loopback binding, local profiles and CEX+on-chain are stated, but no passage covers account-free use or absence of cloud sync.

### `q-plugin_developer-031` · dev · documentation_qa/commands

**题目：** I want to drive dsh-model-deploy from CI: which subcommands cover model inspection, probing the machine, a local benchmark and a benchmark on a remote host?

**要求：** drive the plugin from CI; subcommand for model inspection; subcommand for probing the machine; local benchmark; remote-host benchmark

- **`D055` · `ethanrise/dsh-model-deploy`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：Which subcommands cover model inspection, probing the machine, a local benchmark and a remote-host benchmark
  - 其他条件：recorded quote is a capabilities-bullet fragment with no subcommand shown | CI use only implied by the standalone CLI section
  - 审计观察：Four subcommand families are asked for, but the quoted evidence is a dangling example lead-in plus SSH prerequisites; no inspect/env/bench subcommand is shown, so the doc-QA answer is unsupported.
  - 原文：dsh-model-deploy inspect model.onnx [CLI] (supports) || dsh-model-deploy env [CLI] (supports) || dsh-model-deploy bench model.onnx --runs 100 [CLI] (supports) || dsh-model-deploy remote-bench orin-dev model.onnx --runs 100 [CLI] (supports)
  - 出处：https://github.com/ethanrise/dsh-model-deploy/blob/7cc8f37503ca947887035f473363788ec1f7a10d/README.md
  - 建议理由：README answers it in the CLI section with four commands; the recorded quote is only a capability fragment. Add the CLI block, label unchanged.

### `q-security_privacy-031` · test · documentation_qa/options

**题目：** What do the `profile` and `pollMs` settings control in dsh-model-sync, and how low can the poll interval go?

**要求：** what the profile setting controls; what pollMs controls; lowest allowed poll interval

- **`D056` · `jiay98528-dev/dsh-model-sync`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：What profile and pollMs control in dsh-model-sync and how low the poll interval can go
  - 其他条件：what the profile setting controls | what pollMs controls | lowest allowed poll interval
  - 审计观察：Quote is the pollMs row only; the query's first half (what profile controls) has no supporting text, though the validator says the table defines profile.
  - 原文：| `profile` | `web` | Which `$DSH_HOME/profiles/<name>` to read and write | [Config] (supports) || | `pollMs` | `60000` | Poll interval parameter, minimum `5000`. Pages currently refresh quota every 60 seconds | [Config] (supports)
  - 出处：https://github.com/jiay98528-dev/dsh-model-sync/blob/HEAD/README.md
  - 建议理由：The recorded Config quote already gives profile's meaning and pollMs's 5000 minimum, so the observation is wrong and no evidence gap exists.

### `q-technical_power_user-021` · test · documentation_qa/installation

**题目：** dsh-narra-channel is not on npm yet, so what is the exact build-and-install sequence from a fresh clone, and which tarball does the CLI end up adding?

**要求：** dsh-narra-channel is unpublished on npm; exact build-and-install sequence from a fresh clone; which tarball the CLI adds

- **`D057` · `NetMind-AI/dsh-narra-channel`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：the exact build-and-install sequence from a fresh clone and the tarball the CLI adds
  - 其他条件：dsh-narra-channel is unpublished on npm | which tarball the CLI ends up adding
  - 审计观察：Quoted evidence only states the package is unpublished; it contains none of the build/install commands or the tarball name the query asks for.
  - 原文：The npm package has not been published yet. Build a tarball from a trusted checkout: [dsh-narra-channel > Build and install from source] (supports) || git clone https://github.com/NetMind-AI/dsh-narra-channel.git [dsh-narra-channel > Build and install from source] (supports) || pnpm pack [dsh-narra-channel > Build and install from source] (supports) || dsh plugin --profile web add ./narra-dsh-narra-channel-0.1.5.tgz [dsh-narra-channel > Build and install from source] (supports)
  - 出处：https://github.com/NetMind-AI/dsh-narra-channel/blob/HEAD/README.md
  - 建议理由：Quote is only a fragment; the same section gives the clone-to-pack steps and the exact tarball name, so it needs adding. Label stays relevant.

### `q-troubleshooting-005` · test · plugin_discovery/semantic

**题目：** When everything starts failing I can't tell whether I broke my prompts or the service is down. A small always-visible signal in the corner, plus a loud cue the moment the overall state flips, would settle it.

**要求：** tell whether my own prompts broke or the service is down; a small always-visible status signal in the corner; a loud cue the moment the overall state flips

- **`D058` · `realcloudblue/dsh-deepseek-status-monitor`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：an always-visible corner status signal plus a loud cue the moment the overall state flips
  - 其他条件：tell whether my own prompts broke or the service is down
  - 审计观察：Only the status-pill bullet is quoted; the 'loud cue the moment the overall state flips' is unsupported, and the validator leans on a 'full-screen triple flash' absent from the evidence.
  - 原文：It lets you check whether DeepSeek services are healthy without leaving the conversation, and plays a full-screen triple flash whenever the overall state flips between normal and an incident. [DeepSeek Status Monitor (dsh-deepseek-status-monitor)] (supports) || A floating service-health bar in the top-right corner of the DeepSeek Harness (DSH) Web UI. [DeepSeek Status Monitor (dsh-deepseek-status-monitor)] (supports)
  - 出处：https://github.com/realcloudblue/dsh-deepseek-status-monitor/blob/HEAD/README.md
  - 建议理由：Quote proves the flash but not the always-visible corner pill; the intro names the floating top-right bar, so add it. Label stays relevant.

### `q-troubleshooting-026` · dev · documentation_qa/usage

**题目：** With dsh-premium-themes installed, how do I switch to one of the imported palettes, and can I drop the palette row again afterwards without uninstalling the package?

**要求：** switch to one of the imported palettes; drop the palette row again afterwards without uninstalling the package

- **`D059` · `xiaoyanzi191/dsh-premium-themes`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：Switch to an imported palette, then drop the palette row without uninstalling
  - 其他条件：no package uninstall needed
  - 审计观察：Only the hot-plug removal text is quoted; nothing shows how to switch to an imported palette, which is the query's first ask, yet the validator treats that section as answering both halves.
  - 原文：Imported palettes persist in the plugin's own settings namespace (machine ids
derive from the name; non-latin names get a generated id), appear as chips next
to the built-ins, and can be deleted from the dialog (removing the active one
restores the base preference). [Custom palette import] (supports) || remove the row (or add `disabled: true`) — the next refresh drops the row and
any active palette falls back to the base preference. [Install (hot-plug)] (supports)
  - 出处：https://github.com/xiaoyanzi191/dsh-premium-themes/blob/HEAD/README.md
  - 建议理由：Recorded quote covers only the repaint claim; the README elsewhere puts imported palettes as chips beside the built-ins, answering the switch ask. Add it.

### `q-troubleshooting-031` · test · documentation_qa/commands

**题目：** In Leppy Loop, what are the defaults for `--max-iterations` and `--worker-timeout`, and do those flags belong to the web slash command or only to the separate CLI composition?

**要求：** default for --max-iterations; default for --worker-timeout; whether the flags belong to the web slash command or only the separate CLI composition

- **`D060` · `aleleppy/leppy-loop-deepseek`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：Defaults of --max-iterations and --worker-timeout and whether these flags are CLI-only
  - 其他条件：web slash command versus separate CLI composition
  - 审计观察：Quoted evidence answers only the CLI-vs-slash half, then cites the --artifacts-dir row; neither requested default appears in the record.
  - 原文：These technical arguments are for the separately exported CLI startup composition, not the human Web slash interface. [CLI startup options] (supports) || | `--worker-timeout` | 30 minutes | [CLI startup options] (supports) || | `--max-iterations` | 64 | [CLI startup options] (supports)
  - 出处：https://github.com/aleleppy/leppy-loop-deepseek/blob/f87915467e7c4936abea0f0f0b6897d11ed6e727/README.md
  - 建议理由：Recorded snippet holds both defaults but not the CLI-versus-slash line, which the same section states outright; add that sentence instead of downgrading.

### `q-vague_requirement-002` · test · plugin_discovery/semantic

**题目：** I'd like to see my inbox and reply to messages without switching to another tab or app while I'm in the middle of work.

**要求：** read the inbox without switching app or tab; reply without switching app or tab

- **`D061` · `lucagiftzek/dsh-mail`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：Read the inbox and reply to mail in-app without switching tab or app
  - 其他条件：inbox view inside DSH | reply without another app
  - 审计观察：Evidence quote is Google/Microsoft OAuth client setup; it never shows the sidebar inbox view or the reply composer the query asks for.
  - 原文：a simple composer with reply and forward [What is in version 0.2 (phases 1 to 4 of v2)] (supports) || Mail in the DSH sidebar and mail tools for your agents: IMAP, POP3, SMTP and OAuth2 accounts. [dsh-mail] (supports)
  - 出处：https://github.com/lucagiftzek/dsh-mail/blob/HEAD/README.md
  - 建议理由：Sidebar placement is quoted; the reply half is answered by the Mail tab bullet with its composer and reply, which should be added. Label stays.

### `q-web_profile-010` · dev · plugin_discovery/technical_capability

**题目：** Clicking a mesh file in the workspace should render it in an interactive 3D viewport in the sidebar, report volume and watertightness, and let me move the byte route.

**要求：** clicking a mesh file in the workspace opens a preview; interactive 3D viewport in the sidebar; report volume and watertightness; a mesh route I can move/configure

- **`D062` · `439436269-ctrl/dsh-preview-stl`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：Click an STL in Workspace files, sidebar 3D viewport, volume/watertightness, movable byte route
  - 其他条件：recorded quote misses click-to-open | recorded quote misses routePath config
  - 审计观察：Quote is the routePath config row only; the sidebar 3D viewport, volume and watertightness - three of four requirements - have no supporting text in the record (seed reason is a placeholder).
  - 原文：Registers a document-preview renderer for `.stl` files, so clicking one in **Workspace files** opens it in the right Sidebar. [dsh-preview-stl > What it does] (supports) || | `routePath` | `/api/preview/stl` | Authenticated mesh route. Must stay under `/api`; otherwise it falls back to the default. | [dsh-preview-stl > Configuration] (supports)
  - 出处：https://github.com/439436269-ctrl/dsh-preview-stl/blob/b1eb81546c905999268e4683daec0a98a6b3b2ad/README.md
  - 建议理由：Add the Workspace-files click sentence and the routePath config row; both verbatim in README, label unchanged.

### `q-web_profile-012` · test · plugin_discovery/constrained

**题目：** On Windows 11 I want native balloon popups when a session is created, starts, finishes or errors, including headless runs from outside the GUI, but only for two workspace prefixes I name.

**要求：** Windows 11 host; native balloon popups; session created/started/finished/errored events; headless runs from outside the GUI; only two workspace prefixes I name

- **`D063` · `hsiu1214/dsh-a2a-notify`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：Two-prefix workspace allowlist gating Windows 11 balloon popups on session events
  - 其他条件：no sentence states that only the two named prefixes notify | recorded quote describes silencing, not an exclusivity gate
  - 审计观察：Validator reads this as a cwd-prefix allowlist, but the line says notifyWorkspaces silences your own GUI chats and unknown-cwd sessions always notify, so 'only two prefixes I name' is unsupported.
  - 原文：`notifyWorkspaces` silences your own GUI chats (e.g. the workspace you type in) while keeping external dispatchers loud. [dsh-a2a-notify > Configuration] (supports) || notifyWorkspaces:                # cwd prefix allowlist; empty = all [dsh-a2a-notify > Configuration] (supports) || Sessions with an unknown cwd always notify. [dsh-a2a-notify > Configuration] (unclear)
  - 出处：https://github.com/hsiu1214/dsh-a2a-notify/blob/HEAD/README.md
  - 建议理由：A cwd-prefix allowlist exists, but exclusivity to two named prefixes is never stated and unknown-cwd sessions still notify.

### `q-web_profile-020` · test · plugin_discovery/lexical

**题目：** What is node scripts/build.mjs for versus scripts/build-node.mjs, and do I have to restart dsh web after touching anything under server/*.py?

**要求：** what node scripts/build.mjs is for; what scripts/build-node.mjs is for; whether dsh web must restart after touching server/*.py

- **`D064` · `lucagiftzek/dsh-artifacts`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：What build.mjs does, what build-node.mjs does, and whether server/*.py edits need a dsh web restart
  - 其他条件：recorded quote stops before the server/*.py restart answer
  - 审计观察：The quoted evidence never names build-node.mjs, and the server snippet stops at 'falls back to its legacy', so neither the build-node comparison nor the dsh web restart answer is supported.
  - 原文：Changes to server/*.py need restart that proxy (seconds; dsh-web is untouched). [dsh-artifacts 2 > Install / operate] (supports) || Node half (template engine + agent tools): node scripts/build-node.mjs (src/*.ts → lib/, committed); type check with tsc -p tsconfig.json. Loads at the next dsh web start. [dsh-artifacts 2 > Install / operate] (supports)
  - 出处：https://github.com/lucagiftzek/dsh-artifacts/blob/HEAD/README.md
  - 建议理由：Add the server/*.py sentence: it answers the restart question (proxy restarts, dsh web untouched). Label unchanged.

### `q-web_profile-022` · dev · documentation_qa/installation

**题目：** No npm account here. Can I install dsh-obsidian-bridge straight from GitHub, and what goes in cordis.patch.yml afterwards?

**要求：** no npm account; install straight from GitHub; what goes in cordis.patch.yml afterwards

- **`D065` · `AIMarshallLee/dsh-obsidian-bridge`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：GitHub install without an npm account plus the cordis.patch.yml contents to add afterwards
  - 其他条件：recorded quote is empty | install command points at github:Daseanle, not this repo owner
  - 审计观察：The quoted install targets github:Daseanle/dsh-obsidian-bridge while the labeled repo is AIMarshallLee/dsh-obsidian-bridge, so the documented GitHub path installs another owner's repo.
  - 原文：**Option A: From GitHub (recommended — no npm account needed)** [dsh-obsidian-bridge > Install into DSH] (supports) || Create or edit `cordis.patch.yml` in your DSH config directory: [dsh-obsidian-bridge > Configuration] (supports) || vaultPath: /path/to/your/vault [dsh-obsidian-bridge > Configuration] (supports) || dsh plugin --profile web add github:Daseanle/dsh-obsidian-bridge [dsh-obsidian-bridge > Install into DSH] (unclear)
  - 出处：https://github.com/AIMarshallLee/dsh-obsidian-bridge/blob/41681423b54b5b6b05d486b8c3a3584821a59884/README.md
  - 建议理由：Empty recorded quote; add the Option A line and the cordis.patch.yml example, noting the command's github:Daseanle owner.

### `q-windows_desktop-030` · test · documentation_qa/limitations

**题目：** What should I expect from dsh-plugin-workbench's editor - long file handling, syntax highlighting, and whether a save can overwrite changes made elsewhere?

**要求：** long file handling; syntax highlighting in the editor; whether a save can overwrite changes made elsewhere

- **`D066` · `ghbhiee/dsh-plugin-workbench`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：Editor expectations: long file handling, syntax highlighting, and save overwriting others' changes
  - 其他条件：long file handling not covered by the recorded quote | syntax highlighting not covered by the recorded quote | recorded no-clobber claim contradicted by Known limitations
  - 审计观察：Quote says a save overwrites whatever is on disk, but the same README's Surface notes refuse a stale write with 409 stale_version, so the save-overwrite answer contradicts itself.
  - 原文：The preview lays out the first 2 000 lines and says so [dsh-plugin-workbench > Known limitations] (supports) || No syntax highlighting while editing [dsh-plugin-workbench > Known limitations] (supports) || no conflict detection: a save overwrites whatever is on disk [dsh-plugin-workbench > Known limitations] (refutes)
  - 出处：https://github.com/ghbhiee/dsh-plugin-workbench/blob/HEAD/README.md
  - 建议理由：Quote answers only the save part; Known limitations supplies the long-file and highlighting answers, but also contradicts the no-clobber claim


## ④ 其它（泄露 / 合成 / 语言 / 重复 / 歧义）

### `q-advanced_dsh_user-009` · dev · plugin_discovery/technical_capability

**题目：** I want to register my own right-sidebar tab type through `ctx.sidebarRightTabs` and the keyed `sidebar.right.pane.tab` seat, and keep the iframe inside it alive when I switch to another tab and back.

**要求：** register a right-sidebar tab type via ctx.sidebarRightTabs; body in the keyed sidebar.right.pane.tab seat; iframe survives switching to another tab and back

- **`D067` · `chendefine/dsh-sidebar-vscode`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：register a right-sidebar tab type via ctx.sidebarRightTabs and keep its iframe alive across tab switches
  - 其他条件：body goes into the keyed sidebar.right.pane.tab seat | frame lives in a persistent host under document.body, not the tab body
  - 审计观察：Six expansions match the exact ctx.sidebarRightTabs / sidebar.right.pane.tab tokens; their reasons show tab registration only, not the iframe surviving a tab switch.
  - 原文：Registers the official right-Sidebar **page tab type** `vscode` (two stages: the static definition into `ctx.sidebarRightTabs` — guide-page entry box included — and the body into the keyed `sidebar.right.pane.tab` seat) [Features] (supports) || **Switching to a sibling tab and back is therefore free** — the frame, its WebSocket and its editor state never noticed [Features] (supports) || `workbenchRuntime.ts` keeps it in a persistent host under `document.body` that never leaves the DOM [Features]
  - 出处：https://github.com/chendefine/dsh-sidebar-vscode/blob/0c21d8349489d0c2112f4a604e6f6c681ea4d409/README.md
  - 建议理由：The quoted line proves both registration stages only; the same Features list states switching away and back is free, so that sentence should be added.

### `q-beginner-010` · dev · plugin_discovery/technical_capability

**题目：** What happens to the agent loop when every search API key is rate-limited or out of monthly quota? Is there a setup that rotates a pool of credentials and still answers without a key?

**要求：** all search keys rate-limited or out of monthly quota; rotate a pool of credentials; still answer without a key

- **`D068` · `frederico-kluser/dsh-tavily-resilient-search`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：rotate a pool of search keys and answer keyless when keys are rate-limited or out of quota
  - 其他条件：language: README and quote are Portuguese, query is English; no English version | agent loop must not break (no thrown turn)
  - 审计观察：Seed README and its only quoted evidence are Portuguese while the query is English; auto-signals report seed_cjk_ratio 0.0, so the CJK-only check cannot see the mismatch.
  - 原文：com **rotação atómica e resiliente de um agrupamento
de credenciais** e contingência *keyless* — sem quebrar o `agent loop` quando as
chaves atingem limites de taxa (429), esgotam a cota mensal (432/433) ou são
revogadas (401). [dsh-tavily-resilient-search] (supports) || quando todo o pool está impedido, ativa-se a contingência **keyless**
  (`X-Tavily-Access-Mode: keyless`); [O problema que resolve] (supports) || Sem nenhuma chave o plugin **não rebenta o boot**: degrada para o modo
*keyless-on
  - 出处：https://github.com/frederico-kluser/dsh-tavily-resilient-search/blob/HEAD/README.md
  - 建议理由：All three needs are documented, but the README and its only quote are Portuguese while the query is English; label unchanged.

### `q-beginner-016` · dev · plugin_discovery/lexical

**题目：** Where does `web.searchProvider` actually get set, and which keys does the inserted search-provider row take — `apiKeyEnv`, `baseURL`, `searchDepth`?

**要求：** where web.searchProvider gets set; keys accepted by the inserted search-provider row (apiKeyEnv, baseURL, searchDepth)

- **`D069` · `cxykyw/dsh-web-search-tavily`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Where `web.searchProvider` is set and which option keys the inserted tavily row takes
  - 其他条件：apiKeyEnv | baseURL | searchDepth
  - 审计观察：Discovery query hands over the target row's exact option vocabulary (web.searchProvider, apiKeyEnv, baseURL, searchDepth), leaving only a lexical match to the Tavily provider README.
  - 原文：the provider row is inserted **and** `web.searchProvider` is set to `tavily` for you [Install] (supports) || | `apiKeyEnv` | `TAVILY_API_KEY` | Credential reference / environment variable name to resolve the key from. | [Options] (supports) || | `baseURL` | `https://api.tavily.com` | Tavily API base URL (point it at a proxy if you need one). | [Options] (supports) || | `searchDepth` | `basic` | `basic` (fast, 1 credit) or `advanced` (deeper crawl, more credits). | [Options] (supports)
  - 出处：https://github.com/cxykyw/dsh-web-search-tavily/blob/8e4ba095ab1b2ffea6edc80127513bf5195e216b/README.md
  - 建议理由：Query reuses this README's exact option names (apiKeyEnv, baseURL, searchDepth), so it is a lexical match to one README; label still supported.

### `q-beginner-017` · dev · plugin_discovery/lexical

**题目：** What replaces the stock model menu with a vertical list and an animated Three.js particle control, and what happens in a browser missing CSS `color-mix()` or `:has()`?

**要求：** vertical model menu replacing the stock one; animated Three.js particle control; behavior in a browser without CSS color-mix() or :has()

- **`D070` · `jiaoTaiLang404/dsh-model-ocean-selector`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Which plugin replaces the stock model menu with a vertical list, a Three.js particle control, and a CSS fallback
  - 审计观察：Phrasing lifts the README's own description ('replaces the stock model menu with a vertical list and an animated Three.js particle control'); a beginner would not name an implementation library.
  - 原文：A DeepSeek Harness Web UI plugin that replaces the stock compact model menu with a vertical model list and an animated reasoning-effort control. [DSH Model Ocean Selector] (supports) || Renders three independently seeded Three.js square-particle streams from right to left. [Features] (supports) || The animation requires a modern browser with CSS `color-mix()` and `:has()` support for the full presentation. [Compatibility and limitations] (supports)
  - 出处：https://github.com/jiaoTaiLang404/dsh-model-ocean-selector/blob/HEAD/README.md
  - 建议理由：Query copies this README's own wording (vertical list, Three.js, color-mix()/:has()); a beginner would not name the library, so the lexical match is inflated.

### `q-beginner-020` · test · plugin_discovery/lexical

**题目：** Is there an offline skill pack that pins the agent to LVGL 8.4 so it stops mixing in v9 calls like `lv_display_create()` next to `lv_disp_drv_t`?

**要求：** offline skill pack; pins the agent to LVGL 8.4; stops v9 API calls being mixed into v8.4 code

- **`D071` · `sa998aaron/better-LVGL-for-dsh`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Offline skill pack pinning the agent to LVGL 8.4 and stopping v9 API mixing
  - 审计观察：Query paraphrases the README title and Why paragraph ('offline', 'pins the agent to v8.4', the v9/v8 API pair), so discovery reads as a known-item search for one README.
  - 原文：An offline **LVGL 8.4 knowledge skill pack** for [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (`dsh`) — it teaches the agent to write correct LVGL **v8** API code and, above all, to stop mixing in v9 APIs (the single most common failure mode of LLM-generated LVGL code). [better-LVGL-for-dsh] (supports) || This pack pins the agent to v8.4 facts with nine focused, on-demand skills. [Why] (supports)
  - 出处：https://github.com/sa998aaron/better-LVGL-for-dsh/blob/HEAD/README.md
  - 建议理由：Query reuses the README's own example pair (`lv_display_create()` next to `lv_disp_drv_t`), so it is a known-item search; label unchanged.

### `q-devops_infra-011` · test · plugin_discovery/constrained

**题目：** Windows box only, and no third-party relay is allowed: mirror one native application window into a sidebar panel, keep the frames coming straight from a capture service on localhost, and replay my mouse and keystrokes into the real window.

**要求：** Windows machine only; no third-party relay; mirror one native application window; into a sidebar panel; frames from a capture service on localhost; replay mouse and keyboard into the real window

- **`D072` · `1azybug/dsh-real-time-computer-use`** — 🔎 已复核 · 动作 `remove_relevant` · decision `—`
  - 核心需求：Mirror one native application window into a sidebar panel with local frames and input replay
  - 其他条件：Windows machine only | no third-party relay | frames from a capture service on localhost
  - 审计观察：Frames go to the model as desktop tiles; there is no sidebar panel or single-window mirror, and the plugin needs DSH in WSL rather than a Windows-only box.
  - 原文：full-screen capture, look back at any frame of the last ~20 minutes by timestamp, and mouse/keyboard injection. [dsh-computer-use] (refutes) || DSH running in **WSL**; the Windows helper is launched through WSL interop. [Requirements] (refutes) || | Plugin (`lib/index.js`) | WSL, inside the DSH host process | registers the model-visible tools, owns the helper process, hands frames to the model | [Architecture] (refutes) || | Helper (`helper/CuHelper.exe`) | Windows | desktop capture (DXGI, GDI f
  - 出处：https://github.com/1azybug/dsh-real-time-computer-use/blob/93feea1e353daf5424a01ec43be5f7f2298b84da/README.md
  - 建议理由：It captures the whole desktop and hands frames to the model, and its host half must run in WSL, so a Windows-only single-window mirror is not what it does.

### `q-devops_infra-014` · dev · plugin_discovery/constrained

**题目：** A terminal front door installed from a git spec on a host that must not run a build: the bundles have to be committed and self-contained, with only the harness seam resolved externally through the host.

**要求：** a terminal front door (TUI); install from a git spec; host must not run a build; bundles committed and self-contained; only the harness seam resolved externally through the host

- **`D073` · `Shadoso-w/dsh-cli-mode`** — 🔎 已复核 · 动作 `remove_relevant` · decision `—`
  - 核心需求：a TUI terminal front door, git-installed, no build on host, committed self-contained bundles
  - 其他条件：install from a git spec (met) | host must not run a build (met) | only the harness seam resolved externally (met) | a terminal front door (TUI) - not met
  - 审计观察：'!' command line inside the web composer, served by the host - a shell escape, not a terminal front door; only the no-build git install fits.
  - 原文：Command-line mode for the DeepSeek Harness Web GUI composer. [dsh-cli-mode] (refutes) || 在 Web UI 对话框中以 `！` 或 `!` 开头时，整行作为真实命令行在会话工作目录中执行，不再发送给模型。 [dsh-cli-mode] (refutes) || dsh plugin --profile web add <package-or-tarball-or-git-url> [Install into a profile] (supports) || 因此**不需要构建步骤** [Architecture] (supports)
  - 出处：https://github.com/Shadoso-w/dsh-cli-mode/blob/HEAD/README.md
  - 建议理由：Surface is the Web GUI composer's `!` shell escape, not a terminal front door; only the install/no-build traits match.

- **`D074` · `junjiangao/dsh-tui-plugin`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：terminal front door installed from a git spec with committed, self-contained bundles and no build
  - 其他条件：all five seed requirements are supported by the README | recorded quote covers only the committed-bundles requirement | query reads as the README install paragraph reworded (synthetic/leakage)
  - 审计观察：Reads as the README install paragraph reworded ('git spec', 'bundles committed and self-contained', 'harness seam resolved externally through the host') rather than a user question.
  - 原文：The DeepSeek Harness interactive terminal front door (`dsh --profile tui`) as a **standalone plugin project** [dsh-tui-plugin] (supports) || it declares `dsh.bundle.patch` and ships **prebuilt, self-contained ESM bundles under `lib/`** (committed to git) [Installing from GitHub] (supports) || A git install therefore needs **no build step** [Installing from GitHub] (supports) || only the `@deepseek-ai/*` seam stays external and resolves through the host's profiles fallback links [Installing from 
  - 出处：https://github.com/junjiangao/dsh-tui-plugin/blob/HEAD/README.md
  - 建议理由：Label fine; query is the install paragraph reworded (synthetic/leaked wording) and the quote covers one of five requirements.

### `q-devops_infra-023` · test · documentation_qa/configuration

**题目：** For dsh-jira, where do I declare which project keys are visible in the ticket view, and does editing that config need a restart?

**要求：** where to declare which Jira project keys are visible in the ticket view; whether editing that config needs a restart

- **`D075` · `pimili-app/dsh-jira`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：where dsh-jira declares visible project keys and whether that config needs a restart
  - 其他条件：key is `spaces` in cordis.patch.yml (answered) | edits are hot-reloaded, no restart (answered) | answer exists only in French while the query is English
  - 审计观察：English query answered only by a French README: the config table and the hot-reload sentence are French, and the pipeline's CJK-only ratio check (0.0) cannot catch it.
  - 原文：Tout passe par `cordis.patch.yml`, donc rechargé à chaud sur le profil `web` : [Configuration] (supports) || spaces: [ABC, OPS] [Configuration] (supports) || Clés de projet Jira proposées dans la vue (et seules autorisées côté API). [Configuration] (supports)
  - 出处：https://github.com/pimili-app/dsh-jira/blob/HEAD/README.md
  - 建议理由：Both parts answered (config.spaces in cordis.patch.yml; hot-reloaded, no restart), but only in French for an English query.

### `q-security_privacy-017` · dev · plugin_discovery/lexical

**题目：** Which plugin checks the version of my install and exposes `installPath`, `upstreamRemote` and a `patchesBranch` that defaults to `local-patches`, updating only while the checkout sits on that branch?

**要求：** checks the install version; installPath option; upstreamRemote option; patchesBranch default local-patches; updates only while on that branch

- **`D076` · `Jxy-hy/dsh-updater`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Plugin checking the install version with installPath, upstreamRemote and patchesBranch defaulting to local-patches
  - 其他条件：leakage: three private config keys plus the local-patches default are named verbatim | recorded quote shows only the rebase-on-that-branch behaviour
  - 审计观察：Discovery query names three private config keys plus the local-patches default, so the gold repo is fingerprinted by exact strings rather than by a described need.
  - 原文：A DeepSeek Harness web plugin that checks the local DSH version against the official latest and updates the installation checkout [dsh-updater] (supports) || | `installPath` | auto-detect (cwd walk-up) | Absolute path of the DSH checkout (the git repo to update) | [Configuration] (supports) || | `upstreamRemote` | `upstream` | Remote holding the official repo | [Configuration] (supports) || | `patchesBranch` | `local-patches` | Local branch expected to carry your commits; updates only run on it 
  - 出处：https://github.com/Jxy-hy/dsh-updater/blob/HEAD/README.md
  - 建议理由：Label holds: Config table matches every key and the branch guard. But the query fingerprints the repo by private keys, so discovery is lexical, not need-based.

### `q-security_privacy-018` · test · plugin_discovery/lexical

**题目：** I'm after the bundle whose budget policy is created in one call with `scope: 'tree'`, `enforcement: 'hard'`, `tokenLimit` and `wallTimeMs`.

**要求：** budget policy created in one call; scope: 'tree'; enforcement: 'hard'; tokenLimit; wallTimeMs

- **`D077` · `vibeinging/dsh-agent-budget`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Bundle whose budget policy is created in one call with scope tree, enforcement hard, tokenLimit and wallTimeMs
  - 其他条件：leakage: the query reproduces the Service API snippet's literal option names and values | recorded quote is an install lead-in with no API content
  - 审计观察：Query reproduces the README Service API snippet including literal option values, so the bundle is identified by string match rather than by any stated need.
  - 原文：const view = await ctx.agentBudget.create(agent, { [Service API] (supports) || scope: 'tree', [Service API] (supports) || enforcement: 'hard', [Service API] (supports) || tokenLimit: 200_000, [Service API] (supports) || wallTimeMs: 30 * 60_000, [Service API] (supports)
  - 出处：https://github.com/vibeinging/dsh-agent-budget/blob/HEAD/README.md
  - 建议理由：Label holds: create() takes all four options in one call. But the query copies the snippet's literal values, so the match is lexical; quote was unrelated.

### `q-security_privacy-019` · test · plugin_discovery/lexical

**题目：** Which plugin's profile block accepts `sources`, `extraPaths` and a `maxIndexEntries` cap that keeps the skill catalog from bloating the prompt?

**要求：** sources in the profile block; extraPaths; maxIndexEntries cap; cap keeps the skill catalog from bloating the prompt

- **`D078` · `Jesse-njx/dsh-skillport`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Plugin whose profile block takes sources, extraPaths and a maxIndexEntries prompt-bloat cap
  - 其他条件：leakage: three private config keys name the repo verbatim | recorded quote is the Config lead-in without any key
  - 审计观察：Discovery query lists the plugin's private profile keys (sources, extraPaths, maxIndexEntries), which uniquely identify the gold repo without describing the need.
  - 原文：All fields optional (profile patch or `cordis.patch.yml`): [Config] (supports) || sources: [dsh, claude, agents, gemini] [Config] (supports) || extraPaths: [] [Config] (supports) || maxIndexEntries: 100 [Config] (supports) || # prompt-bloat cap: beyond this, skillport's model-invocable [Config] (supports)
  - 出处：https://github.com/Jesse-njx/dsh-skillport/blob/HEAD/README.md
  - 建议理由：Label holds: all three keys exist and maxIndexEntries is the prompt-bloat cap. But the query lists the private keys, so discovery is lexical, not need-based.

### `q-security_privacy-020` · test · plugin_discovery/lexical

**题目：** I want to switch off `enableModelTool` so only the GUI button and `/restart` can restart the harness - which plugin owns that key alongside `maxDelayMs` and `restartWakeMode`?

**要求：** enableModelTool switchable off; only the GUI button and /restart can restart; keys maxDelayMs and restartWakeMode

- **`D079` · `keyiadiannao/dsh-power-button`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Plugin owning enableModelTool (restart limited to the GUI button and /restart) plus maxDelayMs and restartWakeMode
  - 其他条件：leakage: three private config keys plus the README's own restart wording | recorded quote is a Desktop-section aside with no config content
  - 审计观察：Query lists three private config keys plus the README's exact restart behaviour, so the owning plugin is identified by string match alone; no semantic need is described.
  - 原文：| `enableModelTool` | `true` | Register the `restart_harness` model tool. Set `false` to keep restart on the GUI button and `/restart` only. | [Configuration] (supports) || | `maxDelayMs` | `5000` | Upper bound (ms) for the model tool's `delayMs`. The effective floor is 1000 ms. | [Configuration] (supports) || What the session that asked for a restart is told afterwards. [Configuration] (supports)
  - 出处：https://github.com/keyiadiannao/dsh-power-button/blob/HEAD/README.md
  - 建议理由：Label holds: the table carries all three keys and the GUI-plus-/restart wording. But the query is a string fingerprint of private keys, not a need.

### `q-technical_power_user-003` · dev · plugin_discovery/semantic

**题目：** When an image shows up in the chat, I want to drop the original file straight back into the message box, or save a byte-identical copy, without re-uploading anything.

**要求：** an image shows up in the chat; drop the original back into the message box; or save a byte-identical copy; no re-upload

- **`D080` · `Moh114514/dsh-image-context-menu`** — 🔎 已复核 · 动作 `keep_relevant` · decision `—`
  - 核心需求：Put the original chat image back in the composer, or save a byte-identical copy, without re-uploading
  - 其他条件：image already in the chat: supported (generated cards, sent images) | composer insert: supported | byte-identical copy: supported (copy / download original-byte) | no re-upload: supported (existing session RPC, SHA-256 verified)
  - 审计观察：Reason echoes the query wording (byte-identical, no re-upload) but describes hash-addressed storage and recall, not putting the original back in the composer or saving a copy.
  - 原文：Adds these five actions to **Codex-generated images and images you send yourself**: [Image Context Menu for DeepSeek Harness] (supports) || Add the original image to the conversation composer without changing its text or sending a message. [Image Context Menu for DeepSeek Harness] (supports) || Download an original-byte copy. [Image Context Menu for DeepSeek Harness] (supports) || The plugin reads an original only after an image action or image-tab load: generated images use the existing session
  - 出处：https://github.com/Moh114514/dsh-image-context-menu/blob/HEAD/README.md
  - 建议理由：Observation is misattributed: the five quoted actions answer the composer insert and the original-byte copy, and the SHA-256 check covers byte identity.

### `q-technical_power_user-006` · dev · plugin_discovery/technical_capability

**题目：** I need a seam where each messaging transport is registered as a channel object, inbound provider traffic is normalized to one message shape with actor and place, and consumers answer through the same registry.

**要求：** each messaging transport registered as a channel object; inbound provider traffic normalized to one message shape with actor and place; consumers answer through the same registry

- **`D081` · `wowyuarm/dsh-channel-gateway`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Transports registered as Channel objects, inbound normalized with actor/place, consumers replying via the same registry
  - 其他条件：channel object per transport: supported | one normalized InboundMessage with actor and place: supported | consumer answers through ctx.channels.send: supported | formulation: query reuses the README's own contract names
  - 审计观察：Query reuses the Contract's field names (actor and place) and its registry framing, so it reads as a paraphrase of the README type rather than a user request.
  - 原文：A channel adapter normalizes provider traffic into one message contract, the gateway authorizes it and announces a single `channel/inbound` event, and a consumer answers through `ctx.channels.send` with the route the inbound message carried. [dsh-channel-gateway > intro] (supports) || | Inbound | `InboundMessage { channel, providerMessageId, actor, place, visibility, text, attachments?, timestamp, replyTo?, raw? }` | [dsh-channel-gateway > Contract] (supports) || | A transport | `Channel { name,
  - 出处：https://github.com/wowyuarm/dsh-channel-gateway/blob/HEAD/README.md
  - 建议理由：Answer is fully supported, but the query copies the README's own contract vocabulary ('actor and place', 'channel object'), so it rewards paraphrase matching.

### `q-technical_power_user-016` · dev · plugin_discovery/lexical

**题目：** Which row reads `$DSH_WORKSPACE_ROOT`, falls back to `process.cwd()`, and takes a `root` key as an override by id in cordis.patch.yml instead of a second insert entry?

**要求：** reads $DSH_WORKSPACE_ROOT; falls back to process.cwd(); root override by id in cordis.patch.yml; no second insert entry

- **`D082` · `JoeMartini/dsh-workspace-guard`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Which row reads $DSH_WORKSPACE_ROOT, falls back to process.cwd(), and overrides root by id in cordis.patch.yml
  - 其他条件：env var with process.cwd() fallback: supported | root override by id in cordis.patch.yml: supported | no second insert entry: supported | formulation: exact config strings give the answer away
  - 审计观察：Discovery query names the plugin's private env var and config keys ($DSH_WORKSPACE_ROOT, root-override-by-id), making it an exact-string lookup rather than intent-based discovery.
  - 原文：The bundle's own `cordis.patch.yml` already inserts the plugin with a default root (`$DSH_WORKSPACE_ROOT` env var, falling back to `process.cwd()`). [dsh-workspace-guard > Installation] (supports) || To customize the root, **override** by id in your profile's `cordis.patch.yml` (do not `insert` a second entry — that causes a duplicate-id error): [dsh-workspace-guard > Installation] (supports)
  - 出处：https://github.com/JoeMartini/dsh-workspace-guard/blob/HEAD/README.md
  - 建议理由：Query is answerable by exact-string lookup: it names `$DSH_WORKSPACE_ROOT`, `process.cwd()` and root-override-by-id straight from the Installation section.

### `q-technical_power_user-018` · dev · plugin_discovery/lexical

**题目：** Which tab estimates VRAM from `nvidia-smi` or amdgpu sysfs, exposes `TOTAL_VRAM_BYTES` and `SAFE_MARGIN_BYTES` at the top of its `lib/client.js`, and loads `.gguf` weights through llama-server?

**要求：** VRAM estimated from nvidia-smi or amdgpu sysfs; TOTAL_VRAM_BYTES and SAFE_MARGIN_BYTES at the top of lib/client.js; loads .gguf weights through llama-server; a UI tab provides it

- **`D083` · `Vmarcelo49/dsh-local-models`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：a Local Models tab estimates VRAM from nvidia-smi/amdgpu sysfs and loads .gguf through llama-server
  - 其他条件：TOTAL_VRAM_BYTES and SAFE_MARGIN_BYTES at the top of lib/client.js | a UI tab provides it
  - 审计观察：Phrasing is the README Requirements bullet turned into a question, naming code constants and a file path; it reads as a fingerprint lookup, not a plausible user question.
  - 原文：A `dsh` addon that adds a **Local Models** tab to the dsh Web GUI: pick a `.gguf` file, tune context and speculative decoding, watch a live VRAM estimate, and load it through `llama-server` [dsh-local-models] (supports) || The VRAM budget is detected (`nvidia-smi` for NVIDIA, amdgpu sysfs for AMD, all visible GPUs summed) and can be pinned in the tab's Runtime card; the 16 GB fallback and the safety margin live at the top of `lib/client.js` (`TOTAL_VRAM_BYTES`, `SAFE_MARGIN_BYTES`) [dsh-local-mo
  - 出处：https://github.com/Vmarcelo49/dsh-local-models/blob/HEAD/README.md
  - 建议理由：Label holds; the wording recites the Requirements bullet plus internal constants, so it reads as a fingerprint lookup, not a user question.

### `q-technical_power_user-020` · dev · plugin_discovery/lexical

**题目：** Row config with `maxInlineBytes: 16384` and `allowedOrigins` for extra trusted browser origins, documents stored under `$DSH_HOME`: which HTML-in-chat layer is that?

**要求：** row config with maxInlineBytes: 16384; allowedOrigins for extra trusted browser origins; documents stored under $DSH_HOME; HTML-in-chat layer

- **`D084` · `mostkia/dsh-htmlui`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：the HTML-in-chat layer with maxInlineBytes: 16384, allowedOrigins and $DSH_HOME storage
  - 其他条件：allowedOrigins for extra trusted browser origins | documents stored under $DSH_HOME | HTML-in-chat layer
  - 审计观察：Query embeds exact private config keys/values (maxInlineBytes: 16384, allowedOrigins, $DSH_HOME) that uniquely identify the plugin; discovery should not carry the answer fingerprint.
  - 原文：maxInlineBytes: 16384 # cap on one inline html/css/js fragment [@mostkia/dsh-htmlui > Configuration] (supports) || allowedOrigins: [] # extra trusted browser origins (see Security) [@mostkia/dsh-htmlui > Configuration] (supports) || Runtime data lives under `$DSH_HOME/htmlui` [@mostkia/dsh-htmlui > Configuration] (supports)
  - 出处：https://github.com/mostkia/dsh-htmlui/blob/HEAD/README.md
  - 建议理由：Quote covers only allowedOrigins; Configuration also names maxInlineBytes: 16384 and $DSH_HOME/htmlui, so add them. Label stays relevant.

### `q-troubleshooting-003` · test · plugin_discovery/semantic

**题目：** There's a maintenance chore I keep re-running by hand in an old conversation. I'd like it to fire later on a schedule, each attempt starting clean instead of inheriting that chat, and I want a record afterwards of what actually ran.

**要求：** the chore should fire later on a schedule; each attempt starts clean instead of inheriting the old conversation; a record afterwards of what actually ran

- **`D085` · `adithyanraj03/dsh-schedule-later`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：fire a maintenance chore later on a schedule
  - 其他条件：each attempt starts clean instead of inheriting that chat | a record afterwards of what actually ran
  - 审计观察：Its own reason says it schedules a message into the same chat with no fresh session and no run history, so the clean-start and run-record requirements both fail.
  - 原文：A [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) plugin that schedules a message into a dsh chat for later — picked by you from a date and time picker in the message box, or by the model with its own tools. [dsh-schedule-later] (supports) || Schedule it, close the tab, go to sleep: the dsh process sends it on time as a **normal user bubble**, and the model replies to it exactly as if you had pressed Send. [dsh-schedule-later] (refutes) || **This chat only.** It schedules int
  - 出处：https://github.com/adithyanraj03/dsh-schedule-later/blob/c893834b3be8737a05a803fc85d50600bbc06965/README.md
  - 建议理由：Scheduling works, but delivery is a normal bubble in the same chat, so clean-start fails; completed-run history is not documented.

### `q-troubleshooting-018` · test · plugin_discovery/lexical

**题目：** A preset row gets rejected when the preset mounts and new sessions won't start at all. Is a missing `allowParallelInProgress` the culprit, and which script proves the whole preset is valid?

**要求：** a preset row gets rejected when the preset mounts; new sessions will not start at all; whether a missing allowParallelInProgress is the culprit; which script proves the whole preset is valid

- **`D086` · `summersummer-liu/dsh-socratic-mode`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Why a preset row is rejected at mount (allowParallelInProgress) and which script validates it
  - 其他条件：new sessions refuse to start | whether the missing private key is the culprit
  - 审计观察：Discovery query names the private preset key `allowParallelInProgress` and asks for the validation script, so the target README's mount-time troubleshooting trap is identifiable by string match alone.
  - 原文：The preset card shows 加载失败 (failed to load) and new sessions refuse to start. [Troubleshooting] (supports) || Child rows are validated when the preset mounts; one invalid child fails the whole preset. [Troubleshooting] (supports) || A known trap: `@deepseek-ai/dsh-tool-todo` requires `allowParallelInProgress` with no default — omitting it fails the preset. [Troubleshooting] (supports) || Run `npm run check`. [Troubleshooting] (supports)
  - 出处：https://github.com/summersummer-liu/dsh-socratic-mode/blob/HEAD/README.md
  - 建议理由：Label is correct, but the query leaks the private preset key and the internal check script, so it is a string-match known-item search.

### `q-vague_requirement-003` · test · plugin_discovery/semantic

**题目：** The things I'm supposed to do are buried in group chats. I want something that goes through them and hands me a short list of what needs doing.

**要求：** scan group chats; extract what needs doing; return a short actionable list

- **`D087` · `OverDustD7/dsh-chat-digest`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Scan group chats and return a short list of what needs doing
  - 其他条件：short actionable list | without reading the chats yourself
  - 审计观察：Query reuses the README hook almost verbatim ('buried in group chats' / 'what you have to do'), so discovery reads as a known-item search.
  - 原文：**What you have to do is buried in group chats. This plugin keeps a panel of it, and an agent reads the chats for you.** [dsh-chat-digest] (supports) || the session reads your chat logs, picks out what you must do [dsh-chat-digest] (supports)
  - 出处：https://github.com/OverDustD7/dsh-chat-digest/blob/HEAD/README.md
  - 建议理由：Label is correct, but the query nearly copies the README hook ('buried in group chats'), making relevance a known-item lexical match.

### `q-vague_requirement-016` · dev · plugin_discovery/lexical

**题目：** I need shell commands scheduled with a standard 5-field cron expression, a `vaultPath` for where they run, and a `notifyWechat` switch for failure alerts.

**要求：** shell commands on a standard 5-field cron expression; a vaultPath for where they run; a notifyWechat switch for failure alerts

- **`D088` · `AmeliaCai67/dsh-cron`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Shell commands on a 5-field cron, a vaultPath working directory, and a notifyWechat failure-alert switch
  - 其他条件：5-field cron + shell commands: supported | vaultPath working directory: supported (Configuration table) | notifyWechat failure switch: supported (Configuration table) | formulation: query names the plugin's private config keys, so it is a string-match lookup
  - 审计观察：Discovery query names the private config keys `vaultPath` and `notifyWechat`, so the target plugin is identifiable by keyword match alone.
  - 原文：Schedule bash commands with standard 5-field cron expressions — with task tiers, failure notification, automatic retry, and smoke testing. [dsh-cron-scheduler > intro] (supports) || | `vaultPath` | `string` | `process.env.DSH_CWD ?? homedir()` | Task working directory + state file location | [dsh-cron-scheduler > Configuration] (supports) || | `notifyWechat` | `boolean` | `true` | Master switch for failure notification | [dsh-cron-scheduler > Configuration] (supports)
  - 出处：https://github.com/AmeliaCai67/dsh-cron/blob/a6986ab4d0d97981ad0720fcdd32b7807282143f/README.md
  - 建议理由：All three requirements are documented; the label stands. Query quotes the private keys `vaultPath`/`notifyWechat`, so relevance is keyword matching.

### `q-vague_requirement-019` · dev · plugin_discovery/lexical

**题目：** After installing, I need to confirm all three source patches report `bound` for the web profile using `dsh harmony status --profile web`.

**要求：** confirm all three source patches report bound; for the web profile; using dsh harmony status --profile web

- **`D089` · `memorax-ai/dsh-turn-fold`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Confirm all three source patches report `bound` for the web profile via dsh harmony status
  - 其他条件：all three patches bound: supported | web profile: supported | `dsh harmony status --profile web`: supported | formulation: query hands over the README's exact verification command
  - 审计观察：Discovery query hands over the exact `dsh harmony status --profile web` command and the `bound` check, so the target is a known-item lookup.
  - 原文：dsh harmony status --profile web   # all three patches must be `bound` [dsh-turn-fold > Install] (supports) || Three shape-guarded Source Patches run in memory against the compiled browser
bundle. [dsh-turn-fold > How it works] (supports)
  - 出处：https://github.com/memorax-ai/dsh-turn-fold/blob/HEAD/README.md
  - 建议理由：Install block documents the command, the web profile and the three-patch bound check; label stands, but the query reproduces the exact command.

### `q-vague_requirement-020` · test · plugin_discovery/lexical

**题目：** I want to pin speech-to-text to `whisper-local` and text-to-speech to `say` instead of letting auto-detection pick the backend.

**要求：** pin speech-to-text to the whisper-local backend; pin text-to-speech to the say backend; stop auto-detection from choosing the backend

- **`D090` · `Jesse-njx/dsh-voice`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Pin STT to whisper-local and TTS to say instead of letting auto-detection choose a backend
  - 其他条件：STT pinned to whisper-local: supported | TTS pinned to say: supported | auto-detection overridden: supported (configured backend always wins) | formulation: query quotes private enum values, and whisper-local is also a pool repo name
  - 审计观察：Query quotes the seed's private backend enum values `whisper-local` and `say`; `whisper-local` is also a repo name in the pool, so the target is matched by string, not by a described need.
  - 原文：backend: whisper-local | openai | macos | fake   # absent = auto (whisper-local → macos) [dsh-voice > Config] (supports) || backend: say | piper | edge-tts | fake            # absent = auto (say → piper) [dsh-voice > Config] (supports) || Selection is pure and unit-tested: configured backend always wins; otherwise offline fallback order (`whisper-local → macos`, `say → piper`); cloud never auto-selected; no offline backend → a clear error telling you what to configure. [dsh-voice > Backends] (su
  - 出处：https://github.com/Jesse-njx/dsh-voice/blob/HEAD/README.md
  - 建议理由：Both pins are settable and override auto-selection, so the label holds; the query leaks enum values, one of which is also a repo name.

### `q-web_profile-001` · dev · plugin_discovery/semantic

**题目：** I keep the browser GUI open for hours on an OLED laptop and the static panels and bright text worry me; I want the interface to dim and shift itself during long sessions.

**要求：** browser GUI open for hours on an OLED laptop; interface dims itself during long sessions; interface shifts itself during long sessions

- **`D091` · `scsmash3r/dsh-ui-colors`** — 🔎 已复核 · 动作 `incomplete_evidence` · decision `—`
  - 核心需求：A browser UI that dims and shifts itself during long OLED sessions
  - 其他条件：OLED-friendly dark surfaces: supported statically (Cyan OLED preset) | dims itself over a long session: not documented | shifts itself over a long session: not documented | nothing in the excerpt denies such behaviour, so removal is not evidenced
  - 审计观察：Palette/theme picker with an OLED-friendly 'Cyan OLED' preset, but no idle dimming or automatic hue shifting, i.e. none of the session-long behaviour the query describes.
  - 原文：The top row exposes a `Bluish` / `Olive` / `Ember` / `Midnight Plum` / `Deep Charcoal` / `Solarized` / `Cyan OLED` / `Neon Yellow` / `Acid Hacker Green` picker plus a **Full semantic theme** switch. [dsh-ui-colors > Palette] (unclear) || The presets are fixed snapshots of the current DSH base scale. [dsh-ui-colors > Palette] (unclear) || `Cyan OLED` uses a cool cyan-tinted neutral scale with near-black `900`–`1000` steps, a cyan blue scale, and a bright cyan deepseek accent. Its dark end is deli
  - 出处：https://github.com/scsmash3r/dsh-ui-colors/blob/HEAD/README.md
  - 建议理由：Only manual palette presets are documented; nothing states or denies automatic dimming or hue shifting over a long session, so the label stays unresolved.

### `q-web_profile-009` · dev · plugin_discovery/technical_capability

**题目：** I want a cloud model provider whose model list and per-model thinking levels come from the provider's own API rather than a list baked into the release.

**要求：** cloud model provider; model list from the provider's own API; per-model thinking levels from the provider's own API; not a list baked into the release

- **`D092` · `pd90506/dsh-ollama`** — 🔎 已复核 · 动作 `remove_relevant` · decision `—`
  - 核心需求：Cloud provider whose model list and per-model thinking levels come from its API, not a shipped catalog
  - 其他条件：cloud model provider: supported (Ollama Cloud route) | model list from provider API: refuted — the 19-model catalog ships in src/catalog.js | per-model thinking levels from provider API: refuted — THINKING_ALWAYS_ON is the route's own field | not a baked-in list: refuted — catalog freshness is a release, not a poll
  - 审计观察：README says the package ships the 19-model metadata (windows, thinking, vision) in `src/catalog.js`, regenerated by `npm run sync` — the baked-in list the query rejects.
  - 原文：DSH plugin adding **Ollama Cloud** as an ordinary provider [pd90506/dsh-ollama > intro] (supports) || That
metadata — 19 models, correct windows, correct reasoning and image declarations — is what this
package ships. [pd90506/dsh-ollama > Why this is a plugin and not a paragraph of YAML] (refutes) || **Catalog freshness is a release, not a poll.** [pd90506/dsh-ollama > Limitations] (refutes) || new Ollama cloud model arrives via `npm run sync` and a version bump. [pd90506/dsh-ollama > Limitation
  - 出处：https://github.com/pd90506/dsh-ollama/blob/HEAD/README.md
  - 建议理由：The catalog and thinking metadata ship with the package and change only on release, so the API-sourced list the query asks for is explicitly refused.

- **`D093` · `snnh/dsh-llm-service-lite`** — 🔎 已复核 · 动作 `partially_relevant` · decision `—`
  - 核心需求：Cloud provider adapter whose model list and per-model thinking levels come from the endpoint's API
  - 其他条件：third-party/cloud provider: supported | model list from the endpoint: supported — the config page asks the endpoint which models it serves | per-model thinking levels from the API: refuted — capabilities are declared in the profile | no release-baked catalog: no model list ships with the package
  - 审计观察：Provider protocol, capabilities and model catalog come from a `providers` configuration file in the profile, not the provider's own live API.
  - 原文：and asks an endpoint which models it serves [snnh/dsh-llm-service-lite > Install > Mount] (supports) || A model entry's `capabilities` are declarations about the endpoint, never guesses [snnh/dsh-llm-service-lite > Use this package > Declare what a model can do] (refutes) || and each must be described completely rather than derived from a catalog [snnh/dsh-llm-service-lite > Use this package > When to choose it] (refutes)
  - 出处：https://github.com/snnh/dsh-llm-service-lite/blob/HEAD/README.md
  - 建议理由：Endpoint model discovery is documented, but thinking levels are hand-declared per model, so the API-sourced metadata ask is only half met.

### `q-web_profile-017` · dev · plugin_discovery/lexical

**题目：** I need a schedule written as a six-field Cron expression, a when_idle mode that defers outside Beijing peak hours, and an HTTP POST that only accepts an X-DSH-Scheduled-Tasks header.

**要求：** six-field Cron expression schedule; when_idle mode deferring outside Beijing peak hours; HTTP POST that only accepts the X-DSH-Scheduled-Tasks header

- **`D094` · `Sev7een/dsh-plugin-automations`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Six-field Cron schedule, when_idle Beijing deferral, POST requiring X-DSH-Scheduled-Tasks
  - 其他条件：leakage: query reuses verbatim README identifiers when_idle and X-DSH-Scheduled-Tasks | n_identifiers reported as 0 despite two exact identifiers
  - 审计观察：Discovery query reproduces private identifiers - the when_idle mode name and the X-DSH-Scheduled-Tasks header - so the gold repo is reachable by exact string match; n_identifiers is reported as 0.
  - 原文：`when_idle` runs outside Beijing peak hours (`09:00-12:00` and `14:00-18:00`) and automatically defers to the next valley window. [dsh-plugin-automations > Features] (supports) || `X-DSH-Scheduled-Tasks: 1` [dsh-plugin-automations > HTTP API] (supports)
  - 出处：https://github.com/Sev7een/dsh-plugin-automations/blob/HEAD/README.md
  - 建议理由：Leakage: query-string copying of when_idle and X-DSH-Scheduled-Tasks makes the gold repo reachable by exact match; label unchanged.

### `q-web_profile-032` · dev · documentation_qa/commands

**题目：** Does dsh-lockstep's apply touch my installed packages, and which exit code tells me the lockfile has drifted?

**要求：** whether apply touches my installed packages; exit code that means the lockfile has drifted

- **`D095` · `da-beda/dsh-lockstep`** — 🔎 已复核 · 动作 `keep_with_note` · decision `—`
  - 核心需求：Whether apply touches installed packages, and the exit code that signals lockfile drift
  - 其他条件：duplicate intent with q-web_profile-016 | recorded Security quote does not answer the exit-code half
  - 审计观察：Same retrieval intent as q-web_profile-016 in this batch: both ask about apply semantics and the drift exit code for da-beda/dsh-lockstep, and both are built from the identical two Commands quotes.
  - 原文：`apply` refuses to write without `--write`. It never runs `dsh plugin update`. [dsh-lockstep > Commands] (supports) || Exit codes: `0` all current, `2` drift (`behind` or `unpinned`) or missing `--write`. [dsh-lockstep > Commands] (supports) || It does not execute package install scripts. [dsh-lockstep > Security] (supports)
  - 出处：https://github.com/da-beda/dsh-lockstep/blob/bafc167ad56c29a81af3f5f2d82a367c5e50e2a1/README.md
  - 建议理由：Duplicate intent with q-web_profile-016 (same apply and exit-code need, same two Commands quotes); recorded Security quote misses the exit code.

### `q-windows_desktop-009` · test · plugin_discovery/technical_capability

**题目：** I want a file browser in the harness web UI that can also read extra absolute folders outside the current workspace, with writes and uploads staying off until I enable them.

**要求：** file browser in the harness web UI; read extra absolute folders outside the workspace; writes and uploads off until enabled

- **`D096` · `ghbhiee/dsh-plugin-workbench`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：web-UI file browser that reads extra absolute folders, with writes and uploads off by default
  - 其他条件：extra absolute folders outside the workspace | writes and uploads only after enabling
  - 审计观察：BM25 reason echoes 'workspace/browser/extra folders', but this is a session/workspace sidebar: no file-tree browser, no upload, writes pinned to the primary folder.
  - 原文：Everything that mutates or spawns is off by default. [dsh-plugin-workbench > Configure] (supports) || | `writeEnabled` | `false` | Allow write/upload/mkdir/rename/delete, and show the editing UI | [dsh-plugin-workbench > Configure] (supports) || A file browser, file preview, and browser terminal for the [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) web UI, as an out-of-tree plugin. [dsh-plugin-workbench] (supports)
  - 出处：https://github.com/ghbhiee/dsh-plugin-workbench/blob/HEAD/README.md
  - 建议理由：Recorded quote covers only readRoots; the intro names the web-UI file browser and Configure keeps writes/uploads off by default, so add both.

### `q-windows_desktop-017` · dev · plugin_discovery/lexical

**题目：** If I fill in `ntfyUrl` and `topic`, which events push by default, and what is `alarmCmd` for?

**要求：** fill in ntfyUrl and topic; which events push by default; what alarmCmd does

- **`D097` · `ray062/dsh-obvious-grid`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：which events push by default after filling ntfyUrl and topic, and what alarmCmd is for
  - 其他条件：default trigger list | alarmCmd purpose
  - 审计观察：Discovery query names the plugin's private config keys ntfyUrl, topic and alarmCmd exactly as the README Config table does, so the target is identifiable by string match alone.
  - 原文：| `notifyOn` | `[turn-end, error, approval-wait]` | which triggers push | [dsh-obvious-grid > Config] (supports) || | `alarmCmd` | `""` | optional alarm shell command; unset = silent | [dsh-obvious-grid > Config] (supports) || - **AFK notifications** on exactly three triggers (obvious-grid semantics): [dsh-obvious-grid > What you get] (supports)
  - 出处：https://github.com/ray062/dsh-obvious-grid/blob/HEAD/README.md
  - 建议理由：Recorded quote only shows the ntfyUrl/topic defaults; Config answers the default triggers and alarmCmd, so add those rows (query reads as a key lookup).

### `q-windows_desktop-018` · test · plugin_discovery/lexical

**题目：** What do `maxReturnedRows` and `maxCellChars` cap, and will GBK or UTF-16 exports load at all?

**要求：** what maxReturnedRows caps; what maxCellChars caps; whether GBK or UTF-16 exports load

- **`D098` · `ningbonb/dsh-csv-analyst`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：what maxReturnedRows and maxCellChars cap, and whether GBK or UTF-16 exports load
  - 其他条件：maxReturnedRows cap | maxCellChars cap | GBK/UTF-16 load behaviour
  - 审计观察：Discovery query quotes two distinctive config keys (maxReturnedRows, maxCellChars) verbatim from the README Configuration table, turning the panel into a keyword lookup.
  - 原文：| `maxReturnedRows` | 200 | Maximum preview or result page size | [DSH CSV Analyst > Configuration] (supports) || | `maxCellChars` | 4096 | UTF-16 code units per header or cell | [DSH CSV Analyst > Configuration] (supports) || `.xlsx`, legacy `.xls`, GBK and UTF-16 files must first be exported to UTF-8 CSV; UTF-8 BOM is supported. [DSH CSV Analyst > Limits and safety] (supports)
  - 出处：https://github.com/ningbonb/dsh-csv-analyst/blob/HEAD/README.md
  - 建议理由：Recorded quote only says bad config fails at load; Configuration names both caps and Limits and safety answers GBK/UTF-16, so add them.

### `q-windows_desktop-019` · dev · plugin_discovery/lexical

**题目：** Does `convert_unit` get data-transfer rates like `Mbps` to `MB/s` right, and what does `maxDecimals` change in the output?

**要求：** convert_unit on data-transfer rates (Mbps to MB/s); what maxDecimals changes in the output

- **`D099` · `TYEclipse/dsh-units`** — 🔎 已复核 · 动作 `add_evidence` · decision `—`
  - 核心需求：convert_unit on Mbps to MB/s, and what maxDecimals changes in the output
  - 其他条件：data-transfer rate correctness | maxDecimals effect on returned values
  - 审计观察：Discovery query names the tool convert_unit and key maxDecimals and reuses the README's exact Mbps-to-MB/s example, so the target is fixed by strings rather than a described need.
  - 原文：convert_unit { value: 100, from: "Mbps", to: "MB/s" } [dsh-units > Usage] (supports) || → 100 mbit/s = 12.5 mb/s (data transfer rate, × 0.125) [dsh-units > Usage] (supports) || maxDecimals: 6   # display rounding: decimals ≥ 1, significant digits below (1–12) [dsh-units > Configuration] (supports) || **Display-only rounding.** Internal computation keeps full float precision; rounding applies to the returned `result` only. [dsh-units > Safety model] (supports)
  - 出处：https://github.com/TYEclipse/dsh-units/blob/HEAD/README.md
  - 建议理由：Recorded quote only defines convert_unit; Usage shows the exact Mbps-to-MB/s result and Configuration explains maxDecimals rounding, so add them.

