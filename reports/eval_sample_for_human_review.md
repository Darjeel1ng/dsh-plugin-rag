# Evaluation sample for human review

- dataset_id: `sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`
- queries in sample: 30 (of 335 total)
- selection: stratified round-robin over task_type x subtype x difficulty
- each item shows the query, split, ground truth and the evidence record

| # | query | task | subtype | diff | split | #rel |
|---|---|---|---|---|---|---|
| 1 | What does the Cost Tracker plugin actually put on screen - only a total for the chat, or also my real DeepSeek balance and the price of each reply? | documentation_qa | capabilities | easy | test | 1 |
| 2 | Windows 10 desktop profile, Node 20 only, and I want a native toast in the corner whenever an approval prompt or a finished run needs me, with per-event delays I can tune and no external service. | plugin_discovery | constrained | easy | test | 5 |
| 3 | I added dsh-plugin-store — what command or step makes the store tab actually appear, and where does it surface? | documentation_qa | commands | easy | dev | 1 |
| 4 | I want to pin speech-to-text to `whisper-local` and text-to-speech to `say` instead of letting auto-detection pick the backend. | plugin_discovery | lexical | easy | test | 2 |
| 5 | How do I switch dsh-second-brain off without uninstalling it, and what's the hard cap on the injected block? | documentation_qa | configuration | easy | dev | 1 |
| 6 | Several teams share one harness host, and each team should only ever be able to browse folders and open sessions inside its own directory subtree. | plugin_discovery | semantic | easy | dev | 1 |
| 7 | Trying to install the plugin called dsh-plugin-devkit — does it come from npm, from GitHub, or a local path, and what has to happen after the add command? | documentation_qa | installation | easy | dev | 1 |
| 8 | Someone told me I can use free OpenCode Zen models inside the harness with no API key and no extra background process. Does that just appear in the normal model picker? | plugin_discovery | technical_capability | easy | dev | 7 |
| 9 | Will dsh-taskboard-en close a task by itself once the agent session goes idle, and where does it store task data? | documentation_qa | limitations | easy | dev | 1 |
| 10 | Speech-to-text and read-aloud tools in a profile that has python3 but nothing exported in the environment — the API key should be picked up from the harness credential store before any environment variable is consulted. | plugin_discovery | constrained | medium | dev | 3 |
| 11 | What do the `profile` and `pollMs` settings control in dsh-model-sync, and how low can the poll interval go? | documentation_qa | options | easy | test | 1 |
| 12 | I'm after the bundle whose budget policy is created in one call with `scope: 'tree'`, `enforcement: 'hard'`, `tokenLimit` and `wallTimeMs`. | plugin_discovery | lexical | hard | test | 1 |
| 13 | The dsh-ms-office tools seem to have stopped responding — what does the README suggest I type into the chat box to diagnose and repair it? | documentation_qa | troubleshooting | easy | dev | 1 |
| 14 | I have a Postgres database and would rather ask questions about it in ordinary chat. Can the assistant learn my tables and try a change on a separate branch so the real data stays untouched? | plugin_discovery | semantic | hard | test | 1 |
| 15 | I've installed dsh-desktop-pet-naiwa from npm — how do I actually switch the bundle on, and where is its sidebar entry supposed to appear? | documentation_qa | usage | easy | dev | 1 |
| 16 | A document generator that checks its output against a JSON-schema pack and gives me a pass-or-fail receipt without spending any model calls. | plugin_discovery | technical_capability | medium | dev | 1 |
| 17 | In dsh-fallback-router, what's the practical difference between the official, loop and none fallback policies, and which one keeps the last route from being a dead end? | documentation_qa | capabilities | hard | dev | 1 |
| 18 | My Windows machine has no git and no Office installed, and the docx-to-PDF conversion has to happen locally through a Python interpreter I point at myself. | plugin_discovery | constrained | hard | dev | 1 |
| 19 | In Leppy Loop, what are the defaults for `--max-iterations` and `--worker-timeout`, and do those flags belong to the web slash command or only to the separate CLI composition? | documentation_qa | commands | hard | test | 1 |
| 20 | Which plugin's profile block accepts `sources`, `extraPaths` and a `maxIndexEntries` cap that keeps the skill catalog from bloating the prompt? | plugin_discovery | lexical | medium | test | 1 |
| 21 | In the clinepass entry, when would I actually want `allowReservedRouteKey` turned on, and what precisely stops happening when I set `seed` to false? | documentation_qa | configuration | hard | dev | 1 |
| 22 | Halfway through a delegated task the helper agent runs out of output tokens and just stops. I'd rather it pick the same conversation back up once automatically than restart it by hand. | plugin_discovery | semantic | medium | dev | 1 |
| 23 | For dsh-webview-wrapper: can I install it into a copy of my existing profile rather than the stock web one, and what does it need on Linux beforehand? | documentation_qa | installation | medium | dev | 1 |
| 24 | What happens to the agent loop when every search API key is rate-limited or out of monthly quota? Is there a setup that rotates a pool of credentials and still answers without a key? | plugin_discovery | technical_capability | hard | dev | 2 |
| 25 | Where does dsh-plugin-background-compaction admit that a precomputed summary can be thrown away and recomputed, and what does that cost in billed input? | documentation_qa | limitations | hard | test | 1 |
| 26 | I keep the web client in a background tab all day: I only want a sound and a system notification for sessions I am not currently reading, and browser notifications must stay off until I grant permission myself. | plugin_discovery | constrained | medium | dev | 6 |
| 27 | What per-option fields does the dsh-rich-questions survey spec accept besides the label: description, insight, and diagram? | documentation_qa | options | hard | dev | 1 |
| 28 | After installing, I need to confirm all three source patches report `bound` for the web profile using `dsh harmony status --profile web`. | plugin_discovery | lexical | easy | dev | 1 |
| 29 | I get delegate_worker not registered and spawn EPERM on Windows with dsh-plugin-coding-delegate — what do those two mean and how do I fix them? | documentation_qa | troubleshooting | hard | dev | 1 |
| 30 | After renaming a method in a large repo, which files and call sites actually break? | plugin_discovery | semantic | easy | dev | 4 |

