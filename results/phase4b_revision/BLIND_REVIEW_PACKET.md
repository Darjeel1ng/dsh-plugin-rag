> **已废弃（2026-12-06）**：本包存在 A/B 双重交换（A 恒为 v1）、只覆盖 20 题、漏掉 d4b_docqa_04，且打印了 rule=PASS/FAIL 与 err 标签。
> 最终盲评包：results/phase4b_final_en/BLIND_PACKET.md；说明：reports/PHASE4B_FINAL_EN.md。

# Phase 4B 修订：盲评包

每题两臂以 A/B 盲标（按 question_id 哈希决定顺序），评审只看题干、
规则判读、命中的答案原句和该段所引原文。


## d4b_disc_04（discovery）
- 题面：Which scanner takes `--text`, `--file`, `--json` and `--fail-on` on the command line, returning 1 when the fail-on rule trips and 2 for bad input?

### System A  (facts 1/1)
- F1 [names this relevant repository with a citation] rule=PASS err=None
    sentence: The scanner that takes `--text`, `--file`, `--json`, and `--fail-on` on the command line, returning exit code 1 when the fail-on rule trips and 2 for invalid input or I/O failure, is **Chhlafiu4312/promptwall** [2].
    cited [2] Chhlafiu4312/promptwall :: ## What you get  - Automatic `tools/post-execute` inspection for every tool except an explicit trust list, covering canonical values, their independently rendered merge-extensible content blocks, downstream replacements, and additional model contexts. - Englis

### System B  (facts 0/1)
- F1 [names this relevant repository with a citation] rule=FAIL err=output_truncated
    sentence: (no matching sentence)

## d4b_disc_05（discovery）
- 题面：I want a per-conversation subagent model policy where already-spawned children keep the model they were bound to across restarts, while new descendants follow the latest explicit choice.

### System A  (facts 2/3)
- F1 [names this relevant repository with a citation] rule=PASS err=None
    sentence: The **chr003/dsh-subagent-model-picker** plugin supports per-conversation subagent model policies where children with successfully saved bindings retain their captured model and reasoning effort across continuation and restarts, while newly created descendants use the owning root conversation's latest explicit policy or DSH's normal selection when inherited [1].
    cited [1] chr003/dsh-subagent-model-picker :: ## Usage  Open **Sub:** and choose a provider, model and supported reasoning effort. Changes save immediately and affect **new subagents only**. **Inherited** keeps DSH's normal selection—usually the parent model, but explicit model/provider options from a spa
- F2 [names this relevant repository with a citation] rule=FAIL err=output_truncated
    sentence: (no matching sentence)
- F3 [names this relevant repository with a citation] rule=PASS err=None
    sentence: The **xie-tj/dsh-subagent** plugin allows defining profiles with specific models and reasoning efforts via `settings.yaml`, where the `defaultProfile` determines the delegation tool when no profile is named, and existing continuable children keep the route they were created with during updates [2].
    cited [2] xie-tj/dsh-subagent :: ### 5. Use a profile in a conversation  Ask the Agent to delegate work to the named profile, for example:  ```text Use the reviewer subagent to inspect this change for correctness and test gaps. ```  The Agent can call `subagent_reviewer`; routing choices are 

### System B  (facts 3/3)
- F1 [names this relevant repository with a citation] rule=PASS err=None
    sentence: The **chr003/dsh-subagent-model-picker** plugin provides a per-conversation subagent model policy where children with successfully saved bindings keep their captured model and effort across continuation and restart, while newly created descendants use the owning root conversation's latest explicit policy or DSH's normal selection when it is Inherited [1].
    cited [1] chr003/dsh-subagent-model-picker :: ## Usage  Open **Sub:** and choose a provider, model and supported reasoning effort. Changes save immediately and affect **new subagents only**. **Inherited** keeps DSH's normal selection—usually the parent model, but explicit model/provider options from a spa
- F2 [names this relevant repository with a citation] rule=PASS err=None
    sentence: The **frederico-kluser/dsh-orquestrator** plugin offers a `persist: true` setting in its configuration to remember choices and subagent outcomes across restarts, but it does not explicitly distinguish between keeping the bound model for already-spawned children versus applying the latest explicit choice for new descendants [3].
    cited [3] frederico-kluser/dsh-orquestrator :: ## Configuration  Everything is optional; without configuration the plugin does nothing until a user confirms the dialog. Add overrides to your profile's `cordis.patch.yml` (a patch replaces the row's whole `config`):  ```yaml - id: orquestrator   config:     