## Details

### 1. `q-windows_desktop-027` (test, documentation_qa/capabilities)

**Query:** What does the Cost Tracker plugin actually put on screen - only a total for the chat, or also my real DeepSeek balance and the price of each reply?

- difficulty / specificity: easy / specific
- generation role: windows_desktop
- seed repos: dexwebcode/dsh-plugin-cost-tracker
- relevant repos (1): dexwebcode/dsh-plugin-cost-tracker
- evidence [Cost Tracker — реальный баланс и стоимость в интерфейсе DSH]: "2. **Стоимость текущего чата** — там же, сумма всех завершённых ходов."
  - source: https://raw.githubusercontent.com/dexwebcode/dsh-plugin-cost-tracker/HEAD/README.md
- evidence [Cost Tracker — реальный баланс и стоимость в интерфейсе DSH]: "3. **Стоимость каждого ответа** — под сообщением ассистента (≈ цена в деньгах)."
  - source: https://raw.githubusercontent.com/dexwebcode/dsh-plugin-cost-tracker/HEAD/README.md

### 2. `q-technical_power_user-013` (test, plugin_discovery/constrained)

**Query:** Windows 10 desktop profile, Node 20 only, and I want a native toast in the corner whenever an approval prompt or a finished run needs me, with per-event delays I can tune and no external service.

- difficulty / specificity: easy / specific
- generation role: technical_power_user
- seed repos: FANLS05/dsh-desktop-notifications
- relevant repos (5): FANLS05/dsh-desktop-notifications, FlyGame91/dsh-helper, JamesYasR/dsh-system-notify, ltao0829/dsh-task-notify, nishit130/dsh-notification
- ambiguous repos: knownothing114/dsh-notify, nanshang328/dsh-desk-card
- evidence [dsh-desktop-notifications > Install]: "Requirements: Windows 10/11, DSH with the desktop profile, Node 20+ (the host supplies it)."
  - source: https://raw.githubusercontent.com/FANLS05/dsh-desktop-notifications/HEAD/README.md