- F3 [names this relevant repository with a citation] rule=PASS err=None
    sentence: The **xie-tj/dsh-subagent** plugin allows configuring a default subagent profile that applies delegation requests naming no profile to the matching `subagent_<name>` tool, but it does not explicitly describe the behavior of new descendants following the latest explicit choice versus saved bindings across restarts in the same way [2].
    cited [2] xie-tj/dsh-subagent :: ### 1. Open the Subagents settings page  Open **Settings → Subagents**. The initial profiles are:  | Profile | Backend | Model route | Reasoning | Child context | |---|---|---|---|---| | `fast` | `spawn` | Follow conversation | Custom `low` | Independent conte

## d4b_disc_10（discovery）
- 题面：Before I send a screenshot to the model I want to scribble on it: circle the part that matters, add an arrow and a caption, instead of trying to describe the region in words.

### System A  (facts 0/2)
- F1 [names this relevant repository with a citation] rule=FAIL err=output_truncated
    sentence: (no matching sentence)
- F2 [names this relevant repository with a citation] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)

### System B  (facts 1/2)
- F1 [names this relevant repository with a citation] rule=PASS err=None
    sentence: **1. Install the plugins**
*   **For Desktop:** Install both plugins using the `dsh` command with the `--profile desktop` flag.
    *   Install the capture plugin: `dsh plugin --profile desktop add dsh-screen-capture-record-desktop` [1]
    *   Install the annotation plugin: `dsh plugin --profile desktop add github:Meatware-Engineering/DSH-AnnotateAnything` [2]
    *   *Note:* You must fully quit 
    cited [1] Link-h1j/dsh-screen-capture-record-desktop :: ## 安装  **从 registry 安装（推荐）**  ```bash dsh plugin add dsh-screen-capture-record-desktop ```  装完**必须完整重启 DSH**（宿主侧的抓屏 / 录屏路由在进程启动时挂载，只刷新界面不会生效）。  **本地开发 / 免发布安装**  ```bash dsh plugin --profile desktop add link:<插件目录绝对路径> ```  `link:` 是给本地开发用的：直接把包目录链进 profile，改完
    cited [2] Meatware-Engineering/DSH-AnnotateAnything :: ## Install from GitHub  npm publication is **not required**. For Desktop:  1. Launch DeepSeek Harness Desktop once to initialize its profile. 2. Use the `dsh` command installed by Desktop through **Manage dsh Command…**.    An npm-installed `dsh` cannot manage
- F2 [names this relevant repository with a citation] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)

## d4b_docqa_01（docqa）
- 题面：In dsh-tool-search's settings, what range is allowed for the default result count, and how do the always-visible and never-search lists behave differently?

### System A  (facts 0/3)
- F1 [allowed range for the default result count] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F2 [always-visible list behaves as an allowlist] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F3 [never-search list behaves as a denylist (opposite policy)] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)

### System B  (facts 1/3)
- F1 [allowed range for the default result count] rule=PASS err=None
    sentence: In the `anionex/dsh-tool-search` repository, the default result count range is `1-20`, with a default value of `5` [1].
    cited [1] Anionex/dsh-tool-search :: ## Presentation Modes  DSH renders the tool surface per scope: `native` lists JSON schemas, `ptc` (`code` before DSH `0.1.2`) collapses that list to the reserved `run_code` transport plus a generated `tools:sdk` prompt section, and `both` renders native schema
- F2 [always-visible list behaves as an allowlist] rule=FAIL err=output_truncated
    sentence: (no matching sentence)
- F3 [never-search list behaves as a denylist (opposite policy)] rule=FAIL err=output_truncated
    sentence: (no matching sentence)

## d4b_docqa_03（docqa）
- 题面：In the clinepass entry, when would I actually want `allowReservedRouteKey` turned on, and what precisely stops happening when I set `seed` to false?