### 3. `q-devops_infra-030` (dev, documentation_qa/commands)

**Query:** I added dsh-plugin-store — what command or step makes the store tab actually appear, and where does it surface?

- difficulty / specificity: easy / specific
- generation role: devops_infra
- seed repos: anjaymi/dsh-plugin-store
- relevant repos (1): anjaymi/dsh-plugin-store
- evidence [dsh-plugin-store > Install]: "The **插件市场 / Plugin Store** tab appears under *Settings → Plugins*."
  - source: https://raw.githubusercontent.com/anjaymi/dsh-plugin-store/HEAD/README.md

### 4. `q-vague_requirement-020` (test, plugin_discovery/lexical)

**Query:** I want to pin speech-to-text to `whisper-local` and text-to-speech to `say` instead of letting auto-detection pick the backend.

- difficulty / specificity: easy / specific
- generation role: vague_requirement
- seed repos: Jesse-njx/dsh-voice
- relevant repos (2): Jesse-njx/dsh-voice, jbwashington/dsh-voice
- ambiguous repos: Linj1k/dsh-whisper-local, unera/dsh-speech-gate
- evidence [dsh-voice > Config]: "      backend: whisper-local | openai | macos | fake   # absent = auto (whisper-local → macos)"
  - source: https://raw.githubusercontent.com/Jesse-njx/dsh-voice/HEAD/README.md

### 5. `q-web_profile-024` (dev, documentation_qa/configuration)

**Query:** How do I switch dsh-second-brain off without uninstalling it, and what's the hard cap on the injected block?

- difficulty / specificity: easy / specific
- generation role: web_profile
- seed repos: DiaryOfUranus/dsh-second-brain
- relevant repos (1): DiaryOfUranus/dsh-second-brain
- evidence [dsh-second-brain > Configuration]: "| `maxChars` | `1000` (patch ships `1300`) | Hard cap of the injected block; floor `300` |"
  - source: https://raw.githubusercontent.com/DiaryOfUranus/dsh-second-brain/HEAD/README.md
- evidence [dsh-second-brain > Configuration]: "| `inject` | **on** | Set `false` (or env `DSH_SB_INJECT=0`) to disable without uninstalling |"
  - source: https://raw.githubusercontent.com/DiaryOfUranus/dsh-second-brain/HEAD/README.md

### 6. `q-technical_power_user-002` (dev, plugin_discovery/semantic)

**Query:** Several teams share one harness host, and each team should only ever be able to browse folders and open sessions inside its own directory subtree.

- difficulty / specificity: easy / broad
- generation role: technical_power_user
- seed repos: JoeMartini/dsh-workspace-guard
- relevant repos (1): JoeMartini/dsh-workspace-guard
- evidence [dsh-workspace-guard]: "restricts directory picker browsing, workspace creation, and session `cwd` to a configured root directory."
  - source: https://raw.githubusercontent.com/JoeMartini/dsh-workspace-guard/HEAD/README.md

### 7. `q-devops_infra-021` (dev, documentation_qa/installation)

**Query:** Trying to install the plugin called dsh-plugin-devkit — does it come from npm, from GitHub, or a local path, and what has to happen after the add command?

- difficulty / specificity: easy / specific
- generation role: devops_infra
- seed repos: d-ouyang/dsh-plugin-devkit
- relevant repos (1): d-ouyang/dsh-plugin-devkit
- evidence [dsh-plugin-devkit > Install]: "# Option 1 (recommended): from npm (package name is dsh-plugin-devkit) dsh plugin --profile web add dsh-plugin-devkit  # Option 2: from GitHub dsh plugin --profile web add github:d-ouyang/dsh-plugin-devkit"
  - source: https://raw.githubusercontent.com/d-ouyang/dsh-plugin-devkit/HEAD/README.md

### 8. `q-beginner-009` (dev, plugin_discovery/technical_capability)

**Query:** Someone told me I can use free OpenCode Zen models inside the harness with no API key and no extra background process. Does that just appear in the normal model picker?

- difficulty / specificity: easy / specific
- generation role: beginner
- seed repos: 1624318455/dsh-plugin-adapter
- relevant repos (7): 1624318455/dsh-plugin-adapter, FishBottle7/opencode2dsh, JackGuo0310/opencode2dsh, artorias-zj/dsh-opencode-free-model, ddldxiacan/dsh-freetap, randomix777/dsh-opencode-zen, x5427876/dsh-opencode-free
- evidence [(preamble)]: "**Free OpenCode Zen models, natively inside DSH (DeepSeek Harness).**  No API key. No registration. No extra process."
  - source: https://raw.githubusercontent.com/1624318455/dsh-plugin-adapter/HEAD/README.md

### 9. `q-web_profile-030` (dev, documentation_qa/limitations)

**Query:** Will dsh-taskboard-en close a task by itself once the agent session goes idle, and where does it store task data?

- difficulty / specificity: easy / specific
- generation role: web_profile
- seed repos: erroristhefeature/dsh-taskboard-en
- relevant repos (1): erroristhefeature/dsh-taskboard-en
- evidence [dsh-taskboard-en > What it does]: "- Requires a human to move a task to Done."
  - source: https://raw.githubusercontent.com/erroristhefeature/dsh-taskboard-en/HEAD/README.md
- evidence [dsh-taskboard-en > What it does]: "- Stores task data in `dsh-taskboard.json` under `DSH_HOME`."
  - source: https://raw.githubusercontent.com/erroristhefeature/dsh-taskboard-en/HEAD/README.md

### 10. `q-advanced_dsh_user-014` (dev, plugin_discovery/constrained)

**Query:** Speech-to-text and read-aloud tools in a profile that has python3 but nothing exported in the environment — the API key should be picked up from the harness credential store before any environment variable is consulted.

- difficulty / specificity: medium / specific
- generation role: advanced_dsh_user
- seed repos: ch1bug/dsh-mimo-agent-tools
- relevant repos (3): aaaadrop/dsh-voice-kit, ch1bug/dsh-mimo-agent-tools, ggfgfgf-on/dsh-voice-dialog
- ambiguous repos: WYR-233/dsh-multi-tts
- evidence [mimo-agent-tools > Configuration]: "The API key is resolved at tool-call time from the **DSH credentials service** first (key name `XIAOMI_API_KEY` — the web Models page writes keys there), falling back to the environment."
  - source: https://raw.githubusercontent.com/ch1bug/dsh-mimo-agent-tools/HEAD/README.md

### 11. `q-security_privacy-031` (test, documentation_qa/options)

**Query:** What do the `profile` and `pollMs` settings control in dsh-model-sync, and how low can the poll interval go?

- difficulty / specificity: easy / specific
- generation role: security_privacy
- seed repos: jiay98528-dev/dsh-model-sync
- relevant repos (1): jiay98528-dev/dsh-model-sync
- evidence [Config]: "| `pollMs` | `60000` | Poll interval parameter, minimum `5000`. Pages currently refresh quota every 60 seconds |"
  - source: https://raw.githubusercontent.com/jiay98528-dev/dsh-model-sync/HEAD/README.md

### 12. `q-security_privacy-018` (test, plugin_discovery/lexical)

**Query:** I'm after the bundle whose budget policy is created in one call with `scope: 'tree'`, `enforcement: 'hard'`, `tokenLimit` and `wallTimeMs`.

- difficulty / specificity: hard / specific
- generation role: security_privacy
- seed repos: vibeinging/dsh-agent-budget
- relevant repos (1): vibeinging/dsh-agent-budget
- ambiguous repos: winter-street/dsh-plugin-agent-budget
- evidence [@deepseek-ai/dsh-agent-budget > Service API]: "scope: 'tree',   enforcement: 'hard',   tokenLimit: 200_000,   wallTimeMs: 30 * 60_000,"
  - source: https://raw.githack.com/vibeinging/dsh-agent-budget/HEAD/README.md