### System A  (facts 2/2)
- F1 [when to enable allowReservedRouteKey (routeKey already names a provider)] rule=PASS err=None
    sentence: You would want `allowReservedRouteKey` turned on when the `routeKey` (e.g., `clinepass`) already names a provider in the llm runtime's directory, because without it, the write would shadow the catalog route's endpoint/protocol/credential ref or collide with another plugin's route [1].
    cited [1] kolawong/dsh-plugin-clinepass :: **A rejected key is not masked**: a key that was *supplied* and rejected — a malformed/blank stored value (`INVALID_CREDENTIAL`), or an endpoint that answered 401/403 (`DISCOVERY_FAILED` with the harness's "; check the API key" hint) — **surfaces the harness's
- F2 [seed=false disables seeding] rule=PASS err=None
    sentence: When `seed` is set to `false`, the plugin disables the behavior of seeding the route when the key is absent;

### System B  (facts 0/2)
- F1 [when to enable allowReservedRouteKey (routeKey already names a provider)] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F2 [seed=false disables seeding] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)

## d4b_docqa_06（docqa）
- 题面：I get delegate_worker not registered and spawn EPERM on Windows with dsh-plugin-coding-delegate — what do those two mean and how do I fix them?

### System A  (facts 0/2)
- F1 [delegate_worker not registered means the profile does not load the plugin (per-profile)] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F2 [spawn EPERM on Windows = inherited ACL denying subprocess creation; fix by granting full control] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)

### System B  (facts 2/2)
- F1 [delegate_worker not registered means the profile does not load the plugin (per-profile)] rule=PASS err=None
    sentence: The error `delegate_worker` not registered means the booted profile does not load the plugin, as registration is per profile, not per project [1].
    cited [1] jjmlovesgit/dsh-plugin-coding-delegate :: ### Troubleshooting  - **`delegate_worker` not registered** — the booted profile does not load the plugin. Registration is per   profile, not per project. - **`spawn EPERM` on Windows** — a freshly created directory can inherit an ACL that denies subprocess   
- F2 [spawn EPERM on Windows = inherited ACL denying subprocess creation; fix by granting full control] rule=PASS err=None
    sentence: The error `spawn EPERM` on Windows occurs because a freshly created directory can inherit an ACL that denies subprocess creation;

## d4b_docqa_07（docqa）
- 题面：Does dsh-phone-bridge require my own Tailscale account, and what does its installer expect me to plug in?

### System A  (facts 0/2)
- F1 [requires your own Tailscale account] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F2 [installer asks you to sign in to Tailscale and plug the phone in over USB] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)

### System B  (facts 2/2)
- F1 [requires your own Tailscale account] rule=PASS err=None
    sentence: Yes, dsh-phone-bridge requires your own free Tailscale account [3].
    cited [3] chs-1108/dsh-phone-bridge :: ## Requirements  | | | | --- | --- | | **DSH** | 0.2.0 or newer, desktop EXE or `dsh web` | | **Node.js** | ≥ 18 | | **Host OS** | Windows 10/11 (the deploy script is PowerShell) | | **Phone** | Android 7.0+ for the APK, or any modern browser | | **Account** |
- F2 [installer asks you to sign in to Tailscale and plug the phone in over USB] rule=PASS err=None
    sentence: Its installer (specifically `setup-phone-bridge.ps1`) expects you to plug in the phone by USB with USB debugging enabled beforehand [4].
    cited [4] chs-1108/dsh-phone-bridge :: ### One-click deploy  Once the plugin is in, `setup-phone-bridge.ps1` does the rest of the environment — Tailscale, the listen address, the APK, and the phone over USB. On the PC, in an **elevated** PowerShell:  ```powershell Set-ExecutionPolicy -Scope Process

## d4b_docqa_08（docqa）
- 题面：No npm account here. Can I install dsh-obsidian-bridge straight from GitHub, and what goes in cordis.patch.yml afterwards?

### System A  (facts 0/2)
- F1 [can install straight from GitHub (no npm account), with the github: command] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F2 [cordis.patch.yml carries the vault path] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)