### 13. `q-advanced_dsh_user-034` (dev, documentation_qa/troubleshooting)

**Query:** The dsh-ms-office tools seem to have stopped responding — what does the README suggest I type into the chat box to diagnose and repair it?

- difficulty / specificity: easy / specific
- generation role: advanced_dsh_user
- seed repos: svkoh/dsh-ms-office
- relevant repos (1): svkoh/dsh-ms-office
- evidence [dsh-ms-office > Troubleshooting]: "In the dsh chat box, type:  ``` Check whether the dsh-ms-office plugin is working properly and fix it"
  - source: https://raw.githack.com/svkoh/dsh-ms-office/HEAD/README.md

### 14. `q-beginner-004` (test, plugin_discovery/semantic)

**Query:** I have a Postgres database and would rather ask questions about it in ordinary chat. Can the assistant learn my tables and try a change on a separate branch so the real data stays untouched?

- difficulty / specificity: hard / broad
- generation role: beginner
- seed repos: czNail/Stellane
- relevant repos (1): czNail/Stellane
- ambiguous repos: tieveto666-code/dsh-data-mode
- evidence [Stellane]: "Stellane is a DeepSeek Harness plugin for asking questions and testing ideas in ordinary chat. It helps the Agent understand tables, remember verified relationships and revisit them when data changes."
  - source: https://raw.githack.com/czNail/Stellane/HEAD/README.md

### 15. `q-troubleshooting-025` (dev, documentation_qa/usage)

**Query:** I've installed dsh-desktop-pet-naiwa from npm — how do I actually switch the bundle on, and where is its sidebar entry supposed to appear?

- difficulty / specificity: easy / specific
- generation role: troubleshooting
- seed repos: Night-maze/dsh-desktop-pet-naiwa
- relevant repos (1): Night-maze/dsh-desktop-pet-naiwa
- evidence [桌宠-奶娃小时候 (DSH Desktop Pet) > Quick start]: "Then enable the `dsh-desktop-pet-naiwa` bundle in **Plugins** (or add it to `dsh.profile.bundles`), remove any absolute-path development row, and restart/reload."
  - source: https://cdn.jsdelivr.net/gh/Night-maze/dsh-desktop-pet-naiwa@HEAD/README.md
- evidence [桌宠-奶娃小时候 (DSH Desktop Pet) > Quick start]: "After the first client-graph scan, the sidebar shows **🐾 桌宠**; refresh the page if it is not there yet."
  - source: https://cdn.jsdelivr.net/gh/Night-maze/dsh-desktop-pet-naiwa@HEAD/README.md

### 16. `q-vague_requirement-010` (dev, plugin_discovery/technical_capability)

**Query:** A document generator that checks its output against a JSON-schema pack and gives me a pass-or-fail receipt without spending any model calls.

- difficulty / specificity: medium / specific
- generation role: vague_requirement
- seed repos: sharework-ai/dsh-docwright
- relevant repos (1): sharework-ai/dsh-docwright
- ambiguous repos: chenjie1129/deepseek-harness-reliability-governor, victorzhong0110/dsh-outcome-loop
- evidence [docwright > Quickstart (deterministic, ~2 minutes, no API key)]: "You get an all-green receipt in seconds — zero LLM calls. This is the deterministic first-run moment;"
  - source: https://cdn.jsdelivr.net/gh/sharework-ai/dsh-docwright@HEAD/README.md

### 17. `q-plugin_developer-026` (dev, documentation_qa/capabilities)

**Query:** In dsh-fallback-router, what's the practical difference between the official, loop and none fallback policies, and which one keeps the last route from being a dead end?

- difficulty / specificity: hard / specific
- generation role: plugin_developer
- seed repos: hongxin-y/dsh-fallback-router
- relevant repos (1): hongxin-y/dsh-fallback-router
- evidence [dsh-fallback-router > 1. The core idea: model profiles > Fallback policy (one button per profile)]: "| `official` | `[this model, officialModel]` | fall back to the official model (default `deepseek-official/deepseek-flash`) |"
  - source: https://raw.githubusercontent.com/hongxin-y/dsh-fallback-router/HEAD/README.md
- evidence [dsh-fallback-router > 1. The core idea: model profiles > Fallback policy (one button per profile)]: "| `loop` | `[this model, every other model once]` | ring fallback: walk the declared list once, so the last route still has somewhere to go |"
  - source: https://raw.githubusercontent.com/hongxin-y/dsh-fallback-router/HEAD/README.md

### 18. `q-windows_desktop-011` (dev, plugin_discovery/constrained)

**Query:** My Windows machine has no git and no Office installed, and the docx-to-PDF conversion has to happen locally through a Python interpreter I point at myself.

- difficulty / specificity: hard / specific
- generation role: windows_desktop
- seed repos: bauerelizabeth07139/dsh-plugin-dxpdf
- relevant repos (1): bauerelizabeth07139/dsh-plugin-dxpdf
- ambiguous repos: SeerableOfficial/dsh-anydoc-markdown, wjh-ux/dsh-wechat-media
- evidence [dsh-plugin-dxpdf > Install > CLI]: "`git ls-remote` and fails with `'git' is not recognized`."
  - source: https://raw.githubusercontent.com/bauerelizabeth07139/dsh-plugin-dxpdf/HEAD/README.md
- evidence [dsh-plugin-dxpdf > Requirements]: "**Python ≥ 3.8 on `PATH`** — or pointed at explicitly with `pythonPath` or"
  - source: https://raw.githubusercontent.com/bauerelizabeth07139/dsh-plugin-dxpdf/HEAD/README.md

### 19. `q-troubleshooting-031` (test, documentation_qa/commands)

**Query:** In Leppy Loop, what are the defaults for `--max-iterations` and `--worker-timeout`, and do those flags belong to the web slash command or only to the separate CLI composition?

- difficulty / specificity: hard / specific
- generation role: troubleshooting
- seed repos: aleleppy/leppy-loop-deepseek
- relevant repos (1): aleleppy/leppy-loop-deepseek
- evidence [Leppy Loop for DeepSeek Harness > CLI startup options]: "These technical arguments are for the separately exported CLI startup composition, not the human Web slash interface."
  - source: https://raw.githubusercontent.com/aleleppy/leppy-loop-deepseek/HEAD/README.md
- evidence [Leppy Loop for DeepSeek Harness > CLI startup options]: "| `--artifacts-dir` | `<git-common-dir>/leppy-loop/runs` |"
  - source: https://raw.githubusercontent.com/aleleppy/leppy-loop-deepseek/HEAD/README.md

### 20. `q-security_privacy-019` (test, plugin_discovery/lexical)

**Query:** Which plugin's profile block accepts `sources`, `extraPaths` and a `maxIndexEntries` cap that keeps the skill catalog from bloating the prompt?

- difficulty / specificity: medium / specific
- generation role: security_privacy
- seed repos: Jesse-njx/dsh-skillport
- relevant repos (1): Jesse-njx/dsh-skillport
- ambiguous repos: lihuu/dsh-lazy-skill
- evidence [dsh-skillport > Config]: "sources: [dsh, claude, agents, gemini]   # which discovery sets to scan     extraPaths: []"
  - source: https://raw.githubusercontent.com/Jesse-njx/dsh-skillport/HEAD/README.md

### 21. `q-troubleshooting-023` (dev, documentation_qa/configuration)

**Query:** In the clinepass entry, when would I actually want `allowReservedRouteKey` turned on, and what precisely stops happening when I set `seed` to false?

- difficulty / specificity: hard / specific
- generation role: troubleshooting
- seed repos: kolawong/dsh-plugin-clinepass
- relevant repos (1): kolawong/dsh-plugin-clinepass
- evidence [dsh-plugin-clinepass > Configuration]: "| `allowReservedRouteKey` | `false` | seed even when `routeKey` already names a provider in the llm runtime's directory"
  - source: https://raw.githubusercontent.com/kolawong/dsh-plugin-clinepass/HEAD/README.md