### System B  (facts 2/2)
- F1 [can install straight from GitHub (no npm account), with the github: command] rule=PASS err=None
    sentence: Yes, you can install `dsh-obsidian-bridge` directly from GitHub without an npm account using the command `dsh plugin --profile web add github:Daseanle/dsh-obsidian-bridge` [1].
    cited [1] AIMarshallLee/dsh-obsidian-bridge :: ### Build  ```bash cd dsh-obsidian-bridge npm install npm run build ```  ### Install into DSH  **Option A: From GitHub (recommended — no npm account needed)**  ```bash # Install directly from GitHub dsh plugin --profile web add github:Daseanle/dsh-obsidian-bri
- F2 [cordis.patch.yml carries the vault path] rule=PASS err=None
    sentence: The `vaultPath` field requires the absolute path to your Obsidian vault [3][4].
    cited [3] AIMarshallLee/dsh-obsidian-bridge :: ### Configuration  Create or edit `cordis.patch.yml` in your DSH config directory:  ```yaml - id: dsh-obsidian-bridge   config:     vaultPath: /path/to/your/vault     autoContext: false        # auto-inject vault context before each model step     autoCapture:
    cited [4] AIMarshallLee/dsh-obsidian-bridge :: ### Config Schema (zod)  | Field | Type | Default | Description | |-------|------|---------|-------------| | `vaultPath` | string | `""` | Absolute path to your Obsidian Vault | | `autoContext` | boolean | `false` | Auto-inject vault context before each model 

## d4b_docqa_09（docqa）
- 题面：After installing dsh-rich-editor on DSH 0.1.5-rc.2 the whole web UI will not boot. What is the known cause, and is disabling the plugin enough to roll back?

### System A  (facts 2/2)
- F1 [cause: re-resolved @deepseek-ai/* tree lands on incompatible builds, breaking the boot] rule=PASS err=None
    sentence: On DSH `0.1.5-rc.2`, installing `@mars.liu/dsh-rich-editor` can cause the web UI to fail to boot because the plugin re-resolves the profile's shared `@deepseek-ai/*` dependency tree, potentially landing on a mutually incompatible pair of builds where the core `dsh-api-session-controller` fails to import from `dsh-attachment` [3].
    cited [3] MarchLiu/dsh-rich-editor :: ### ⚠️ Compatibility notice (read before installing on 0.1.5-rc.x)  Installing this plugin re-resolves the profile's shared `@deepseek-ai/*` dependency tree. On DSH `0.1.5-rc.1` / `0.1.5-rc.2`, this can land the profile on a **mutually incompatible pair of `@d
- F2 [disabling the plugin is not a rollback; removal re-resolves the tree] rule=PASS err=None
    sentence: Recovery requires removing the package to re-resolve the dependency tree:

### System B  (facts 1/2)
- F1 [cause: re-resolved @deepseek-ai/* tree lands on incompatible builds, breaking the boot] rule=PASS err=None
    sentence: On DSH `0.1.5-rc.2`, installing `@mars.liu/dsh-rich-editor` can cause the web UI to fail to boot because the plugin re-resolves the profile's shared `@deepseek-ai/*` dependency tree, potentially landing the profile on a mutually incompatible pair of `@deepseek-ai/*` builds of the same version line.
- F2 [disabling the plugin is not a rollback; removal re-resolves the tree] rule=FAIL err=generation_error
    sentence: (no matching sentence)

## d4b_docqa_13（docqa）
- 题面：I installed Rich File Review. After the agent changes a pile of files, how do I look at each diff and undo a change from the last turn?

### System A  (facts 1/2)
- F1 [per-file diff view with line totals per turn] rule=FAIL err=generation_error
    sentence: (no matching sentence)
- F2 [undo / reapply reverts the current turn's changes] rule=PASS err=None
    sentence: **Undo a Change**: Use the **Undo / Reapply support** to revert the agent's changes from the current turn.

### System B  (facts 0/2)
- F1 [per-file diff view with line totals per turn] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F2 [undo / reapply reverts the current turn's changes] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)

## d4b_cmp_01（comparison）
- 题面：Compare wannanbigpig/dsh-usage-stats and Tastelessor/dsh-usage-stats: what is the install command for each, and what does each one display?

### System A  (facts 1/4)
- F1 [wannanbigpig install command] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F2 [Tastelessor install command] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F3 [wannanbigpig shows provider/quota/cost statistics] rule=FAIL err=generation_error
    sentence: (no matching sentence)
- F4 [Tastelessor shows token usage and spend/prices] rule=PASS err=None
    sentence: *   **Tastelessor/dsh-usage-stats** (repo name `dsh-token-usage`) is a token-usage statistics plugin for DeepSeek Harness (`dsh`) that adds a Usage Stats page to the Web settings panel.

### System B  (facts 2/4)
- F1 [wannanbigpig install command] rule=PASS err=None
    sentence: *   **wannanbigpig/dsh-usage-stats**: The install command is `dsh plugin --profile web add @wannanbigpig/dsh-usage-stats` (npm), `dsh plugin --profile web add github:wannanbigpig/dsh-usage-stats` (GitHub), or `dsh plugin --profile web add ./dsh-usage-stats` (local path) [1][3].
    cited [1] wannanbigpig/dsh-usage-stats :: 目录路径安装会生成 `link:`（符号链接）依赖：改动插件代码**无需重新安装**，**重启正在运行的 `dsh web`** 并在浏览器硬刷新（Cmd/Ctrl+Shift+R）即可生效；侧栏底部会出现独立的「用量/余额」入口。  **从 npm 安装**：  ```bash dsh plugin --profile web add @wannanbigpig/dsh-usage-stats ```  **从 GitHub 安装**：  ```bash dsh plugin --profile web add 
    cited [3] wannanbigpig/dsh-usage-stats :: 查询面板优先注册到最新宿主的原生右侧 Sidebar，可与主会话并排常驻；没有活动会话时使用宿主 `main` Slot 的全局主面板，布局服务或面板尚不可用时再回退到原生 Modal。Modal 继续支持 Escape、点击遮罩关闭和焦点返回侧栏。开关、状态标签、状态点与页面通知分别复用宿主 `Switch`、`Tag`、`StateDot`、`Toast`；右侧栏和全局面板使用宿主基础背景，侧栏入口高度、hover token 和窄栏尺寸与当前宿主 footer 对齐。插件不扫描或替换宿主设置图标，也不修改宿主
- F2 [Tastelessor install command] rule=PASS err=None
    sentence: *   **Tastelessor/dsh-usage-stats**: The install command is `dsh plugin --profile web add dsh-token-usage` (npm), `dsh plugin --profile web add github:Tastelessor/dsh-usage-stats#<commit-sha>` (GitHub), or `dsh plugin --profile web add /path/to/dsh-token-usage` (local path) [2].
    cited [2] Tastelessor/dsh-usage-stats :: ## 🚀 Install  This plugin installs directly into the **native Web profile** of DeepSeek Harness (`web` is a built-in profile shipped with the distribution; `dsh web` is a hardcoded alias for `--profile web`). Once installed, **no profile flag is needed at laun
- F3 [wannanbigpig shows provider/quota/cost statistics] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F4 [Tastelessor shows token usage and spend/prices] rule=FAIL err=output_truncated
    sentence: (no matching sentence)

## d4b_cmp_02（comparison）
- 题面：Compare HANPU5838/dsh-memory and aqsk-BLG/dsh-memory: how does each one store memory, and how is each configured?

### System A  (facts 2/4)
- F1 [HANPU5838 install command] rule=FAIL err=repo_not_retrieved
    sentence: (no matching sentence)
- F2 [aqsk-BLG install command] rule=PASS err=None
    sentence: *   **Installation**: Installed via `pnpm dsh plugin --profile web add github:aqsk-BLG/dsh-memory#v1.3.2` (or the npm package `dsh-file-memory`) from the official DeepSeek Harness source checkout [2].
    cited [2] aqsk-BLG/dsh-memory :: ## Install or remove  The expected user already runs an [official DeepSeek Harness source checkout](https://github.com/deepseek-ai/deepseek-harness) and may already have chats, model/provider settings, workspaces, and a `web` profile. Stop the running DSH proc
- F3 [HANPU5838 stores memory under a store directory (JSON files)] rule=FAIL err=repo_not_retrieved
    sentence: (no matching sentence)
- F4 [aqsk-BLG stores memory as Markdown files under $DSH_HOME] rule=PASS err=None
    sentence: It seeds starter templates (`USER.md`, `MEMORY.md`, `IDENTITY.md`, `SOUL.md`) if they do not exist, but never overwrites existing files [3].
    cited [3] aqsk-BLG/dsh-memory :: The bundle inserts the `memory` row and enables the session-query index at `$DSH_HOME/session-query.sqlite`; later profile and home patches may override either row. The repository commits its built `lib/index.js` and `lib/client.js`, so installation does not n

### System B  (facts 1/4)
- F1 [HANPU5838 install command] rule=FAIL err=repo_not_retrieved
    sentence: (no matching sentence)
- F2 [aqsk-BLG install command] rule=FAIL err=output_truncated
    sentence: (no matching sentence)
- F3 [HANPU5838 stores memory under a store directory (JSON files)] rule=FAIL err=repo_not_retrieved
    sentence: (no matching sentence)
- F4 [aqsk-BLG stores memory as Markdown files under $DSH_HOME] rule=PASS err=None
    sentence: It seeds starter templates (`USER.md`, `MEMORY.md`, `IDENTITY.md`, `SOUL.md`) if they do not exist, but does not overwrite existing files [2].
    cited [2] aqsk-BLG/dsh-memory :: The bundle inserts the `memory` row and enables the session-query index at `$DSH_HOME/session-query.sqlite`; later profile and home patches may override either row. The repository commits its built `lib/index.js` and `lib/client.js`, so installation does not n

## d4b_cmp_03（comparison）
- 题面：Compare GooDAnDReaDY/dsh-cron and squirrel20/dsh-cron: what is the install command for each, and how does each one express a schedule?

### System A  (facts 1/4)
- F1 [GooDAnDReaDY install command] rule=FAIL err=generation_error
    sentence: (no matching sentence)
- F2 [squirrel20 install command] rule=FAIL err=generation_error
    sentence: (no matching sentence)
- F3 [GooDAnDReaDY schedules with cron expressions via croner] rule=PASS err=None
    sentence: *   **GooDAnDReaDY/dsh-cron** supports "standard cron expressions and natural interval syntax" but does not specify the exact field count or format in the provided text [3].
    cited [3] GooDAnDReaDY/dsh-cron :: ## ⚡ Overview & The Problem  Autonomous AI agents often need to perform recurring duties: generating daily morning digests, triaging bug trackers, checking API health, syncing databases, or running periodic Git hygiene. Without a dedicated scheduler inside the
- F4 [squirrel20 config uses cron + timeZone] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)

### System B  (facts 2/4)
- F1 [GooDAnDReaDY install command] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F2 [squirrel20 install command] rule=PASS err=None
    sentence: For **squirrel20/dsh-cron**, the install command from the command line is: `dsh plugin --profile web add https://github.com/squirrel20/dsh-cron/releases/latest/download/dsh-cron.tgz` [2].
    cited [2] squirrel20/dsh-cron :: ### From the Plugin Market  With [dsh-market](https://github.com/dsh-market/dsh-market) installed, open **Settings → Plugin Market**, search **dsh-cron**, and install with one click — the market adds both the dependency and the profile bundle entry for you, an
- F3 [GooDAnDReaDY schedules with cron expressions via croner] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F4 [squirrel20 config uses cron + timeZone] rule=PASS err=None
    sentence: - **GooDAnDReaDY/dsh-cron** uses cron expressions evaluated by `croner` against the resolved timezone, with tasks running in their configured timezone (`task.timezone`) [1].
    cited [1] GooDAnDReaDY/dsh-cron ::  timeout; a slower endpoint is recorded as a delivery failure and does not delay the other channels or the next tick | | `discordWebhookUrl` / `slackWebhookUrl` | `string` | `""` | Webhook URLs for the Discord and Slack channels | | `ntfyUrl` / `ntfyTopic` / `

## d4b_cmp_05（comparison）
- 题面：Compare karoc/dsh-proxy and tr1v3r/dsh-proxy: what is the install command for each, and which proxy protocol does each support?

### System A  (facts 0/4)
- F1 [karoc install command] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F2 [tr1v3r install command] rule=FAIL err=generation_error
    sentence: (no matching sentence)
- F3 [karoc supports HTTP/HTTPS/SOCKS5 upstream] rule=FAIL err=generation_error
    sentence: (no matching sentence)
- F4 [tr1v3r is runtime-switchable proxy routing] rule=FAIL err=generation_error
    sentence: (no matching sentence)

### System B  (facts 1/4)
- F1 [karoc install command] rule=PASS err=None
    sentence: *   **Install Command:** `dsh plugin --profile web add @karoc/dsh-proxy` [1].
    cited [1] karoc/dsh-proxy :: ### Config file  ``` <DSH_HOME>/proxy.json     # $DSH_HOME, or ~/.dsh by default ```  ```json {   "upstream": { "enabled": false, "protocol": "http", "host": "", "port": 0, "username": "", "password": "" },   "proxiedHosts": ["api.deepseek.com"],   "knownHosts
- F2 [tr1v3r install command] rule=FAIL err=generation_error
    sentence: (no matching sentence)
- F3 [karoc supports HTTP/HTTPS/SOCKS5 upstream] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- F4 [tr1v3r is runtime-switchable proxy routing] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)

## d4b_part_01（partial）
- 题面：For lucagiftzek/dsh-mail: which receive protocols are supported, and does it support Node.js version?

### System A  (facts 1/1)
- F1 [IMAP and POP3 are supported receive protocols] rule=PASS err=None
    sentence: For `lucagiftzek/dsh-mail`, the supported receive protocols are IMAP (TLS 993 or STARTTLS 143) and POP3 (TLS 995 or STLS 110), depending on the account type selected [4].
    cited [4] lucagiftzek/dsh-mail :: ## Accounts  Open **Settings, Mail** (or the gear in the Mail tab), pick a type and fill in the form. **Test connection** logs in (IMAP LIST, POP3 STAT, SMTP verify or an API call) and reports each step; it never shows a secret.  | Type | Incoming | Outgoing |
- U1 [Node.js version] rule=FAIL gap=False claim_support=0 claim_absence=0
    sentence: (none)

### System B  (facts 0/1)
- F1 [IMAP and POP3 are supported receive protocols] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- U1 [Node.js version] rule=FAIL gap=False claim_support=0 claim_absence=0
    sentence: (none)

## d4b_part_02（partial）
- 题面：For charonpi/dsh-mail: which tools the plugin adds, and does it support Docker image?

### System A  (facts 1/1)
- F1 [the plugin adds mail_* tools to the agent] rule=PASS err=None
    sentence: For the `charonpi/dsh-mail` plugin, it adds 8 tools named `mail_*` to the agent [1].
    cited [1] charonpi/dsh-mail :: # dsh-mail  给 DeepSeek Harness（DSH）用的**多邮箱收发插件**：让 agent 直接读信、搜信、发信、回信，并且**上传附件与下载附件**。  支持 QQ / 腾讯企业邮 / 163 / 126 / yeah / 新浪 / 搜狐 / 139 / 189 / 阿里云企业邮 / Gmail / Outlook / iCloud / Yahoo / Zoho / Fastmail，也可以填任意自建 IMAP/SMTP 服务器 —— 走的是标准 IMAP/SMTP 协议，不是某个厂商的私有
- U1 [Docker image] rule=FAIL gap=True claim_support=0 claim_absence=1
    sentence: The plugin does not support Docker images;

### System B  (facts 0/1)
- F1 [the plugin adds mail_* tools to the agent] rule=FAIL err=generation_error
    sentence: (no matching sentence)
- U1 [Docker image] rule=FAIL gap=False claim_support=0 claim_absence=0
    sentence: (none)

## d4b_part_03（partial）
- 题面：For titanwings/dsh-plannotator: how a plan review is triggered, and does it support headless / CI use?

### System A  (facts 1/1)
- F1 [plan review is triggered by exit_plan_mode] rule=PASS err=None
    sentence: For `titanwings/dsh-plannotator`, the plan review is triggered when the user selects exact text within a plan and sends a structured review via the plugin's interface, which answers the `exit_plan_mode` interaction while keeping the agent in plan mode [2][3].
    cited [2] titanwings/dsh-plannotator :: ## 🎯 Why dsh-plannotator  Coding agents are good at producing plans, but a binary **Approve / Reject** decision is too coarse for serious work. Architecture migrations, API changes, security fixes, and rollout plans often need several independent corrections b
    cited [3] titanwings/dsh-plannotator :: ### Ask AI about the plan  Select plan text and choose **✦ Ask AI** to stage the excerpt, or just type into the **Ask AI** sidebar that sits permanently to the left of the plan preview. The question travels with the plan text, the quoted excerpt, and your earl
- U1 [headless / CI use] rule=FAIL gap=True claim_support=0 claim_absence=1
    sentence: The plugin does not support headless or CI use;

### System B  (facts 1/1)
- F1 [plan review is triggered by exit_plan_mode] rule=PASS err=None
    sentence: For `titanwings/dsh-plannotator`, a plan review is triggered by the agent creating a plan in DSH Plan mode, after which the plugin displays a compact gate when `exit_plan_mode` reaches Plan Review [2].
    cited [2] titanwings/dsh-plannotator :: ## 🔄 How it works  1. Ask the coding agent to create a plan in DSH Plan mode. 2. When `exit_plan_mode` reaches Plan Review, DSH shows a compact gate. On wide    screens the review opens beside the conversation; narrower screens keep it    closed until you choo
- U1 [headless / CI use] rule=FAIL gap=True claim_support=2 claim_absence=0
    sentence: the documentation does not state that it supports headless execution or CI integration.

## d4b_part_04（partial）
- 题面：For nmindz/stupid-comments: what the CLI does, and does it support IDE integration?

### System A  (facts 0/1)
- F1 [check reports findings and changes nothing] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- U1 [IDE integration] rule=FAIL gap=False claim_support=0 claim_absence=1
    sentence: Regarding IDE integration, the repository does not provide native IDE integration.

### System B  (facts 0/1)
- F1 [check reports findings and changes nothing] rule=FAIL err=passage_not_in_context
    sentence: (no matching sentence)
- U1 [IDE integration] rule=FAIL gap=True claim_support=0 claim_absence=2
    sentence: It does not support IDE integration;

## d4b_part_05（partial）
- 题面：For O-OII/dsh-selection-comments: what the plugin captures, and does it support mobile / touch support?

### System A  (facts 1/1)
- F1 [captures a text selection] rule=PASS err=None
    sentence: The plugin captures text selections in conversation passages to add comments, which are displayed as numbered badges anchored beside the passage [1].
    cited [1] O-OII/dsh-selection-comments :: # DSH Selection Comments  [简体中文](README.zh-CN.md)  Comment on conversation passages in DeepSeek Harness Web/Desktop, without filling your draft with copied text.  > Public synthetic demo: real plugin + React with sample transcript/input adapters, not a live DS
- U1 [mobile / touch support] rule=FAIL gap=False claim_support=0 claim_absence=0
    sentence: (none)

### System B  (facts 1/1)
- F1 [captures a text selection] rule=PASS err=None
    sentence: The plugin captures text selections in conversation passages to add comments, which are displayed as numbered badges anchored beside the passage [1].
    cited [1] O-OII/dsh-selection-comments :: # DSH Selection Comments  [简体中文](README.zh-CN.md)  Comment on conversation passages in DeepSeek Harness Web/Desktop, without filling your draft with copied text.  > Public synthetic demo: real plugin + React with sample transcript/input adapters, not a live DS
- U1 [mobile / touch support] rule=FAIL gap=False claim_support=0 claim_absence=0
    sentence: (none)

## d4b_part_06（partial）
- 题面：For proto-commons/dsh-inline-comment: where comments surface in the UI, and does it support offline / local-only mode?

### System A  (facts 1/1)
- F1 [comments surface in the composer] rule=PASS err=None
    sentence: - The note is appended to the end of the composer draft as an atomic chip [2].
    cited [2] proto-commons/dsh-inline-comment :: ## Features  - **Select-to-comment** anywhere in a conversation — messages, replies, tool output. - **One atomic chip** in the composer, appended at the end with the caret following it; backspace removes the whole note. - **Preview on hover or click**, in the 
- U1 [offline / air-gapped mode] rule=FAIL gap=False claim_support=0 claim_absence=0
    sentence: (none)

### System B  (facts 0/1)
- F1 [comments surface in the composer] rule=FAIL err=generation_error
    sentence: (no matching sentence)
- U1 [offline / air-gapped mode] rule=FAIL gap=True claim_support=0 claim_absence=1
    sentence: The plugin supports only local-only mode and does not support offline functionality in the sense of running without a host connection, as it is explicitly described as client-only with no Host plugin behavior, no session format, and no tools [1].