- evidence [dsh-plugin-clinepass > Configuration]: "| `seed` | `true` | seed the route when absent; `false` disables |"
  - source: https://raw.githubusercontent.com/kolawong/dsh-plugin-clinepass/HEAD/README.md

### 22. `q-windows_desktop-003` (dev, plugin_discovery/semantic)

**Query:** Halfway through a delegated task the helper agent runs out of output tokens and just stops. I'd rather it pick the same conversation back up once automatically than restart it by hand.

- difficulty / specificity: medium / broad
- generation role: windows_desktop
- seed repos: quaner1234-cmd/dsh-subagent-watchdog
- relevant repos (1): quaner1234-cmd/dsh-subagent-watchdog
- ambiguous repos: AndrasSama/dsh-omp-advisor
- evidence [dsh-subagent-watchdog > Why]: "the runtime ends the turn with `stopReason: 'max-tokens'`, reports the failure to the delegating agent, and stops"
  - source: https://cdn.jsdelivr.net/gh/quaner1234-cmd/dsh-subagent-watchdog@HEAD/README.md

### 23. `q-devops_infra-022` (dev, documentation_qa/installation)

**Query:** For dsh-webview-wrapper: can I install it into a copy of my existing profile rather than the stock web one, and what does it need on Linux beforehand?

- difficulty / specificity: medium / specific
- generation role: devops_infra
- seed repos: no1xsyzy/dsh-webview-wrapper
- relevant repos (1): no1xsyzy/dsh-webview-wrapper
- evidence [`dsh-webview-wrapper` > Installation > Custom profile]: "The shipped `web` profile already lists the Web layers (`@deepseek-ai/dsh-base`, `@deepseek-ai/dsh-web-app`) in its `dsh.profile.bundles`. To use a custom profile, copy it and add only the wrapper:"
  - source: https://raw.githack.com/no1xsyzy/dsh-webview-wrapper/HEAD/README.md

### 24. `q-beginner-010` (dev, plugin_discovery/technical_capability)

**Query:** What happens to the agent loop when every search API key is rate-limited or out of monthly quota? Is there a setup that rotates a pool of credentials and still answers without a key?

- difficulty / specificity: hard / specific
- generation role: beginner
- seed repos: frederico-kluser/dsh-tavily-resilient-search
- relevant repos (2): DDDMUC/dsh-free-search, frederico-kluser/dsh-tavily-resilient-search
- ambiguous repos: JaMoLpE88/dsh-free-websearch, drscrewdriver/dsh-union-search
- evidence [dsh-tavily-resilient-search]: "**rotação atómica e resiliente de um agrupamento de credenciais** e contingência *keyless* — sem quebrar o `agent loop` quando as chaves atingem limites de taxa (429), esgotam a cota mensal (432/433) ou são revogadas (401)."
  - source: https://raw.githubusercontent.com/frederico-kluser/dsh-tavily-resilient-search/HEAD/README.md

### 25. `q-troubleshooting-029` (test, documentation_qa/limitations)

**Query:** Where does dsh-plugin-background-compaction admit that a precomputed summary can be thrown away and recomputed, and what does that cost in billed input?

- difficulty / specificity: hard / specific
- generation role: troubleshooting
- seed repos: Jisiyong-A/dsh-plugin-background-compaction
- relevant repos (1): Jisiyong-A/dsh-plugin-background-compaction
- evidence [dsh-plugin-background-compaction > Limitations]: "- **A background call can be wasted.** When `toolResultPruner` rewrites the surface between   precompute and commit, the pinned span no longer matches, the held summary is dropped and booked   as a miss, and a fresh one is computed."
  - source: https://raw.githubusercontent.com/Jisiyong-A/dsh-plugin-background-compaction/HEAD/README.md
- evidence [dsh-plugin-background-compaction > Limitations]: "- **Tokens are spent to buy latency.** +2.2% billed input versus stock compaction in the benchmark."
  - source: https://raw.githubusercontent.com/Jisiyong-A/dsh-plugin-background-compaction/HEAD/README.md

### 26. `q-advanced_dsh_user-015` (dev, plugin_discovery/constrained)

**Query:** I keep the web client in a background tab all day: I only want a sound and a system notification for sessions I am not currently reading, and browser notifications must stay off until I grant permission myself.

- difficulty / specificity: medium / specific
- generation role: advanced_dsh_user
- seed repos: dingyi222666/dsh-session-notification
- relevant repos (6): 0xshawn/dsh-dev-plugins, dingyi222666/dsh-session-notification, lixiangzhong/dsh-notify, malko/dsh-malko-prefs, pd90506/dsh-web-notification, vilicvane/dsh-plugin-web-notify
- ambiguous repos: Unintendedz/dsh-attention-notify
- evidence [dsh-session-notification > Browser notifications & the quiet default]: "Browser (system-level) notifications are **off by default**; turning the switch on asks for the browser's permission first (a user gesture). Once granted, a notification is shown when the event's session is not the one you are reading, or when the tab is in the background."
  - source: https://raw.githubusercontent.com/dingyi222666/dsh-session-notification/HEAD/README.md

### 27. `q-technical_power_user-033` (dev, documentation_qa/options)

**Query:** What per-option fields does the dsh-rich-questions survey spec accept besides the label: description, insight, and diagram?

- difficulty / specificity: hard / specific
- generation role: technical_power_user
- seed repos: svgop/dsh-rich-questions
- relevant repos (1): svgop/dsh-rich-questions
- evidence [dsh-rich-questions > Authoring guide]: ""description": "One-line tradeoff, always visible.","
  - source: https://raw.githubusercontent.com/svgop/dsh-rich-questions/HEAD/README.md

### 28. `q-vague_requirement-019` (dev, plugin_discovery/lexical)

**Query:** After installing, I need to confirm all three source patches report `bound` for the web profile using `dsh harmony status --profile web`.

- difficulty / specificity: easy / specific
- generation role: vague_requirement
- seed repos: memorax-ai/dsh-turn-fold
- relevant repos (1): memorax-ai/dsh-turn-fold
- ambiguous repos: memorax-ai/dsh-harmony
- evidence [dsh-turn-fold > Install]: "dsh harmony status --profile web   # all three patches must be `bound`"
  - source: https://cdn.jsdelivr.net/gh/memorax-ai/dsh-turn-fold@HEAD/README.md

### 29. `q-web_profile-034` (dev, documentation_qa/troubleshooting)

**Query:** I get delegate_worker not registered and spawn EPERM on Windows with dsh-plugin-coding-delegate — what do those two mean and how do I fix them?

- difficulty / specificity: hard / specific
- generation role: web_profile
- seed repos: jjmlovesgit/dsh-plugin-coding-delegate
- relevant repos (1): jjmlovesgit/dsh-plugin-coding-delegate
- evidence [dsh-plugin-coding-delegate > Getting Started > Troubleshooting]: "- **`delegate_worker` not registered** — the booted profile does not load the plugin. Registration is per"
  - source: https://raw.githubusercontent.com/jjmlovesgit/dsh-plugin-coding-delegate/HEAD/README.md
- evidence [dsh-plugin-coding-delegate > Getting Started > Troubleshooting]: "- **`spawn EPERM` on Windows** — a freshly created directory can inherit an ACL that denies subprocess"
  - source: https://raw.githubusercontent.com/jjmlovesgit/dsh-plugin-coding-delegate/HEAD/README.md

### 30. `q-windows_desktop-002` (dev, plugin_discovery/semantic)

**Query:** After renaming a method in a large repo, which files and call sites actually break?

- difficulty / specificity: easy / broad
- generation role: windows_desktop
- seed repos: Locael123/dsh-code-impact
- relevant repos (4): CC19990113/dsh-plugin-codegraph, JohnXu22786/codegraph, Locael123/dsh-code-impact, huuthuan-nguyen/dsh-knowcode
- evidence [dsh-code-impact]: "a symbol index, a reference graph, and an inheritance model that answer "what did this edit touch?" instead of "grep the repo and re-run everything""
  - source: https://raw.githubusercontent.com/Locael123/dsh-code-impact/HEAD/README.md
