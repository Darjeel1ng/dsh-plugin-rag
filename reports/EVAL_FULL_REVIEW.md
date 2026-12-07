# Evaluation set — full human review export

- dataset_id: `sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`
- queries: **335** (dev 171 / test 164)
- 逐字保留 Phase 2 的 query 文本与 relevance 标签；审计观察放在独立字段，不改原始标签。
- 生成: `scripts/export_eval_review.py`；校验: 全部通过

## 索引

| 项 | 数量 |
|---|---:|
| 总 query | 335 |
| dev / test | 171 / 164 |
| plugin_discovery | 188 |
| documentation_qa | 147 |
| multi-relevant | 82 |
| 含 ambiguous 判断 | 97 |
| 被审计标记 | 73 |
| 建议人工重点复核 | 62 |

| subtype | 数量 |
|---|---:|
| capabilities | 19 |
| commands | 19 |
| configuration | 18 |
| constrained | 49 |
| installation | 18 |
| lexical | 39 |
| limitations | 19 |
| options | 17 |
| semantic | 50 |
| technical_capability | 50 |
| troubleshooting | 19 |
| usage | 18 |

| difficulty | 数量 |
|---|---:|
| easy | 81 |
| hard | 79 |
| medium | 175 |

**标记类别分布**：query_evidence_mismatch 20, answer_leakage 18, multi_constraint_mismatch 13, synthetic_bias 7, ambiguous_reconfirm 6, language_sampling_bias 5, missing_relevant 3, evaluation_dependency 3, duplicate_intent 1

---

# A. Plugin Discovery

## plugin_discovery / semantic — 50 queries

### 1. `q-advanced_dsh_user-001` · dev · medium/broad

**Query（逐字）:** My sidebar is drowning in every project folder I have ever opened — I want it to list only the workspaces I am actually working in right now, and to be able to unload the rest without losing any session history.

- persona: `advanced_dsh_user` · seed: `n431mn/lazy-workspace-manager` · relevant 1 / ambiguous 1
- 约束条件: sidebar shows only currently active workspaces; unload other workspaces; keep session history

**Relevant repos**

- `n431mn/lazy-workspace-manager` (seed) · ✅ full — Feature line restricts the sidebar to actively loaded workspace folders; README's unload semantics hide a folder without deleting session files, so history survives.

**Ambiguous repos**

- `Timebro9999/dsh-session-deck` · 审计建议: keep_ambiguous — Pinned band, recent-activity view and collapsible sections reduce clutter, but nothing shows unloading a workspace while preserving its sessions.

**Evidence**

- [lazy-workspace-manager > Features] "**On-Demand Sidebar Loading**: Restricts the sidebar to actively loaded workspace folders and their respective conversations."
  - source: https://cdn.jsdelivr.net/gh/n431mn/lazy-workspace-manager@HEAD/README.md

**Validator:** accepted — On-demand sidebar loading restricts the sidebar to actively loaded workspace folders and their conversations, matching the need to hide all the rest.

### 2. `q-advanced_dsh_user-002` · test · easy/broad

**Query（逐字）:** Half the time I want to show the agent something small that is on my screen, and saving a file first is a waste of a step. I'd like to grab a region and have it show up in the message I'm already writing.

- persona: `advanced_dsh_user` · seed: `xiaoy616/dsh-screenshot-chat` · relevant 1 / ambiguous 0
- 约束条件: capture a screen region; insert it into the message being written; no intermediate file save

**Relevant repos**

- `xiaoy616/dsh-screenshot-chat` (seed) · ✅ full — Native region-capture overlay drops the selection into the current composer as an image attachment, so no file-save step; it is macOS-only and the query states no OS.

**Evidence**

- [dsh-screenshot-chat > Features] "**One-click region capture** — opens the native macOS selection overlay (the same one as `⇧⌘4`), and the selected region arrives in the current conversation's composer as an **image attachment**"
  - source: https://raw.githack.com/xiaoy616/dsh-screenshot-chat/HEAD/README.md

**Validator:** accepted — One-click region capture that lands in the current composer as an image attachment matches the described need exactly.

**⚠️ Audit flags**
- **missing_relevant** (medium) `lsnnn123/dsh-screenshot-win`: Query names no OS while the only relevant repo is macOS-only; this valid Windows plugin adds a composer camera button whose region shot lands as an attachment in the current input box.

**→ 建议人工重点复核**

### 3. `q-advanced_dsh_user-003` · test · medium/broad

**Query（逐字）:** I have a screen recording of a UI bug sitting in a folder, and I want to watch it beside the conversation while I explain what goes wrong, with the clip's real resolution and frame count visible.

- persona: `advanced_dsh_user` · seed: `XIANGDEEN/dsh-sidebar-video-player` · relevant 1 / ambiguous 0
- 约束条件: play a local screen recording; beside the conversation in the sidebar; show real resolution; show exact frame count

**Relevant repos**

- `XIANGDEEN/dsh-sidebar-video-player` (seed) · ✅ full — README intro confirms right-sidebar playback with resolution and exact frame count; the quoted feature line only shows local playback.

**Evidence**

- [DSH Sidebar Video Player > Features] "Play a local video by picker or drag-and-drop, or load an HTTP(S) video URL."
  - source: https://raw.githack.com/XIANGDEEN/dsh-sidebar-video-player/HEAD/README.md

**Validator:** accepted — Local video playback in the right sidebar with resolution and exact frame-count telemetry matches the described need.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `XIANGDEEN/dsh-sidebar-video-player`: Quoted line only confirms local video playback; it never shows the resolution or exact frame count that the query asks for and the validator asserts as telemetry.

**→ 建议人工重点复核**

### 4. `q-advanced_dsh_user-004` · dev · medium/broad

**Query（逐字）:** The group chats I already live in should be able to reach an agent running on my own Windows machine, with the messaging stack provisioned for me instead of me wiring it together by hand.

- persona: `advanced_dsh_user` · seed: `gongyubai/dsh-astrbot` · relevant 3 / ambiguous 0
- 约束条件: reach the agent from group chats; agent on a local Windows machine; messaging stack provisioned, not hand-wired

**Relevant repos**

- `Alphainfix/wechat-clawbot` (expansion) · ⚠️ partial — Expansion reason shows a plugin-managed WeChat bridge to local DSH, but the README Limitations says 'No group chats', which is the query's primary requirement.
- `gongyubai/dsh-astrbot` (seed) · ✅ full — Windows 10/11 QQ bridge that provisions its own AstrBot/NapCat runtimes and exposes QQ sessions to the local agent.
- `luzhengyangtx/dsh-telegram-duty` (expansion) · ⚠️ partial — Telegram bridge that long-polls a whitelisted chat id and wakes local DSH, but its FAQ says it will not answer messages in groups.

**Evidence**

- [DSH AstriaX Native > First setup] "Create a NapCat instance, start it, log in to QQ, then pair it with AstrBot."
  - source: https://raw.githubusercontent.com/gongyubai/dsh-astrbot/HEAD/README.md

**Validator:** accepted — Windows-only QQ/AstrBot bridge with runtime provisioning matches the group-chats-to-local-agent need.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (high) `Alphainfix/wechat-clawbot`: Query asks group chats, yet wechat-clawbot's Limitations says 'No group chats' and dsh-telegram-duty's FAQ says it ignores groups; two of three relevant repos cannot do the primary need.

**→ 建议人工重点复核**

### 5. `q-advanced_dsh_user-005` · test · medium/broad

**Query（逐字）:** Before I hand a laptop back I want one conversation gone for good — transcript, attachments, every local copy of it — while the rest of my history stays exactly where it is.

- persona: `advanced_dsh_user` · seed: `fufu1437/dsh-delete-chat` · relevant 2 / ambiguous 0
- 约束条件: delete one conversation permanently; remove transcript, attachments and every local copy; leave other history untouched

**Relevant repos**

- `SereinHK/dsh-plugin-session-delete` (expansion) · ✅ full — Reason: deletes one conversation for real from disk in the Web sidebar and leaves other history intact; bulk cleanup only targets empty sessions.
- `fufu1437/dsh-delete-chat` (seed) · ✅ full — Evidence: permanently deletes one conversation together with every local copy of its data.

**Evidence**

- [Conversation Deletion (@fufu1437/dsh-delete-chat)] "A DeepSeek Harness (DSH) plugin that **permanently deletes one conversation** together with every local copy of its data."
  - source: https://raw.githubusercontent.com/fufu1437/dsh-delete-chat/HEAD/README.md

**Validator:** accepted — Permanent deletion of one conversation together with every local copy of its data matches the request.

### 6. `q-beginner-001` · dev · medium/broad

**Query（逐字）:** I'm on a Mac and I'd like the assistant to do things outside the chat window — ping me when a long test run finishes, grab a screenshot, or switch on dark mode. Is there something that adds that?

- persona: `beginner` · seed: `wu04186767/dsh-plugin-macos` · relevant 1 / ambiguous 3
- 约束条件: Mac; ping when a long test run finishes; grab a screenshot; switch on dark mode

**Relevant repos**

- `wu04186767/dsh-plugin-macos` (seed) · ✅ full — README advertises 21 local Mac tools including notifications, screenshots and dark mode, covering all three asks.

**Ambiguous repos**

- `JoblessJoe/dsh-ping-me` · 审计建议: keep_ambiguous — Pings the phone when a turn finishes (one of the three asks) but adds no screenshot or dark mode and is not a local Mac tool.
- `jiangdunchun/dsh-feishu-beacon` · 审计建议: keep_ambiguous — Reports long-task progress to Feishu, covering only the finish notification.
- `xiaoy616/dsh-screenshot-chat` · 审计建议: keep_ambiguous — macOS region screenshots as a composer attachment, not an assistant tool; no notification or dark-mode part.

**Evidence**

- [(preamble)] "21 local tools for notifications, clipboard, screenshots, speech, keep-awake, dark mode,"
  - source: https://raw.githack.com/wu04186767/dsh-plugin-macos/HEAD/README.md

**Validator:** accepted — README advertises the macOS tool set for notifications, screenshots and dark mode, matching the ask.

### 7. `q-beginner-002` · dev · easy/broad

**Query（逐字）:** The interface feels sterile. Is there a little creature in the corner that reacts while the model thinks?

- persona: `beginner` · seed: `orxz/deepseek-harness-pets` · relevant 2 / ambiguous 0
- 约束条件: a little creature in the corner; reacts while the model thinks

**Relevant repos**

- `FenyxHuang/dsh-desktop-pet` (expansion) · ✅ full — Reason says the whale lives in the shell overlay and shows live agent status (rests, thinks, works), reacting as the model works.
- `orxz/deepseek-harness-pets` (seed) · ⚠️ partial — Corner overlay is confirmed, but the quoted excerpt only says a persistent whale floats bottom-right; the reacts-while-thinking behavior is not in the supplied text.

**Evidence**

- [deepseek-harness-pets] "A persistent little whale floats in the **bottom-right corner** of the DSH Web UI (`shell.overlay` slot — never touches your chat stream)."
  - source: https://cdn.jsdelivr.net/gh/orxz/deepseek-harness-pets@HEAD/README.md

**Validator:** accepted — A persistent corner pet overlay that reacts to turns matches the request.

### 8. `q-beginner-003` · dev · medium/broad

**Query（逐字）:** I only remember roughly when a fix happened, not which project it was in. Is there a page that puts all my conversations on one timeline by day and lets me search them?

- persona: `beginner` · seed: `20zxknk/dsh-session-hub` · relevant 1 / ambiguous 1
- 约束条件: all conversations from every project on one page; timeline ordered by day; searchable

**Relevant repos**

- `20zxknk/dsh-session-hub` (seed) · ✅ full — Lists every Session across every Workspace on one page, ordered by day by default, with search over title and Workspace path.

**Ambiguous repos**

- `smwyylc/dsh-work-diary` · 审计建议: keep_ambiguous — Groups and lists a day's sessions but generates a diary and offers no search across all conversations.

**Evidence**

- [dsh-session-hub > Summary] "lists every Session across every Workspace on one page, ordered by day by default, with search over title and Workspace path, running and archived filters, and a per-Workspace colour that survives sorting."
  - source: https://raw.githubusercontent.com/20zxknk/dsh-session-hub/HEAD/README.md

**Validator:** accepted — Cross-workspace session list ordered by day with search matches the timeline need.

### 9. `q-beginner-004` · test · hard/broad

**Query（逐字）:** I have a Postgres database and would rather ask questions about it in ordinary chat. Can the assistant learn my tables and try a change on a separate branch so the real data stays untouched?

- persona: `beginner` · seed: `czNail/Stellane` · relevant 1 / ambiguous 1
- 约束条件: Postgres database; ask questions in ordinary chat; learn/understand my tables; try a change on a separate branch; keep the real data untouched

**Relevant repos**

- `czNail/Stellane` (seed) · ⚠️ partial — Quoted text covers chat Q&A and table understanding only; Postgres and the separate-branch, source-untouched experiment are the query anchors and are not in the excerpt.

**Ambiguous repos**

- `tieveto666-code/dsh-data-mode` · 审计建议: keep_ambiguous — Connects Postgres and answers natural-language questions with schema inspection, but SQL is strictly read-only with no branch or sandbox for trying a change.

**Evidence**

- [Stellane] "Stellane is a DeepSeek Harness plugin for asking questions and testing ideas in ordinary chat. It helps the Agent understand tables, remember verified relationships and revisit them when data changes."
  - source: https://raw.githack.com/czNail/Stellane/HEAD/README.md

**Validator:** accepted — Postgres table understanding plus branch experiments that leave the source unchanged matches the request.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `czNail/Stellane`: Query hinges on Postgres and branch experiments that keep real data untouched; the excerpt cuts the intro before the 'Neon branching or Stello ... separate database branches' sentence.

**→ 建议人工重点复核**

### 10. `q-beginner-005` · dev · medium/specific

**Query（逐字）:** My mum keeps asking how many days she has left before she can stop working and what she would get each month. Can the assistant work that out from her birth month and contribution history?

- persona: `beginner` · seed: `Smallballoons01/retirement-calc` · relevant 1 / ambiguous 0
- 约束条件: days left before she can stop working; what she would get per month; inputs from birth month and contribution history

**Relevant repos**

- `Smallballoons01/retirement-calc` (seed) · ✅ full — Preamble promises the two answers asked (days until retirement, monthly amount); the input fields are not in the quoted line but the calculator's rules section covers birth date and contribution years.

**Evidence**

- [(preamble)] "Two answers: **how many days until you can retire**, and **how much you get per month afterwards**."
  - source: https://cdn.jsdelivr.net/gh/Smallballoons01/retirement-calc@HEAD/README.md

**Validator:** accepted — README promises days-until-retirement and the monthly amount, the two answers asked for.

### 11. `q-devops_infra-001` · dev · medium/broad

**Query（逐字）:** I switch branches a lot while an agent is working in the same repo and I keep losing track. I'd like the branch, the dirty-file counts, how far ahead or behind upstream I am and the short commit hash sitting right next to where I type, with the commit opening on the remote.

- persona: `devops_infra` · seed: `mjnhmd/dsh-git-bar` · relevant 3 / ambiguous 1
- 约束条件: current branch; dirty-file counts; ahead/behind upstream; short commit hash next to where I type; clicking the commit opens it on the remote; visible while an agent works in the same repo

**Relevant repos**

- `Athosoo/dsh-git-graph-sidebar` (expansion) · ⚠️ partial — Composer chip only switches branches and 'hides itself on active sessions'; branch, short head, dirty count and ahead/behind are in a sidebar tab, and the commit card copies the SHA without opening the remote.
- `Weidows/dsh-git` (expansion) · ⚠️ partial — Composer chip shows repo, branch, ahead/behind and a dirty dot (no counts); the short hash appears only in the panel history and nothing opens the commit on the remote.
- `mjnhmd/dsh-git-bar` (seed) · ✅ full — README lists branch/detached HEAD, working-tree change totals, ahead/behind and a clickable short commit that opens on the origin remote (GitHub, GitLab, Bitbucket).

**Ambiguous repos**

- `MYiYang/dsh-git-branch` · 审计建议: keep_ambiguous — Status route returns branch, commit and ahead/behind, but no composer-adjacent bar and no dirty-file counts are described, so the gap stays unconfirmed.

**Evidence**

- [dsh-git-bar] "- working-tree change totals (staged / unstaged / untracked in the tooltip) - ahead/behind counts against the upstream branch"
  - source: https://cdn.jsdelivr.net/gh/mjnhmd/dsh-git-bar@HEAD/README.md

**Validator:** accepted — git-bar's README documents the branch, dirty totals, ahead/behind and a clickable short commit above the composer, matching the need exactly.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (medium) `Athosoo/dsh-git-graph-sidebar`: Labeled relevant, yet its composer chip hides on active sessions, the status data lives in a sidebar tab, and the commit card copies the SHA instead of opening the remote.

**→ 建议人工重点复核**

### 12. `q-devops_infra-002` · test · medium/broad

**Query（逐字）:** Archiving old conversations only hides them, so I end up with a growing pile I cannot audit. I want to open that hidden set, see log paths and live/persisted status, un-hide the ones that still matter and permanently remove the rest.

- persona: `devops_infra` · seed: `DreamStan/dsh-archive-session` · relevant 2 / ambiguous 1
- 约束条件: open the archived/hidden set; see log paths; see live vs persisted status; unarchive what still matters; permanently delete the rest

**Relevant repos**

- `DreamStan/dsh-archive-session` (seed) · ✅ full — Settings page lists every archived session with workspace path, full log path and a Running/Open (idle)/Persisted badge, plus Unarchive and permanent Delete.
- `Joe-0202/dsh-archive-manager` (expansion) · ✅ full — Archived tab shows session log/cache/data missing/running badges, Unarchive, and permanent delete of the session log directory + cache; it covers the whole ask.

**Ambiguous repos**

- `joyboy-yy/dsh-archive-purge` · 审计建议: keep_ambiguous — Purges archived sessions and fixes ghost rows, but no audit list, log paths or unarchive are described, so only the delete half is shown.

**Evidence**

- [@dsh-external/dsh-archive-session > Settings UI] "- **Close session** – turn an idle in-memory session into persisted-only - **Unarchive** – make the session visible again in the sidebar - **Delete** – permanently delete the session (enabled only after it is persisted-only)"
  - source: https://raw.githubusercontent.com/DreamStan/dsh-archive-session/HEAD/README.md

**Validator:** accepted — Settings UI shows Close/Unarchive/Delete with the persisted-only precondition, covering auditing and removing hidden sessions.

### 13. `q-devops_infra-003` · test · easy/broad

**Query（逐字）:** Most of my jobs run unattended and I wander off, so I want a short audible cue at the exact moment a turn finishes or the agent stops and waits for me to approve something.

- persona: `devops_infra` · seed: `uAcharGG/dsh-ui-chime` · relevant 4 / ambiguous 1
- 约束条件: audible cue; fires at turn finish; fires when the agent waits for approval

**Relevant repos**

- `DevTarlow/dsh-response-chime` (expansion) · ✅ full — Fires at turn end and when the agent stops to ask something, including turns that finish in other conversations.
- `mkpoli/dsh-finish-sound` (expansion) · ✅ full — Finish cue at turn end plus a distinct cue when an approval or ask_user_question starts waiting, the two moments asked for.
- `uAcharGG/dsh-ui-chime` (seed) · ✅ full — Rings on approval/asked (the waiting moment) and the Features section also covers turn completion.
- `wzy816/dsh-plugin-cue` (expansion) · ✅ full — Web Audio cue when a top-level session finishes a turn plus a distinct alert when approval, question or plan review waits.

**Ambiguous repos**

- `furkancak1r/dsh-composer-plus` · 审计建议: keep_ambiguous — Only an FAQ line about OS notifications, a side feature of a broad QoL plugin with no dedicated audible cue described.

**Evidence**

- [@uachar/dsh-ui-chime > Features] "- Rings when **an approval is requested** (`approval/asked`) — the model is waiting on a permission decision."
  - source: https://raw.githack.com/uAcharGG/dsh-ui-chime/HEAD/README.md

**Validator:** accepted — The chime rings on approval requests (and turn completion), which is the unattended-run cue described.

### 14. `q-devops_infra-004` · test · medium/specific

**Query（逐字）:** Halfway through a long refactor I want to ask a tangent question without derailing the main thread or losing the context the agent already built up, and I want that tangent chat to behave like a real conversation.

- persona: `devops_infra` · seed: `vaniawang/dsh-side-conversation` · relevant 3 / ambiguous 3
- 约束条件: ask a tangent question mid-task; main thread not derailed; tangent keeps the context the agent already built up; tangent behaves like a real conversation

**Relevant repos**

- `shuirongshen/dsh-git-fork-chat` (expansion) · ✅ full — Forks any turn into a branch with full inherited context while the main line is preserved, so the tangent is a real conversation.
- `sleep123937/dsh-assist-chat` (expansion) · ✅ full — Second conversation in the right dock that already knows the main thread's context while the main thread stays exactly as it was.
- `vaniawang/dsh-side-conversation` (seed) · ✅ full — Forked baseline gives one side session per parent conversation and completed turn boundary, so the accumulated context carries over.

**Ambiguous repos**

- `agi321/dsh-temp-chat` · 审计建议: keep_ambiguous — Keeps the main thread clean and supports multi-turn replay, but the helper runs with zero parent context, so whether the built-up context counts as kept is genuinely unclear.
- `borncode-app/dsh-side-chat` · 审计建议: keep_ambiguous — Only a moved-into-monorepo notice listing the side chat; no behaviour described, so context inheritance cannot be confirmed.
- `wucl12/dsh-side-branch` · 审计建议: keep_ambiguous — Read-only side branch keeps the question out of main context, but it is quote-oriented, so an ongoing conversation is unconfirmed.

**Evidence**

- [Side Conversation > Features] "- **Forked baseline** — one side session per parent conversation and completed   turn boundary."
  - source: https://raw.githack.com/vaniawang/dsh-side-conversation/HEAD/README.md

**Validator:** accepted — Forked-baseline side sessions inherit parent context in a separate chat, which is the tangent-question need.

### 15. `q-devops_infra-005` · test · hard/broad

**Query（逐字）:** We keep re-solving the same incidents. I want to mine the records of past agent work into reviewed, citable know-how that later sessions can pull in as reusable artefacts instead of re-deriving everything.

- persona: `devops_infra` · seed: `lizhiyao/oh-my-knowledge` · relevant 1 / ambiguous 1
- 约束条件: mine the records of past agent work; reviewed, citable know-how; later sessions pull it in as reusable artefacts

**Relevant repos**

- `lizhiyao/oh-my-knowledge` (seed) · ✅ full — README's stated goal turns real work, methods and decision reasoning into readable, traceable and continually revised knowledge, i.e. citable artefacts for later sessions.

**Ambiguous repos**

- `funcpn/volens` · 审计建议: keep_ambiguous — Keeps design docs in step with decisions, producing durable records, but mining past agent work into reusable know-how is not shown.

**Evidence**

- [OMK] "turn insights, methods, and the reasoning behind decisions from real work and collaboration into readable, traceable knowledge that can be continually revised"
  - source: https://raw.githubusercontent.com/lizhiyao/oh-my-knowledge/HEAD/README.md

**Validator:** accepted — The README's stated goal of turning real work into traceable, revisable knowledge that later sessions reuse matches the mining/reuse need.

### 16. `q-plugin_developer-001` · dev · easy/broad

**Query（逐字）:** I don't want a second brain or an embedding index - just a small memory that keeps a handful of plain markdown files I can open in my editor, and only records something when the model explicitly decides to write it down.

- persona: `plugin_developer` · seed: `CuteSamurai24/dsh-md-memory` · relevant 2 / ambiguous 1
- 约束条件: no second brain or embedding index; a handful of plain markdown files openable in an editor; records only when the model explicitly decides to write

**Relevant repos**

- `CuteSamurai24/dsh-md-memory` (seed) · ✅ full — Evidence: the disk holds files you can open in a text editor and nothing is saved unless the model calls `memory`; README adds three .md files and no vector/full-text engine.
- `goodddGrades/dsh-behuman` (expansion) · ✅ full — Plain Markdown store (MEMORY.md plus one .md per fact) with no retrieval or embedding index; writes are the agent's own decision, with a configurable catch-up pass after 10 quiet tool calls.

**Ambiguous repos**

- `RocoFish/deepseek-memory` · 审计建议: keep_ambiguous — Curated and retrieval-free with model-written tools, but the store is JSON not Markdown and the default gated after-turn consolidation can write without an explicit memory call.

**Evidence**

- [dsh-md-memory] "the disk holds files you can open in a text editor, and nothing is saved unless the model calls `memory`."
  - source: https://raw.githubusercontent.com/CuteSamurai24/dsh-md-memory/HEAD/README.md

**Validator:** accepted — README describes a deliberately small file memory, editable on disk and written only when the model calls the memory tool; no name leaked.

### 17. `q-plugin_developer-002` · test · medium/broad

**Query（逐字）:** Long transcripts become impossible to re-read. I want a find bar over the conversation that jumps me to the matching turn with the hit highlighted, and the usual keyboard shortcut should open it.

- persona: `plugin_developer` · seed: `minhaoli/dsh-session-search` · relevant 4 / ambiguous 0
- 约束条件: find bar over the conversation; jumps to the matching turn with the hit highlighted; the usual keyboard shortcut opens it

**Relevant repos**

- `Timur-Ziyangareev/find-in-chat` (expansion) · ⚠️ partial — Searches the whole open session, jumps to the turn and highlights the match, but 'No global keyboard shortcut: the control is the way in' - the shortcut constraint is missed.
- `iamwaller/dsh-find` (expansion) · ✅ full — Complete-history search, every hit painted, Enter walks matches, Ctrl/Cmd+F on desktop - all three asks.
- `minhaoli/dsh-session-search` (seed) · ✅ full — Find bar with Ctrl/Cmd+F, match list and jump-to-highlight; only loaded history is searchable, as the quoted limits say.
- `rex178178/dsh-turnbar` (expansion) · ✅ full — Whole-session in-conversation search that scrolls the highlight into view and jumps; opens with Cmd+K, a shortcut though not Ctrl/Cmd+F.

**Evidence**

- [dsh-session-search > Two limits it does not hide] "The find bar states both of these rather than pretending otherwise:"
  - source: https://cdn.jsdelivr.net/gh/minhaoli/dsh-session-search@HEAD/README.md
- [dsh-session-search > Two limits it does not hide] "**Only loaded history is searchable.** The transcript is paged (the "load earlier" control at the top), so older turns that were never loaded have no DOM to scan."
  - source: https://cdn.jsdelivr.net/gh/minhaoli/dsh-session-search@HEAD/README.md

**Validator:** accepted — README's find bar scans the loaded transcript, lists matches and jumps to a highlighted hit with Ctrl/Cmd+F; the scope limits are quoted.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (medium) `Timur-Ziyangareev/find-in-chat`: Labeled relevant although the query requires the usual shortcut to open the find bar; the README states it deliberately has no global keyboard shortcut.

**→ 建议人工重点复核**

### 18. `q-plugin_developer-003` · test · medium/broad

**Query（逐字）:** When a thread branches a lot I lose track of which message it split from. I'd like the whole conversation to open as a tree I can drag and zoom, instead of a flat indented list.

- persona: `plugin_developer` · seed: `qian-dsh/dsh-session-map` · relevant 3 / ambiguous 0
- 约束条件: the whole conversation as a tree; drag and zoom; instead of a flat indented list

**Relevant repos**

- `JRJRJPRO/dsh-chat-tree` (expansion) · ✅ full — Tree of every branch down the right edge with click-to-jump, a draggable divider and node scaling 50-250%; a tree view, though not free canvas pan/zoom.
- `onenameneo/dsh-plugin-loom-chat` (expansion) · ✅ full — Pannable, zoomable canvas showing the complete parent/sibling/descendant tree, with branching from any window.
- `qian-dsh/dsh-session-map` (seed) · ✅ full — Third 'Tree map' tab; drag = pan, wheel = zoom, click a node to switch sessions.

**Evidence**

- [dsh-session-map > Install] "**After restarting DSH**, the conversation view gains a third tab: **Conversation | Traces | Tree map**."
  - source: https://cdn.jsdelivr.net/gh/qian-dsh/dsh-session-map@HEAD/README.md

**Validator:** accepted — README adds a draggable, zoomable session-tree map tab that directly replaces the flat indented list the query describes.

### 19. `q-plugin_developer-004` · dev · easy/broad

**Query（逐字）:** Before I send a screenshot to the model I want to scribble on it: circle the part that matters, add an arrow and a caption, instead of trying to describe the region in words.

- persona: `plugin_developer` · seed: `thezavtrak-a11y/dsh-image-annotate` · relevant 2 / ambiguous 0
- 约束条件: annotate a screenshot before it goes to the model; circle the part that matters; add an arrow; add a caption

**Relevant repos**

- `Link-h1j/dsh-screen-capture-record-desktop` (expansion) · ✅ full — Screenshot button opens a region picker, then an annotation toolbar (pen/rectangle/arrow/text) before the image is attached.
- `thezavtrak-a11y/dsh-image-annotate` (seed) · ✅ full — Paste-to-draw overlay with pen, arrow, rectangle, ellipse and text stamp, flattened into the PNG before it is filed as an attachment.

**Evidence**

- [dsh-image-annotate > Limitations] "- One image per paste: clips carrying text or several images are left to the shell."
  - source: https://raw.githack.com/thezavtrak-a11y/dsh-image-annotate/HEAD/README.md
- [dsh-image-annotate > Limitations] "drawings do not persist between overlay openings"
  - source: https://raw.githack.com/thezavtrak-a11y/dsh-image-annotate/HEAD/README.md

**Validator:** accepted — Paste-to-draw overlay provides pen, arrow, ellipse and text tools baked into the sent image; the quoted limits belong to that overlay.

### 20. `q-plugin_developer-005` · test · easy/broad

**Query（逐字）:** Two small things annoy me: I can't start a chat without first picking a workspace, and switching an installed plugin off means hand-editing YAML. I would like both from the UI.

- persona: `plugin_developer` · seed: `Unintendedz/dsh-ui-enhancements` · relevant 1 / ambiguous 0
- 约束条件: start a chat without first picking a workspace; switch an installed plugin off from the UI instead of hand-editing YAML

**Relevant repos**

- `Unintendedz/dsh-ui-enhancements` (seed) · ✅ full — New Session defaults the composer to No workspace; Settings -> Plugins -> Plugin list toggles every installed bundle, applied to the host Loader immediately.

**Evidence**

- [dsh-ui-enhancements > Current enhancements > Conversations without a workspace] "Select **New Session** and start typing. The composer defaults to **No workspace**; its existing workspace picker can still select or add a workspace."
  - source: https://raw.githack.com/Unintendedz/dsh-ui-enhancements/HEAD/README.md
- [dsh-ui-enhancements > Current enhancements > Profile plugin switches] "Changes are applied to the host Loader immediately and survive DSH restarts."
  - source: https://raw.githack.com/Unintendedz/dsh-ui-enhancements/HEAD/README.md

**Validator:** accepted — Both requested changes, no-workspace sessions and profile plugin switches, are documented enhancements of this repo.

### 21. `q-security_privacy-001` · test · medium/broad

**Query（逐字）:** I don't trust the output my tools and web pages feed the agent. Before the model ever reads that text I want it inspected, and anything that looks like a secret on its way into a network tool should wait for my say-so.

- persona: `security_privacy` · seed: `Chhlafiu4312/promptwall` · relevant 1 / ambiguous 0
- 约束条件: inspect untrusted tool and web output before the model reads it; secret heading into a network tool waits for user approval

**Relevant repos**

- `Chhlafiu4312/promptwall` (seed) · ✅ full — injectionAction row documents inspecting/sanitising suspicious output; validator confirms the secret-egress approval gate.

**Evidence**

- [PromptWall > Configuration] "| `injectionAction` | `sanitize` | `monitor`, `sanitize`, or `block` suspicious output. Dangerous and truncated output still fails closed."
  - source: https://raw.githubusercontent.com/Chhlafiu4312/promptwall/HEAD/README.md

**Validator:** accepted — README is a prompt-injection firewall and secret-egress guard that inspects untrusted tool output and asks before secrets enter network tools.

### 22. `q-security_privacy-002` · dev · medium/broad

**Query（逐字）:** I want to fire prompts at my harness from my phone while I'm away from the desk, but I refuse to open a port on my router. Can it ride my own private network and still let me send photos?

- persona: `security_privacy` · seed: `chs-1108/dsh-phone-bridge` · relevant 3 / ambiguous 2
- 约束条件: fire prompts at the harness from a phone; no router port opened; ride the user's own private network; send photos

**Relevant repos**

- `chs-1108/dsh-phone-bridge` (seed) · ✅ full — Requirements show phone (APK/browser) on the user's own Tailscale account, so a private network with no router port; validator says Highlights confirm photos.
- `furkancak1r/dsh-composer-plus` (expansion) · ✅ full — Reason: mobile connect over same Wi-Fi or Tailscale, with photo sending from the composer, so no router port.
- `sorsama/deepseek-harness-relay` (expansion) · ✅ full — Reason: pairs over LAN/Tailscale in front of the loopback harness and proxies the full web UI including photo attachments.

**Ambiguous repos**

- `xcisxc29/dsh-qq-plugin` · 审计建议: keep_ambiguous — Phone prompts and images with no public IP, but via Tencent QQ rather than the user's own private network.
- `xcisxc29/dsh-wechat` · 审计建议: keep_ambiguous — Phone prompts and photos with no public IP, but through the Tencent WeChat gateway, again not the user's private network.

**Evidence**

- [Requirements] "| **Host OS** | Windows 10/11 (the deploy script is PowerShell) | | **Phone** | Android 7.0+ for the APK, or any modern browser | | **Account** | Your own free [Tailscale](https://login.tailscale.com/start) account"
  - source: https://raw.githubusercontent.com/chs-1108/dsh-phone-bridge/HEAD/README.md

**Validator:** accepted — Requirements tie the phone bridge to the user's own Tailscale account, and Highlights confirm photos over the private tailnet.

### 23. `q-security_privacy-003` · dev · easy/broad

**Query（逐字）:** The assistant forgets everything the moment a session ends. I want durable memory that lives in a plain file I own, with no hosted database and no account anywhere.

- persona: `security_privacy` · seed: `Jelee0145/dsh-mem` · relevant 4 / ambiguous 2
- 约束条件: durable memory across sessions; plain file the user owns; no hosted database; no account anywhere

**Relevant repos**

- `AaronWang-cpu/dsh-memory` (expansion) · ✅ full — Reason: memory kept in a plain JSONL file the user can read, edit and back up; no hosted database or account.
- `Jelee0145/dsh-mem` (seed) · ✅ full — MemoryFile extends MemoryService with atomic JSON-file persistence, i.e. a plain file with no hosted database or account.
- `annkun/dsh-memory` (expansion) · ✅ full — Reason: pure-file, zero-dependency cross-session memory; no hosted database or account.
- `lengfengng-tech/dsh-workspace-memories` (expansion) · ✅ full — Reason: per-workspace durable memory files injected into every session; no hosted database or account.

**Ambiguous repos**

- `maple110011/dsh-obsidian-math` · 审计建议: keep_ambiguous — Plain Markdown in the user's own vault with no account, but it is a maths-notes assistant rather than harness session memory.
- `mnbvcxzaqwertyuioplm/dsh-memory` · 审计建议: keep_ambiguous — Local SQLite rather than a plain file, and semantic recall needs a Zhipu key; base memory may still be local.

**Evidence**

- [dsh-mem — cross-session memory for DeepSeek Harness > The capability seam] "`MemoryFile extends MemoryService`; atomic JSON-file persistence"
  - source: https://raw.githubusercontent.com/Jelee0145/dsh-mem/HEAD/README.md

**Validator:** accepted — Capability seam documents atomic JSON-file persistence for cross-session memory with no hosted database or account.

### 24. `q-security_privacy-004` · test · medium/broad

**Query（逐字）:** Is there a study tutor I can host myself, where my notes and progress stay in my own database and there are no accounts or billing to think about?

- persona: `security_privacy` · seed: `Li-Evan/BloomTutor` · relevant 2 / ambiguous 1
- 约束条件: self-hosted study tutor; notes and progress in own database; no accounts; no billing

**Relevant repos**

- `Li-Evan/BloomTutor` (seed) · ✅ full — Self-hosted single-user tutor, no accounts or billing, data stays in own database; an LLM API key is the only external dependency.
- `SenmuuuuW/dsh-diagnostic-tutor` (expansion) · ✅ full — Reason: self-hosted AI tutor with notes, map and progress in a local JSON store; no accounts or billing.

**Ambiguous repos**

- `ChenYichener/dsh-translate` · 审计建议: keep_ambiguous — Self-hosted with no accounts and it has an AI tutor, but it is a translation workbench, not a study tutor keeping notes and progress.

**Evidence**

- [Quick Start: Web Mode] "The web app is a self-hosted, single-user tutor: no accounts, no billing. You bring an API key for any OpenAI-compatible model; everything you create stays in your own database."
  - source: https://raw.githack.com/Li-Evan/BloomTutor/HEAD/README.md

**Validator:** accepted — Web Mode states a self-hosted single-user tutor with no accounts or billing and all data in your own database.

### 25. `q-security_privacy-005` · test · medium/broad

**Query（逐字）:** Give me a project health panel beside the chat that is incapable of writing to my ticket files - strictly read-only, and every suggested action just text I copy.

- persona: `security_privacy` · seed: `vitaliy-bobrov/dsh-plugin-bmad-sprint-board` · relevant 1 / ambiguous 0
- 约束条件: project health panel beside the chat; strictly read-only; never writes the ticket files; suggested actions are copyable text

**Relevant repos**

- `vitaliy-bobrov/dsh-plugin-bmad-sprint-board` (seed) · ✅ full — Quote: read-only, never writes to the ticket store, and every action it offers is a string you copy.

**Evidence**

- [BMAD Sprint Board] "**Read-only.** It never writes to your ticket store. Every action it offers is a string you copy."
  - source: https://raw.githack.com/vitaliy-bobrov/dsh-plugin-bmad-sprint-board/HEAD/README.md

**Validator:** accepted — README declares the board strictly read-only, never writing to the ticket store, with every action a copied string.

### 26. `q-technical_power_user-001` · test · medium/broad

**Query（逐字）:** I want the assistant to actually look at a screenshot I paste and describe what is in it, and it should keep going if the first vision API I configured starts rejecting requests.

- persona: `technical_power_user` · seed: `huashenglian/dsh-her-eyes` · relevant 2 / ambiguous 2
- 约束条件: analyze a screenshot pasted into the chat; describe what is in the image; keep going when the primary vision API starts rejecting requests

**Relevant repos**

- `huashenglian/dsh-her-eyes` (seed) · ✅ full — Features: OpenAI-compatible endpoint/apiKey/model, and automatic fallback to the backup once the primary fails past the retry count.
- `mengruoa/dsh-vision-toolkit` (expansion) · ✅ full — Judge reason: image Q&A for pasted screenshots on text-only models plus multiple vision providers with automatic fallback; no evidence chunk was supplied.

**Ambiguous repos**

- `Anionex/dsh-vision-toolkit` · 审计建议: keep_ambiguous — Pasted-screenshot image Q&A is confirmed, but only one vision provider with retries is documented, so the fallback requirement cannot be resolved either way.
- `ashafizullah/dsh-telegram` · 审计建议: keep_ambiguous — Vision reads images that arrive over Telegram; neither the pasted-screenshot path nor a second vision API fallback is evidenced.

**Evidence**

- [dsh-her-eyes > Features] "OpenAI-compatible `endpoint` + `apiKey` + `model`; if the primary fails consecutively beyond the retry count, the AI automatically falls back to the backup."
  - source: https://raw.githubusercontent.com/huashenglian/dsh-her-eyes/HEAD/README.md

**Validator:** accepted — A vision endpoint with automatic fallback to a backup once the primary keeps failing is exactly her-eyes' documented feature; no name leaked.

### 27. `q-technical_power_user-002` · dev · easy/broad

**Query（逐字）:** Several teams share one harness host, and each team should only ever be able to browse folders and open sessions inside its own directory subtree.

- persona: `technical_power_user` · seed: `JoeMartini/dsh-workspace-guard` · relevant 1 / ambiguous 0
- 约束条件: several teams share one harness host; each team browses only inside its own directory subtree; sessions open only inside that subtree

**Relevant repos**

- `JoeMartini/dsh-workspace-guard` (seed) · ✅ full — Evidence confines directory-picker browsing, workspace creation and session cwd to a configured root, and the validator reports the README's when-to-use covers per-user subtree confinement.

**Evidence**

- [dsh-workspace-guard] "restricts directory picker browsing, workspace creation, and session `cwd` to a configured root directory."
  - source: https://raw.githubusercontent.com/JoeMartini/dsh-workspace-guard/HEAD/README.md

**Validator:** accepted — The README's When to use says multiple users share a host and each is confined to their own subtree; the guard covers directory browsing, workspace creation and session cwd.

### 28. `q-technical_power_user-003` · dev · medium/broad

**Query（逐字）:** When an image shows up in the chat, I want to drop the original file straight back into the message box, or save a byte-identical copy, without re-uploading anything.

- persona: `technical_power_user` · seed: `Moh114514/dsh-image-context-menu` · relevant 2 / ambiguous 0
- 约束条件: an image shows up in the chat; drop the original back into the message box; or save a byte-identical copy; no re-upload

**Relevant repos**

- `Moh114514/dsh-image-context-menu` (seed) · ✅ full — Evidence: add the original image back to the conversation composer without changing its text or sending; the validator adds an original-byte download among five actions.
- `xiciyang/dsh-visual-memory` (expansion) · ⚠️ partial — Stores screenshots verbatim by content hash and recalls them by sha256/turn; that is hash-addressed recall, not a composer insert or a save-a-copy action taken from the chat.

**Evidence**

- [Image Context Menu for DeepSeek Harness] "Add the original image to the conversation composer without changing its text or sending a message."
  - source: https://cdn.jsdelivr.net/gh/Moh114514/dsh-image-context-menu@HEAD/README.md

**Validator:** accepted — Adding the original image back to the composer without sending, plus the original-byte download, are among the five documented image context-menu actions.

**⚠️ Audit flags**
- **evaluation_dependency** (medium) `xiciyang/dsh-visual-memory`: Reason echoes the query wording (byte-identical, no re-upload) but describes hash-addressed storage and recall, not putting the original back in the composer or saving a copy.

**→ 建议人工重点复核**

### 29. `q-technical_power_user-004` · test · easy/broad

**Query（逐字）:** I keep hitting error messages I do not understand in the web UI; I would like to select one and get a plain-language explanation in a side panel that I can keep questioning.

- persona: `technical_power_user` · seed: `pandarayc/dsh-eli5` · relevant 2 / ambiguous 1
- 约束条件: an error message in the web UI; select it; get a plain-language explanation; explanation lives in a side panel; keep questioning it

**Relevant repos**

- `QuinnKevin/dsh-concept-explainer` (expansion) · ✅ full — Judge reason: select text, get a streamed explanation in the right sidebar where follow-ups stay - the requested interaction.
- `pandarayc/dsh-eli5` (seed) · ✅ full — Usage lists quick follow-ups after the first answer (plainer, example, draw it, why says so); the validator ties selection, side panel and follow-ups together.

**Ambiguous repos**

- `Uzumaku13/DSH-side-chat-advisor` · 审计建议: keep_ambiguous — Side chat panel with threads and follow-ups, but nothing shows it explains a selected error message in plain language.

**Evidence**

- [dsh-eli5 — plain words > Usage] "after the first answer, quick follow-ups: plainer / example / draw it / why says so / in context"
  - source: https://cdn.jsdelivr.net/gh/pandarayc/dsh-eli5@HEAD/README.md

**Validator:** accepted — The intro and Two paths table describe selecting an error message, clicking the wheel action, a side panel and follow-ups kept inside that action.

### 30. `q-technical_power_user-005` · dev · hard/broad

**Query（逐字）:** Our long sessions get summarized by a model, and the summary quietly invents details that later answers treat as facts. I would rather drop the model from that rewrite step entirely.

- persona: `technical_power_user` · seed: `tingfeng-droid/dsh-compaction-vcc` · relevant 2 / ambiguous 0
- 约束条件: long sessions get summarized by a model; summaries invent details later treated as facts; drop the model from the rewrite step entirely

**Relevant repos**

- `dogbotowo-oss/dsh-long-memory` (expansion) · ✅ full — Judge reason: deterministic rule-based memory that never calls a model and keeps raw evidence across compaction, replacing model-written summaries.
- `tingfeng-droid/dsh-compaction-vcc` (seed) · ✅ full — Section argues LLM-summarization compaction manufactures hallucination and keeping original tokens avoids it; the validator confirms the model leaves the summarization step.

**Evidence**

- [dsh-compaction-vcc > Why keeping original tokens prevents hallucination] "**LLM-summarization compaction manufactures hallucination.** Ask a model to summarize history and it will fill in the details it cannot quite recall with plausible-sounding wording"
  - source: https://raw.githubusercontent.com/tingfeng-droid/dsh-compaction-vcc/HEAD/README.md

**Validator:** accepted — The README states the plugin removes the model from the summarization step and keeps original tokens; the cited section is its hallucination rationale.

### 31. `q-troubleshooting-001` · dev · medium/broad

**Query（逐字）:** I want to turn typed prompts into pictures and paste text to get spoken audio without leaving my chat window, and I'd rather every generated file stayed in a folder on my own disk instead of being shipped to some hosted service.

- persona: `troubleshooting` · seed: `vamyane/dsh-local-studio` · relevant 1 / ambiguous 1
- 约束条件: text prompts to images; pasted text to spoken audio; inside the chat window; generated files kept in a local folder; no hosted service

**Relevant repos**

- `vamyane/dsh-local-studio` (seed) · ✅ full — Requirements point ComfyUI at local http://127.0.0.1:8188 and say both local services are optional, keeping generation and outputs local.

**Ambiguous repos**

- `11zz-prog/dsh-delivery-box` · 审计建议: keep_ambiguous — Puts generated files in one local folder but offers no image or speech generation, so it matches only the storage constraint.

**Evidence**

- [dsh-local-studio > Requirements] "| ComfyUI | optional | default `http://127.0.0.1:8188` |"
  - source: https://raw.githack.com/vamyane/dsh-local-studio/HEAD/README.md
- [dsh-local-studio > Requirements] "Both services are optional: without them the panel still opens and tells you what to start."
  - source: https://raw.githack.com/vamyane/dsh-local-studio/HEAD/README.md

**Validator:** accepted — Local ComfyUI image generation and GPT-SoVITS speech with files kept on disk match the stated need, and no plugin name leaks.

### 32. `q-troubleshooting-002` · test · medium/broad

**Query（逐字）:** Opening the harness on my phone is painful: the buttons are tiny, the conversation doesn't use the screen, and nothing sits at the bottom for navigation. I'd like the interface to rearrange itself when the window gets narrow.

- persona: `troubleshooting` · seed: `Perederey/dsh-mobile-ui` · relevant 4 / ambiguous 0
- 约束条件: opening the harness on a phone should be usable, not painful; buttons are too small, so touch targets must grow; the conversation should use the full screen width; something should sit at the bottom for navigation; the interface should rearrange itself when the window gets narrow

**Relevant repos**

- `Perederey/dsh-mobile-ui` (seed) · ✅ full — Quoted: touch-friendly on phones/tablets via injected responsive CSS - larger touch targets, full-width conversation, bottom-safe padding - which covers the phone, touch-target, width and narrow-window asks.
- `donoteatme/dsh-local-link` (expansion) · ✅ full — Reason: Mobile View makes the stock Web UI phone-usable with drawer navigation and a narrow-screen layout (expansion reason only, no quoted README).
- `ericleoo/dsh-mobile` (expansion) · ✅ full — Reason: below 1024px it gives full-bleed chat, a sidebar drawer and full-screen sheets (expansion reason only).
- `lan450/dsh-mobile-ui` (expansion) · ✅ full — Reason: runs only at 820px and below with overflow containment, sidebar overlay and a safe-area composer (expansion reason only).

**Evidence**

- [dsh-mobile-ui] "Makes the DSH Web GUI touch-friendly on phones and tablets by:"
  - source: https://cdn.jsdelivr.net/gh/Perederey/dsh-mobile-ui@HEAD/README.md
- [dsh-mobile-ui] "- **Injecting responsive CSS** — larger touch targets, full-width conversation, bottom-safe padding"
  - source: https://cdn.jsdelivr.net/gh/Perederey/dsh-mobile-ui@HEAD/README.md

**Validator:** accepted — Responsive CSS, larger touch targets, full-width conversation and bottom padding match the mobile complaint.

### 33. `q-troubleshooting-003` · test · medium/broad

**Query（逐字）:** There's a maintenance chore I keep re-running by hand in an old conversation. I'd like it to fire later on a schedule, each attempt starting clean instead of inheriting that chat, and I want a record afterwards of what actually ran.

- persona: `troubleshooting` · seed: `titanwings/dsh-automation` · relevant 1 / ambiguous 1
- 约束条件: the chore should fire later on a schedule; each attempt starts clean instead of inheriting the old conversation; a record afterwards of what actually ran

**Relevant repos**

- `titanwings/dsh-automation` (seed) · ✅ full — Quoted: schedule plus permission boundary produce a fresh root Agent, a fresh Session and durable run history - one-to-one with the three asks.

**Ambiguous repos**

- `adithyanraj03/dsh-schedule-later` · 审计建议: not_relevant — Its own reason says it schedules a message into the same chat with no fresh session and no run history, so the clean-start and run-record requirements both fail.

**Evidence**

- [⏱️ dsh-automation > ✨ dsh-automation turns all three requirements into one workflow.] "**Self-contained task + schedule + permission boundary → fresh root Agent + fresh Session + durable run history**"
  - source: https://raw.githack.com/titanwings/dsh-automation/HEAD/README.md

**Validator:** accepted — Fresh root agent plus fresh session plus durable run history matches scheduled clean runs with a record.

**⚠️ Audit flags**
- **ambiguous_reconfirm** (medium) `adithyanraj03/dsh-schedule-later`: Left ambiguous, but its own reason says it posts into the same chat with no fresh session and no run history - the two requirements the query insists on.

**→ 建议人工重点复核**

### 34. `q-troubleshooting-004` · dev · easy/broad

**Query（逐字）:** Long generations leave me staring at a spinner. I'd like something small and playable to open in the corner and keep going even if I close it, against a couple of AI opponents.

- persona: `troubleshooting` · seed: `tongji-1/dsh-doudizhu` · relevant 1 / ambiguous 0
- 约束条件: something to play while long generations run; small, opens in the corner of the interface; keeps playing even if the window is closed; played against a couple of AI opponents

**Relevant repos**

- `tongji-1/dsh-doudizhu` (seed) · ✅ full — Quoted: floating-window Dou Dizhu while DSH is thinking, against two DeepSeek-reasoning opponents, and the hand carries on when the window is minimized or closed.

**Evidence**

- [dsh-doudizhu] "Play a hand of three-seat Dou Dizhu (斗地主) in a floating window while DeepSeek Harness is thinking — against two opponents that reason with DeepSeek."
  - source: https://raw.githack.com/tongji-1/dsh-doudizhu/HEAD/README.md
- [dsh-doudizhu] "active agent keeps running underneath it, and so does the card game: a hand carries on while the window is minimized or closed entirely."
  - source: https://raw.githack.com/tongji-1/dsh-doudizhu/HEAD/README.md

**Validator:** accepted — Floating window during generation, two AI opponents and surviving close are all in the intro evidence.

### 35. `q-troubleshooting-005` · test · medium/broad

**Query（逐字）:** When everything starts failing I can't tell whether I broke my prompts or the service is down. A small always-visible signal in the corner, plus a loud cue the moment the overall state flips, would settle it.

- persona: `troubleshooting` · seed: `realcloudblue/dsh-deepseek-status-monitor` · relevant 1 / ambiguous 0
- 约束条件: tell whether my own prompts broke or the service is down; a small always-visible status signal in the corner; a loud cue the moment the overall state flips

**Relevant repos**

- `realcloudblue/dsh-deepseek-status-monitor` (seed) · ⚠️ partial — Quoted pill gives seven service states with a colour-coded signal light, so the always-visible status half is met; the loud cue on a state flip is not in the quoted evidence.

**Evidence**

- [DeepSeek Status Monitor (dsh-deepseek-status-monitor) > Features] "- **Status pill**: Seven states at a glance — operational, degraded, partial outage, major outage, maintenance, unknown, and checking — each with a color-coded signal light."
  - source: https://cdn.jsdelivr.net/gh/realcloudblue/dsh-deepseek-status-monitor@HEAD/README.md

**Validator:** accepted — The status pill plus full-screen triple flash on state flip matches the always-visible signal and loud cue; no name leak.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `realcloudblue/dsh-deepseek-status-monitor`: Only the status-pill bullet is quoted; the 'loud cue the moment the overall state flips' is unsupported, and the validator leans on a 'full-screen triple flash' absent from the evidence.

**→ 建议人工重点复核**

### 36. `q-vague_requirement-001` · test · medium/broad

**Query（逐字）:** When I drag the window edge while I'm halfway through a long answer, everything shifts around and I lose the sentence I was reading. I'd like the text to just stay put.

- persona: `vague_requirement` · seed: `nnnanann/Deepseek-harness-freeze-content-on-window-resize` · relevant 1 / ambiguous 0
- 约束条件: text stays put while the window is resized; keeps the sentence being read in place

**Relevant repos**

- `nnnanann/Deepseek-harness-freeze-content-on-window-resize` (seed) · ✅ full — README intro says it stops the conversation you are reading from moving when the window is resized and keeps a reading-position anchor.

**Evidence**

- [Freeze content on window resize > Known limitations] "- **Browser zoom** (`Ctrl`+wheel) changes the font size, so text still re-flows; the   reading-position anchor is what pulls the reading line back in that case."
  - source: https://cdn.jsdelivr.net/gh/nnnanann/Deepseek-harness-freeze-content-on-window-resize@HEAD/README.md

**Validator:** accepted — The plugin freezes the reading position on window resize and the quoted limitation confirms the reading-position anchor; no name leaks.

### 37. `q-vague_requirement-002` · test · easy/broad

**Query（逐字）:** I'd like to see my inbox and reply to messages without switching to another tab or app while I'm in the middle of work.

- persona: `vague_requirement` · seed: `lucagiftzek/dsh-mail` · relevant 1 / ambiguous 1
- 约束条件: read the inbox without switching app or tab; reply without switching app or tab

**Relevant repos**

- `lucagiftzek/dsh-mail` (seed) · ✅ full — Sidebar Mail tab with a thread reading view and a composer with reply/forward; the quoted excerpt is Google/Microsoft OAuth setup instead.

**Ambiguous repos**

- `proteuscrypto/wapliss-for-deepseek` · 审计建议: keep_ambiguous — Linked WhatsApp device lets the agent read and send messages on request, but there is no inbox view or user-side reply composer.

**Evidence**

- [dsh-mail > Accounts > Google and Microsoft (OAuth2)] "There is no shared app: you create your own OAuth client once (free), paste"
  - source: https://raw.githubusercontent.com/lucagiftzek/dsh-mail/HEAD/README.md

**Validator:** accepted — The sidebar Mail tab with reading view and reply composer matches the inbox-without-switching need.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `lucagiftzek/dsh-mail`: Evidence quote is Google/Microsoft OAuth client setup; it never shows the sidebar inbox view or the reply composer the query asks for.

**→ 建议人工重点复核**

### 38. `q-vague_requirement-003` · test · medium/broad

**Query（逐字）:** The things I'm supposed to do are buried in group chats. I want something that goes through them and hands me a short list of what needs doing.

- persona: `vague_requirement` · seed: `OverDustD7/dsh-chat-digest` · relevant 1 / ambiguous 0
- 约束条件: scan group chats; extract what needs doing; return a short actionable list

**Relevant repos**

- `OverDustD7/dsh-chat-digest` (seed) · ✅ full — README hook says what you have to do is buried in group chats and the plugin keeps a panel of it; quick start reads chat exports.

**Evidence**

- [dsh-chat-digest > Quick start (a fresh install)] "Three steps, no pipeline required — the plugin has a **default data contract**: put chat exports in"
  - source: https://cdn.jsdelivr.net/gh/OverDustD7/dsh-chat-digest@HEAD/README.md

**Validator:** accepted — The README's core promise is reading chat exports and extracting what the user must do into a panel.

**⚠️ Audit flags**
- **synthetic_bias** (medium) `OverDustD7/dsh-chat-digest`: Query reuses the README hook almost verbatim ('buried in group chats' / 'what you have to do'), so discovery reads as a known-item search.

**→ 建议人工重点复核**

### 39. `q-vague_requirement-004` · dev · medium/broad

**Query（逐字）:** I need a separate place to chat about sensitive stuff where it won't drag in my other conversations or my project notes.

- persona: `vague_requirement` · seed: `Doub1eS/dsh-Private-Browsing` · relevant 1 / ambiguous 0
- 约束条件: separate space for sensitive chats; does not pull in other conversations; does not pull in project notes

**Relevant repos**

- `Doub1eS/dsh-Private-Browsing` (seed) · ✅ full — Privacy behavior says it does not read DSH Sessions, workspace instructions, memory services, or other private-conversation journals when generating a reply.

**Evidence**

- [DSH Private Browsing > Privacy behavior] "- The plugin does not read DSH Sessions, workspace instructions, memory services, or other private-conversation journals when generating a reply."
  - source: https://raw.githubusercontent.com/Doub1eS/dsh-Private-Browsing/HEAD/README.md

**Validator:** accepted — Privacy behavior says it does not read other sessions, workspace instructions or memory services, which is the separation asked for.

### 40. `q-vague_requirement-005` · dev · medium/broad

**Query（逐字）:** I'm putting together a literature review and I need help finding real papers and checking my citations instead of inventing sources.

- persona: `vague_requirement` · seed: `userInner/dsh-academic-research` · relevant 4 / ambiguous 1
- 约束条件: find real papers; check my citations; avoid invented sources

**Relevant repos**

- `Flan246/dsh-research-writing` (expansion) · ✅ full — Label reason: Crossref/OpenAlex literature search with citation formatting and a citation audit.
- `literaf/dsh-ai4scholar` (expansion) · ✅ full — Label reason: searches Google Scholar, Semantic Scholar, PubMed and arXiv so citations point at real papers.
- `raktim-mondol/academic-harness` (expansion) · ✅ full — Label reason: literature search, paper retrieval, citation tools and claim checking against stored quotations.
- `userInner/dsh-academic-research` (seed) · ✅ full — Feature line lists evidence-aware literature review and citation checking, i.e. real sources rather than invented ones.

**Ambiguous repos**

- `wxxb789/dsh-raven-research` · 审计建议: keep_ambiguous — Research task runner with source allow/block controls; academic paper search and citation checking are not shown.

**Evidence**

- [`@onpeople/dsh-academic-research`] "- evidence-aware bilingual literature review, academic writing, citation checking, and reviewer-response guidance;"
  - source: https://raw.githack.com/userInner/dsh-academic-research/HEAD/README.md

**Validator:** accepted — The feature line lists literature review and citation checking with evidence-aware integrity rules against fabricated sources.

### 41. `q-web_profile-001` · dev · medium/broad

**Query（逐字）:** I keep the browser GUI open for hours on an OLED laptop and the static panels and bright text worry me; I want the interface to dim and shift itself during long sessions.

- persona: `web_profile` · seed: `domparent/OLEDCare` · relevant 1 / ambiguous 1
- 约束条件: browser GUI open for hours on an OLED laptop; interface dims itself during long sessions; interface shifts itself during long sessions

**Relevant repos**

- `domparent/OLEDCare` (seed) · ✅ full — Presets/rungs give black surfaces, gamma-aware dimming, idle deep-dim plus nap and a ~12 h hue-rotation cycle — the automatic dim/shift behaviour asked for.

**Ambiguous repos**

- `scsmash3r/dsh-ui-colors` · 审计建议: not_relevant — Palette/theme picker with an OLED-friendly 'Cyan OLED' preset, but no idle dimming or automatic hue shifting, i.e. none of the session-long behaviour the query describes.

**Evidence**

- [OLEDCare > Settings] "Three presets — **Off**, **Balanced** (default: black surfaces, 85% text, nap at 10 min), **Maximum** (70% text, deep dim at 3 min, nap at 5 min) — plus a Custom state that appears when you tweak any field:"
  - source: https://raw.githubusercontent.com/domparent/OLEDCare/HEAD/README.md

**Validator:** accepted — Presets and settings cover pure-black surfaces, gamma-aware dimming, idle ladder and hue rotation for long OLED sessions.

**⚠️ Audit flags**
- **ambiguous_reconfirm** (low) `scsmash3r/dsh-ui-colors`: Static palette plugin with an OLED-friendly preset but no automatic dim or hue shift; the ambiguous label should resolve to not relevant.

**→ 建议人工重点复核**

### 42. `q-web_profile-002` · dev · medium/broad

**Query（逐字）:** Re-finding one phrase in a very long transcript is painful — the browser's own find box jumps my page around, so I'd like searching that leaves the layout alone.

- persona: `web_profile` · seed: `Johnson-lab1111/dsh-ctrlf` · relevant 3 / ambiguous 0
- 约束条件: find a phrase in a long transcript; search without moving the page/layout

**Relevant repos**

- `Johnson-lab1111/dsh-ctrlf` (seed) · ✅ full — Quote: no `<mark>` wrapping or node cloning; matches paint via the CSS Custom Highlight API, so nothing reflows and the page does not jump.
- `iamwaller/dsh-find` (expansion) · ✅ full — Searches the complete session history and paints hits with the CSS Custom Highlight API, so matches appear without mutating the transcript; only a chosen result scrolls.
- `minhaoli/dsh-session-search` (expansion) · ✅ full — In-app find bar over the transcript that highlights via the CSS Custom Highlight API instead of a wrapped `<mark>`, leaving the rendered transcript untouched.

**Evidence**

- [DSH CtrlF > Why it feels different from a browser find] "**Does not touch the DOM.** No `<mark>` wrapping, no node cloning. Matches are"
  - source: https://raw.githubusercontent.com/Johnson-lab1111/dsh-ctrlf/HEAD/README.md

**Validator:** accepted — README explains the finder never touches the DOM (no mark wrapping or cloning), which is why the layout stays put.

### 43. `q-web_profile-003` · dev · easy/broad

**Query（逐字）:** Every new chat starts from zero and I have to re-explain who I am and what's in flight; I want each session to open already knowing my current context.

- persona: `web_profile` · seed: `DiaryOfUranus/dsh-second-brain` · relevant 2 / ambiguous 3
- 约束条件: a fresh session must not start from zero; each session opens already knowing identity and current work

**Relevant repos**

- `DiaryOfUranus/dsh-second-brain` (seed) · ✅ full — Injects a memory block through `systemPrompt.context` into every new session, matching the starts-from-zero complaint.
- `plur-ai/dsh-plugin` (expansion) · ✅ full — Registers a system-prompt memory section that DSH re-renders every session, so new sessions start knowing prior corrections and context.

**Ambiguous repos**

- `398894496-arch/KRouter` · 审计建议: keep_ambiguous — Local Markdown memory recalled by a per-message prompt hook (on mention) rather than standing context injected at session start.
- `MountBatten718/dsh-session-handoff` · 审计建议: keep_ambiguous — Writes a handoff doc and injects it as the first message of one clean new session at a threshold; not standing context for every new chat.
- `sleep123937/dsh-assist-chat` · 审计建议: keep_ambiguous — A side chat forks the current thread and knows its context, but that is per-thread rather than persistent identity across new sessions.

**Evidence**

- [dsh-second-brain] "The goal is simple: a fresh conversation should not start from zero. It should already know"
  - source: https://raw.githubusercontent.com/DiaryOfUranus/dsh-second-brain/HEAD/README.md

**Validator:** accepted — Opening section targets exactly the fresh-session-starts-from-zero problem via injected current context.

### 44. `q-web_profile-004` · test · medium/broad

**Query（逐字）:** My conversations run for hundreds of turns and the same reasoning text keeps getting re-sent, so I pay for it twice — I want old thinking dropped from context but still recoverable.

- persona: `web_profile` · seed: `miao-pa-si-wutao/dsh-think-strip` · relevant 1 / ambiguous 2
- 约束条件: stop re-sending old reasoning in context; keep the dropped reasoning recoverable

**Relevant repos**

- `miao-pa-si-wutao/dsh-think-strip` (seed) · ✅ full — Quote strips historical reasoning blocks and oversized tool outputs from context; originals are archived per timestamp with a searchable index.jsonl, so they stay recoverable.

**Ambiguous repos**

- `William20100221/dsh-clear-conversation` · 审计建议: keep_ambiguous — Drops earlier turns from the model request while keeping them in the transcript: recoverable, but all-or-nothing rather than reasoning-only.
- `idianzi/dsh-context-handoff` · 审计建议: keep_ambiguous — Avoids re-sending old history by starting a new session from a handoff doc; a wholesale session switch, not selective reasoning stripping.

**Evidence**

- [dsh-think-strip] "This plugin strips historical **reasoning blocks** and **oversized tool outputs** out of the model's context."
  - source: https://cdn.jsdelivr.net/gh/miao-pa-si-wutao/dsh-think-strip@HEAD/README.md

**Validator:** accepted — README strips historical reasoning blocks from context while archiving originals to disk with an index, matching drop-but-recoverable.

### 45. `q-web_profile-005` · test · easy/broad

**Query（逐字）:** I want my browser chat to read like an old green-screen terminal, with scanlines and a blinking prompt line under the composer.

- persona: `web_profile` · seed: `victorcastro55/dsh-matrix-terminal` · relevant 2 / ambiguous 0
- 约束条件: old green-screen terminal look; scanlines; blinking prompt line under the composer

**Relevant repos**

- `blyatman996/Deepseek-Harness-GlassTTY` (expansion) · ✅ full — Full-screen 1970s glass-teletype CRT with phosphor-green palettes, crawling scanlines and a blinking phosphor prompt; the composer is replaced by an on-demand bottom input line.
- `victorcastro55/dsh-matrix-terminal` (seed) · ✅ full — Seed README: phosphor-green terminal skin with a body::after scanline overlay and a blinking prompt line in the `conversation.composer.dock` slot under the composer.

**Evidence**

- [dsh-matrix-terminal > Requirements] "- Dark only, deliberately. A terminal has one look."
  - source: https://raw.githack.com/victorcastro55/dsh-matrix-terminal/HEAD/README.md

**Validator:** accepted — README specifies a scanline overlay and a blinking prompt line docked under the composer, exactly the requested look.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `victorcastro55/dsh-matrix-terminal`: The only quoted line is 'Dark only, deliberately'; neither the scanline overlay nor the blinking prompt line the query asks for appears in the evidence, though the README documents both.

### 46. `q-windows_desktop-001` · dev · medium/broad

**Query（逐字）:** I keep screen recordings and voice memos in my project folder and want to play them inside the app's side panel with a working seek bar, instead of launching a separate media player.

- persona: `windows_desktop` · seed: `DonGeeo87/cg-media-viewer` · relevant 3 / ambiguous 2
- 约束条件: screen recordings and voice memos (video + audio); play inside the app's side panel; working seek bar; no separate media player

**Relevant repos**

- `439436269-ctrl/dsh-media-preview` (expansion) · ✅ full — Expansion reason: video and audio previews in the right panel over a Range-aware host route, so recordings and voice memos both play and seek in place.
- `439436269-ctrl/dsh-preview-media` (expansion) · ✅ full — Expansion reason: canonical package of the same in-panel video and audio preview with HTTP Range seeking.
- `DonGeeo87/cg-media-viewer` (seed) · ✅ full — Registers video and audio viewers in the right sidebar; real seek when the dsh-media-web-preview route answers Range on api/media, with an honest no-seek fallback when it does not.

**Ambiguous repos**

- `LiFenrir/dsh-video-preview` · 审计建议: keep_ambiguous — In-panel video with Range seeking, but video only, so voice memos are uncovered.
- `XIANGDEEN/dsh-sidebar-video-player` · 审计建议: keep_ambiguous — Sidebar video player with seek and folder playlist, but no audio playback for voice memos.

**Evidence**

- [cg-media-viewer > Requirements] "For ranged seeking, a route that answers `Range` on `api/media`: that is"
  - source: https://raw.githubusercontent.com/DonGeeo87/cg-media-viewer/HEAD/README.md
- [cg-media-viewer > Known limits] "No subtitle tracks, playlists or playback rate: it is the browser's player."
  - source: https://raw.githubusercontent.com/DonGeeo87/cg-media-viewer/HEAD/README.md

**Validator:** accepted — Sidebar playback with Range-based seeking matches the README Requirements and Known limits, and the plugin is not named.

### 47. `q-windows_desktop-002` · dev · easy/broad

**Query（逐字）:** After renaming a method in a large repo, which files and call sites actually break?

- persona: `windows_desktop` · seed: `Locael123/dsh-code-impact` · relevant 4 / ambiguous 0
- 约束条件: after renaming a method; large repo; identify which files and call sites break

**Relevant repos**

- `CC19990113/dsh-plugin-codegraph` (expansion) · ✅ full — Expansion reason: declaration and call-edge graph with unresolved call-site accounting, which answers which callers break after a rename.
- `JohnXu22786/codegraph` (expansion) · ✅ full — Expansion reason: callers/callees and dependency graph over a parsed codebase, pitched as risk screening before making changes.
- `Locael123/dsh-code-impact` (seed) · ✅ full — Seed evidence: symbol index, reference graph and inheritance model answer 'what did this edit touch?' for a rename in a large repo.
- `huuthuan-nguyen/dsh-knowcode` (expansion) · ✅ full — Expansion reason: blast-radius traversal lists affected files and tests and is meant to run before renaming a method.

**Evidence**

- [dsh-code-impact] "a symbol index, a reference graph, and an inheritance model that answer "what did this edit touch?" instead of "grep the repo and re-run everything""
  - source: https://raw.githubusercontent.com/Locael123/dsh-code-impact/HEAD/README.md

**Validator:** accepted — The opening description of a symbol index and reference graph answering post-edit impact matches the rename question.

### 48. `q-windows_desktop-003` · dev · medium/broad

**Query（逐字）:** Halfway through a delegated task the helper agent runs out of output tokens and just stops. I'd rather it pick the same conversation back up once automatically than restart it by hand.

- persona: `windows_desktop` · seed: `quaner1234-cmd/dsh-subagent-watchdog` · relevant 1 / ambiguous 1
- 约束条件: delegated/helper subagent; runs out of output tokens (max-tokens); auto-continue the same conversation; only once, no restart loop

**Relevant repos**

- `quaner1234-cmd/dsh-subagent-watchdog` (seed) · ✅ full — README continues the same durable child conversation once after a max-tokens turn/end ('at most once', keyed on durable session id); the quoted Why line is the motivation, not the fix.

**Ambiguous repos**

- `AndrasSama/dsh-omp-advisor` · 审计建议: keep_ambiguous — Auto-continues a failed turn with a continue-from-where-you-left-off message, but keyed on turn errors rather than max-tokens and not subagent-scoped.

**Evidence**

- [dsh-subagent-watchdog > Why] "the runtime ends the turn with `stopReason: 'max-tokens'`, reports the failure to the delegating agent, and stops"
  - source: https://cdn.jsdelivr.net/gh/quaner1234-cmd/dsh-subagent-watchdog@HEAD/README.md

**Validator:** accepted — README states Watchdog continues the same child conversation exactly once after max-tokens; confirmed in What it does.

### 49. `q-windows_desktop-004` · dev · easy/broad

**Query（逐字）:** My harness window looks grey all day - can a rotating landscape photo sit behind the interface without me swapping themes?

- persona: `windows_desktop` · seed: `imcp-pro/dsh-client-background` · relevant 3 / ambiguous 2
- 约束条件: rotating landscape photo background; behind the harness interface; without swapping themes

**Relevant repos**

- `DevTarlow/dsh-background-swapper` (expansion) · ✅ full — Expansion reason: puts a user photo behind the whole interface with opacity, tint and blur, without changing theme.
- `IRdotAI/dsh-studio` (expansion) · ✅ full — Expansion reason: ships wallpapers with daily and slideshow rotation behind the interface.
- `imcp-pro/dsh-client-background` (seed) · ✅ full — Seed evidence: 100 curated wallpapers rotate on a configurable interval, and the effect adapts to the active theme rather than replacing it.

**Ambiguous repos**

- `Galaxy-VN/dsh-pixel-themes` · 审计建议: keep_ambiguous — Animated ASCII wallpaper behind the interface, but shipped as a theme pack rather than rotating photographic wallpaper.
- `ruegg114514/dsh-colorlab` · 审计建议: keep_ambiguous — Can show a chosen photo behind glass panels but supplies no rotating landscape set and is itself a theme.

**Evidence**

- [@imcp-pro/dsh-client-background > Features] "**100 curated wallpapers** rotate on a configurable interval."
  - source: https://raw.githubusercontent.com/imcp-pro/dsh-client-background/HEAD/README.md

**Validator:** accepted — Features says 100 curated wallpapers rotate on a configurable interval, matching the background need without naming the plugin.

### 50. `q-windows_desktop-005` · test · medium/broad

**Query（逐字）:** I want to jump back to a prompt from twenty turns ago, fix the wording, and let the agent answer again, with the files from that point restored too.

- persona: `windows_desktop` · seed: `daha1216/dsh-retrace` · relevant 2 / ambiguous 1
- 约束条件: jump back to a prompt about twenty turns ago; edit its wording; let the agent answer again; restore the files from that point

**Relevant repos**

- `Tinger-X/dsh-session-enhance` (expansion) · ⚠️ partial — Edit a past message, re-answer and branch work, but file restoration is only on the Roadmap ('Conversation rollback that rewinds files changed mid-turn'), so the files-restored requirement is unimplemented.
- `daha1216/dsh-retrace` (seed) · ✅ full — Seed evidence: edit a past user message and re-answer, plus artifact rollback of conversation, files, or both with a dry-run preview.

**Ambiguous repos**

- `Demo-0416/deepseek-harness-tui` · 审计建议: keep_ambiguous — Rewind returns to an earlier prompt and can fork, but editing the wording and restoring files from that point are not evidenced.

**Evidence**

- [🧭 dsh-retrace > ✨ Features] "edit a past user message in place and re-answer, with a collapsible"
  - source: https://raw.githubusercontent.com/daha1216/dsh-retrace/HEAD/README.md
- [🧭 dsh-retrace > ✨ Features] "**↩️ Artifact rollback** — conversation only, files only, or both, with a dry-run preview;"
  - source: https://raw.githubusercontent.com/daha1216/dsh-retrace/HEAD/README.md

**Validator:** accepted — Features lists editing a past user message and re-answering plus artifact rollback of conversation and files.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (medium) `Tinger-X/dsh-session-enhance`: Labeled relevant for edit-and-regenerate, but the query also requires restoring files from that point; the README lists file rollback only under Roadmap, so one explicit requirement is unimplemented.

**→ 建议人工重点复核**

---

## plugin_discovery / technical_capability — 50 queries

### 1. `q-advanced_dsh_user-006` · test · hard/specific

**Query（逐字）:** I want an agent to start a session with a small core tool set and pull the rest in only after it searches for them, so the first request is not carrying dozens of JSON tool schemas.

- persona: `advanced_dsh_user` · seed: `Anionex/dsh-tool-search` · relevant 5 / ambiguous 0
- 约束条件: start with a small core tool set; load the rest only after a search; avoid dozens of JSON schemas on the first request

**Relevant repos**

- `Anionex/dsh-tool-search` (seed) · ✅ full — Keeps the real DSH registry intact while a new agent initially sees the maintained core set plus tool_search.
- `LuminariSoftwares/tool-guardian` (expansion) · ✅ full — Tool router fetches a schema only when the model asks, cutting per-request schema tokens from about 20k to about 1k.
- `imaused/dsh-mcp-bridge` (expansion) · ✅ full — MCP-scoped lazy loading: one bootstrap schema instead of twelve MCP tool schemas, activated per agent and unloaded after use.
- `swimmwatch/dsh-tool-search` (expansion) · ✅ full — Small configurable always-on set; tool_search discovers the rest and tool_unload drops unused ones.
- `vibeinging/dsh-tool-search` (expansion) · ✅ full — Search-selected tool expansion with a per-agent selection restored before the first request, keeping the visible surface small.

**Evidence**

- [dsh-tool-search] "`dsh-tool-search` keeps the real DSH tool registry intact while reducing the model-visible tool surface. A new Agent initially sees the maintained core tool set plus `tool_search`."
  - source: https://raw.githubusercontent.com/Anionex/dsh-tool-search/HEAD/README.md

**Validator:** accepted — Core tool set plus tool_search on demand is exactly the described reduction of model-visible tool schemas.

### 2. `q-advanced_dsh_user-007` · test · hard/specific

**Query（逐字）:** I need an agent preset whose very first request exposes only a persistent bash plus the editor tool, then unlocks the normal Standard tool catalog from the second request onward.

- persona: `advanced_dsh_user` · seed: `ruby1304/dsh-preset-anchored-standard` · relevant 4 / ambiguous 0
- 约束条件: agent preset; first request exposes only persistent bash plus str_replace_editor; full Standard catalog from the second request

**Relevant repos**

- `GY-Bai/dsh-anchored-subagent` (expansion) · ✅ full — Reason: every session and subagent starts on the Minimal bash plus str_replace_editor pair, then gets the full tool catalog.
- `Jungod1121/dsh-anchored-standard` (expansion) · ✅ full — Ships the Anchored Standard preset that anchors request one and then unlocks the normal Standard catalog.
- `lzt02276551/dsh-liangshen` (expansion) · ✅ full — Anchors request one on bash plus str_replace_editor and unlocks the full assembled catalog after the first durable tool call, so request two sees it.
- `ruby1304/dsh-preset-anchored-standard` (seed) · ✅ full — Evidence: first request anchored on persistent bash plus str_replace_editor; full Standard catalog from request #2.

**Evidence**

- [dsh-preset-anchored-standard] "that anchors a session's **first request** on the official Minimal preset's real tool pair — persistent `bash` + `str_replace_editor`"
  - source: https://cdn.jsdelivr.net/gh/ruby1304/dsh-preset-anchored-standard@HEAD/README.md
- [dsh-preset-anchored-standard] "exposes the **full Standard catalog** from request #2 on."
  - source: https://cdn.jsdelivr.net/gh/ruby1304/dsh-preset-anchored-standard@HEAD/README.md

**Validator:** accepted — First request anchored on persistent bash + str_replace_editor, then the full Standard catalog from request two, matches.

### 3. `q-advanced_dsh_user-008` · test · medium/specific

**Query（逐字）:** Can I get one settings surface that enumerates every live plugin's Config leaves in a single searchable list, where the live-tunable values apply on the spot without reloading that plugin?

- persona: `advanced_dsh_user` · seed: `genius-alray/dsh-advanced-settings` · relevant 1 / ambiguous 1
- 约束条件: one settings surface; enumerate every live plugin's Config leaves; single searchable list; live-tunable values apply without reloading the plugin

**Relevant repos**

- `genius-alray/dsh-advanced-settings` (seed) · ✅ full — Quoted line confirms volatile fields save via ctx.settings.mutate with no plugin reload; the README page is one row per Config leaf with a search box.

**Ambiguous repos**

- `fan56/dsh-tui-pi` · 审计建议: keep_ambiguous — Searchable TUI settings browser with per-field live values, but only some fields hot-apply and it is unclear it covers every plugin's Config leaves.

**Evidence**

- [dsh-advanced-settings > Features] "**Volatile fields save immediately** through `ctx.settings.mutate` (revision-guarded, no plugin reload)."
  - source: https://raw.githubusercontent.com/genius-alray/dsh-advanced-settings/HEAD/README.md

**Validator:** accepted — Searchable per-Config-leaf settings page with live-tunable values saved without a plugin reload matches the request.

### 4. `q-advanced_dsh_user-009` · dev · hard/specific

**Query（逐字）:** I want to register my own right-sidebar tab type through `ctx.sidebarRightTabs` and the keyed `sidebar.right.pane.tab` seat, and keep the iframe inside it alive when I switch to another tab and back.

- persona: `advanced_dsh_user` · seed: `chendefine/dsh-sidebar-vscode` · relevant 7 / ambiguous 0
- 约束条件: register a right-sidebar tab type via ctx.sidebarRightTabs; body in the keyed sidebar.right.pane.tab seat; iframe survives switching to another tab and back

**Relevant repos**

- `ApeInCodeMountain/llm-wiki-sidebar` (expansion) · ⚠️ partial — Reason shows ctx.sidebarRightTabs registration and the keyed seat, but the tab renders markdown, not a persistent iframe.
- `SyaJask/dsh-2sidebar` (expansion) · ⚠️ partial — Registers a tab type and the keyed seats; its README keeps tree state only while the tab is mounted, so nothing survives a tab switch.
- `Wilyte/dsh-codegraph-search` (expansion) · ⚠️ partial — Registration and keyed seat are shown; no evidence of an iframe kept alive across sibling tabs.
- `chendefine/dsh-sidebar-vscode` (seed) · ✅ full — Seed README documents a persistent host under document.body, so switching to a sibling tab and back is free; the quote only shows the two-stage registration.
- `ice-ai-lab/dsh-plugin-pi-ui` (expansion) · ⚠️ partial — Takes over the files kind via ctx.sidebarRightTabs and supplies the keyed body; iframe persistence is not shown.
- `jimorsm/dsh-browser-view` (expansion) · ⚠️ partial — Registers a tab and renders live browser content into the keyed seat, but tab-switch persistence is not stated.
- `wyzh0117/dsh-notebook` (expansion) · ⚠️ partial — Same two-phase registration shown; no evidence the iframe survives a tab switch.

**Evidence**

- [dsh-sidebar-vscode > Features] "two stages: the static definition into `ctx.sidebarRightTabs` — guide-page entry box included — and the body into the keyed `sidebar.right.pane.tab` seat)"
  - source: https://raw.githubusercontent.com/chendefine/dsh-sidebar-vscode/HEAD/README.md

**Validator:** accepted — Documents the two-stage ctx.sidebarRightTabs registration and the persistent iframe that survives sibling-tab switches.

**⚠️ Audit flags**
- **evaluation_dependency** (high) `ApeInCodeMountain/llm-wiki-sidebar`: Six expansions match the exact ctx.sidebarRightTabs / sidebar.right.pane.tab tokens; their reasons show tab registration only, not the iframe surviving a tab switch.

**→ 建议人工重点复核**

### 5. `q-advanced_dsh_user-010` · dev · hard/specific

**Query（逐字）:** Automatic compaction fires at a token threshold the preset derives from the context window; I need to move that trigger, but a profile patch aimed at the host's compaction row seems to be ignored.

- persona: `advanced_dsh_user` · seed: `CodeMody/dsh-compaction-tunable` · relevant 5 / ambiguous 1
- 约束条件: compaction trigger derived from the context window; move the trigger; host compaction-row patch is ignored

**Relevant repos**

- `CodeMody/dsh-compaction-tunable` (seed) · ✅ full — Evidence explains the id: compaction-basic host row is disabled and not the preset-owned engine, which is the thing to tune.
- `Senguk520/dsh-multitask` (expansion) · ✅ full — Reason: compaction lives in an isolate unreachable by a host patch and exposes budget and trigger as a configurable card.
- `kuanfu0430/dsh-compaction-tune` (expansion) · ✅ full — Percent or token threshold with an explicit compactIfNeeded call below the 80% cap, directly moving when compaction fires.
- `snailium/dsh-command-context-trim` (expansion) · ✅ full — Explains thresholdTokens and headroomTokens and the preset isolate; /context-tune lands a tuned preset.
- `snylonue/dsh-context-policy` (expansion) · ✅ full — Documents the profile patch on the real percentage-compaction entry with thresholdRatio and headroomTokens.

**Ambiguous repos**

- `JoblessJoe/smart-compaction` · 审计建议: keep_ambiguous — Replaces the threshold trigger with model-initiated compact_now and context_status; it changes who decides rather than retuning the threshold value.

**Evidence**

- [Auto-compaction trigger > Why the YAML override did not work] "A profile patch that targets `id: compaction-basic` edits that disabled host row, not the preset-owned engine."
  - source: https://raw.githubusercontent.com/CodeMody/dsh-compaction-tunable/HEAD/README.md

**Validator:** accepted — Explains the preset-derived compaction trigger and why patching the host compaction-basic row does nothing.

### 6. `q-beginner-006` · dev · medium/specific

**Query（逐字）:** Is there a way for the agent to pop up a form, ask me for an API token, and use it later without the token ever showing up in the conversation or the model's context?

- persona: `beginner` · seed: `SiyuQian/dsh-secrets` · relevant 1 / ambiguous 0
- 约束条件: agent pops up a form to request an API token; token usable later; token never appears in the conversation or model context

**Relevant repos**

- `SiyuQian/dsh-secrets` (seed) · ✅ full — Secure form for API keys, passwords and tokens, with values never reaching the model; later use is the plugin's premise.

**Evidence**

- [(preamble)] "lets the agent ask you for API keys, passwords, and tokens through a secure form, without the values ever reaching the model"
  - source: https://cdn.jsdelivr.net/gh/SiyuQian/dsh-secrets@HEAD/README.md

**Validator:** accepted — Secure form for API tokens that never reach the model matches the request.

### 7. `q-beginner-007` · test · hard/specific

**Query（逐字）:** I already have the Codex command-line tool installed. Can the assistant read how much plan quota is left and hand a really hard task over to it with the right model?

- persona: `beginner` · seed: `AK-blank/dsh-codex-bridge` · relevant 1 / ambiguous 2
- 约束条件: Codex CLI already installed; read how much plan quota is left; hand a hard task to Codex with the right model

**Relevant repos**

- `AK-blank/dsh-codex-bridge` (seed) · ✅ full — Usage says check the Codex quota, then delegate a hard problem to Codex with the right model and effort.

**Ambiguous repos**

- `598934321/dsh-quota-pill` · 审计建议: keep_ambiguous — Shows Codex subscription quota in a pill but has no task-delegation capability.
- `Paprikas/dsh-usage-meter` · 审计建议: keep_ambiguous — Reads Codex plan windows and reset times but only displays them; it cannot hand a task over.

**Evidence**

- [dsh-codex-bridge > Usage] "Check the Codex quota, then delegate this hard problem to Codex with the right model and effort."
  - source: https://raw.githubusercontent.com/AK-blank/dsh-codex-bridge/HEAD/README.md

**Validator:** accepted — Usage covers reading Codex quota and delegating a hard task with the right model and effort.

### 8. `q-beginner-008` · test · medium/broad

**Query（逐字）:** Can a tool drive the Chrome window I'm already signed into — my cookies and extensions included — instead of opening a separate browser with remote debugging turned on?

- persona: `beginner` · seed: `bpc-oss/chrome-faithful` · relevant 4 / ambiguous 1
- 约束条件: drive the Chrome already signed in; cookies and extensions included; not a separate browser with remote debugging

**Relevant repos**

- `Castor6/BrowserRig` (expansion) · ✅ full — Runs Playwright against the existing Chromium profile, including logged-in sessions and installed extensions.
- `DeveloperYe/dsh-doyourweb-remote` (expansion) · ✅ full — Controls the existing, logged-in Chrome and Edge tabs from DSH instead of launching a separate browser.
- `bpc-oss/chrome-faithful` (seed) · ✅ full — Drives the Chrome that already holds logins, extensions and history.
- `dougen/dsh-cdp` (expansion) · ✅ full — Drives the in-use Chromium with logins, cookies and extensions left in place.

**Ambiguous repos**

- `wjh-ux/dsh-wechat-media` · 审计建议: keep_ambiguous — Its extension mode reaches the real Chrome, but that is a side module of a WeChat bridge rather than a browser-driving tool.

**Evidence**

- [Chrome Faithful] "AI agents drive the Chrome that already holds your logins, extensions, and history."
  - source: https://raw.githubusercontent.com/bpc-oss/chrome-faithful/HEAD/README.md

**Validator:** accepted — Drives the already-signed-in Chrome with logins and extensions instead of a separate debug browser.

### 9. `q-beginner-009` · dev · easy/specific

**Query（逐字）:** Someone told me I can use free OpenCode Zen models inside the harness with no API key and no extra background process. Does that just appear in the normal model picker?

- persona: `beginner` · seed: `1624318455/dsh-plugin-adapter` · relevant 7 / ambiguous 0
- 约束条件: free OpenCode Zen models; no API key; no extra background process; appears in the normal model picker

**Relevant repos**

- `1624318455/dsh-plugin-adapter` (seed) · ✅ full — Headline promises free OpenCode Zen models natively in DSH with no key, registration or extra process; the README elsewhere shows the zen-free provider in the picker.
- `FishBottle7/opencode2dsh` (expansion) · ✅ full — Native LlmAdapter streams the Zen free lane into the model picker with no key or extra process.
- `JackGuo0310/opencode2dsh` (expansion) · ✅ full — Same native adapter: free Zen models appear as a regular provider in the picker with no API key.
- `artorias-zj/dsh-opencode-free-model` (expansion) · ✅ full — Host plugin adds the Zen free lane to the model picker with no key, decoding all three wire protocols.
- `ddldxiacan/dsh-freetap` (expansion) · ✅ full — Registers the anonymous Zen lane as a normal DSH provider with no key or registration.
- `randomix777/dsh-opencode-zen` (expansion) · ✅ full — Uses Zen's shared anonymous free quota (no key required) and stores an optional key through the Models page.
- `x5427876/dsh-opencode-free` (expansion) · ✅ full — Adds free Zen models to the picker with anonymous access by default and no separate server.

**Evidence**

- [(preamble)] "**Free OpenCode Zen models, natively inside DSH (DeepSeek Harness).**  No API key. No registration. No extra process."
  - source: https://raw.githubusercontent.com/1624318455/dsh-plugin-adapter/HEAD/README.md

**Validator:** accepted — Free OpenCode Zen models with no key, registration or extra process, surfaced inside DSH, matches the need.

### 10. `q-beginner-010` · dev · hard/specific

**Query（逐字）:** What happens to the agent loop when every search API key is rate-limited or out of monthly quota? Is there a setup that rotates a pool of credentials and still answers without a key?

- persona: `beginner` · seed: `frederico-kluser/dsh-tavily-resilient-search` · relevant 2 / ambiguous 2
- 约束条件: all search keys rate-limited or out of monthly quota; rotate a pool of credentials; still answer without a key

**Relevant repos**

- `DDDMUC/dsh-free-search` (expansion) · ✅ full — Rotates multiple keys per engine and falls back to keyless free engines, so search keeps answering under 401/402/429.
- `frederico-kluser/dsh-tavily-resilient-search` (seed) · ✅ full — Quoted evidence (Portuguese) describes atomic credential-pool rotation plus keyless contingency when keys hit rate limits, monthly quota or revocation.

**Ambiguous repos**

- `JaMoLpE88/dsh-free-websearch` · 审计建议: keep_ambiguous — Five keyless lanes with failover and cooldowns cover the no-key path but never rotate credentials.
- `drscrewdriver/dsh-union-search` · 审计建议: keep_ambiguous — Fails over across keyless free engines with per-engine cooldowns but offers no credential-pool rotation.

**Evidence**

- [dsh-tavily-resilient-search] "**rotação atómica e resiliente de um agrupamento de credenciais** e contingência *keyless* — sem quebrar o `agent loop` quando as chaves atingem limites de taxa (429), esgotam a cota mensal (432/433) ou são revogadas (401)."
  - source: https://raw.githubusercontent.com/frederico-kluser/dsh-tavily-resilient-search/HEAD/README.md

**Validator:** accepted — Key-pool rotation plus keyless fallback when keys hit rate or quota limits matches the question.

**⚠️ Audit flags**
- **language_sampling_bias** (low) `frederico-kluser/dsh-tavily-resilient-search`: Seed README and its only quoted evidence are Portuguese while the query is English; auto-signals report seed_cjk_ratio 0.0, so the CJK-only check cannot see the mismatch.

**→ 建议人工重点复核**

### 11. `q-devops_infra-006` · test · medium/specific

**Query（逐字）:** In code mode a program fans out to a dozen tools and the model only ever sees the final return value. I need every sub-dispatch recorded at both dispatch boundaries, with its arguments and its outcome.

- persona: `devops_infra` · seed: `lisycotana/dsh-code-lens` · relevant 1 / ambiguous 1
- 约束条件: in code mode, a run_code program; record every sub-dispatch; both dispatch boundaries; arguments and outcome per dispatch

**Relevant repos**

- `lisycotana/dsh-code-lens` (seed) · ✅ full — README is explicitly 'Observability for DeepSeek Harness code-mode sub-dispatches - the tool calls a run_code program makes that the model never sees', with arguments and results.

**Ambiguous repos**

- `CNSeniorious000/dsh-py-codeact` · 审计建议: keep_ambiguous — SUBTOOL rows surface sub-calls, but recording each dispatch boundary with arguments and outcome is not described, so the specifics stay unconfirmed.

**Evidence**

- [dsh-code-lens] "Observability for DeepSeek Harness **code-mode sub-dispatches** — the tool calls a `run_code` program makes that the model never sees."
  - source: https://raw.githack.com/lisycotana/dsh-code-lens/HEAD/README.md

**Validator:** accepted — The README is explicitly observability for code-mode sub-dispatches, recording sub-call arguments and results at both boundaries.

### 12. `q-devops_infra-007` · dev · medium/specific

**Query（逐字）:** Let the model transcode whatever file I hand it by shelling out to ffmpeg, pandoc, imagemagick or libreoffice, and when a format pair is impossible have it tell me which targets are available instead of failing blindly.

- persona: `devops_infra` · seed: `ai-tool-labs/dsh-converter` · relevant 1 / ambiguous 0
- 约束条件: shell out to ffmpeg, pandoc, imagemagick or libreoffice; transcode whatever file is handed in; on impossible pairs list the available targets

**Relevant repos**

- `ai-tool-labs/dsh-converter` (seed) · ✅ full — Tools section states unsupported pairs return the list of available targets and a missing converter returns its install command, on top of the shell-out conversion set.

**Evidence**

- [dsh-converter > 1. Tools] "Unsupported pairs return the list of available targets; missing converter returns the install command"
  - source: https://raw.githubusercontent.com/ai-tool-labs/dsh-converter/HEAD/README.md

**Validator:** accepted — The tools table states unsupported pairs return the available targets and a missing converter returns its install command.

### 13. `q-devops_infra-008` · test · hard/specific

**Query（逐字）:** The MCP client here only accepts a URL plus static headers, so I want a pure patch row pointing at a managed memory endpoint that reads the bearer token from the environment when the profile loads, with no plugin code shipped.

- persona: `devops_infra` · seed: `renorai/dsh-renor` · relevant 1 / ambiguous 0
- 约束条件: MCP client takes a URL plus static headers only; pure patch row with no plugin code shipped; managed memory endpoint; bearer token read from the environment at profile load

**Relevant repos**

- `renorai/dsh-renor` (seed) · ✅ full — README says it is 'a configuration file (cordis.patch.yml) and this README' with no code of its own, points at the hosted Renor memory MCP, and reads RENOR_API_KEY at profile load.

**Evidence**

- [dsh-renor > Why an API key and not a browser sign-in] "its streamable-http config accepts a URL and static headers only. So this plugin sends your Renor API key as `Authorization: Bearer <key>`."
  - source: https://cdn.jsdelivr.net/gh/renorai/dsh-renor@HEAD/README.md

**Validator:** accepted — Renor ships only a cordis.patch.yml row: dsh-mcp-client against a hosted memory endpoint with the key read from RENOR_API_KEY at profile load - every constraint holds.

### 14. `q-devops_infra-009` · test · hard/specific

**Query（逐字）:** I want the agent to build, launch, poll and collect results from a finite-element model on an open-source solver, and every part I care about is a box or a cylinder.

- persona: `devops_infra` · seed: `feihong-li/dsh-abaqus` · relevant 1 / ambiguous 0
- 约束条件: build, launch, poll and collect FEM results; open-source solver; box or cylinder geometry only

**Relevant repos**

- `feihong-li/dsh-abaqus` (seed) · ✅ full — Six tools cover env/spec/build/run/status/results; Limitations say box and cylinder only, with tets needing the Abaqus backend, i.e. CalculiX on the normal path.

**Evidence**

- [dsh-abaqus — Abaqus / CalculiX modelling driver for DeepSeek Harness > Limitations (v1)] "- `box` and `cylinder` geometry only; tets (`C3D4`) need the Abaqus backend."
  - source: https://raw.githubusercontent.com/feihong-li/dsh-abaqus/HEAD/README.md
- [dsh-abaqus — Abaqus / CalculiX modelling driver for DeepSeek Harness > Install] "Then restart DSH: the plugin is loaded at start-up, and its six tools appear (`abaqus_env`, `abaqus_spec`, `abaqus_build`, `abaqus_run`, `abaqus_status`, `abaqus_results`). Ask the agent to call "
  - source: https://raw.githubusercontent.com/feihong-li/dsh-abaqus/HEAD/README.md

**Validator:** accepted — Limitations restrict geometry to box and cylinder; the tool list covers build, run, status and results collection.

### 15. `q-devops_infra-010` · test · hard/specific

**Query（逐字）:** I need something that lives outside the pnpm → sh → node process tree so it can notice the web server dying, restart it, and pick up sessions that were interrupted mid-turn, running as a systemd user unit.

- persona: `devops_infra` · seed: `ddtcorex/dsh-maestro-core` · relevant 1 / ambiguous 4
- 约束条件: lives outside the pnpm -> sh -> node process tree; notices the web server dying; restarts it; picks up sessions interrupted mid-turn; runs as a systemd user unit

**Relevant repos**

- `ddtcorex/dsh-maestro-core` (seed) · ✅ full — README says it runs outside the tree as a systemd daemon, polls :3080 and restarts on crash, and auto-resumes interrupted or dangling sessions after boot.

**Ambiguous repos**

- `androidly/dsh-restart-control` · 审计建议: keep_ambiguous — Detects systemd/K8s/Docker and restarts the host, but the restart is user-triggered; no crash watching and no turn resumption.
- `davidgereb/dsh-plugin-watchdog` · 审计建议: keep_ambiguous — Boot scan resumes sessions with durable pending work, but nothing shows it lives outside the process tree or restarts the server.
- `edusrez/dsh-smart-restart` · 审计建议: keep_ambiguous — Wakes the agent after a detected restart, but it is an in-process plugin and does not watch for or restart a dead server.
- `mkpoli/dsh-continue-all` · 审计建议: keep_ambiguous — One-click continue for sessions left open by an unexpected exit; covers resumption only, not an external supervisor.

**Evidence**

- [dsh-maestro-core > Install > Systemd daemon (optional, for crash detection outside the tree)] "The template leaves `Environment=TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` commented — uncomment via `systemctl --user edit dsh-web-supervisor` if you want Telegram, otherwise it logs only."
  - source: https://raw.githubusercontent.com/ddtcorex/dsh-maestro-core/HEAD/README.md

**Validator:** accepted — Runs outside the pnpm->sh->node tree as a systemd user unit for crash detection and restart, and auto-resume recovers interrupted sessions.

**⚠️ Audit flags**
- **query_evidence_mismatch** (low) `ddtcorex/dsh-maestro-core`: Quoted evidence is the Telegram env template line from the systemd section; it shows a unit exists but not the crash polling, restart or mid-turn resume the query asks about.

### 16. `q-plugin_developer-006` · dev · hard/specific

**Query（逐字）:** My MCP servers dump every tool schema into the context window at session start and the token bill is brutal. I want each server to advertise only its name and a short description, with the full schema fetched when the model actually goes to use it.

- persona: `plugin_developer` · seed: `alone-tree/dsh-skill-mcp-manager` · relevant 3 / ambiguous 0
- 约束条件: MCP tool schemas must not be resident in context at session start; each server advertises only its name plus a short description; full tool schema fetched only when the model actually uses the tool

**Relevant repos**

- `LuminariSoftwares/tool-guardian` (expansion) · ✅ full — Router keeps a name-plus-one-line catalogue in context and describe_tool returns one full schema on demand, matching the deferred-schema mechanism.
- `adithyanraj03/dsh-mcp-summon` (expansion) · ✅ full — One resident mcp_summon tool carries a per-server card (name, capability summary); real tools and schemas arrive only after a summon.
- `alone-tree/dsh-skill-mcp-manager` (seed) · ✅ full — Quoted evidence: at session start an on-demand server exposes only its name and short tool descriptions.

**Evidence**

- [Capability (能力库) — dsh-skill-mcp-manager > Core features > 2. MCP on-demand loading (the core feature, carefully polished)] "At session start, an on-demand server exposes only its **name + short tool descriptions**."
  - source: https://raw.githubusercontent.com/alone-tree/dsh-skill-mcp-manager/HEAD/README.md

**Validator:** accepted — Core feature is MCP on-demand loading that exposes only name plus short tool descriptions at session start.

**⚠️ Audit flags**
- **missing_relevant** (high) `MikotoMyWife/dsh-mcp-loader`: Corpus repo absent from relevant_repos: one loader tool per MCP server (mcp_<server> plus a per-server description) and real schemas enter context only after the loader is called.

**→ 建议人工重点复核**

### 17. `q-plugin_developer-007` · test · hard/specific

**Query（逐字）:** Pointing a second profile at the same harness home isolates nothing - sessions and stored credentials are shared. I need a sibling home that holds exactly one relay key and its own conversations, with nothing copied across from my main install.

- persona: `plugin_developer` · seed: `AlannerFranklin/dsh-relay-isolation` · relevant 1 / ambiguous 0
- 约束条件: a separate harness home, not just a second profile; exactly one relay key (AGENTROUTER_API_KEY); its own sessions and conversations; nothing copied across from the main install

**Relevant repos**

- `AlannerFranklin/dsh-relay-isolation` (seed) · ✅ full — Evidence: a profile only separates plugin composition while sessions, storages and .credentials.yaml live in DSH_HOME; the permissions table grants only AGENTROUTER_API_KEY and says other keys are never copied.

**Evidence**

- [dsh-relay-isolation > English > Why a separate home, not just a separate profile] "A profile only separates **plugin composition**. Sessions, storages, and `.credentials.yaml` live in `DSH_HOME` and are shared by every profile that uses the same home"
  - source: https://raw.githubusercontent.com/AlannerFranklin/dsh-relay-isolation/HEAD/README.md
- [dsh-relay-isolation > English > Permissions it gets] "| Credentials | only `AGENTROUTER_API_KEY` | Other keys in the main home are never copied |"
  - source: https://raw.githubusercontent.com/AlannerFranklin/dsh-relay-isolation/HEAD/README.md

**Validator:** accepted — README explains profiles share DSH_HOME sessions and credentials and provisions a sibling home holding only the relay key.

### 18. `q-plugin_developer-008` · dev · hard/specific

**Query（逐字）:** I want the agent working inside the 3D editor session I already have open - running Python in a persistent kernel, grabbing viewport frames - and falling back to background headless jobs whenever there is no GUI.

- persona: `plugin_developer` · seed: `sixtysevenlf/dsh-blender-plugin` · relevant 1 / ambiguous 0
- 约束条件: work inside the 3D editor session already open; run Python in a persistent kernel; capture viewport frames; fall back to background headless jobs when there is no GUI

**Relevant repos**

- `sixtysevenlf/dsh-blender-plugin` (seed) · ✅ full — First evidence line covers scene inspection, persistent-kernel Python and viewport/custom-angle frames; the second covers the background headless-job fallback when Blender has no GUI.

**Evidence**

- [DSH × Blender > Features] "It can inspect the scene, run Python in a persistent kernel, take a viewport or custom-angle frame, and iterate one step at a time."
  - source: https://cdn.jsdelivr.net/gh/sixtysevenlf/dsh-blender-plugin@HEAD/README.md
- [DSH × Blender > Features] "- **Headless jobs with visual feedback.** If Blender has no GUI, the agent submits a background headless job (`blender_run(kind="headless")`) and collects scripts, logs, and rendered frames from it."
  - source: https://cdn.jsdelivr.net/gh/sixtysevenlf/dsh-blender-plugin@HEAD/README.md

**Validator:** accepted — Features list the persistent Python kernel, viewport frames and background headless-job fallback exactly as asked.

### 19. `q-plugin_developer-009` · test · hard/specific

**Query（逐字）:** Catalog installs make me nervous: I want every install pinned to an immutable commit, the checks evaluated against that exact commit, third-party lifecycle scripts blocked unless I approve them, and the profile rolled back when an install fails.

- persona: `plugin_developer` · seed: `w2112515/dsh-plugin-marketplace` · relevant 1 / ambiguous 1
- 约束条件: every install pinned to an immutable commit; checks evaluated against that exact commit; third-party lifecycle scripts blocked unless approved; profile rolled back when an install fails

**Relevant repos**

- `w2112515/dsh-plugin-marketplace` (seed) · ✅ full — Install safety pins a 40-character commit and runs capability preflight at it; the README also consent-gates lifecycle scripts and rolls back the profile manifest, lockfile and workspace config on failure.

**Ambiguous repos**

- `bobby-sheng/dshget-plugin` · 审计建议: keep_ambiguous — Commit/lockfile provenance and install audit records, but its own text calls this post-install evidence: scripts may still run and there is no rollback, so it covers 2 of 4 constraints.

**Evidence**

- [DSH Plugin Marketplace > Install safety] "Automatic installs pin an immutable 40-character commit and always go through capability preflight"
  - source: https://raw.githack.com/w2112515/dsh-plugin-marketplace/HEAD/README.md

**Validator:** accepted — Install safety pins an immutable commit, checks eligibility at that commit, gates lifecycle scripts on consent and rolls back on failure.

### 20. `q-plugin_developer-010` · test · medium/specific

**Query（逐字）:** I want to tune a local inference engine from a settings card and see, live, whether the weights plus KV cache and workspace actually fit my GPU, with a warning before I launch something that will OOM.

- persona: `plugin_developer` · seed: `cybtachyon/dsh-plugin-local-infer` · relevant 2 / ambiguous 0
- 约束条件: tune a local inference engine from a settings card; live estimate of weights plus KV cache and workspace against the GPU; a warning before launching something that will OOM

**Relevant repos**

- `Vmarcelo49/dsh-local-models` (expansion) · ✅ full — Local Models settings tab tunes gguf/context/KV-cache types and shows a live VRAM estimate (weights + K/V + overhead vs detected GPU) with fits rows before loading.
- `cybtachyon/dsh-plugin-local-infer` (seed) · ✅ full — Quoted VRAM Est. meter prices weights, KV cache, overhead and workspace against the card and reports fits / tight / over as values change.

**Evidence**

- [dsh-plugin-local-infer > Using the plugin] "- **Watch the VRAM Est. meter.** It prices weights, KV cache, overhead, and workspace against your card as you adjust values, and shows the verdict (`fits` / `tight` / `over`)"
  - source: https://raw.githubusercontent.com/cybtachyon/dsh-plugin-local-infer/HEAD/README.md

**Validator:** accepted — Settings card's VRAM meter prices weights, KV cache, overhead and workspace and reports fits/tight/over as requested.

### 21. `q-security_privacy-006` · test · hard/specific

**Query（逐字）:** I want a provider integration that pulls the key from the harness credential store instead of keeping its own copy, and promises the key is never logged or sent anywhere except that one upstream API. Does that exist?

- persona: `security_privacy` · seed: `cwbcheng/dsh-commandcode-provider-zdr` · relevant 3 / ambiguous 1
- 约束条件: provider integration; key read from the harness credential store; key never logged; key sent only to that one upstream API

**Relevant repos**

- `Momonaka/commandcode-dash` (expansion) · ✅ full — Reason: provider routes read the key from exactly one place, the harness credential store, and requests go only to that upstream.
- `cwbcheng/dsh-commandcode-provider-zdr` (seed) · ✅ full — Reads the key from the $DSH_HOME credential store via the credential seam; never logged or sent anywhere but the Command Code API.
- `lordraiden/dsh-mistral-pro` (expansion) · ✅ full — Reason: Mistral provider keeps keys in the DSH credential store, never logs or re-shows them, and sends only to the Mistral API.

**Ambiguous repos**

- `shaneconner/dsh-provider-login` · 审计建议: keep_ambiguous — OAuth login flows with tokens in the credential store, but not an API-key provider and no no-logging promise shown.

**Evidence**

- [dsh-commandcode-provider (ZDR fork) > Permissions & privacy] "Reads your API key from the dsh credential store (`$DSH_HOME/.credentials.yaml`) via the standard credential seam — the key is never logged or sent anywhere but the Command Code API."
  - source: https://raw.githubusercontent.com/cwbcheng/dsh-commandcode-provider-zdr/HEAD/README.md

**Validator:** accepted — Permissions and privacy state the key comes from the credential store and is never logged or sent anywhere but the upstream API.

### 22. `q-security_privacy-007` · test · medium/specific

**Query（逐字）:** Something that catches files dragged out of Windows Explorer and hands their absolute paths to other modules - and apparently the native binding behind it only exists for win32-x64.

- persona: `security_privacy` · seed: `initialencounter/dsh-plugin-drone` · relevant 3 / ambiguous 1
- 约束条件: drag files out of Windows Explorer; hand their absolute paths to other modules; native binding exists only for win32-x64

**Relevant repos**

- `AKIRACOD/dsh-drag-and-drop` (expansion) · ✅ full — Reason: dropped files become chips carrying native absolute paths, including Windows drive-letter and UNC paths.
- `bill9109/dsh-drag-and-drop` (expansion) · ✅ full — Reason: drag-and-drop inserts the dropped files' original absolute filesystem paths into the conversation.
- `initialencounter/dsh-plugin-drone` (seed) · ⚠️ partial — Quote only records the win32-x64-only flextrek native binding; the Explorer drag and absolute-path hand-off are not quoted.

**Ambiguous repos**

- `Johnny-xuan/dsh-paste-to-path` · 审计建议: keep_ambiguous — Catches pasted/dropped/chosen files but saves its own copy on the host, not the dropped file's original absolute path; targets older DSH.

**Evidence**

- [dsh-plugin-drone > Requirements] "Windows x64 (the `flextrek` native binding currently supports `win32-x64-msvc` only)"
  - source: https://raw.githubusercontent.com/initialencounter/dsh-plugin-drone/HEAD/README.md

**Validator:** accepted — Requirement confirms the win32-x64-only native binding, and the drag feature broadcasts absolute paths to other modules.

### 23. `q-security_privacy-008` · dev · hard/specific

**Query（逐字）:** I need the settings route of a bridge to stay on loopback and to reject cross-site calls outright - a mandatory custom header on every request, reads included, and no CORS approval.

- persona: `security_privacy` · seed: `toddpan/dsh-xiaozhi` · relevant 3 / ambiguous 2
- 约束条件: settings route stays on loopback; cross-site calls rejected; mandatory custom header on every request, reads included; no CORS approval

**Relevant repos**

- `Jfreey/dsh-plugin-sync` (expansion) · ✅ full — Reason: loopback-only peers, mandatory x-dsh-plugin-sync: 1 header on /state and /api, preflight never answered.
- `qianyumeng0228/dsh-plug-store` (expansion) · ✅ full — Reason: API routes need a loopback Host plus a mandatory x-dsh-store: 1 header a cross-site page cannot set.
- `toddpan/dsh-xiaozhi` (seed) · ✅ full — Quote: cross-site forms/images cannot set a custom header and the cors:false router never approves the preflight; validator adds loopback-only settings.

**Ambiguous repos**

- `MerkurevSergei/dsh-notion-oauth-ui` · 审计建议: keep_ambiguous — Loopback-only and rejects cross-site, but gated by method pinning and JSON Content-Type, not a mandatory header on reads.
- `hyqhyq3/dsh-gemini-oauth-bridge` · 审计建议: keep_ambiguous — Host/Origin fence with 403s for cross-site and null-Origin requests, but no mandatory custom header on reads shown.

**Evidence**

- [dsh-xiaozhi · drive DSH by voice with the Xiaozhi assistant > 7. Security model] "cross-site forms/images cannot set a custom header and a cross-origin `fetch` preflights, which this `cors: false` router never approves"
  - source: https://raw.githack.com/toddpan/dsh-xiaozhi/HEAD/README.md

**Validator:** accepted — Security model shows loopback-only settings, a mandatory admin header on every request including reads, and cors:false rejecting preflights.

### 24. `q-security_privacy-009` · dev · medium/specific

**Query（逐字）:** I need something that republishes agents which already live in another local tool as selectable presets, translating their frontmatter tool list so a read-only role cannot pick up write or edit.

- persona: `security_privacy` · seed: `borncode-app/dsh-minimax-bridge` · relevant 1 / ambiguous 0
- 约束条件: republish agents from another local tool as selectable presets; translate their frontmatter tool list; read-only role cannot gain write or edit

**Relevant repos**

- `borncode-app/dsh-minimax-bridge` (seed) · ✅ full — Quote: frontmatter tools list is translated to Harness plugin rows; validator confirms agents republished as presets and read-only roles get no write/edit.

**Evidence**

- [Features] "`tools:` in an agent's frontmatter is translated to Harness plugin rows"
  - source: https://raw.githubusercontent.com/borncode-app/dsh-minimax-bridge/HEAD/README.md

**Validator:** accepted — Features republish another tool's agents as presets and translate the tools list so a read-only role gets no write/edit.

### 25. `q-security_privacy-010` · test · hard/specific

**Query（逐字）:** Two harness instances on the same machine: I want one to message the other by port and find the other side's rotating web token on its own, instead of me copying it across every restart.

- persona: `security_privacy` · seed: `Kewnn/dsh-peer-chat` · relevant 1 / ambiguous 1
- 约束条件: two harness instances on the same machine; message the other by port; discover the other's rotating web token automatically; no manual token copying

**Relevant repos**

- `Kewnn/dsh-peer-chat` (seed) · ✅ full — Quote: the web token rotates each restart and the plugin reads it from the peer's logs, retrying when stale; validator adds port-addressed peers.

**Ambiguous repos**

- `daetz-coder/dsh-multi-chat` · 审计建议: keep_ambiguous — Port-range discovery, but the excerpt shows a pane/phone view with manual token entry, not peer messaging with token discovery.

**Evidence**

- [dsh-peer-chat > Features] "Automatic token discovery.** The web token rotates on every restart; the plugin reads it from the peer's own   logs and retries once if it turns out stale."
  - source: https://raw.githubusercontent.com/Kewnn/dsh-peer-chat/HEAD/README.md

**Validator:** accepted — Features describe port-addressed peers and automatic discovery of the peer's rotating web token from its logs.

### 26. `q-technical_power_user-006` · dev · hard/specific

**Query（逐字）:** I need a seam where each messaging transport is registered as a channel object, inbound provider traffic is normalized to one message shape with actor and place, and consumers answer through the same registry.

- persona: `technical_power_user` · seed: `wowyuarm/dsh-channel-gateway` · relevant 1 / ambiguous 0
- 约束条件: each messaging transport registered as a channel object; inbound provider traffic normalized to one message shape with actor and place; consumers answer through the same registry

**Relevant repos**

- `wowyuarm/dsh-channel-gateway` (seed) · ✅ full — Contract struct shows the normalized InboundMessage with channel, actor and place; the validator confirms channels register into the same registry consumers reply through.

**Evidence**

- [dsh-channel-gateway > Contract] "`InboundMessage { channel, providerMessageId, actor, place, visibility, text, attachments?, timestamp, replyTo?, raw? }`"
  - source: https://raw.githubusercontent.com/wowyuarm/dsh-channel-gateway/HEAD/README.md

**Validator:** accepted — The Contract section defines InboundMessage with actor and place plus channel registration, matching the requested normalization seam.

**⚠️ Audit flags**
- **synthetic_bias** (medium) `wowyuarm/dsh-channel-gateway`: Query reuses the Contract's field names (actor and place) and its registry framing, so it reads as a paraphrase of the README type rather than a user request.

**→ 建议人工重点复核**

### 27. `q-technical_power_user-007` · dev · hard/specific

**Query（逐字）:** Which layer can render agent-authored HTML in the conversation but keeps each document in an opaque origin without allow-same-origin, gated per document by an HMAC capability token?

- persona: `technical_power_user` · seed: `mostkia/dsh-htmlui` · relevant 3 / ambiguous 2
- 约束条件: render agent-authored HTML in the conversation; opaque origin with no allow-same-origin; per-document HMAC capability-token gate

**Relevant repos**

- `Weihong-Liu/dsh-html-live-preview` (expansion) · ⚠️ partial — Renders model-written HTML live in the chat in a sandbox iframe with allow-scripts and no allow-same-origin; no per-document token gate is mentioned.
- `aur3l14no/dsh-html-render` (expansion) · ⚠️ partial — srcdoc iframe with allow-scripts and no allow-same-origin gives the opaque origin, but no HMAC capability token per document is mentioned.
- `mostkia/dsh-htmlui` (seed) · ✅ full — Security section shows the opaque origin without allow-same-origin; the validator confirms per-document HMAC capability tokens in the same section.

**Ambiguous repos**

- `AlseFum/dsh-pluginlet` · 审计建议: keep_ambiguous — Sandboxed opaque-origin iframe runtime for pluginlets; whether it renders agent-authored HTML inside the conversation is undetermined.
- `Nono-neko/dsh-browser` · 审计建议: keep_ambiguous — Has the opaque-origin iframe and per-document capability tokens, but for proxied web pages rather than agent-authored HTML in the chat.

**Evidence**

- [@mostkia/dsh-htmlui > Security] "and **without** `allow-same-origin`: an opaque origin, no cookies, no local storage,"
  - source: https://cdn.jsdelivr.net/gh/mostkia/dsh-htmlui@HEAD/README.md

**Validator:** accepted — The Security section documents an opaque-origin iframe without allow-same-origin and per-document HMAC capability tokens.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (medium) `Weihong-Liu/dsh-html-live-preview`: Meets the opaque-origin iframe part, but nothing shows the per-document HMAC capability-token gate the query requires; labeled relevant on two of three constraints.
- **multi_constraint_mismatch** (medium) `aur3l14no/dsh-html-render`: srcdoc iframe with allow-scripts and no allow-same-origin covers the sandbox constraint, but no capability-token gate is evidenced, so the label covers only part of the query.

**→ 建议人工重点复核**

### 28. `q-technical_power_user-008` · test · medium/specific

**Query（逐字）:** Looking for something that can bound a tool call which never declared a timeout, given that `ToolDefinition.timeoutMs` is optional and handled cooperatively rather than as a hard race.

- persona: `technical_power_user` · seed: `argszero/cordis-plugin-tool-deadline-guard` · relevant 1 / ambiguous 0
- 约束条件: bound a tool call that never declared a timeout; account for timeoutMs being optional and cooperative rather than a hard race

**Relevant repos**

- `argszero/cordis-plugin-tool-deadline-guard` (seed) · ✅ full — Honest limits explains timeoutMs as a cooperative contract; the validator confirms the package exists to put deadlines on tool calls that declare none.

**Evidence**

- [@argszero/cordis-plugin-tool-deadline-guard > Honest limits] "`timeoutMs` is a *cooperative* contract: declaring it asserts that the"
  - source: https://raw.githubusercontent.com/argszero/cordis-plugin-tool-deadline-guard/HEAD/README.md

**Validator:** accepted — The package exists to put deadlines on tool calls that declare no timeoutMs, and Honest limits explains that the field is a cooperative contract.

### 29. `q-technical_power_user-009` · test · medium/specific

**Query（逐字）:** Bindings to a messenger should each run their own worker so messages for one contact serialize while different contacts are answered concurrently, with bearer tokens kept in harness credentials.

- persona: `technical_power_user` · seed: `NetMind-AI/dsh-narra-channel` · relevant 1 / ambiguous 0
- 约束条件: one worker per messenger binding; messages for one contact serialize; different contacts answered concurrently; bearer tokens kept in harness credentials

**Relevant repos**

- `NetMind-AI/dsh-narra-channel` (seed) · ✅ full — Capabilities: one independent Channel Worker per binding, serialized within a binding while different bindings work concurrently; validator adds tokens held in harness credentials.

**Evidence**

- [dsh-narra-channel > Capabilities] "Run one independent Channel Worker per binding. Messages are serialized within a binding while different bindings can work concurrently."
  - source: https://cdn.jsdelivr.net/gh/NetMind-AI/dsh-narra-channel@HEAD/README.md

**Validator:** accepted — Capabilities states one Channel Worker per binding with serialization inside a binding, concurrent bindings, and tokens held in harness credentials.

### 30. `q-technical_power_user-010` · dev · medium/specific

**Query（逐字）:** I want a per-conversation subagent model policy where already-spawned children keep the model they were bound to across restarts, while new descendants follow the latest explicit choice.

- persona: `technical_power_user` · seed: `chr003/dsh-subagent-model-picker` · relevant 3 / ambiguous 2
- 约束条件: per-conversation subagent model policy; already-spawned children keep their bound model across restarts; new descendants follow the latest explicit choice

**Relevant repos**

- `chr003/dsh-subagent-model-picker` (seed) · ✅ full — Usage: children with saved bindings keep their captured model and effort across continuation and restart; validator adds that new descendants follow the root's latest policy.
- `frederico-kluser/dsh-orquestrator` (expansion) · ✅ full — Judge reason: per-conversation subagent model/effort picker that persists choices and rebuilds a finished child's options from its recorded descriptor after restart.
- `xie-tj/dsh-subagent` (expansion) · ✅ full — Named subagent profiles fix a model route, and existing continuable children retain the route resolved when they were created.

**Ambiguous repos**

- `BackMountainBird/dsh-ultracode` · 审计建议: keep_ambiguous — Durable per-session effort tier inherited by descendants, but it pins reasoning effort rather than per-conversation subagent model choice.
- `Silasvanceneo/dsh-dynamic-multiagent` · 审计建议: keep_ambiguous — Persists per-node subagent models and effort, but routing is a global role/category table and only the orchestration switch is per-conversation.

**Evidence**

- [DSH Subagent Model Picker > Usage] "Children with successfully saved bindings keep their captured model and effort across continuation and restart."
  - source: https://raw.githubusercontent.com/chr003/dsh-subagent-model-picker/HEAD/README.md

**Validator:** accepted — Usage says saved child bindings keep their captured model across continuation and restart while new descendants follow the root's latest policy.

### 31. `q-troubleshooting-006` · dev · hard/specific

**Query（逐字）:** Is there an SDK that lets my own extension publish a settings namespace, so the user gets a real form for those values and the same values can also be edited at the file level?

- persona: `troubleshooting` · seed: `oneinitAI/dsh-settings-plus` · relevant 1 / ambiguous 1
- 约束条件: an SDK so my own extension can publish a settings namespace; the user gets a real settings form for those values; the same values editable at the file level

**Relevant repos**

- `oneinitAI/dsh-settings-plus` (seed) · ✅ full — Quoted table: any plugin registers its own namespace through the SDK, and the edit surface is form-level plus file-level.

**Ambiguous repos**

- `chimneyQ/dsh-model-rotator` · 审计建议: keep_ambiguous — Namespace config schema plus rendered settings form is the right shape, but it is a model-failover plugin rather than a settings SDK and the file-level surface is missing from the reason, so the ambiguity is real.

**Evidence**

- [DSH Settings Plus > Official settings vs dsh-settings-plus] "| Plugin-authored settings | host-managed only | any plugin registers its own namespace through the SDK |"
  - source: https://cdn.jsdelivr.net/gh/oneinitAI/dsh-settings-plus@HEAD/README.md
- [DSH Settings Plus > Official settings vs dsh-settings-plus] "| Edit surface | a single settings form | form-level editing, plus a file-level editing surface |"
  - source: https://cdn.jsdelivr.net/gh/oneinitAI/dsh-settings-plus@HEAD/README.md

**Validator:** accepted — The comparison table shows plugins registering their own namespace through the SDK and a file-level editing surface.

### 32. `q-troubleshooting-007` · dev · hard/specific

**Query（逐字）:** I need a guard that inspects any tool call whose arguments carry a command string and can refuse it outright, and that no other extension can loosen and no approval policy can route around.

- persona: `troubleshooting` · seed: `NightPainters/dsh-subagent-guard` · relevant 2 / ambiguous 2
- 约束条件: inspects any tool call whose arguments carry a command string; can refuse that call outright; no other extension can loosen the guard; no approval policy can route around it

**Relevant repos**

- `Drifter-yh/dsh-tool-policy` (expansion) · ✅ full — Reason: rule policy denies any tool by argument match (e.g. bash command contains) with default deny, covering inspection plus outright refusal; tamper-resistance rests on that default deny rather than a quoted guarantee.
- `NightPainters/dsh-subagent-guard` (seed) · ✅ full — Quoted: Gate 2 inspects any tool whose arguments carry a command string keyed by commandArg, and there is no ask path and no approval policy (never included) that can bypass the denial.

**Ambiguous repos**

- `melosic/dsh-dev-workflow` · 审计建议: keep_ambiguous — Five command/file guards with some deny defaults, but curated dev patterns rather than any command-carrying call - partial overlap only.
- `pricklywiggles/dsh-circuit-breaker` · 审计建议: keep_ambiguous — Unbypassable ctx.tools.guard() denials, but the trigger is repeated calls rather than command-string inspection, so it is adjacent rather than settled.

**Evidence**

- [dsh-subagent-guard > Three gates > Gate 2 — command denylist (`ctx.tools.guard`)] "Which tools does it inspect? **Any tool whose arguments carry a command string**, keyed by `commandArg` (default `command`)."
  - source: https://cdn.jsdelivr.net/gh/NightPainters/dsh-subagent-guard@HEAD/README.md
- [dsh-subagent-guard > Three gates > Gate 2 — command denylist (`ctx.tools.guard`)] "returned string denies the call; there is no `ask` path around it and no approval policy (`never` included) can bypass it."
  - source: https://cdn.jsdelivr.net/gh/NightPainters/dsh-subagent-guard@HEAD/README.md

**Validator:** accepted — Gate 2 documents inspection of any tool carrying a command argument and denial that no approval policy can bypass.

### 33. `q-troubleshooting-008` · test · medium/specific

**Query（逐字）:** Parallel subagents editing the same checkout keep colliding. Can each child get its own branch and working directory under a per-repo folder, while still sharing the repository's object store?

- persona: `troubleshooting` · seed: `CSY656/dsh-worktree` · relevant 5 / ambiguous 1
- 约束条件: each parallel child gets its own branch; its own working directory under a per-repo folder; children still share the repository's object store; usable while subagents edit the same checkout

**Relevant repos**

- `CSY656/dsh-worktree` (seed) · ✅ full — Quoted: /worktree create builds .dsh/worktrees/<slug> on branch worktree-<slug>, i.e. a per-repo folder plus its own branch on the same repository.
- `Letter2025/dsh-task-worktree` (expansion) · ✅ full — Reason: each task gets its own git worktree on its own branch, recorded in a per-repo manifest (expansion reason only).
- `Luck9Star/dsh-worktrees` (expansion) · ✅ full — Reason: worktree_create at ~/.dsh/worktrees/<repo>/<session>/<name> with a branch per task, then delegate subagents there (expansion reason only).
- `nightosong/gord-dsh-worktree` (expansion) · ✅ full — Reason: per-project worktrees at <project>/.dsh/worktrees/<code> on independent branches sharing the repo (expansion reason only).
- `shenkonghui/dsh-worktree-manager` (expansion) · ✅ full — Reason: git worktree list/create/select at task start so each task runs in its own checkout and branch (expansion reason only; shared object store is inherent to worktrees).

**Ambiguous repos**

- `kangtsang/dsh-worktree-space` · 审计建议: keep_ambiguous — Per-repo task spaces under .worktree-space, but the excerpt does not confirm branch-per-child git worktrees, so the ambiguity is justified.

**Evidence**

- [dsh-worktree > Usage] "/worktree create feature/demo    → creates .dsh/worktrees/feature+demo, branch worktree-feature+demo"
  - source: https://raw.githubusercontent.com/CSY656/dsh-worktree/HEAD/README.md

**Validator:** accepted — Usage shows per-slug worktree creation with its own branch and folder, which is the isolation asked about, and no plugin name leaks.

### 34. `q-troubleshooting-009` · test · medium/specific

**Query（逐字）:** I'd like the assistant to drop a horizontally scrollable strip of openly licensed pictures into its reply, and to have a vision model screen each candidate for relevance and safety before it is shown.

- persona: `troubleshooting` · seed: `TomaxWade/dsh-gallery` · relevant 1 / ambiguous 0
- 约束条件: the assistant drops a horizontally scrollable strip of pictures into its reply; the pictures are openly licensed; a vision model screens each candidate for relevance and safety before it is shown

**Relevant repos**

- `TomaxWade/dsh-gallery` (seed) · ✅ full — Quoted: image_search over Wikimedia Commons / Openverse (CC-licensed, key-less) plus vision_curate for relevance/safety, with horizontal-scroll image cards in conversation.

**Evidence**

- [dsh-gallery > Capabilities] "- Two agent tools: `image_search` (Wikimedia Commons / Openverse, CC-licensed, key-less) and `vision_curate` (relevance / safety / one-line caption)"
  - source: https://raw.githack.com/TomaxWade/dsh-gallery/HEAD/README.md
- [dsh-gallery > Capabilities] "- In-conversation image cards: horizontal scroll, tap to enlarge, caption + source attribution, an `unfiltered` badge when no vision model is configured"
  - source: https://raw.githack.com/TomaxWade/dsh-gallery/HEAD/README.md

**Validator:** accepted — Capabilities list CC-licensed search plus vision curation for relevance/safety and horizontal-scroll image cards.

### 35. `q-troubleshooting-010` · dev · hard/specific

**Query（逐字）:** Which component rewrites each finished reasoning paragraph into the chat history, and why does the chosen summary model fall back to the deployment default every time the host restarts?

- persona: `troubleshooting` · seed: `lyuwen/dsh-thinking-summary` · relevant 1 / ambiguous 0
- 约束条件: which component rewrites each finished reasoning paragraph into the chat history; why the chosen summary model falls back to the deployment default on every host restart

**Relevant repos**

- `lyuwen/dsh-thinking-summary` (seed) · ✅ full — Quoted: summaries are computed per completed paragraph (the in-progress tail shows 'Thinking...'), and the model choice lives in host memory so a restart resets it to the deployment default.

**Evidence**

- [dsh-thinking-summary > Known limitations] "The summary-model choice lives in host memory for the plugin's lifetime; a   restart resets it to the default (DeepSeek-V4-Flash, or the deployment's   default model)."
  - source: https://raw.githubusercontent.com/lyuwen/dsh-thinking-summary/HEAD/README.md
- [dsh-thinking-summary > Known limitations] "- Summaries are computed per completed paragraph; the in-progress tail paragraph   shows "Thinking…" until it completes."
  - source: https://raw.githubusercontent.com/lyuwen/dsh-thinking-summary/HEAD/README.md

**Validator:** accepted — Known limitations covers per-paragraph summarisation and the host-memory model choice reset on restart.

### 36. `q-vague_requirement-006` · test · hard/specific

**Query（逐字）:** I want my requests to fall through an ordered list of model and provider routes when one dies, with circuit breaking so a dead route doesn't get hammered again.

- persona: `vague_requirement` · seed: `elanski/dsh-failover-continue` · relevant 2 / ambiguous 1
- 约束条件: ordered list of model and provider routes; fail over when a route dies; circuit breaking so a dead route is not hammered

**Relevant repos**

- `elanski/dsh-failover-continue` (seed) · ✅ full — Feature line states an ordered fallback chain with two-level (model + provider) circuit breaking.
- `orchispring/dsh-poor-router` (expansion) · ✅ full — README has same-tier rerouting when a provider dies plus a provider circuit breaker (AUTH/QUOTA 10 min, 429 90 s).

**Ambiguous repos**

- `wxxb789/dsh-legion` · 审计建议: keep_ambiguous — Model routing and delegation policy for subagents; no fallback chain or circuit breaking is described.

**Evidence**

- [dsh-failover-continue > English] "- **Ordered fallback chain** with two-level circuit breaking (model + provider)."
  - source: https://raw.githubusercontent.com/elanski/dsh-failover-continue/HEAD/README.md

**Validator:** accepted — Concrete ordered-fallback plus per-model/per-provider circuit-breaking need is matched by the README's fallback-chain bullet; plugin never named.

### 37. `q-vague_requirement-007` · dev · medium/specific

**Query（逐字）:** Something that reads my repo's state and suggests a commit or a push right above the message box, without any destructive action happening on its own.

- persona: `vague_requirement` · seed: `codehz/dsh-git-ops` · relevant 1 / ambiguous 3
- 约束条件: read repo state; suggest a commit or push above the message box; no destructive action on its own

**Relevant repos**

- `codehz/dsh-git-ops` (seed) · ✅ full — README says it shows safe Commit/Push recommendations above the composer from a read-only status probe; writes are explicit one-shot actions.

**Ambiguous repos**

- `P4rthPat3l/dsh-git-desk` · 审计建议: keep_ambiguous — Drafts a commit message from the staged patch, but it is a desk panel with discard/commit actions rather than a non-destructive suggestion above the input.
- `alanhaskey/dsh-gitmate` · 审计建议: keep_ambiguous — Full git client with branches, graph and AI-marked actions; a read-only commit/push suggestion at the composer is not shown.
- `furkancak1r/dsh-composer-plus` · 审计建议: keep_ambiguous — Composer with a Changes panel and branch map; no commit/push suggestion right above the input is described.

**Evidence**

- [dsh-git-ops] "- the Host runs a bounded, local, read-only `git status --porcelain=v2 --branch --untracked-files=normal` probe;"
  - source: https://raw.githubusercontent.com/codehz/dsh-git-ops/HEAD/README.md

**Validator:** accepted — Read-only git status probe feeding commit/push suggestions above the composer is the described behaviour; no plugin or repo name appears.

### 38. `q-vague_requirement-008` · test · hard/specific

**Query（逐字）:** The built-in compaction only ever folds the oldest stretch of a conversation. I want to choose specific finished turns — like a debugging detour — and compact just those.

- persona: `vague_requirement` · seed: `DerekZhangbj/dsh-compaction-selective` · relevant 2 / ambiguous 1
- 约束条件: choose specific finished turns; compact exactly those turns; e.g. a debugging detour

**Relevant repos**

- `DerekZhangbj/dsh-compaction-selective` (seed) · ✅ full — README intro says the plugin lets you say which finished turns to compact and folds exactly that span; the quoted row is the upstream idle-span API gap.
- `MimicHunterZ/dsh-agent-compact` (expansion) · ✅ full — Tool compresses only the agent-chosen finished span via startAnchor/endAnchor instead of the oldest conversation stretch.

**Ambiguous repos**

- `mrbeandev/dsh-hypercompact` · 审计建议: keep_ambiguous — Budgeted checkpoint compaction with protection rules; whether the user can choose specific finished turns is not shown.

**Evidence**

- [dsh-compaction-selective > Feature matrix] "That last row is an **upstream API gap**, not a plugin bug: DSH exposes `compactNow` (idle, but the span is chosen for you) and `compactRegion` (explicit span, but only while a turn is open)."
  - source: https://raw.githubusercontent.com/DerekZhangbj/dsh-compaction-selective/HEAD/README.md

**Validator:** accepted — README states the plugin's whole point is picking finished turns (e.g. a debugging detour) and folding exactly that span, so the need is genuinely served.

### 39. `q-vague_requirement-009` · test · medium/specific

**Query（逐字）:** A plugin that adds MCP tools for understanding images, pulling text out of scans, locating things in a picture and telling speakers apart in a recording.

- persona: `vague_requirement` · seed: `ShuiHan268/dsh-qwen-mm-plugins` · relevant 1 / ambiguous 2
- 约束条件: MCP tools for image understanding; OCR of scans; locate things in an image (grounding); tell speakers apart in a recording

**Relevant repos**

- `ShuiHan268/dsh-qwen-mm-plugins` (seed) · ✅ full — Features list names vision_chat, ocr, grounding, transcribe_audio (ASR) and omni_multi_speaker_asr (speaker diarization).

**Ambiguous repos**

- `alanzhao0128/dsh-image-plugins` · 审计建议: keep_ambiguous — Configures image understanding through a vision route; OCR, grounding and speaker separation are not shown.
- `vitas/dsh-ocr-free` · 审计建议: keep_ambiguous — Adds OCR-to-text tools for image-less models; image understanding, grounding and speaker separation are absent.

**Evidence**

- [dsh-qwen-mm-plugins > Features] "12 tools under `mcp__qwen-mm-plugins-api__*`: `vision_chat` (image understanding), `ocr`, `grounding`, `transcribe_audio` (ASR)"
  - source: https://cdn.jsdelivr.net/gh/ShuiHan268/dsh-qwen-mm-plugins@HEAD/README.md

**Validator:** accepted — Feature list names vision_chat, ocr, grounding and transcribe_audio (ASR), covering all four requested MCP capabilities.

### 40. `q-vague_requirement-010` · dev · medium/specific

**Query（逐字）:** A document generator that checks its output against a JSON-schema pack and gives me a pass-or-fail receipt without spending any model calls.

- persona: `vague_requirement` · seed: `sharework-ai/dsh-docwright` · relevant 1 / ambiguous 2
- 约束条件: document generator; validate output against a JSON-schema pack; pass-or-fail receipt; zero model calls

**Relevant repos**

- `sharework-ai/dsh-docwright` (seed) · ✅ full — README says every generated document is validated against its pack JSON Schema and rule set, and the deterministic check returns an all-green receipt with zero LLM calls.

**Ambiguous repos**

- `chenjie1129/deepseek-harness-reliability-governor` · 审计建议: keep_ambiguous — Deterministic checks and receipts for agent reliability, but no document generator validated against a schema pack.
- `victorzhong0110/dsh-outcome-loop` · 审计建议: keep_ambiguous — Deterministic contract checks include json-schema pass/fail evidence, but it verifies outcomes rather than generating documents.

**Evidence**

- [docwright > Quickstart (deterministic, ~2 minutes, no API key)] "You get an all-green receipt in seconds — zero LLM calls. This is the deterministic first-run moment;"
  - source: https://cdn.jsdelivr.net/gh/sharework-ai/dsh-docwright@HEAD/README.md

**Validator:** accepted — Quickstart shows JSON-schema pack validation producing an all-green receipt with zero LLM calls, exactly the deterministic pass/fail ask.

### 41. `q-web_profile-006` · dev · hard/specific

**Query（逐字）:** I want a sidebar view that aggregates my own local session logs by provider and model, with cache-hit rates and charts, plus a JSON endpoint I can poll from a script.

- persona: `web_profile` · seed: `sole373/dsh-token-usage` · relevant 3 / ambiguous 3
- 约束条件: sidebar view; aggregate my own local session logs; break down by provider and model; cache-hit rates and charts; JSON endpoint pollable from a script

**Relevant repos**

- `LaoYueHanNi/dsh-token-usage` (expansion) · ⚠️ partial — Sidebar Token Usage dashboard with provider/model boards, cache-hit rate and trend charts, but no JSON/HTTP endpoint for script polling is documented.
- `PolinniZhong/dsh-personal-center` (expansion) · ⚠️ partial — Aggregates local logs with per-provider/per-model cache-hit detail, heatmap charts and a polled `/personal-center/stats` JSON route, but it is a Settings section, not a sidebar view.
- `sole373/dsh-token-usage` (seed) · ✅ full — Sidebar panel with four charts and cache-hit rates plus `GET {prefix}/usage` JSON built from the host's own session logs grouped by provider and model.

**Ambiguous repos**

- `gdy01/dsh-token-cost` · 审计建议: keep_ambiguous — Has `/dsh-token-cost/api/stats` JSON and cache-hit tokens but aggregates by project and model, with no provider breakdown.
- `jiuwu02/dsh-token-panorama` · 审计建议: keep_ambiguous — Provider/model ledgers, cache-hit rate, charts and CSV/JSON export; a pollable stats JSON route is only hinted at, not documented.
- `myname1234/dsh-deepseek-usage` · 审计建议: keep_ambiguous — DeepSeek-only usage dashboard with a JSON fetch route and cache-hit rate; not a provider+model aggregation of local logs.

**Evidence**

- [dsh-token-usage] "| Usage panel | Sidebar "Token usage" → main panel (summary figures + four charts + a detail table) |"
  - source: https://cdn.jsdelivr.net/gh/sole373/dsh-token-usage@HEAD/README.md
- [dsh-token-usage > Requirements] "- A readable local session log (default `$DSH_HOME/sessions`, or `~/.dsh/sessions`"
  - source: https://cdn.jsdelivr.net/gh/sole373/dsh-token-usage@HEAD/README.md

**Validator:** accepted — Usage panel has four charts and cache-hit rates, and a /usage JSON endpoint reads the host's local session logs.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (medium) `PolinniZhong/dsh-personal-center`: Both expansions miss an explicit ask: Personal Center is a Settings section, not a sidebar view, and LaoYueHanNi documents no pollable JSON endpoint.

**→ 建议人工重点复核**

### 42. `q-web_profile-007` · dev · hard/specific

**Query（逐字）:** Several credentials behind one stable provider identity, with account selection, cooldowns and health visible to me — and the state endpoint must never hand back secrets.

- persona: `web_profile` · seed: `monotykamary/dsh-multiprovider` · relevant 3 / ambiguous 2
- 约束条件: several credentials under one provider identity; account selection; cooldowns and health visible; state endpoint never returns secrets

**Relevant repos**

- `AITabby/dockyard-dsh` (expansion) · ✅ full — Shared account pool per provider with policy modes, cooldowns, health, opaque credential references and no raw tokens in snapshots or page state.
- `GooDAnDReaDY/dsh-ollama-cloud-provider` (expansion) · ✅ full — One Ollama Cloud identity over pooled keys with pinning, persistent cooldowns, per-account health/spend and loopback `/state`/`/usage` routes; apiKey stays a secret-role field.
- `monotykamary/dsh-multiprovider` (seed) · ✅ full — Quote: owns account selection, affinity, health and cooldowns; README adds opaque credential references that never enter browser snapshots.

**Ambiguous repos**

- `bailinghub/bailinghub-dsh-plugin` · 审计建议: keep_ambiguous — Per-conversation business-account selection behind one provider, but no cooldown/health state or secret-free state endpoint is shown.
- `polan-prologue/dsh-web-search-plus` · 审计建议: keep_ambiguous — Multi-key Tavily pool with cooldowns, live per-key state and write-only secrets, but for web search rather than model-provider credentials.

**Evidence**

- [🔀 dsh-multiprovider] "It owns account selection, affinity, health, cooldowns, and operator preferences."
  - source: https://cdn.jsdelivr.net/gh/monotykamary/dsh-multiprovider@HEAD/README.md

**Validator:** accepted — Provider identity stays stable while accounts are selected with health/cooldowns, and settings endpoints are documented as secret-free.

### 43. `q-web_profile-008` · test · medium/specific

**Query（逐字）:** I'd like to watch a running agent's reasoning stream from outside the browser, with a local HTTP API I can curl for sessions, tailed events and pushed text blocks.

- persona: `web_profile` · seed: `Aik358/dsh-anchored-monitor` · relevant 3 / ambiguous 2
- 约束条件: watch reasoning from outside the browser; local HTTP API; curl sessions, tailed events and pushed text blocks

**Relevant repos**

- `Aik358/dsh-anchored-monitor` (seed) · ✅ full — Monitor serves a loopback HTTP API (base URL quoted) including `POST /api/push` for reasoning blocks and a pushed-text channel, so outside clients can read and push.
- `StarChen-Cycler/dsh-ctl` (expansion) · ✅ full — Loopback HTTP control plane with `/ctl/sessions` and `/ctl/tail` (history snapshot then live frames) plus a `ctl` curl wrapper for SSH use.
- `kelemiao/dsh-api` (expansion) · ✅ full — Loopback HTTP API with session list/history, per-session SSE stream and raw events.mux, documented with curl examples.

**Ambiguous repos**

- `Dax233/dsh-session-bridge` · 审计建议: not_relevant — Exposes `lastReasoning`/`liveReasoning` through DSH agent tools; there is no local HTTP endpoint an outside client can curl.
- `heartmove/dsh-session-bridge` · 审计建议: not_relevant — Same fork: reasoning is read with agent tools (`session_bridge_read`), not a curl-able local HTTP API.

**Evidence**

- [dsh-anchored-monitor > API] "The monitor process exposes (default `http://127.0.0.1:9301`):"
  - source: https://raw.githubusercontent.com/Aik358/dsh-anchored-monitor/HEAD/README.md
- [dsh-anchored-monitor > API] "| POST | `/api/push` | push a reasoning block `{sessionId, text, sequence?, timestamp?}` |"
  - source: https://raw.githubusercontent.com/Aik358/dsh-anchored-monitor/HEAD/README.md

**Validator:** accepted — API table documents the loopback HTTP base URL plus /api/push for reasoning blocks, matching out-of-GUI monitoring.

### 44. `q-web_profile-009` · dev · medium/specific

**Query（逐字）:** I want a cloud model provider whose model list and per-model thinking levels come from the provider's own API rather than a list baked into the release.

- persona: `web_profile` · seed: `Asheblog/dsh-ollama-cloud` · relevant 2 / ambiguous 3
- 约束条件: cloud model provider; model list from the provider's own API; per-model thinking levels from the provider's own API; not a list baked into the release

**Relevant repos**

- `Asheblog/dsh-ollama-cloud` (seed) · ✅ full — Every mount asks the endpoint what it serves — `/api/tags` for membership, `/api/show` per model for thinking levels — and the release is explicitly not treated as the model list.
- `ckanner/dsh-plugin-chatgpt` (expansion) · ✅ full — Requests `GET /v1/models` with the account grant; roster, context windows and reasoning levels come from the account listing rather than a hard-coded list.

**Ambiguous repos**

- `dsh-plugins/dsh-claude-provider` · 审计建议: keep_ambiguous — Model list is fetched from `GET /v1/models`, but matched models get their reasoning-mode sets from the plugin's recorded Claude table.
- `pd90506/dsh-ollama` · 审计建议: not_relevant — README says the package ships the 19-model metadata (windows, thinking, vision) in `src/catalog.js`, regenerated by `npm run sync` — the baked-in list the query rejects.
- `snnh/dsh-llm-service-lite` · 审计建议: not_relevant — Provider protocol, capabilities and model catalog come from a `providers` configuration file in the profile, not the provider's own live API.

**Evidence**

- [dsh-ollama-cloud > Usage > The catalog: the endpoint is the authority] "Ollama adds and retires cloud models on its own schedule, so this plugin does not treat its own release as the model list."
  - source: https://raw.githubusercontent.com/Asheblog/dsh-ollama-cloud/HEAD/README.md

**Validator:** accepted — Catalog subsection says model membership and capabilities are fetched from the endpoint rather than shipping in the release.

**⚠️ Audit flags**
- **ambiguous_reconfirm** (medium) `pd90506/dsh-ollama`: Resolve to not relevant: the README says the 19-model context/thinking metadata ships in `src/catalog.js`, regenerated only by `npm run sync` — the baked list the query excludes.

**→ 建议人工重点复核**

### 45. `q-web_profile-010` · dev · hard/specific

**Query（逐字）:** Clicking a mesh file in the workspace should render it in an interactive 3D viewport in the sidebar, report volume and watertightness, and let me move the byte route.

- persona: `web_profile` · seed: `439436269-ctrl/dsh-preview-stl` · relevant 3 / ambiguous 0
- 约束条件: clicking a mesh file in the workspace opens a preview; interactive 3D viewport in the sidebar; report volume and watertightness; a mesh route I can move/configure

**Relevant repos**

- `439436269-ctrl/dsh-preview-stl` (seed) · ⚠️ partial — Quoted Configuration row covers only routePath (must stay under /api); the sidebar viewport plus volume/watertightness rest on the validator's claim, not on the record's evidence.
- `439436269-ctrl/dsh-stl-preview` (expansion) · ✅ full — Reason (no quoted evidence): the legacy copy registers an STL sidebar preview with interactive 3D viewport, volume and watertightness over an /api mesh route.
- `H-h-Hh/dsh-stl-viewer` (expansion) · ⚠️ partial — Reason gives a 3D side-card viewer with volume, surface area and watertightness, but nothing about a movable or configurable mesh route.

**Evidence**

- [dsh-preview-stl > Configuration] "| `routePath` | `/api/preview/stl` | Authenticated mesh route. Must stay under `/api`; otherwise it falls back to the default. |"
  - source: https://raw.githubusercontent.com/439436269-ctrl/dsh-preview-stl/HEAD/README.md

**Validator:** accepted — README renders .stl in a sidebar 3D viewport, reports volume and watertightness, and exposes a configurable routePath.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `439436269-ctrl/dsh-preview-stl`: Quote is the routePath config row only; the sidebar 3D viewport, volume and watertightness - three of four requirements - have no supporting text in the record (seed reason is a placeholder).

**→ 建议人工重点复核**

### 46. `q-windows_desktop-006` · test · hard/specific

**Query（逐字）:** Videos above the RPC preview read limit show as unsupported, so I need an authenticated stream route that answers HTTP Range with 206 and 416 and lets the player seek.

- persona: `windows_desktop` · seed: `LiFenrir/dsh-video-preview` · relevant 5 / ambiguous 2
- 约束条件: videos above the RPC preview read limit; authenticated stream route; HTTP Range with 206 and 416; player can seek

**Relevant repos**

- `439436269-ctrl/dsh-media-preview` (expansion) · ✅ full — Expansion reason: authenticated /api route with Accept-Ranges, 206 Content-Range and 416, feeding a seekable native player.
- `439436269-ctrl/dsh-preview-media` (expansion) · ✅ full — Expansion reason: same package renamed, authenticated range route answering 206/416 and making desktop seeking work.
- `LiFenrir/dsh-video-preview` (seed) · ✅ full — Seed evidence: authenticated Host route /api/dsh-video-preview/stream implements HTTP Range 206/416, so seeking is not limited by the RPC preview cap.
- `atzx/dsh-plugin-media-gen` (expansion) · ✅ full — Registers GET|HEAD /api/media-gen/file answering 200 with Accept-Ranges, 206 with Content-Range and 416, streaming instead of buffering.
- `wilsonchengassistant/dsh-media-web-preview` (expansion) · ✅ full — Expansion reason: companion Host route streams with HTTP Range and 206 so the native player can seek.

**Ambiguous repos**

- `DonGeeo87/cg-media-viewer` · 审计建议: keep_ambiguous — Viewer only: it seeks only when another plugin supplies the range route and registers no route of its own.
- `wilsonchengassistant/dsh-file-download` · 审计建议: keep_ambiguous — Has an authenticated 206/416 range route, but serves attachment downloads rather than a seekable video player.

**Evidence**

- [DSH Video Preview > Features] "Authenticated Host route `/api/dsh-video-preview/stream` that implements HTTP `Range` (`206` / `416`), so seeking is not limited by the RPC preview cap."
  - source: https://raw.githubusercontent.com/LiFenrir/dsh-video-preview/HEAD/README.md

**Validator:** accepted — Features bullet describes the authenticated stream route implementing HTTP Range 206/416 beyond the RPC preview cap, with no names or slugs.

### 47. `q-windows_desktop-007` · dev · hard/specific

**Query（逐字）:** Is there a check for duplicate loader entry ids across a profile's bundle list, including plugin junctions and aggregate bundles, that still works once boot is already broken?

- persona: `windows_desktop` · seed: `Lstalu/dsh-bundle-dedup-guard` · relevant 1 / ambiguous 1
- 约束条件: check duplicate loader entry ids; across a profile's bundle list; include plugin junctions and aggregate bundles; still work once boot is broken

**Relevant repos**

- `Lstalu/dsh-bundle-dedup-guard` (seed) · ✅ full — Seed evidence: checks duplicate loader entry ids, plus aggregate bundles and plugin junction integrity; the standalone CLI is pure disk reads and works even when boot is broken.

**Ambiguous repos**

- `cyber-moshen/dsh-plugin-market` · 审计建议: keep_ambiguous — Pre-install fan-out audit flags duplicate entry ids from aggregate bundles, but only before install, not once boot is already broken.

**Evidence**

- [dsh-bundle-dedup-guard > How it works > Known limitation] "The loader deduplicates **before** creating any plugin entry, so when duplicates already exist at boot, an in-process check cannot run — the tree never mounts."
  - source: https://raw.githubusercontent.com/Lstalu/dsh-bundle-dedup-guard/HEAD/README.md
- [dsh-bundle-dedup-guard > How it works > Known limitation] "it is pure disk reads and works even when boot is broken."
  - source: https://raw.githubusercontent.com/Lstalu/dsh-bundle-dedup-guard/HEAD/README.md

**Validator:** accepted — Known limitation says an in-process duplicate check cannot run when boot is broken, while the disk-only check still works.

### 48. `q-windows_desktop-008` · dev · hard/specific

**Query（逐字）:** Every model invocation should count toward a threshold, including steps triggered by tool results, and the count has to survive compaction, paging and restarts.

- persona: `windows_desktop` · seed: `Sharl210/dsh-round-inject` · relevant 1 / ambiguous 1
- 约束条件: every model invocation counts toward a threshold; include steps triggered by tool results; count survives compaction, paging and restarts

**Relevant repos**

- `Sharl210/dsh-round-inject` (seed) · ✅ full — Seed evidence: every model invocation counts once, including tool-result-triggered steps; the counter is a persisted projection that compaction, paging, resume and restarts cannot reset.

**Ambiguous repos**

- `mpinaev/dsh-context-governor` · 审计建议: keep_ambiguous — Reads persisted tokenUsage projections that survive paging and compaction, but counts tokens per call rather than model invocations.

**Evidence**

- [dsh-round-inject > Features] "the counter is a persisted projection per session, so **compaction, paging, session resume and host restarts cannot reset it**"
  - source: https://cdn.jsdelivr.net/gh/Sharl210/dsh-round-inject@HEAD/README.md

**Validator:** accepted — Features describes a persisted per-session counter that compaction, paging, resume and restarts cannot reset, matching the need.

### 49. `q-windows_desktop-009` · test · medium/specific

**Query（逐字）:** I want a file browser in the harness web UI that can also read extra absolute folders outside the current workspace, with writes and uploads staying off until I enable them.

- persona: `windows_desktop` · seed: `ghbhiee/dsh-plugin-workbench` · relevant 2 / ambiguous 1
- 约束条件: file browser in the harness web UI; read extra absolute folders outside the workspace; writes and uploads off until enabled

**Relevant repos**

- `ghbhiee/dsh-plugin-workbench` (seed) · ✅ full — Seed evidence: Configure allows extra absolute read directories beyond the session workspace root and gates write/upload/mkdir/rename/delete behind enabling the editing UI.
- `lihongxu0221/dsh-workspace-ui` (expansion) · ⚠️ partial — A workspace/session sidebar that persists extra source folders for workspace reads; it has no file-tree browser or upload UI, and writes stay inside the primary folder unless policy allows more.

**Ambiguous repos**

- `louisremi/dsh-always-on` · 审计建议: keep_ambiguous — Full Files-tab browser with sandbox-gated writes and uploads, but no way to add arbitrary absolute folders outside the workspace.

**Evidence**

- [dsh-plugin-workbench > Configure] "Extra absolute directories the browser may read, beyond the session workspace root."
  - source: https://raw.githubusercontent.com/ghbhiee/dsh-plugin-workbench/HEAD/README.md
- [dsh-plugin-workbench > Configure] "Allow write/upload/mkdir/rename/delete, and show the editing UI"
  - source: https://raw.githubusercontent.com/ghbhiee/dsh-plugin-workbench/HEAD/README.md

**Validator:** accepted — Configure documents extra absolute read roots beyond the workspace and write/upload enabling, with no identifier leakage.

**⚠️ Audit flags**
- **evaluation_dependency** (medium) `lihongxu0221/dsh-workspace-ui`: BM25 reason echoes 'workspace/browser/extra folders', but this is a session/workspace sidebar: no file-tree browser, no upload, writes pinned to the primary folder.

**→ 建议人工重点复核**

### 50. `q-windows_desktop-010` · dev · medium/specific

**Query（逐字）:** I want to call the running harness from my own scripts through an OpenAI-compatible HTTP surface with /v1/models and streaming chat completions, rather than the ACP/JSON-RPC stdio bridge.

- persona: `windows_desktop` · seed: `wattetheria/dsh-api-server` · relevant 4 / ambiguous 1
- 约束条件: call the running harness from own scripts; OpenAI-compatible HTTP surface; /v1/models and streaming chat completions; not the ACP/JSON-RPC stdio bridge

**Relevant repos**

- `AprilCrystal/dsh-remote` (expansion) · ✅ full — Expansion reason: serves /v1/models and streaming chat completions for dsh-agent, pointable from external clients with a token.
- `huyang2024/dsh-openai-api` (expansion) · ✅ full — Expansion reason: OpenAI-compatible /v1/models plus streaming chat and responses endpoints backed by real DSH agent sessions.
- `paulalesius/dsh-openai-api` (expansion) · ✅ full — Expansion reason: OpenAI-compatible /v1/models and streaming /v1/chat/completions on a running dsh web server.
- `wattetheria/dsh-api-server` (seed) · ✅ full — Seed evidence: HTTP URL of the running DSH Web profile, explicitly 'not DSH's separate ACP/JSON-RPC stdio bridge'.

**Ambiguous repos**

- `Cai-kunkun/dsh-llm-gateway` · 审计建议: keep_ambiguous — OpenAI-compatible local gateway, but it translates to raw model streams instead of exposing harness agent sessions.

**Evidence**

- [@wattetheria/dsh-api-server] "This is intentionally the **API Server** path, not DSH's separate ACP/JSON-RPC stdio bridge."
  - source: https://raw.githack.com/wattetheria/dsh-api-server/HEAD/README.md
- [@wattetheria/dsh-api-server] "Wattetheria connects to the HTTP URL owned by the running DSH Web profile."
  - source: https://raw.githack.com/wattetheria/dsh-api-server/HEAD/README.md

**Validator:** accepted — README provides GET /v1/models and streaming /v1/chat/completions and distinguishes them from the ACP/JSON-RPC bridge.

---

## plugin_discovery / constrained — 49 queries

### 1. `q-advanced_dsh_user-011` · test · medium/specific

**Query（逐字）:** Windows 11, a web profile, and source files that live on a mapped network share: I want to hand the agent the genuine UNC path by dragging the file in, with no upload and no copy.

- persona: `advanced_dsh_user` · seed: `AKIRACOD/dsh-drag-and-drop` · relevant 2 / ambiguous 0
- 约束条件: Windows 11; web profile; file on a mapped network share; drag in the genuine UNC path; no upload or copy

**Relevant repos**

- `AKIRACOD/dsh-drag-and-drop` (seed) · ✅ full — Evidence: drag local files in and insert real paths, including Windows drive-letter and UNC network paths.
- `WangZetian-IVERSON/dsh-local-path-attachments` (expansion) · ✅ full — Reason: dropped files become attachments backed by real absolute paths, including UNC, without uploading or copying bytes.

**Evidence**

- [dsh-drag-and-drop — Drag local files in and insert their real paths > Features] "Native paths on macOS, Linux, and Windows - POSIX paths, Windows drive-letter paths, and UNC network paths"
  - source: https://raw.githubusercontent.com/AKIRACOD/dsh-drag-and-drop/HEAD/README.md

**Validator:** accepted — Drag-and-drop inserts genuine native paths including Windows UNC paths, with nothing uploaded or copied.

### 2. `q-advanced_dsh_user-012` · dev · medium/specific

**Query（逐字）:** One of my own plugins crashed the web UI last week, so on this profile I want something that scans only the plugins I installed, quarantines whatever is broken, leaves built-ins alone, and makes no outbound calls except a version check.

- persona: `advanced_dsh_user` · seed: `wuwei6666/dsh-pluginGuard` · relevant 1 / ambiguous 0
- 约束条件: scan only user-installed plugins; quarantine broken ones; leave built-ins alone; no outbound calls except a version check; web profile

**Relevant repos**

- `wuwei6666/dsh-pluginGuard` (seed) · ✅ full — Evidence: re-validates every user plugin and quarantines broken ones; FAQ says the only network request is a read-only version check.

**Evidence**

- [dsh-plugin-guard > Features] "**Scan & isolate**: one click re-validates every user plugin and quarantines the broken ones."
  - source: https://raw.githack.com/wuwei6666/dsh-pluginGuard/HEAD/README.md
- [dsh-plugin-guard > FAQ] "The only network request is a read-only version check against your npm registry for `dsh-plugin-guard` itself. No telemetry, no uploads."
  - source: https://raw.githack.com/wuwei6666/dsh-pluginGuard/HEAD/README.md

**Validator:** accepted — Scans user plugins only, quarantines broken ones, and the only network call is a read-only version check.

### 3. `q-advanced_dsh_user-013` · test · hard/specific

**Query（逐字）:** Approvals sometimes arrive while no browser is connected to my host at all — I need those pushed to a private topic with an access token, rate-limited, and only for the cases where nobody is watching.

- persona: `advanced_dsh_user` · seed: `davidgereb/dsh-plugin-prompt-guard` · relevant 1 / ambiguous 0
- 约束条件: no browser connected; push approvals to a private topic; access token; rate-limited; only when nobody is watching

**Relevant repos**

- `davidgereb/dsh-plugin-prompt-guard` (seed) · ✅ full — Evidence: ntfy topic pushed when no browser client is open, plus optional bearer token for private topics; the README also has cooldownSec.

**Evidence**

- [dsh-plugin-prompt-guard > Configuration] "ntfy.sh topic to push to when the agent needs the user and no browser client is open."
  - source: https://raw.githubusercontent.com/davidgereb/dsh-plugin-prompt-guard/HEAD/README.md
- [dsh-plugin-prompt-guard > Configuration] "Optional ntfy.sh access token for private topics (`Authorization: Bearer`)."
  - source: https://raw.githubusercontent.com/davidgereb/dsh-plugin-prompt-guard/HEAD/README.md

**Validator:** accepted — ntfy topic and token push for the no-browser-open case, with notification cooldown, matches the approval-forwarding need.

### 4. `q-advanced_dsh_user-014` · dev · medium/specific

**Query（逐字）:** Speech-to-text and read-aloud tools in a profile that has python3 but nothing exported in the environment — the API key should be picked up from the harness credential store before any environment variable is consulted.

- persona: `advanced_dsh_user` · seed: `ch1bug/dsh-mimo-agent-tools` · relevant 3 / ambiguous 1
- 约束条件: speech-to-text; read-aloud; python3 available; nothing exported in the environment; API key from harness credential store before env

**Relevant repos**

- `aaaadrop/dsh-voice-kit` (expansion) · ✅ full — Reason: voice input and read-aloud with the key saved host-side in settings, so no environment export is needed.
- `ch1bug/dsh-mimo-agent-tools` (seed) · ✅ full — Evidence: key resolved from the DSH credentials service first, falling back to the environment.
- `ggfgfgf-on/dsh-voice-dialog` (expansion) · ✅ full — Reason: continuous dictation through DSH speech-to-text plus read-aloud; it uses no API keys, so nothing needs exporting.

**Ambiguous repos**

- `WYR-233/dsh-multi-tts` · 审计建议: keep_ambiguous — Read-aloud only, no speech-to-text, and key resolution goes config then environment/.env rather than harness credentials first.

**Evidence**

- [mimo-agent-tools > Configuration] "The API key is resolved at tool-call time from the **DSH credentials service** first (key name `XIAOMI_API_KEY` — the web Models page writes keys there), falling back to the environment."
  - source: https://raw.githubusercontent.com/ch1bug/dsh-mimo-agent-tools/HEAD/README.md

**Validator:** accepted — Credential-store-first API-key resolution for the speech tools matches the described environment.

### 5. `q-advanced_dsh_user-015` · dev · medium/specific

**Query（逐字）:** I keep the web client in a background tab all day: I only want a sound and a system notification for sessions I am not currently reading, and browser notifications must stay off until I grant permission myself.

- persona: `advanced_dsh_user` · seed: `dingyi222666/dsh-session-notification` · relevant 6 / ambiguous 1
- 约束条件: web client in a background tab; sound and system notification; only sessions not currently being read; browser notifications off until permission is granted

**Relevant repos**

- `0xshawn/dsh-dev-plugins` (expansion) · ✅ full — Reason: Web Notifications for background sessions, only while the tab is hidden, with permission requested on the first user gesture.
- `dingyi222666/dsh-session-notification` (seed) · ✅ full — Evidence: notifications off by default, permission asked via a user gesture, shown only when the session is not the one being read or the tab is hidden.
- `lixiangzhong/dsh-notify` (expansion) · ✅ full — Reason: native notification-center banner with alert sound only while you are elsewhere; a focused window shows nothing.
- `malko/dsh-malko-prefs` (expansion) · ✅ full — Reason: opt-in system notifications with per-type sound and volume, foreground notifications off by default, permission asked once on enable.
- `pd90506/dsh-web-notification` (expansion) · ✅ full — Reason: system notifications only while the page is hidden or unfocused, gated on granted permission; sound comes from browser settings.
- `vilicvane/dsh-plugin-web-notify` (expansion) · ✅ full — Reason: chime plus browser notification only when not focused on that session; permission requested on the first click.

**Ambiguous repos**

- `Unintendedz/dsh-attention-notify` · 审计建议: keep_ambiguous — Notifies for completion and approvals with opt-in permission, but no documented current-session gating and no sound feature.

**Evidence**

- [dsh-session-notification > Browser notifications & the quiet default] "Browser (system-level) notifications are **off by default**; turning the switch on asks for the browser's permission first (a user gesture). Once granted, a notification is shown when the event's session is not the one you are reading, or when the tab is in the background."
  - source: https://raw.githubusercontent.com/dingyi222666/dsh-session-notification/HEAD/README.md

**Validator:** accepted — Browser notifications off by default behind a permission gesture, firing only for non-active sessions or a background tab, matches.

### 6. `q-beginner-011` · dev · hard/specific

**Query（逐字）:** I'm stuck on Windows with a licensed 4.8 copy of Visual X-Space, and the CAD import keeps popping a licence dialog. Is there a plugin for that, and does it need a specific Harness version?

- persona: `beginner` · seed: `L050110/dsh-vx-workbench` · relevant 1 / ambiguous 0
- 约束条件: Windows; licensed Visual X-Space 4.8; CAD import shows a licence dialog; needs a specific DSH version

**Relevant repos**

- `L050110/dsh-vx-workbench` (seed) · ✅ full — Requirements pin Windows, Visual X-Space 4.8 and DSH >= 0.2.1-rc.2; the README's stated job is repairing the CAD import path that hits the licence dialog.

**Evidence**

- [dsh-vx-workbench > Requirements] "| OS | Windows (the compatibility layer talks to a Windows-only CAD install) | | DSH | `>= 0.2.1-rc.2` | | Visual X-Space | 4.8 (other builds are detected and reported, not patched blindly) |"
  - source: https://raw.githubusercontent.com/L050110/dsh-vx-workbench/HEAD/README.md

**Validator:** accepted — Requirements pin Windows, Visual X-Space 4.8 and DSH >= 0.2.1-rc.2, and the repair targets the CAD license dialog.

### 7. `q-beginner-012` · test · medium/specific

**Query（逐字）:** The machine I'm working on has no internet access, and I need the agent to pull text from PDFs inside the project folder. It must not upload anything or read paths outside the repo.

- persona: `beginner` · seed: `ralfsqual/dsh-pdf-reader` · relevant 2 / ambiguous 0
- 约束条件: no internet access; extract text from PDFs in the project folder; must not upload anything; must not read paths outside the repo

**Relevant repos**

- `ralfsqual/dsh-pdf-reader` (seed) · ✅ full — Workspace-confined: path must resolve inside the current working directory and escapes are rejected; parsing is local with no network requests.
- `slder/local-knowledge-base` (expansion) · ⚠️ partial — Local pdfjs extraction with nothing uploaded, but it reads an independently configured knowledge-base directory (default %DSH_HOME%/knowledge-base), so project-folder-scoped reading needs that directory pointed at the repo.

**Evidence**

- [dsh-pdf-reader > Security / 安全] "- **Workspace-confined**: `path` must resolve inside the current working directory; escape attempts (e.g. `../`) are rejected."
  - source: https://raw.githack.com/ralfsqual/dsh-pdf-reader/HEAD/README.md
- [dsh-pdf-reader > Security / 安全] "- **Local only**: parsing happens entirely on the host; no network requests are made. / 纯本地解析，无任何网络请求。"
  - source: https://raw.githack.com/ralfsqual/dsh-pdf-reader/HEAD/README.md

**Validator:** accepted — Workspace-confined, local-only PDF parsing with no network requests matches the offline constraint.

### 8. `q-beginner-013` · test · hard/specific

**Query（逐字）:** Web profile, pnpm and a recent git already on the machine. I want a right-hand dock with diffs, a shell and file previews, and I don't want it to fall over when a host capability is missing.

- persona: `beginner` · seed: `navid-kianfar/dsh-advanced-sidebar` · relevant 1 / ambiguous 0
- 约束条件: web profile; pnpm on PATH; recent git; right-hand dock; diffs; shell; file previews; must not fall over when a host capability is missing

**Relevant repos**

- `navid-kianfar/dsh-advanced-sidebar` (seed) · ✅ full — Requirements list pnpm and git 2.23+; the host-capability table gates Changes, Terminal, Preview servers and Open in, so a missing capability disables only the entries that need it.

**Evidence**

- [@achasoft/dsh-advanced-sidebar > Requirements] "- **pnpm** on `PATH`, because `dsh plugin` runs pnpm. - **git 2.23 or newer** on the host `PATH` for Changes, because unstaging uses `git restore --staged`."
  - source: https://cdn.jsdelivr.net/gh/navid-kianfar/dsh-advanced-sidebar@HEAD/README.md
- [@achasoft/dsh-advanced-sidebar > Requirements] "| `subprocess` | Changes, Terminal, Preview servers, Open in |"
  - source: https://cdn.jsdelivr.net/gh/navid-kianfar/dsh-advanced-sidebar@HEAD/README.md

**Validator:** accepted — Requirements (pnpm, git 2.23+) and the host-capability table cover the right-hand dock with diffs, terminal and previews.

### 9. `q-beginner-014` · dev · hard/specific

**Query（逐字）:** I'd like to run this on my own small server with no account and no cloud sync, keeping my wallet addresses local. Can I still see on-chain and exchange holdings in one dashboard?

- persona: `beginner` · seed: `0xRabit/dsh-crypto-portfolio` · relevant 1 / ambiguous 0
- 约束条件: self-hosted on my own small server; no account; no cloud sync; wallet addresses stay local; on-chain and exchange holdings in one dashboard

**Relevant repos**

- `0xRabit/dsh-crypto-portfolio` (seed) · ❔ insufficient — The only quoted text is the repo's secrets disclaimer (no keys, wallets or balances committed); it does not show the self-hosted dashboard or the on-chain plus exchange aggregation the query asks for.

**Evidence**

- [dsh-crypto-portfolio > Privacy (important)] "This repository contains **no private keys, no private wallets, no balances** — `tracker/config.py` ships with `WALLETS = []` and empty keys. All private configs live in git-ignored local `profiles/`."
  - source: https://raw.githubusercontent.com/0xRabit/dsh-crypto-portfolio/HEAD/README.md

**Validator:** accepted — Self-hosted, local-first dashboard unifying on-chain and exchange holdings matches the request.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `0xRabit/dsh-crypto-portfolio`: Query asks for self-hosting with on-chain plus exchange holdings in one dashboard; the only quoted excerpt is a privacy note that no keys, wallets or balances are committed.

**→ 建议人工重点复核**

### 10. `q-beginner-015` · dev · medium/specific

**Query（逐字）:** I'm on the desktop build and would like the interface in Russian. Does a language pack exist that loads like a normal client plugin, without core changes, and falls back to English for anything untranslated?

- persona: `beginner` · seed: `SquirtiPelzig/dsh-locale-ru` · relevant 5 / ambiguous 0
- 约束条件: desktop build; Russian interface; loads like a normal client plugin; no core changes; English fallback for untranslated strings

**Relevant repos**

- `GilGameshx1/dsh-ru-ui` (expansion) · ✅ full — Russian interface pack using the public client locale service with ru->en fallback and no app patching.
- `SquirtiPelzig/dsh-locale-ru` (seed) · ✅ full — Documented external-locale API means no core changes; lookup walks ru -> en per namespace so new keys show English.
- `kvashninsasha-gif/dsh-locale-ru` (expansion) · ✅ full — External Russian dictionary pack installed without patching; untranslated keys stay English.
- `tenkrol/dsh_locale_ru` (expansion) · ✅ full — External client plugin adding a native Russian locale with fallback and no core changes.
- `thezavtrak-a11y/dsh-locale-ru` (expansion) · ✅ full — Client-plugin Russian pack registered through the locale registry, falling back ru->en.

**Evidence**

- [dsh-locale-ru] "The pack is built on the documented external-locale API, so it needs no core changes:"
  - source: https://cdn.jsdelivr.net/gh/SquirtiPelzig/dsh-locale-ru@HEAD/README.md
- [dsh-locale-ru] "Lookup walks `ru → en` per namespace, then `common`, then the key itself, so a key added by a future DSH release shows English instead of a raw key."
  - source: https://cdn.jsdelivr.net/gh/SquirtiPelzig/dsh-locale-ru@HEAD/README.md

**Validator:** accepted — External-locale pack needing no core changes with ru-to-en fallback matches the Russian UI request.

### 11. `q-devops_infra-011` · test · hard/specific

**Query（逐字）:** Windows box only, and no third-party relay is allowed: mirror one native application window into a sidebar panel, keep the frames coming straight from a capture service on localhost, and replay my mouse and keystrokes into the real window.

- persona: `devops_infra` · seed: `wz1184197761/dsh-plugin-wremote` · relevant 1 / ambiguous 1
- 约束条件: Windows machine only; no third-party relay; mirror one native application window; into a sidebar panel; frames from a capture service on localhost; replay mouse and keyboard into the real window

**Relevant repos**

- `wz1184197761/dsh-plugin-wremote` (seed) · ✅ full — Evidence: 'Windows only' via Windows Graphics Capture with user32 SendInput; README body adds the single-window WeChat mirror in a sidebar panel and the 127.0.0.1:8098 capture service - every constraint met.

**Ambiguous repos**

- `1azybug/dsh-real-time-computer-use` · 审计建议: not_relevant — Frames go to the model as desktop tiles; there is no sidebar panel or single-window mirror, and the plugin needs DSH in WSL rather than a Windows-only box.

**Evidence**

- [dsh-plugin-wremote] "> **Windows only.** Capture uses Windows Graphics Capture and input goes through `user32!SendInput`. > There is no macOS or Linux path."
  - source: https://raw.githack.com/wz1184197761/dsh-plugin-wremote/HEAD/README.md

**Validator:** accepted — Windows-only Windows Graphics Capture with user32 SendInput replay from a local capture path matches the stated constraints.

**⚠️ Audit flags**
- **ambiguous_reconfirm** (medium) `1azybug/dsh-real-time-computer-use`: Resolve to not_relevant: frames go to the model as desktop tiles, there is no sidebar panel or single-window mirror, and it needs DSH in WSL rather than a Windows-only box.

**→ 建议人工重点复核**

### 12. `q-devops_infra-012` · dev · hard/specific

**Query（逐字）:** Locked-down server: no Python available, outbound HTTPS only through an HTTP(S) proxy, and the bot must answer nobody at all until my numeric user id is on an allowlist. I still want to drive and attach to live sessions from chat.

- persona: `devops_infra` · seed: `danilinao/dsh-telegram-channel-ru` · relevant 4 / ambiguous 2
- 约束条件: no Python on the server; outbound HTTPS only through an HTTP(S) proxy; numeric user-id allowlist; answers nobody until listed; attach to and drive live sessions from chat

**Relevant repos**

- `Kevin66Z0/dsh-telegram` (expansion) · ✅ full — README: numeric allowChatIds where 'empty denies everything', a CONNECT proxy, and /attach binding a live session; the gate is chat-id based, which equals the user id in a DM.
- `danilinao/dsh-telegram-channel-ru` (seed) · ✅ full — Requirements: 'No Python', HTTP(S)_PROXY support, allowedUserIds 'empty = nobody', and /sessions -> attach on the live session - all four constraints met; the README is bilingual with a full English section.
- `monkey-sking/dsh-im-global` (expansion) · ✅ full — Fail-closed allowlist of numeric platform user ids and chat-driven sessions per the label reason; proxy support is not evidenced in the record.
- `sazzadurrahmaan/dsh-telegram` (expansion) · ✅ full — Deny-by-default numeric Telegram allowlist plus session driving from chat per the label reason; proxy support is not evidenced in the record.

**Ambiguous repos**

- `Oliver0804/dsh-discord-bot` · 审计建议: keep_ambiguous — Discord rather than Telegram; numeric allowedUserIds exists but an empty list falls back to the guild owner, and no proxy support is shown.
- `luzhengyangtx/dsh-telegram-duty` · 审计建议: keep_ambiguous — Has the explicit proxy option and one numeric chat id, but no per-user allowlist and no attach-to-live-session control.

**Evidence**

- [English > Requirements] "Outbound HTTPS to `api.telegram.org`. If your network needs a proxy or a VPN,   set `HTTP(S)_PROXY` for the harness process or route it at the OS level — the   plugin itself knows nothing about tunnels and just uses an ordinary HTTPS   client (with environment proxy support)."
  - source: https://raw.githubusercontent.com/danilinao/dsh-telegram-channel-ru/HEAD/README.md

**Validator:** accepted — Requirements state no Python, HTTP(S)_PROXY support and an allowlist that is a hard gate where an empty list answers nobody.

**⚠️ Audit flags**
- **missing_relevant** (medium) `hi-wenw/dsh-telegram-channel`: Seed's upstream (tier A in corpus): 'No Python required', numeric allowlist 'empty = nobody', HTTP(S)_PROXY, /sessions attach - fits all four constraints but is absent from relevant_repos.

**→ 建议人工重点复核**

### 13. `q-devops_infra-013` · test · hard/specific

**Query（逐字）:** The tooling has to lint and scaffold on macOS and Windows developer laptops, but the real package build only ever runs on Linux with root and 10 GiB of free disk using the distribution's own build tool — and on Node 22, ESM only, no build step for the plugin itself.

- persona: `devops_infra` · seed: `HougeLangley/dsh-aosc-packaging` · relevant 2 / ambiguous 0
- 约束条件: lint and scaffold on macOS and Windows laptops; real package build only on Linux; build needs root and 10 GiB free disk; uses the distribution's own build tool; Node 22, ESM only, no build step for the plugin

**Relevant repos**

- `HougeLangley/dsh-aosc-packaging` (seed) · ✅ full — Requirements table states Node 22 / ESM / no build, all tools on macOS, Windows and Linux, and builds needing Linux + root + Ciel + 10 GiB; the evidence quotes the macOS/Windows vs Linux split.
- `HougeLangley/dsh-ubuntu-packaging` (expansion) · ✅ full — Same split for Ubuntu: inspect/lint/scaffold wherever dsh runs, dpkg/sbuild builds on Linux with root, Node 22 ESM and no build step; the 10 GiB figure exists only in the AOSC seed.

**Evidence**

- [dsh-aosc-packaging > Requirements] "`aosc_build_plan` only prints the commands; it never runs Ciel, Git or BuildIt!. On macOS and Windows the toolkit still covers inspect, lint, scaffold, checksum and plan, but the build itself needs a Linux host with Ciel installed, as the AOSC OS manuals require."
  - source: https://raw.githubusercontent.com/HougeLangley/dsh-aosc-packaging/HEAD/README.md

**Validator:** accepted — Requirements split lint/scaffold on macOS/Windows from the Linux-only Ciel build and state ESM-only with no build step.

### 14. `q-devops_infra-014` · dev · medium/specific

**Query（逐字）:** A terminal front door installed from a git spec on a host that must not run a build: the bundles have to be committed and self-contained, with only the harness seam resolved externally through the host.

- persona: `devops_infra` · seed: `junjiangao/dsh-tui-plugin` · relevant 1 / ambiguous 1
- 约束条件: a terminal front door (TUI); install from a git spec; host must not run a build; bundles committed and self-contained; only the harness seam resolved externally through the host

**Relevant repos**

- `junjiangao/dsh-tui-plugin` (seed) · ✅ full — Evidence matches line for line: a git install needs no build step, third-party deps are bundled, and only the @deepseek-ai/* seam stays external through the host.

**Ambiguous repos**

- `Shadoso-w/dsh-cli-mode` · 审计建议: not_relevant — '!' command line inside the web composer, served by the host - a shell escape, not a terminal front door; only the no-build git install fits.

**Evidence**

- [dsh-tui-plugin > Installing from GitHub (dsh ≥ 0.1.1-rc.2)] "A git install therefore needs **no build step** — pi-tui (with the editor patch baked in), diff, saxes, commander, and marked are all bundled; only the `@deepseek-ai/*` seam stays external and resolves through the host's profiles fallback links."
  - source: https://raw.githubusercontent.com/junjiangao/dsh-tui-plugin/HEAD/README.md

**Validator:** accepted — Install explains a git install needs no build step because bundles are committed and only the harness seam stays external.

**⚠️ Audit flags**
- **synthetic_bias** (medium): Reads as the README install paragraph reworded ('git spec', 'bundles committed and self-contained', 'harness seam resolved externally through the host') rather than a user question.
- **ambiguous_reconfirm** (low) `Shadoso-w/dsh-cli-mode`: Resolve to not_relevant: a web-composer shell escape with no TUI surface; only the git-install and no-build constraints match.

**→ 建议人工重点复核**

### 15. `q-devops_infra-015` · test · medium/specific

**Query（逐字）:** Client-side only: the web profile should have its stock sidebar replaced and a prebuilt client plugin mounted, with no build step on the server and the whole thing pinned to one exact harness release.

- persona: `devops_infra` · seed: `Magic-Mercury/dsh-chat-customizer` · relevant 1 / ambiguous 0
- 约束条件: client-side only; replace the stock sidebar in the web profile; prebuilt client plugin, no build step on the server; pinned to one exact harness release

**Relevant repos**

- `Magic-Mercury/dsh-chat-customizer` (seed) · ✅ full — Evidence: joins the web profile bundle stack, disables the stock ui-sidebar and mounts the dual-mode shell; README adds the prebuilt lib/ and the exact 0.1.0-rc.5 requirement.

**Evidence**

- [dsh-chat-customizer > Install] "The plugin joins the `web` profile's bundle stack, disables the stock `ui-sidebar`, and mounts the dual-mode shell. **Restart the web server** (`dsh web`) for the plugin set to take effect."
  - source: https://raw.githubusercontent.com/Magic-Mercury/dsh-chat-customizer/HEAD/README.md

**Validator:** accepted — A client plugin that disables the stock ui-sidebar in the web profile and ships a prebuilt lib/, pinned by the 0.1.0-rc.5 requirement.

### 16. `q-plugin_developer-011` · dev · hard/specific

**Query（逐字）:** Windows 11 x64 workstation, the harness runs out of a low-integrity workspace, and I need the agent to see and drive the real desktop - but every action has to sit behind an approval that fails closed and a takeover mask I can cancel.

- persona: `plugin_developer` · seed: `RestRegular/dsh-computer-use` · relevant 2 / ambiguous 1
- 约束条件: Windows 11 x64 workstation; harness runs from a low-integrity workspace; agent sees and drives the real desktop; approval gate that fails closed; cancellable takeover mask

**Relevant repos**

- `Iroul1212/DSH-Computer-Use` (expansion) · ⚠️ partial — Windows x64 capture/input and fail-closed approval are documented, but the overlay is click-through with an Esc kill switch (no cancellable takeover mask) and no low-integrity-workspace install path.
- `RestRegular/dsh-computer-use` (seed) · ✅ full — Windows 10/11 x64, requireApproval consent, and a real takeover mask with a Cancel-takeover button; the README stages its helper under %LOCALAPPDATA% so a low-integrity install can still inject input.

**Ambiguous repos**

- `xiangwriter-dev/dsh-xiangwriter-screen-control` · 审计建议: keep_ambiguous — Windows desktop control with an ask-once approval and a Ctrl+Alt+Esc failsafe, but only the first input action prompts and there is no takeover mask.

**Evidence**

- [dsh-computer-use > Install] "Requirements: Windows 10/11 x64, DSH 0.2.1 or newer."
  - source: https://cdn.jsdelivr.net/gh/RestRegular/dsh-computer-use@HEAD/README.md
- [dsh-computer-use > Known limitations] "- Windows x64 only; ARM64 Windows runs the x64 build under emulation (not separately validated)."
  - source: https://cdn.jsdelivr.net/gh/RestRegular/dsh-computer-use@HEAD/README.md
- [dsh-computer-use > Configuration] "consent:       requireApproval: true       scope: turn         # turn | session"
  - source: https://cdn.jsdelivr.net/gh/RestRegular/dsh-computer-use@HEAD/README.md

**Validator:** accepted — Windows-x64 desktop control behind requireApproval consent plus a cancelable takeover mask; the stated constraints are documented.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (medium) `Iroul1212/DSH-Computer-Use`: Windows + approval met, but a click-through overlay + Esc switch is not a cancellable takeover mask, and the low-integrity-workspace case is unaddressed - the gaps that kept xiangwriter ambiguous.

**→ 建议人工重点复核**

### 17. `q-plugin_developer-012` · dev · medium/specific

**Query（逐字）:** Local-only setup: the web GUI sits on loopback behind a generated token, and I want the agent to pull the tokenised URL itself, hand it to a browser tool, and start, restart, stop or status-check that web instance without me pasting anything.

- persona: `plugin_developer` · seed: `NingYuanLee/dsh-gui-auth-url` · relevant 2 / ambiguous 1
- 约束条件: local-only loopback web GUI behind a generated token; agent pulls the tokenised URL itself; hands the URL to a browser tool; start, restart, stop or status-check the web instance without manual pasting

**Relevant repos**

- `NingYuanLee/dsh-gui-auth-url` (seed) · ✅ full — One read-only gui_auth_url tool plus dsh_web_start/restart/stop/status instance tools; the model sees the url text, so nothing is pasted by hand.
- `weichengwu/dsh-web-control` (expansion) · ✅ full — Agent tool dsh_web_control covers status/start/stop/restart/url from inside DSH; caveat: its bind auto-detect prefers Tailscale/LAN before loopback, so loopback has to be chosen explicitly.

**Ambiguous repos**

- `songer522/dsh-launcher` · 审计建议: keep_ambiguous — Companion plugin publishes the tokenised authenticatedUrl, but lifecycle control is a macOS menu-bar GUI with no agent start/stop/status tools.

**Evidence**

- [dsh-gui-auth-url > Usage] "The plugin registers one read-only agent tool, `gui_auth_url`, four instance tools"
  - source: https://cdn.jsdelivr.net/gh/NingYuanLee/dsh-gui-auth-url@HEAD/README.md
- [dsh-gui-auth-url > Usage] "The model sees the `url` text; the other fields are available to programmatic callers."
  - source: https://cdn.jsdelivr.net/gh/NingYuanLee/dsh-gui-auth-url@HEAD/README.md

**Validator:** accepted — Usage documents the gui_auth_url tool and four instance tools to start, restart, stop and status the tokenised loopback GUI.

### 18. `q-plugin_developer-013` · dev · hard/specific

**Query（逐字）:** No administrator rights, no VPN client I'm allowed to install, a Windows laptop - and I still need my private mesh to open the harness GUI with provider and API-key editing intact.

- persona: `plugin_developer` · seed: `anthony1x6000/dsh-remote` · relevant 1 / ambiguous 0
- 约束条件: no administrator rights; no VPN client that may be installed; Windows laptop; private mesh reaches the harness GUI; provider and API-key editing stays usable

**Relevant repos**

- `anthony1x6000/dsh-remote` (seed) · ✅ full — The PortableTailscale bridge is an ephemeral userspace node that needs no admin rights and installs nothing (Windows build supported), and the README states remote model and API-key editing work as over real Tailscale.

**Evidence**

- [dsh-remote > No Tailscale installation (PortableTailscale bridge)] "an ephemeral userspace tailnet node that needs no administrator rights and installs nothing. The node serves the port inside its tunnel and relays to"
  - source: https://raw.githubusercontent.com/anthony1x6000/dsh-remote/HEAD/README.md
- [dsh-remote > Security] "Admission is unchanged: the launch token and signed session cookie still authenticate every browser"
  - source: https://raw.githubusercontent.com/anthony1x6000/dsh-remote/HEAD/README.md

**Validator:** accepted — PortableTailscale bridge needs no admin rights and installs nothing while keeping GUI and API-key editing reachable.

### 19. `q-plugin_developer-014` · test · hard/specific

**Query（逐字）:** Windows machine where the harness, its package manager and the Python runner each sit on a different PATH. I need one setup step that preflights read-only, is safe to re-run, and fails visibly instead of reporting a success it never achieved.

- persona: `plugin_developer` · seed: `ROY32172310/dsh-ego-webqa` · relevant 1 / ambiguous 0
- 约束条件: Windows machine; DSH, pnpm and uvx each on a different PATH; one setup step; read-only preflight; safe to re-run; fails visibly instead of reporting a success it never achieved

**Relevant repos**

- `ROY32172310/dsh-ego-webqa` (seed) · ✅ full — Quick start targets exactly the Windows case where DSH, pnpm and uvx do not share a PATH; doctor is read-only, setup is idempotent and it fails visibly instead of silently disabling QA.

**Evidence**

- [dsh-ego-webqa > Quick start] "Use the setup helper when installing from Windows or when DSH, pnpm, and uvx do not all share the same `PATH`:"
  - source: https://cdn.jsdelivr.net/gh/ROY32172310/dsh-ego-webqa@HEAD/README.md
- [dsh-ego-webqa > Quick start] "# Read-only preflight. It does not install anything."
  - source: https://cdn.jsdelivr.net/gh/ROY32172310/dsh-ego-webqa@HEAD/README.md
- [dsh-ego-webqa > Requirements] "Setup is idempotent, skips downloads when the browser already launches, and installs only Chromium's headless shell:"
  - source: https://cdn.jsdelivr.net/gh/ROY32172310/dsh-ego-webqa@HEAD/README.md

**Validator:** accepted — Quick-start helper exists for the Windows PATH mismatch, with a read-only preflight and idempotent, fail-visible setup.

### 20. `q-plugin_developer-015` · dev · hard/specific

**Query（逐字）:** Privacy-first: nothing leaves the machine except a tightly bounded fact pack handed to a summariser, how many rounds are retained per session and globally must be capped, and a session I have switched off must trigger no model call and store nothing.

- persona: `plugin_developer` · seed: `regrevia/dsh-vantage` · relevant 1 / ambiguous 1
- 约束条件: nothing leaves the machine except a bounded fact pack for a summariser; retained rounds capped per session; retained rounds capped globally; a switched-off session triggers no model call; a switched-off session stores nothing

**Relevant repos**

- `regrevia/dsh-vantage` (seed) · ✅ full — Privacy section caps 20 rounds per session and 200 globally, never copies the full trajectory, and a disabled session causes no model call and no stored round.

**Ambiguous repos**

- `Anilams/dsh-session-observer` · 审计建议: keep_ambiguous — Offers a bounded event window, an enable switch and a token cap, but no per-session/global round caps and no no-store guarantee for a disabled session.

**Evidence**

- [dsh-vantage > Privacy] "The plugin stores at most 20 rounds per session and 200 rounds globally, never copies the full trajectory, and sends the summariser only"
  - source: https://cdn.jsdelivr.net/gh/regrevia/dsh-vantage@HEAD/README.md
- [dsh-vantage > Privacy] "and a disabled session causes no model call and no stored round."
  - source: https://cdn.jsdelivr.net/gh/regrevia/dsh-vantage@HEAD/README.md

**Validator:** accepted — Privacy section caps retained rounds per session and globally, sends only a bounded fact pack, and keeps disabled sessions inert.

### 21. `q-security_privacy-011` · dev · medium/specific

**Query（逐字）:** Windows host, VMware guests held only on local disks, no cloud service in the loop. I want power state, snapshots and VMX parameters from the chat, and the plugin should locate the VMware CLI without me editing PATH.

- persona: `security_privacy` · seed: `scientificmaniac/dsh-vm-control` · relevant 1 / ambiguous 0
- 约束条件: Windows host; VMware guests on local disks only; no cloud service; power state, snapshots and VMX parameters from the chat; locate the VMware CLI without editing PATH

**Relevant repos**

- `scientificmaniac/dsh-vm-control` (seed) · ✅ full — vmrun discovery tries vmrunPath, VMRUN_PATH, Windows registry, install dirs then PATH; validator confirms power/snapshot/VMX tools.

**Evidence**

- [dsh-vm-control > Requirements] "`vmrun` discovery order: explicit `vmrunPath` → `VMRUN_PATH` → Windows registry (`HKLM\SOFTWARE\...\VMware Workstation|Player`) → common install dirs → `PATH`."
  - source: https://cdn.jsdelivr.net/gh/scientificmaniac/dsh-vm-control@HEAD/README.md

**Validator:** accepted — States real VMware needs (power state, snapshots, VMX) plus PATH-free vmrun discovery; dsh-vm-control documents all three tools and the discovery order.

### 22. `q-security_privacy-012` · dev · hard/specific

**Query（逐字）:** Web profile on my own machine: keep the denials and failed gates from each session as local project rules, with the only artefact written inside the harness home directory and nothing shipped to a third party.

- persona: `security_privacy` · seed: `JayYuen666/dsh-lesson-loop` · relevant 1 / ambiguous 0
- 约束条件: web profile on the local machine; denials and failed gates become local project rules; only artefact written inside the harness home; nothing sent to a third party

**Relevant repos**

- `JayYuen666/dsh-lesson-loop` (seed) · ✅ full — Data/privacy row puts the event stream at $DSH_HOME/cache/lesson-loop/events.jsonl; validator confirms denials and gate failures become local rules.

**Evidence**

- [Data and privacy] "Written to disk      | The event stream at `$DSH_HOME/cache/lesson-loop/events.jsonl`"
  - source: https://raw.githubusercontent.com/JayYuen666/dsh-lesson-loop/HEAD/README.md

**Validator:** accepted — Describes turning denials and gate failures into local project rules stored only under $DSH_HOME; lesson-loop's tagline and Data/privacy table match.

### 23. `q-security_privacy-013` · test · hard/specific

**Query（逐字）:** Desktop profile, and it has to bring its own pinned Node runtime from official sources - no global npm installs, and my system Node, shell PATH and npmrc left exactly as they are, even if the first start downloads a few hundred megabytes.

- persona: `security_privacy` · seed: `ferrisching/dsh-reakit` · relevant 1 / ambiguous 3
- 约束条件: desktop profile; own pinned Node runtime from official sources; no global npm installs; system Node, shell PATH and npmrc unchanged; large first-start download acceptable

**Relevant repos**

- `ferrisching/dsh-reakit` (seed) · ✅ full — Quote: first start provisions pinned Node 24.22.1 and REA 6.9.0 from official sources, no global npm i -g, system Node/PATH/npmrc untouched.

**Ambiguous repos**

- `mymde/deepseek-mate` · 审计建议: keep_ambiguous — Downloads its own Electron runtime with no toolchain, but that is not a pinned Node runtime and it may reuse an existing install.
- `omdsh-plugins/omdsh-remdev` · 审计建议: keep_ambiguous — Vendors pnpm and resolves node rather than relying on PATH, but framed around remote-dev setup, not a pinned runtime for the profile.
- `ricardochen1996/dsh-browser-use` · 审计建议: keep_ambiguous — Builds an isolated .venv with nothing installed by hand, but relies on DSH-bundled or system Python and Node 22, not a pinned Node runtime.

**Evidence**

- [dsh-reakit > ✨ Features] "the first start provisions pinned Node 24.22.1 and REA 6.9.0 from official sources with a fully locked dependency graph. No global `npm i -g rea-agents`, and your system Node, shell `PATH` and user `npmrc` are never touched"
  - source: https://raw.githubusercontent.com/ferrisching/dsh-reakit/HEAD/README.md

**Validator:** accepted — Desktop profile with a self-provisioned pinned Node runtime, no global installs and untouched system Node/PATH/npmrc is reakit's Features bullet; no name leaked.

### 24. `q-security_privacy-014` · dev · medium/specific

**Query（逐字）:** Signing in through my existing consumer subscription in a browser beats pasting yet another API key - and on uninstall, the CLI login file the plugin never created should still be sitting there.

- persona: `security_privacy` · seed: `songoao25/dsh-chatgpt-sub` · relevant 3 / ambiguous 4
- 约束条件: browser sign-in with an existing consumer subscription; no API key pasting; uninstall leaves the CLI login file the plugin never created

**Relevant repos**

- `NOirBRight/dsh-llm-cursor` (expansion) · ✅ full — Reason: browser PKCE sign-in with an existing Cursor subscription; stores only $DSH_HOME/cursor-oauth.json and never touches CLI credential files.
- `shaneconner/dsh-provider-login` (expansion) · ✅ full — Reason: browser sign-in for ChatGPT Plus/Claude Pro instead of an API key; writes the harness credential store, not the CLI's own file.
- `songoao25/dsh-chatgpt-sub` (seed) · ✅ full — Uninstall keeps ~/.codex/auth.json (the Codex CLI's own sign-in) and removes only this plugin's binding and the DSH entries it manages.

**Ambiguous repos**

- `hviana/dsh-cli-bridge` · 审计建议: keep_ambiguous — Runs Claude Code/Codex with isolated multi-account logins, but no browser subscription sign-in or uninstall credential preservation shown.
- `tako-dev/dsh-tako` · 审计建议: keep_ambiguous — Browser PKCE sign-in to Tako instead of pasting a key, but it is a service account login and uninstall handling is not shown.
- `thayronarrais/dsh-bridge-subscriptions` · 审计建议: keep_ambiguous — Routes agents through already-signed-in subscription CLIs, but no browser login flow or uninstall behaviour is shown.
- `wanzdoan/agy2dsh` · 审计建议: keep_ambiguous — Runs on an Antigravity subscription with no API key, but the browser login belongs to the external agy CLI and uninstall is unaddressed.

**Evidence**

- [ChatGPT Subscription > Uninstall and roll back] "Uninstalling keeps `~/.codex/auth.json` (the Codex CLI's own sign-in) and removes this plugin's binding and the DSH entries it manages."
  - source: https://cdn.jsdelivr.net/gh/songoao25/dsh-chatgpt-sub@HEAD/README.md

**Validator:** accepted — Consumer-subscription browser sign-in plus uninstall preserving the Codex CLI login file matches chatgpt-sub's Uninstall section; no name leaked.

### 25. `q-security_privacy-015` · test · hard/specific

**Query（逐字）:** A messenger bridge where every conversation scene is authorised on its own, the release is pinned by version with a checksum I can verify, and the default footing is observe only.

- persona: `security_privacy` · seed: `jeskoky-pixel/amadeus-qq` · relevant 1 / ambiguous 1
- 约束条件: messenger bridge; per-conversation authorization; release pinned by version with verifiable checksum; observe-only default

**Relevant repos**

- `jeskoky-pixel/amadeus-qq` (seed) · ✅ full — Release status: install the pinned version and verify the release checksum; validator adds per-scene authorization and observe-only start.

**Ambiguous repos**

- `jiangdunchun/dsh-feishu-beacon` · 审计建议: keep_ambiguous — Feishu messenger integration for task notifications, but nothing on per-conversation authorization, pinned checksums or observe-only default.

**Evidence**

- [Amadeus QQ > Release status] "Install the pinned version and verify the release checksum. Later main changes do not change this immutable archive."
  - source: https://raw.githubusercontent.com/jeskoky-pixel/amadeus-qq/HEAD/README.md

**Validator:** accepted — Per-scene authorization, a pinned checksum-verified release and observe-only start are documented in amadeus-qq's Release status and Install sections.

### 26. `q-technical_power_user-011` · dev · medium/specific

**Query（逐字）:** Running DSH 0.2.2-rc.1 on a box with no search API subscription: I need a web search backend that works with zero keys, optionally pointed at my own SearXNG instance, with nothing beyond Node's built-in fetch installed.

- persona: `technical_power_user` · seed: `natgurlain/dsh-free-web-search` · relevant 5 / ambiguous 0
- 约束条件: DSH 0.2.2-rc.1; no search API subscription or keys; optional self-hosted SearXNG instance; no dependencies beyond Node built-in fetch

**Relevant repos**

- `Jfreey/dsh-searxng-search` (expansion) · ✅ full — Credential-free SearXNG provider that can install or reuse an instance; covers keyless search with own SearXNG. The 0.2.2-rc.1 pin and fetch-only footprint are not stated.
- `bon3less/maxwell-feng_dsh-searxng-web` (expansion) · ✅ full — Backs native web_search with a self-hosted SearXNG, keyless and vendor-free; no version conflict is stated.
- `ddowbnac/dsh-web-search-local` (expansion) · ✅ full — Keyless DuckDuckGo/Bing/Wikipedia metasearch with no account or API key; it has no SearXNG endpoint, which the query makes optional.
- `mercurynomercy/dsh-custom-search-fetch` (expansion) · ✅ full — Keyless SearXNG-backed provider for DSH >=0.2.2-rc.1, matching the query version pin and zero-key requirement.
- `natgurlain/dsh-free-web-search` (seed) · ✅ full — Backends list includes searxng plus keyless duckduckgo/wikipedia/hackernews; a local SearXNG base URL is configurable per the validator. Dependency footprint is not in the quote.

**Evidence**

- [dsh-free-web-search > Configuration] "    backends: ['tavily', 'brave', 'searxng', 'duckduckgo', 'wikipedia', 'hackernews']"
  - source: https://cdn.jsdelivr.net/gh/natgurlain/dsh-free-web-search/HEAD/README.md

**Validator:** accepted — Keyless backends including searxng/duckduckgo, an optional SearXNG instance, no runtime deps beyond fetch and the DSH 0.2.2-rc.1 pin are all documented.

### 27. `q-technical_power_user-012` · dev · medium/specific

**Query（逐字）:** On DSH 0.2.1 and Node 22.19 I want MCP servers defined per repository, mounted only for sessions whose working directory is inside that project, and torn down when the session ends so nothing leaks between repos.

- persona: `technical_power_user` · seed: `micln/dsh-mcp-autoload` · relevant 3 / ambiguous 1
- 约束条件: DSH 0.2.1; Node 22.19; MCP servers defined per repository; mounted only for sessions whose cwd is inside that project; torn down at session end so nothing leaks between repos

**Relevant repos**

- `borgez/dsh-project-mcp` (expansion) · ✅ full — Projects declare their own MCP servers; they mount only for sessions in that project and release on agent disposal/idle.
- `inkyi/dsh-mcp-management` (expansion) · ✅ full — Each workspace gets its own MCP server list, mounted on each session's agent scope; explicit session-end teardown is implied by that scope but not quoted.
- `micln/dsh-mcp-autoload` (seed) · ✅ full — Evidence shows the DSH >=0.2.1-0 and Node ^22.19/24 gate; per-repo mounting and teardown are in the Behavior section per the validator, not in the quoted line.

**Ambiguous repos**

- `troytse/dsh-plugin-codegraph-project` · 审计建议: keep_ambiguous — Project-scoped mounting and release on session close fit, but it is hardwired to one CodeGraph server instead of user-defined per-repo MCP servers.

**Evidence**

- [dsh-mcp-autoload > Install] "Requires DSH `>=0.2.1-0 <0.3.0` and Node.js `^22.19.0 || >=24.0.0`."
  - source: https://cdn.jsdelivr.net/gh/micln/dsh-mcp-autoload@HEAD/README.md

**Validator:** accepted — Behavior documents per-session mounting whose connections close on disposal, with independent per-project manifests; Install pins DSH >=0.2.1 and Node 22.19/24.

### 28. `q-technical_power_user-013` · test · easy/specific

**Query（逐字）:** Windows 10 desktop profile, Node 20 only, and I want a native toast in the corner whenever an approval prompt or a finished run needs me, with per-event delays I can tune and no external service.

- persona: `technical_power_user` · seed: `FANLS05/dsh-desktop-notifications` · relevant 5 / ambiguous 2
- 约束条件: Windows 10; desktop profile; Node 20; native corner toast; notify on approval prompt or finished run; tunable per-event delays; no external service

**Relevant repos**

- `FANLS05/dsh-desktop-notifications` (seed) · ✅ full — Install requirements state Windows 10/11, the desktop profile and Node 20+; per-event approval/question delays per the validator.
- `FlyGame91/dsh-helper` (expansion) · ⚠️ partial — Native Windows toast for approval and completion with zero deps, but only per-type on/off toggles are documented, not tunable per-event delays; desktop-profile and Node 20 support are not stated.
- `JamesYasR/dsh-system-notify` (expansion) · ✅ full — WinRT toasts for approval needed and turn complete, with per-event cooldowns/rate control and no external service.
- `ltao0829/dsh-task-notify` (expansion) · ⚠️ partial — Approval/review-needed and turn completion with corner toast plus OS notification, but the config documented is per-event triggers and toast position/duration, not delays.
- `nishit130/dsh-notification` (expansion) · ⚠️ partial — Native PowerShell toast on both events with per-event switches, but no tunable per-event delays; desktop profile and Node 20 are not stated.

**Ambiguous repos**

- `knownothing114/dsh-notify` · 审计建议: keep_ambiguous — Covers approval and finished-run events, but on Windows it raises a PowerShell popup rather than a native corner toast.
- `nanshang328/dsh-desk-card` · 审计建议: keep_ambiguous — Bottom-right cards with per-event auto-close timeouts and no network, but explicitly not a system toast.

**Evidence**

- [dsh-desktop-notifications > Install] "Requirements: Windows 10/11, DSH with the desktop profile, Node 20+ (the host supplies it)."
  - source: https://raw.githubusercontent.com/FANLS05/dsh-desktop-notifications/HEAD/README.md

**Validator:** accepted — Install requirements list Windows 10/11, the desktop profile and Node 20+, and the config exposes per-event approval/question delays.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (medium) `FlyGame91/dsh-helper`: Only per-type toggles/switches (FlyGame91, nishit130) or position/duration (ltao0829) are documented, not the tunable per-event delays the query requires; 3 of 5 relevant repos miss it.

**→ 建议人工重点复核**

### 29. `q-technical_power_user-014` · test · medium/specific

**Query（逐字）:** I want to reach my local harness from my phone while I am on cellular, with a password and paired devices in front of it, and the harness must not already be listening on 0.0.0.0 when it starts.

- persona: `technical_power_user` · seed: `sorsama/deepseek-harness-relay` · relevant 3 / ambiguous 1
- 约束条件: reach the local harness from a phone on cellular; password authentication; paired devices; harness must not be listening on 0.0.0.0 at startup

**Relevant repos**

- `aliezsq/dsh-aug-remote` (expansion) · ⚠️ partial — Phone PWA with pairing codes and revocable paired devices plus a loopback-only gateway; no password gate is documented.
- `sorsama/deepseek-harness-relay` (seed) · ✅ full — Quick start says to delete any 0.0.0.0 harness binding; the relay provides password and device pairing per the validator.
- `sunrulin123/dsh-community-web-ui` (expansion) · ⚠️ partial — QR-paired mobile access with revocable device sessions and a Cloudflare tunnel while the bind stays loopback; no password gate is documented.

**Ambiguous repos**

- `kjx-talesofai/dsh-plugin-tailscale-remote` · 审计建议: keep_ambiguous — Gives cellular access without 0.0.0.0, but auth is Tailscale plus a per-process token, not a password with paired devices.

**Evidence**

- [dsh-relay > Quick start] "If `~/.dsh/profiles/web/cordis.patch.yml` binds the harness to `0.0.0.0`, delete that row."
  - source: https://cdn.jsdelivr.net/gh/sorsama/deepseek-harness-relay@HEAD/README.md

**Validator:** accepted — Quick start requires removing any 0.0.0.0 harness binding, and remote access is a relay with password and device pairing.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (medium) `sunrulin123/dsh-community-web-ui`: QR pairing covers paired devices, but no password gate is documented; aliezsq/dsh-aug-remote is likewise pairing-code-only, so 2 of 3 relevant repos miss the password requirement.

**→ 建议人工重点复核**

### 30. `q-troubleshooting-011` · test · medium/specific

**Query（逐字）:** I want a still image or a looping video sitting behind translucent panels in the chat UI, but I'm limited to the web profile, my host build is a 0.2.2 release candidate, and there's no compiler installed on this machine.

- persona: `troubleshooting` · seed: `bigm4ngo/dsh-skin` · relevant 3 / ambiguous 0
- 约束条件: a still image or looping video behind translucent panels in the chat UI; web profile only; host build is a 0.2.2 release candidate; no compiler installed, so no build step

**Relevant repos**

- `Hwayn-pixel/dsh-image-skin` (expansion) · ✅ full — Reason: user images, GIFs and looping video behind translucent panels in the DSH web UI, installed per web profile from npm with no build (expansion reason only; the 0.2.2-rc range is not restated).
- `bigm4ngo/dsh-skin` (seed) · ✅ full — Quoted: Requirements pin dsh 0.2.2-rc.x (the plugin manager refuses anything outside it) and the web profile; the intro offers image or video backgrounds with no build step.
- `whiskypr1est/dsh-bg-image` (expansion) · ⚠️ partial — Reason shows only custom chat wallpaper with translucent frosted panels and readability masks - the visual surface alone; web-profile support, the 0.2.2-rc host build and a no-build install are not shown.

**Evidence**

- [dsh-skin > Requirements] "- dsh **0.2.2-rc.x**. The client peers are pinned to that range; the plugin manager refuses anything   outside it rather than half-loading."
  - source: https://raw.githubusercontent.com/bigm4ngo/dsh-skin/HEAD/README.md
- [dsh-skin > Requirements] "- The **web** profile (`dsh web`). The desktop app loads its client differently and is not supported   yet."
  - source: https://raw.githubusercontent.com/bigm4ngo/dsh-skin/HEAD/README.md

**Validator:** accepted — Requirements pin 0.2.2-rc.x and web-only, and the intro offers image or video backgrounds with no build step, matching the stacked constraints.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (medium) `whiskypr1est/dsh-bg-image`: Four constraints, but the reason shows only the wallpaper/frosted-panel surface: web-profile support, the 0.2.2-rc pin and a no-build install are unevidenced, so one requirement is covered.

**→ 建议人工重点复核**

### 31. `q-troubleshooting-012` · test · medium/specific

**Query（逐字）:** Windows, desktop app: pressing Add workspace keeps opening the in-app directory browser. I want the real system folder dialog instead, and it has to survive the next app update without being dropped into Program Files.

- persona: `troubleshooting` · seed: `liell/dsh-workspace-explorer-picker` · relevant 2 / ambiguous 0
- 约束条件: Windows; desktop app; Add workspace should open the real system folder dialog, not the in-app browser; must survive the next app update without landing in Program Files

**Relevant repos**

- `liell/dsh-workspace-explorer-picker` (seed) · ✅ full — Quoted: Windows-only Explorer chooser, installed under $DSH_HOME (user profile) and never inside Program Files, so it survives DSH Desktop updates.
- `lihongxu0221/dsh-workspace-ui` (expansion) · ✅ full — Reason: routes workspace folder selection to the desktop OS folder dialog (__DSH_DIRECTORY_PICKER__) instead of the in-app browser; update survival is not restated (expansion reason only).

**Evidence**

- [dsh-workspace-explorer-picker > Requirements] "| OS | **Windows** (the Explorer chooser is a Windows-only shell feature) |"
  - source: https://raw.githubusercontent.com/liell/dsh-workspace-explorer-picker/HEAD/README.md
- [dsh-workspace-explorer-picker > Features] "- **Survives DSH Desktop updates**: installed under `$DSH_HOME` (user profile),   never inside `Program Files`."
  - source: https://raw.githubusercontent.com/liell/dsh-workspace-explorer-picker/HEAD/README.md

**Validator:** accepted — Requirements make the Windows desktop constraint explicit and Features cover surviving updates under $DSH_HOME rather than Program Files.

### 32. `q-troubleshooting-013` · dev · hard/specific

**Query（逐字）:** Our network blocks most search backends and I only run the web profile on Node 20. I want to hop between engines from the composer without opening Settings or typing a slash command, and I already know that won't fix authentication or blocked hosts.

- persona: `troubleshooting` · seed: `Hudson-Junior-Wang/dsh-search-switcher` · relevant 1 / ambiguous 1
- 约束条件: hop between search engines from the composer; without opening Settings or typing a slash command; web profile on Node 20; accepted that this will not fix authentication or blocked hosts

**Relevant repos**

- `Hudson-Junior-Wang/dsh-search-switcher` (seed) · ✅ full — Quoted: the switcher changes the preferred provider, requires the web profile with Node.js 20+, and states it does not bypass provider authentication or network restrictions.

**Ambiguous repos**

- `NaivG/dsh-network` · 审计建议: keep_ambiguous — Multi-engine search with per-call engine pinning could serve engine hopping, but its engine choice lives in Settings and a sidebar panel, which this query rules out; the excerpt cannot settle which surface wins.

**Evidence**

- [dsh-search-switcher > Requirements] "The switcher only changes the preferred provider. It does not bypass provider authentication, API-key requirements, or network restrictions."
  - source: https://raw.githubusercontent.com/Hudson-Junior-Wang/dsh-search-switcher/HEAD/README.md
- [dsh-search-switcher > Requirements] "- DeepSeek Harness Web profile with Node.js 20 or newer."
  - source: https://raw.githubusercontent.com/Hudson-Junior-Wang/dsh-search-switcher/HEAD/README.md

**Validator:** accepted — The composer switcher without Settings or slash commands plus the web-profile/Node 20 requirement and the auth/network caveat are all documented.

### 33. `q-troubleshooting-014` · test · hard/specific

**Query（逐字）:** My terminal front-end still shows the agent as busy after a request has finished: its readiness check wants a terminal status, but the harness hook reports only HTTP events. I'm on Node 22.19 with an existing TUI profile.

- persona: `troubleshooting` · seed: `Alex-wangyang/dsh-orca-terminal-status` · relevant 2 / ambiguous 0
- 约束条件: terminal front-end still shows the agent busy after the request finished; the readiness check wants a terminal status, but the hook reports only HTTP events; Node 22.19; existing TUI profile

**Relevant repos**

- `Alex-wangyang/dsh-orca-terminal-status` (seed) · ✅ full — Quoted: the Why section explains the HTTP-event vs tui-idle mismatch, and Install gives Node.js ^22.19.0 || >=24 with an existing DSH TUI profile.
- `dsh-plugin-collection/dsh-herdr-site` (expansion) · ✅ full — Reason: reports the agent's working/idle state to a terminal workspace manager, giving the TUI the terminal status it lacks (expansion reason only; Node range not restated).

**Evidence**

- [DSH Orca Terminal Status > Why] "With Orca 1.4.220, DSH can finish a request while Orca still waits for `tui-idle`: DSH's Claude-compatible hooks report HTTP events, whereas that readiness check expects terminal status."
  - source: https://raw.githubusercontent.com/Alex-wangyang/dsh-orca-terminal-status/HEAD/README.md
- [DSH Orca Terminal Status > Install] "Use Node.js `^22.19.0 || >=24` and an existing DSH TUI profile. Install exactly once: do not combine this bundle with a manually inserted copy of the plugin or an Orca release that already emits the same DSH PTY status."
  - source: https://raw.githubusercontent.com/Alex-wangyang/dsh-orca-terminal-status/HEAD/README.md

**Validator:** accepted — The Why section explains the HTTP-event versus terminal-status mismatch, and Install gives the Node range and existing TUI profile.

### 34. `q-troubleshooting-015` · test · hard/specific

**Query（逐字）:** Windows machine, private npm scope: the install dies with a 401, and the background daemon my browser automation depends on either outlives the harness or exits the second it starts.

- persona: `troubleshooting` · seed: `XFY9326/dsh-bsk-daemon` · relevant 2 / ambiguous 0
- 约束条件: Windows machine; install from a private npm scope dies with a 401; background daemon must not outlive the harness; daemon must not exit the second it starts; browser automation depends on that daemon

**Relevant repos**

- `XFY9326/dsh-bsk-daemon` (seed) · ✅ full — Quoted troubleshooting rows cover the 401/403 from npm.pkg.github.com (token missing read:packages) and the daemon exiting immediately, with the foreground-command and bskPath checks.
- `like999888999-ui/dsh-bsk-daemon` (expansion) · ✅ full — Reason: starts the bsk daemon on demand and exits it when idle inside DSH on Windows, which is the outlives-the-harness half of the complaint (expansion reason only; the 401 path is not covered).

**Evidence**

- [dsh-bsk-daemon > Troubleshooting] "| Install fails with 401/403 from `npm.pkg.github.com` | Your npm token is missing or lacks `read:packages`; redo the auth step |"
  - source: https://raw.githack.com/XFY9326/dsh-bsk-daemon/HEAD/README.md
- [dsh-bsk-daemon > Troubleshooting] "| Daemon exits immediately | Run the configured command manually (`bsk daemon start --foreground`) to see the error; check `bskPath` |"
  - source: https://raw.githack.com/XFY9326/dsh-bsk-daemon/HEAD/README.md

**Validator:** accepted — The troubleshooting table covers the 401 from the private scope and the daemon dying immediately at startup.

### 35. `q-vague_requirement-011` · dev · medium/specific

**Query（逐字）:** I want copies of my chats and settings made on a timer, old copies cleaned up so the folder doesn't grow forever, and a couple of extra folders of mine included — as plain zip files I can move around myself.

- persona: `vague_requirement` · seed: `a903067276-rgb/dsh-backup` · relevant 1 / ambiguous 1
- 约束条件: scheduled timer backups; retention cleanup of old copies; include extra custom folders; plain zip archives I can move

**Relevant repos**

- `a903067276-rgb/dsh-backup` (seed) · ✅ full — Feature table has scheduled backups on a timer, rotation keeping the latest N, custom directories and .zip archives.

**Ambiguous repos**

- `furkancak1r/dsh-composer-plus` · 审计建议: keep_ambiguous — Makes and restores backup archives of the DSH home, but scheduling, retention, custom folders and zip output are not shown.

**Evidence**

- [dsh-backup 📦 > Usage] "Settings: backup folder, schedule toggle + interval (hours), retention count, custom directories (one absolute path per line)"
  - source: https://raw.githubusercontent.com/a903067276-rgb/dsh-backup/HEAD/README.md

**Validator:** accepted — README confirms scheduled .zip archives with retention rotation, backup-folder interval and custom directories.

### 36. `q-vague_requirement-012` · test · hard/specific

**Query（逐字）:** I run the harness on my Mac and want to dictate from a second Mac over the network, but I don't want just anyone on the LAN starting a recording — both ends should have to know the same secret.

- persona: `vague_requirement` · seed: `nonmean/dsh-audio-input` · relevant 1 / ambiguous 0
- 约束条件: harness on a Mac; dictate from a second Mac over the network; not open to anyone on the LAN; shared secret on both ends

**Relevant repos**

- `nonmean/dsh-audio-input` (seed) · ✅ full — Remote token must match exactly on the remote helper and leaving it unset disables remote dictation, gating LAN access behind the shared secret.

**Evidence**

- [dsh-audio-input > Setup — Server side > 2. Configure the remote token] "The token is a password you invent — it must match exactly on the remote helper (see below). Leaving it unset disables remote dictation entirely."
  - source: https://cdn.jsdelivr.net/gh/nonmean/dsh-audio-input@HEAD/README.md

**Validator:** accepted — Remote dictation is gated by a shared token that must match on both ends and is disabled when unset; the second-Mac requirement is documented.

### 37. `q-vague_requirement-013` · test · medium/specific

**Query（逐字）:** I'm on Windows but my code lives inside WSL, and the workspace picker only offers Windows drives. I want to browse the Linux side, including mounted Windows drives, without registering IM workspaces.

- persona: `vague_requirement` · seed: `173787247/dsh-wsl-picker` · relevant 4 / ambiguous 0
- 约束条件: Windows host with code in WSL; browse the Linux side including mounted Windows drives; do not register IM workspaces

**Relevant repos**

- `173787247/dsh-wsl-picker` (seed) · ✅ full — Where-it-sits says it lists WSL directories under / and /mnt so a workspace can be picked, and does not register IM workspaces.
- `MFJip612/dsh-remote-wsl` (expansion) · ✅ full — Connect WSL entry picks a distribution and browses Linux folders for a workspace, with tools running Linux-side.
- `WilliamShi666/dsh-wsl-workspace-picker` (expansion) · ✅ full — Replaces the stock workspace browse dialog in both directory-flow slots with a WSL-aware picker rather than Windows-only drives.
- `dsh-wsl-workspace-maintainers/dsh-wsl-workspace` (expansion) · ✅ full — Add WSL workspace dialog browses the distribution tree or absolute Linux paths and creates a normal workspace, not IM workspaces.

**Evidence**

- [dsh-wsl-picker > Where it sits] "Lists WSL directories under / and /mnt so a workspace can be picked. It does not register IM workspaces."
  - source: https://raw.githubusercontent.com/173787247/dsh-wsl-picker/HEAD/README.md

**Validator:** accepted — Where-it-sits confirms listing WSL dirs under / and /mnt and explicitly not registering IM workspaces.

### 38. `q-vague_requirement-014` · test · hard/specific

**Query（逐字）:** I want to reach the web UI on my Linux box from my phone over the public internet. I already have Node 22.13 and pnpm, and I'd rather one command set up nginx and the certificates for me.

- persona: `vague_requirement` · seed: `solla-h/dsh-plugin-mobile-gateway` · relevant 3 / ambiguous 2
- 约束条件: Linux host; reach the web UI from a phone over the public internet; work with the installed Node 22.13 and pnpm; one command sets up nginx; certificates set up for me

**Relevant repos**

- `hxy91819/dsh-auth` (expansion) · ⚠️ partial — Managed Caddy with automatic Let's Encrypt certificates and a one-command setup, but it is not nginx and it requires Node 24.7 or newer.
- `solla-h/dsh-plugin-mobile-gateway` (seed) · ✅ full — Public-IP pairing; setup-helper installs Nginx, Certbot and renewal timers, and it requires Node 22.13 or newer plus pnpm 11.9.x.
- `sorsama/deepseek-harness-relay` (expansion) · ⚠️ partial — Relay gets a phone in over HTTPS with its own or self-signed certificate, but it is a standalone relay rather than the requested one-command nginx plus Certbot setup.

**Ambiguous repos**

- `Clarklevis1995/dsh-plugin-mobile-gateway` · 审计建议: keep_ambiguous — README has the public-IP Linux one-command Nginx+Certbot flow, so the stated LAN/Tailscale reason is wrong; Node 24.9+ versus the stated Node 22.13 keeps it out of full relevance.
- `opentandem/dsh-phone` · 审计建议: keep_ambiguous — Phone pairing goes through the OpenTandem service with a background runner; no nginx or certificate self-hosting.

**Evidence**

- [dsh-plugin-mobile-gateway > Public-IP Pairing on Linux Servers > 2. Install the System Helper] "`setup-helper` installs Nginx, Certbot, the system Helper, and certificate renewal timers. It does not reinstall or update the plugin."
  - source: https://cdn.jsdelivr.net/gh/solla-h/dsh-plugin-mobile-gateway@HEAD/README.md
- [dsh-plugin-mobile-gateway > Install the Plugin] "Requires Node.js 22.13 or newer and pnpm 11.9.x."
  - source: https://cdn.jsdelivr.net/gh/solla-h/dsh-plugin-mobile-gateway@HEAD/README.md

**Validator:** accepted — Public-IP Linux pairing plus setup-helper installing Nginx/Certbot, with the exact Node 22.13/pnpm prerequisite, covers every stated condition.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (medium) `hxy91819/dsh-auth`: Labeled relevant but uses a managed Caddy, removed the Nginx flags and needs Node 24.7+, while the query asks for nginx and states Node 22.13.
- **ambiguous_reconfirm** (low) `Clarklevis1995/dsh-plugin-mobile-gateway`: Reason says public-IP nginx pairing is absent, but the README documents a one-command Nginx+Certbot public-IP setup; only Node 24.9+ against 22.13 still separates it.

**→ 建议人工重点复核**

### 39. `q-vague_requirement-015` · dev · hard/specific

**Query（逐字）:** I want realtime voice inside the harness, I sign in with my ChatGPT account, and I am not interested in setting up local speech-to-text or text-to-speech.

- persona: `vague_requirement` · seed: `aa2246740/dsh-livevoice` · relevant 1 / ambiguous 0
- 约束条件: realtime voice inside the harness; sign in with a ChatGPT account; no local speech-to-text or text-to-speech setup

**Relevant repos**

- `aa2246740/dsh-livevoice` (seed) · ✅ full — Auth section requires a ChatGPT/Codex OAuth sign-in and rules out a platform API key; the plugin is cloud realtime voice, not local STT/TTS.

**Evidence**

- [dsh-livevoice > Auth: OAuth is required] "Live voice **cannot** use a normal OpenAI platform API key or the default DeepSeek LLM login."
  - source: https://raw.githubusercontent.com/aa2246740/dsh-livevoice/HEAD/README.md

**Validator:** accepted — Auth section requires a ChatGPT/Codex OAuth sign-in and rules out API keys, and the plugin is cloud realtime voice rather than local STT/TTS.

### 40. `q-web_profile-011` · test · hard/specific

**Query（逐字）:** I work on Linux and macOS, never Windows, and want a full editor drawer beside the chat on a single-user localhost box.

- persona: `web_profile` · seed: `iMMIQ/dsh-code-server` · relevant 2 / ambiguous 0
- 约束条件: Linux and macOS only, never Windows; full editor drawer beside the chat; single-user localhost box

**Relevant repos**

- `iMMIQ/dsh-code-server` (seed) · ✅ full — Quoted Requirements: 'Linux or macOS on x86-64 or ARM64 - Windows is not supported' and a trusted single-user localhost setup; the editor drawer is the plugin's own premise.
- `k-ying/dsh-vsceditor` (expansion) · ✅ full — Reason: full code-server/VS Code editor drawer beside the chat, loopback-only and scoped to single-user dev machines; nothing conflicts with the Linux/macOS target.

**Evidence**

- [dsh-code-server > Requirements] "- Linux or macOS on x86-64 or ARM64 — Windows is not supported"
  - source: https://raw.githubusercontent.com/iMMIQ/dsh-code-server/HEAD/README.md
- [dsh-code-server > Requirements] "- A trusted, single-user localhost setup (see [Security](#security))"
  - source: https://raw.githubusercontent.com/iMMIQ/dsh-code-server/HEAD/README.md

**Validator:** accepted — Requirements confirm Linux/macOS only on a trusted single-user localhost box, and the README docks a full VS Code drawer beside the conversation.

### 41. `q-web_profile-012` · test · hard/specific

**Query（逐字）:** On Windows 11 I want native balloon popups when a session is created, starts, finishes or errors, including headless runs from outside the GUI, but only for two workspace prefixes I name.

- persona: `web_profile` · seed: `hsiu1214/dsh-a2a-notify` · relevant 1 / ambiguous 1
- 约束条件: Windows 11 host; native balloon popups; session created/started/finished/errored events; headless runs from outside the GUI; only two workspace prefixes I name

**Relevant repos**

- `hsiu1214/dsh-a2a-notify` (seed) · ⚠️ partial — Quoted Install confirms Windows 10/11 balloons (PowerShell 5.1 + WinForms) and Configuration keeps external runs loud; the two-prefix gate and the created/started events are not supported by the quotes.

**Ambiguous repos**

- `suleymanyaryev/dsh-notification-badge` · 审计建议: keep_ambiguous — Native host/browser notifications on turn finish/error/approval could be the balloon surface, but there are no created/started events and no workspace-prefix filter.

**Evidence**

- [dsh-a2a-notify > Install] "Windows 10/11 only (the dispatcher needs PowerShell 5.1 + WinForms, both inbox)."
  - source: https://raw.githubusercontent.com/hsiu1214/dsh-a2a-notify/HEAD/README.md
- [dsh-a2a-notify > Configuration] "`notifyWorkspaces` silences your own GUI chats (e.g. the workspace you type in) while keeping external dispatchers loud. Sessions with an unknown cwd always notify."
  - source: https://raw.githubusercontent.com/hsiu1214/dsh-a2a-notify/HEAD/README.md

**Validator:** accepted — Windows-only balloon dispatcher covers the session events, and notifyWorkspaces is a cwd-prefix allowlist that keeps external runs loud.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `hsiu1214/dsh-a2a-notify`: Validator reads this as a cwd-prefix allowlist, but the line says notifyWorkspaces silences your own GUI chats and unknown-cwd sessions always notify, so 'only two prefixes I name' is unsupported.

**→ 建议人工重点复核**

### 42. `q-web_profile-013` · test · hard/specific

**Query（逐字）:** Two local apps should drive each other over a bridge bound to loopback on an ephemeral port, with a bearer token in a private file and destructive actions refused without an explicit confirm.

- persona: `web_profile` · seed: `Wolfloiz/plugin-janus` · relevant 2 / ambiguous 0
- 约束条件: two local apps drive each other over a bridge; bridge bound to loopback; ephemeral port; bearer token in a private file; destructive actions refused without explicit confirm

**Relevant repos**

- `Wolfloiz/plugin-janus` (seed) · ⚠️ partial — Quoted Security lines give 127.0.0.1-only binding, an ephemeral port and a 32-byte token in ~/.dsh/janus/bridge.json; two-way app control and the confirm gate are not quoted.
- `google-q-dot/dsh-mcp-bridge` (expansion) · ⚠️ partial — Reason covers loopback, ephemeral port, bearer token and a 0600 discovery file, but no explicit-confirm gate for destructive actions.

**Evidence**

- [Janus > Requirements] "- DeepSeek Harness `0.2.2-rc.1` (or a compatible `0.2.x`) with the `web` profile."
  - source: https://raw.githack.com/Wolfloiz/plugin-janus/HEAD/README.md
- [Janus > Security] "- The bridge listens on `127.0.0.1` only, on an ephemeral port."
  - source: https://raw.githack.com/Wolfloiz/plugin-janus/HEAD/README.md
- [Janus > Security] "- A 32-byte random bearer token lives in `~/.dsh/janus/bridge.json` with mode"
  - source: https://raw.githack.com/Wolfloiz/plugin-janus/HEAD/README.md

**Validator:** accepted — Security section documents loopback-only ephemeral-port binding, a 0600 token file and confirm:true for destructive kill/close.

### 43. `q-web_profile-014` · dev · hard/specific

**Query（逐字）:** On the 0.2.2 release line I want to attach a note to an approval decision so the model reads my reason on its next step, with the switches kept in this browser only.

- persona: `web_profile` · seed: `FzqxDedafeiyu/dsh-approval-reason-dock` · relevant 1 / ambiguous 0
- 约束条件: DSH 0.2.2 release line; attach a note/reason to an approval decision; model reads the reason on its next step; switches kept in this browser only

**Relevant repos**

- `FzqxDedafeiyu/dsh-approval-reason-dock` (seed) · ⚠️ partial — Quoted Settings keep both switches in localStorage and only change the allow path; the version table marks 0.2.2-rc.1 verified, but the reason reaching the model's next step is not quoted.

**Evidence**

- [dsh-approval-reason-dock > Settings] "Both are stored in the current browser (`localStorage`) and only change the **allow** path"
  - source: https://raw.githubusercontent.com/FzqxDedafeiyu/dsh-approval-reason-dock/HEAD/README.md
- [dsh-approval-reason-dock > Install] "| `0.2.2-rc.1` | `0.1.1`+ | verified (all 0.1.1 real-machine tests ran here) |"
  - source: https://raw.githubusercontent.com/FzqxDedafeiyu/dsh-approval-reason-dock/HEAD/README.md

**Validator:** accepted — Settings describe browser-local switches on the approval allow path, and the version table confirms the 0.2.2 line.

### 44. `q-web_profile-015` · test · medium/specific

**Query（逐字）:** I schedule unattended agent runs that each need their own session and working directory, and those runs should get full file access with no approval prompt while my interactive runs stay sandboxed.

- persona: `web_profile` · seed: `JuuWaii/autodsh` · relevant 3 / ambiguous 0
- 约束条件: scheduled unattended runs; own session per run; own working directory per run; full file access; no approval prompt; interactive runs stay sandboxed

**Relevant repos**

- `GooDAnDReaDY/dsh-cron` (expansion) · ✅ full — Reason: per-task sandbox presets including danger-full-access with approval pinned to never, each task in its own agent session and workspace.
- `JuuWaii/autodsh` (seed) · ✅ full — Quoted Features: each task runs in its own agent session and working directory; the permission table maps danger-full-access + never to unattended long-running tasks.
- `squirrel20/dsh-cron` (expansion) · ✅ full — Reason: host-side unattended jobs, each a one-shot session with per-job working directory and mode/permission knobs.

**Evidence**

- [autodsh — Automation Task Plugin for DeepSeek Harness > Features] "| Execution isolation | Each task runs in its own agent session and working directory; child tasks inherit the parent's workspace and run context |"
  - source: https://raw.githubusercontent.com/JuuWaii/autodsh/HEAD/README.md
- [autodsh — Automation Task Plugin for DeepSeek Harness > Permission Management (Long-term Authorization)] "| `danger-full-access` | full file access | never | Unattended long-running tasks: full permissions, no approval prompts |"
  - source: https://raw.githubusercontent.com/JuuWaii/autodsh/HEAD/README.md

**Validator:** accepted — Features give per-task session and working-directory isolation, and the permission table shows danger-full-access with no approval prompts.

### 45. `q-windows_desktop-011` · dev · hard/specific

**Query（逐字）:** My Windows machine has no git and no Office installed, and the docx-to-PDF conversion has to happen locally through a Python interpreter I point at myself.

- persona: `windows_desktop` · seed: `bauerelizabeth07139/dsh-plugin-dxpdf` · relevant 1 / ambiguous 2
- 约束条件: Windows machine; no git installed; no Office installed; local docx-to-PDF conversion; point at my own Python interpreter

**Relevant repos**

- `bauerelizabeth07139/dsh-plugin-dxpdf` (seed) · ✅ full — Seed evidence: CLI path for a machine where git is missing, pythonPath for a chosen interpreter, and the engine needs no Microsoft Office or LibreOffice.

**Ambiguous repos**

- `SeerableOfficial/dsh-anydoc-markdown` · 审计建议: keep_ambiguous — Converts documents locally through a configured interpreter, but the output is Markdown rather than PDF.
- `wjh-ux/dsh-wechat-media` · 审计建议: keep_ambiguous — office_convert makes docx into PDF via local Python plus the LibreOffice Kit CLI, so it assumes LibreOffice and a fixed interpreter.

**Evidence**

- [dsh-plugin-dxpdf > Install > CLI] "`git ls-remote` and fails with `'git' is not recognized`."
  - source: https://raw.githubusercontent.com/bauerelizabeth07139/dsh-plugin-dxpdf/HEAD/README.md
- [dsh-plugin-dxpdf > Requirements] "**Python ≥ 3.8 on `PATH`** — or pointed at explicitly with `pythonPath` or"
  - source: https://raw.githubusercontent.com/bauerelizabeth07139/dsh-plugin-dxpdf/HEAD/README.md

**Validator:** accepted — Intro says no Office or LibreOffice needed, the CLI covers missing git, and pythonPath points at a chosen interpreter.

### 46. `q-windows_desktop-012` · dev · hard/specific

**Query（逐字）:** I start the harness from a source checkout on Windows with DSH_HOME mapped to a custom drive folder; I need memory that stays in local files under that same root and never invents a second home directory.

- persona: `windows_desktop` · seed: `aqsk-BLG/dsh-memory` · relevant 2 / ambiguous 0
- 约束条件: harness started from a source checkout on Windows; DSH_HOME mapped to a custom drive folder; memory kept in local files under that root; no second home directory invented

**Relevant repos**

- `RocoFish/deepseek-memory` (expansion) · ✅ full — Expansion reason: plain local-file memory; the user tier resolves $DSH_HOME first and a tier whose location is unknown stays off instead of guessing a home.
- `aqsk-BLG/dsh-memory` (seed) · ✅ full — Seed evidence: omit the override so the plugin uses the root already chosen by DSH ($DSH_HOME, else ~/.dsh), so it does not invent a second home.

**Evidence**

- [dsh-file-memory > Configuration] "Advanced explicit override only. Normally omit it so the plugin uses the same root already selected by DSH: `$DSH_HOME`, otherwise DSH's default `~/.dsh`"
  - source: https://raw.githubusercontent.com/aqsk-BLG/dsh-memory/HEAD/README.md

**Validator:** accepted — Configuration says to omit the override so the plugin reuses the existing DSH_HOME root, matching the local-file memory need.

### 47. `q-windows_desktop-013` · dev · hard/specific

**Query（逐字）:** I need release notes and FAQ copy drafted, but the add-on must run no tool code locally, read no files, and reach exactly one outbound host, with the exact price of each call reported.

- persona: `windows_desktop` · seed: `mario03690/dsh-writer` · relevant 1 / ambiguous 0
- 约束条件: release notes and FAQ copy drafted; no tool code runs locally; read no files; exactly one outbound host; exact price per call reported

**Relevant repos**

- `mario03690/dsh-writer` (seed) · ✅ full — Seed evidence: thin config layer only, so no tool code runs locally; outbound HTTPS only to ainetcafe.com; the tool table gives a price per call.

**Evidence**

- [dsh-writer > Install] "Thin config layer only (one `@deepseek-ai/dsh-mcp-client` row, shipped as `cordis.patch.yml`) — no tool code runs on your machine."
  - source: https://cdn.jsdelivr.net/gh/mario03690/dsh-writer@HEAD/README.md
- [dsh-writer > Compatibility & permissions (at a glance)] "Outbound HTTPS to `ainetcafe.com` only, from the MCP client that dsh already ships."
  - source: https://cdn.jsdelivr.net/gh/mario03690/dsh-writer@HEAD/README.md

**Validator:** accepted — Permissions state no local tool code and one outbound host, and the tool table gives a price per call.

### 48. `q-windows_desktop-014` · test · hard/specific

**Query（逐字）:** On Windows I want several candidate patches generated and filtered by my tests before I apply one, but only in a clean git checkout - nothing dirty, no submodules, and no assumption that this isolates anything.

- persona: `windows_desktop` · seed: `Web0926/dsh-llm-verifier` · relevant 1 / ambiguous 0
- 约束条件: Windows; several candidate patches generated; filtered by my tests; clean git checkout (nothing dirty, no submodules); no assumption that it isolates anything

**Relevant repos**

- `Web0926/dsh-llm-verifier` (seed) · ⚠️ partial — Generates 3/5 candidate patches validated against project tests and rejects dirty/submodule checkouts, but 'No Windows support' with Platforms 'macOS and Linux' contradicts the query's Windows constraint.

**Evidence**

- [dsh-llm-verifier > Security boundaries] "It rejects submodules, sparse checkouts, linked worktrees, and uncommitted changes."
  - source: https://raw.githack.com/Web0926/dsh-llm-verifier/HEAD/README.md
- [dsh-llm-verifier > Security boundaries] "but the current public version is **not a container boundary**"
  - source: https://raw.githack.com/Web0926/dsh-llm-verifier/HEAD/README.md

**Validator:** accepted — Intro generates 3-5 candidate patches filtered by project validation; Security boundaries rejects dirty and submodule repos and disclaims isolation.

**⚠️ Audit flags**
- **multi_constraint_mismatch** (high) `Web0926/dsh-llm-verifier`: Query requires Windows, but the seed README says 'No Windows support' and lists Platforms 'macOS and Linux'; the patch-generation half matches, the platform constraint does not.

**→ 建议人工重点复核**

### 49. `q-windows_desktop-015` · dev · hard/specific

**Query（逐字）:** I run the harness from PowerShell and want duplicate reads collapsed plus a completion gate that executes only the verify command I configured myself - the model must never smuggle in its own test command through a tool argument.

- persona: `windows_desktop` · seed: `gongyijie85/dsh-agent-frugality` · relevant 1 / ambiguous 0
- 约束条件: run the harness from PowerShell; duplicate reads collapsed; completion gate runs only my configured verify command; model cannot supply its own test command

**Relevant repos**

- `gongyijie85/dsh-agent-frugality` (seed) · ✅ full — Seed evidence: read-ledger dedup, and frugality_gate runs only the host-configured DSH_FRUGALITY_VERIFY while ignoring tool-provided verify args unless explicitly allowed; Quick start is PowerShell.

**Evidence**

- [dsh-agent-frugality > FAQ & troubleshooting] "`frugality_gate` only runs the host-configured `DSH_FRUGALITY_VERIFY`; tool-provided verify args are ignored unless `DSH_FRUGALITY_ALLOW_ARG_VERIFY=1` (anti-RCE, SPEC §7.1)."
  - source: https://raw.githubusercontent.com/gongyijie85/dsh-agent-frugality/HEAD/README.md
- [dsh-agent-frugality > Quick start] "dev_inject_plugin D:\plugins\dsh-agent-frugality"
  - source: https://raw.githubusercontent.com/gongyijie85/dsh-agent-frugality/HEAD/README.md

**Validator:** accepted — FAQ says the gate runs only the host-configured DSH_FRUGALITY_VERIFY and ignores tool-supplied args; Quick start is PowerShell.

---

## plugin_discovery / lexical — 39 queries

### 1. `q-advanced_dsh_user-016` · dev · easy/specific

**Query（逐字）:** I'm wiring a chat-bot token into a profile and want the exact keys it expects — `tokenRef`, `TELEGRAM_BOT_TOKEN`, `allowedChatIds` — with the row living in the profile patch rather than the bundle's own patch.

- persona: `advanced_dsh_user` · seed: `CaptainPersia-66/dsh-telegram-bridge` · relevant 2 / ambiguous 5
- 约束条件: exact keys tokenRef, TELEGRAM_BOT_TOKEN, allowedChatIds; row in the profile patch, not the bundle patch; chat-bot token wiring

**Relevant repos**

- `CaptainPersia-66/dsh-telegram-bridge` (seed) · ✅ full — Evidence shows tokenRef: TELEGRAM_BOT_TOKEN in the telegram-bridge row; the README's chat-authorization step supplies allowedChatIds in the profile patch.
- `syncended/deepseek-harness-messenger` (expansion) · ✅ full — Reason: messenger row in profile cordis.patch.yml with telegram.tokenRef: TELEGRAM_BOT_TOKEN and allowedChatIds.

**Ambiguous repos**

- `Gum97/dsh-telegram` · 审计建议: keep_ambiguous — Has tokenRef defaulting to TELEGRAM_BOT_TOKEN, but its allowlist key is allowedUsers, not allowedChatIds.
- `RGarrido03/dsh-telegram-notify` · 审计建议: keep_ambiguous — Profile-patch row with tokenRef/TELEGRAM_BOT_TOKEN, but it is a one-way notifier taking chatId instead of allowedChatIds.
- `SMMURDA/dsh-paean-telegram` · 审计建议: keep_ambiguous — Has allowedChatIds and TELEGRAM_BOT_TOKEN, but the token comes from env/file and config lives in .pi/telegram.json, not a profile patch row.
- `jackControls/dsh-telegram-control` · 审计建议: keep_ambiguous — Patch row documents allowedChatIds, but the token is config.token/$DSH_TELEGRAM_TOKEN with no tokenRef or TELEGRAM_BOT_TOKEN key.
- `monkey-sking/dsh-im-global` · 审计建议: keep_ambiguous — Telegram channel with tokenRef: TELEGRAM_BOT_TOKEN in the profile patch, but its allowlist key is allowedUsers, not allowedChatIds.

**Evidence**

- [Telegram Bridge for DeepSeek Harness > Setup > 2. Give the token to DSH] "Set a `TELEGRAM_BOT_TOKEN` environment variable for the user that launches DSH, or store it through the Harness credential store. The row default is `tokenRef: TELEGRAM_BOT_TOKEN`."
  - source: https://raw.githubusercontent.com/CaptainPersia-66/dsh-telegram-bridge/HEAD/README.md

**Validator:** accepted — README documents tokenRef, TELEGRAM_BOT_TOKEN and allowedChatIds in the profile patch, which the query asks for.

### 2. `q-advanced_dsh_user-018` · test · medium/specific

**Query（逐字）:** Which subcommand lists only programs that no Windows installer manages, and does `method --output scan.json` dump how the scan itself works?

- persona: `advanced_dsh_user` · seed: `BlankDevil/dsh-app-manager` · relevant 1 / ambiguous 0
- 约束条件: subcommand listing programs no Windows installer manages; meaning of method --output scan.json; Windows

**Relevant repos**

- `BlankDevil/dsh-app-manager` (seed) · ✅ full — Evidence: app-manager unmanaged/portable lists programs not managed by a Windows installer; method --output scan.json is documented.

**Evidence**

- [DSH App Manager > 🚀 Usage / 使用方法 > CLI Commands / CLI 命令] "# List programs NOT managed by a Windows installer (portable / manual) app-manager unmanaged app-manager portable"
  - source: https://raw.githubusercontent.com/BlankDevil/dsh-app-manager/HEAD/README.md
- [DSH App Manager > 🚀 Usage / 使用方法 > CLI Commands / CLI 命令] "app-manager method app-manager method --output scan.json"
  - source: https://raw.githubusercontent.com/BlankDevil/dsh-app-manager/HEAD/README.md

**Validator:** accepted — README's CLI list defines the unmanaged/portable aliases and the method --output report, answering both parts of the question.

### 3. `q-advanced_dsh_user-019` · test · medium/specific

**Query（逐字）:** I want to cap the diff text sent to the model and the commits per history page — are `maxDiffChars` and `maxLogEntries` overrides in `cordis.patch.yml`, and what are their defaults?

- persona: `advanced_dsh_user` · seed: `Wanghaoyihaoyi/dsh-git` · relevant 2 / ambiguous 1
- 约束条件: cap the diff text sent to the model; cap commits per history page; maxDiffChars and maxLogEntries as cordis.patch.yml overrides; defaults

**Relevant repos**

- `Wanghaoyihaoyi/dsh-git` (seed) · ✅ full — Evidence shows maxDiffChars: 4000 and maxLogEntries: 2000 with comments giving both defaults.
- `mojiexuan/dsh-git` (expansion) · ✅ full — Reason: documents the same two keys and defaults as cordis.patch.yml overrides.

**Ambiguous repos**

- `qingyou002/dsh-git-commit` · 审计建议: keep_ambiguous — Has a maxDiffChars override but default 48000 and no maxLogEntries or history page, so only half of the asked config.

**Evidence**

- [@wanghaoyihaoyi/dsh-git > Configuration] "maxDiffChars: 4000     # cap on the diff text sent to the model (default 4000)     maxLogEntries: 2000    # max commits per page for the history graph (default 2000; scroll to load more)"
  - source: https://raw.githack.com/Wanghaoyihaoyi/dsh-git/HEAD/README.md

**Validator:** accepted — Configuration block shows maxDiffChars and maxLogEntries with their defaults, answering the request.

### 4. `q-advanced_dsh_user-020` · test · easy/specific

**Query（逐字）:** Is there a console hook with `setIntensity` anywhere in the 0.2–2.5 range and `setVolume` from 0 to 1, or do I only get the on/off toggle in the plugin list?

- persona: `advanced_dsh_user` · seed: `huangzhilin-hzl/dsh-power-type` · relevant 1 / ambiguous 0
- 约束条件: setIntensity console hook; range 0.2-2.5; setVolume 0-1; on/off toggle in the plugin list

**Relevant repos**

- `huangzhilin-hzl/dsh-power-type` (seed) · ✅ full — Evidence shows window.__dshPowerType.setIntensity with range 0.2-2.5; the README also documents setVolume 0-1 and the Plugins toggle.

**Evidence**

- [dsh-power-type > Usage] "window.__dshPowerType.setIntensity(1.5)      // Default: 1; range: 0.2–2.5"
  - source: https://raw.githubusercontent.com/huangzhilin-hzl/dsh-power-type/HEAD/README.md

**Validator:** accepted — Usage documents the setIntensity/setVolume console hook with the quoted ranges alongside the Plugins toggle.

### 5. `q-beginner-016` · dev · medium/specific

**Query（逐字）:** Where does `web.searchProvider` actually get set, and which keys does the inserted search-provider row take — `apiKeyEnv`, `baseURL`, `searchDepth`?

- persona: `beginner` · seed: `cxykyw/dsh-web-search-tavily` · relevant 5 / ambiguous 1
- 约束条件: where web.searchProvider gets set; keys accepted by the inserted search-provider row (apiKeyEnv, baseURL, searchDepth)

**Relevant repos**

- `Jyjays/dsh-websearch-custom` (expansion) · ⚠️ partial — Documents pointing the web row at a custom searchProvider and mounting the provider row; it does not give the row's key list.
- `brilliant751/dsh-web-search-litellm` (expansion) · ⚠️ partial — Lists provider-row keys including baseURL and apiKeyEnv (plus searchToolName) but does not show where web.searchProvider is set.
- `cxykyw/dsh-web-search-tavily` (seed) · ⚠️ partial — The Install sentence shows web.searchProvider set to tavily, but the quoted Options excerpt exposes only apiKeyEnv, not baseURL or searchDepth.
- `fan56/dsh-web-search-tavily` (expansion) · ✅ full — Shows overriding web.searchProvider to tavily in cordis.patch.yml plus key resolution.
- `softspark/dsh-web-search-searxng` (expansion) · ⚠️ partial — Explains that the web seam resolves searchProvider and gives the patch row that moves the selection; no provider-row keys.

**Ambiguous repos**

- `hy-sde/dsh-web-search-public` · 审计建议: keep_ambiguous — Web-search provider bundle that applies a patch layer, but the excerpt never shows searchProvider or the row's config keys.

**Evidence**

- [dsh-tavily-cxykyw > Install] "the provider row is inserted **and** `web.searchProvider` is set to `tavily` for you."
  - source: https://raw.githubusercontent.com/cxykyw/dsh-web-search-tavily/HEAD/README.md
- [dsh-tavily-cxykyw > Options] "| `apiKeyEnv` | `TAVILY_API_KEY` | Credential reference / environment variable name to resolve the key from. |"
  - source: https://raw.githubusercontent.com/cxykyw/dsh-web-search-tavily/HEAD/README.md

**Validator:** accepted — Discovery by framework/config vocabulary (web.searchProvider, searchDepth) without naming the plugin; Install and Options answer both halves.

**⚠️ Audit flags**
- **answer_leakage** (high) `cxykyw/dsh-web-search-tavily`: Discovery query hands over the target row's exact option vocabulary (web.searchProvider, apiKeyEnv, baseURL, searchDepth), leaving only a lexical match to the Tavily provider README.

**→ 建议人工重点复核**

### 6. `q-beginner-017` · dev · hard/specific

**Query（逐字）:** What replaces the stock model menu with a vertical list and an animated Three.js particle control, and what happens in a browser missing CSS `color-mix()` or `:has()`?

- persona: `beginner` · seed: `jiaoTaiLang404/dsh-model-ocean-selector` · relevant 2 / ambiguous 0
- 约束条件: vertical model menu replacing the stock one; animated Three.js particle control; behavior in a browser without CSS color-mix() or :has()

**Relevant repos**

- `AprilCrystal/dsh-client-ui-gpt-helper` (expansion) · ⚠️ partial — Replaces the composer model menu with a provider-grouped list plus an animated particle slider, but the particle control is not Three.js.
- `jiaoTaiLang404/dsh-model-ocean-selector` (seed) · ⚠️ partial — The excerpt shows provider-grouped vertical rows and the color-mix()/:has() requirement; the Three.js particle streams are described elsewhere in the README, not in the quoted text.

**Evidence**

- [DSH Model Ocean Selector > Features] "Displays provider-grouped models as stable vertical rows."
  - source: https://raw.githubusercontent.com/jiaoTaiLang404/dsh-model-ocean-selector/HEAD/README.md
- [DSH Model Ocean Selector > Compatibility and limitations] "- The animation requires a modern browser with CSS `color-mix()` and `:has()` support for the full presentation."
  - source: https://raw.githubusercontent.com/jiaoTaiLang404/dsh-model-ocean-selector/HEAD/README.md

**Validator:** accepted — Describes the vertical model menu with a Three.js particle effort control and the color-mix()/:has() requirement; the selector's README covers both.

**⚠️ Audit flags**
- **synthetic_bias** (medium) `jiaoTaiLang404/dsh-model-ocean-selector`: Phrasing lifts the README's own description ('replaces the stock model menu with a vertical list and an animated Three.js particle control'); a beginner would not name an implementation library.

**→ 建议人工重点复核**

### 7. `q-beginner-019` · test · hard/specific

**Query（逐字）:** Is there something that can `inspect <session-id>` for a seq gap and then `repair` it after writing a `.bak` file, without touching the session unless I pass `--apply`?

- persona: `beginner` · seed: `xiaoshenming/dsh-session-surgeon` · relevant 1 / ambiguous 1
- 约束条件: inspect a session id; detect a seq gap; repair the session; write a .bak backup; mutate only when --apply is passed

**Relevant repos**

- `xiaoshenming/dsh-session-surgeon` (seed) · ✅ full — inspect <id> reports seq gaps and missing ids; repair <id> defaults to --dry-run and rewrites only with --apply, after a .bak.<utc> backup.

**Ambiguous repos**

- `chenzheshushi-commits/dsh-evolve` · 审计建议: keep_ambiguous — Ships a session-log repair script with .bak backups and a --dry preview, but no inspect-for-seq-gap command and no --apply gate.

**Evidence**

- [dsh-session-surgeon > Commands] "| `inspect <id>` | decode every zstd frame, expand packed rows, report seq gaps / missing ids / dangling tool/call / steps after a closed turn |"
  - source: https://raw.githack.com/xiaoshenming/dsh-session-surgeon/HEAD/README.md
- [dsh-session-surgeon > Commands] "| `repair <id>` | default `--dry-run`; `--apply` rewrites after `.bak.<utc>` |"
  - source: https://raw.githack.com/xiaoshenming/dsh-session-surgeon/HEAD/README.md

**Validator:** accepted — Describes the inspect/repair flow with generic terms (seq gaps, .bak, --apply); the Commands table answers it without the plugin being named.

### 8. `q-beginner-020` · test · medium/specific

**Query（逐字）:** Is there an offline skill pack that pins the agent to LVGL 8.4 so it stops mixing in v9 calls like `lv_display_create()` next to `lv_disp_drv_t`?

- persona: `beginner` · seed: `sa998aaron/better-LVGL-for-dsh` · relevant 1 / ambiguous 0
- 约束条件: offline skill pack; pins the agent to LVGL 8.4; stops v9 API calls being mixed into v8.4 code

**Relevant repos**

- `sa998aaron/better-LVGL-for-dsh` (seed) · ✅ full — README opens with 'An offline LVGL 8.4 knowledge skill pack' and the Why section pins the agent to v8.4 facts, so all three requirements are met.

**Evidence**

- [better-LVGL-for-dsh > Why] "Large language models have seen far more LVGL **v9** content than v8.4, so they routinely produce code that mixes the two — e.g. `lv_display_create()` (v9) next to `lv_disp_drv_t` (v8), or `lv_async_call()` which does not exist in v8.4 at all."
  - source: https://cdn.jsdelivr.net/gh/sa998aaron/better-LVGL-for-dsh@HEAD/README.md

**Validator:** accepted — Real LVGL version-confusion complaint; the library API names are the subject matter, not repo identifiers, and the skill pack matches the pin-to-8.4 need.

**⚠️ Audit flags**
- **synthetic_bias** (medium) `sa998aaron/better-LVGL-for-dsh`: Query paraphrases the README title and Why paragraph ('offline', 'pins the agent to v8.4', the v9/v8 API pair), so discovery reads as a known-item search for one README.

**→ 建议人工重点复核**

### 9. `q-plugin_developer-016` · test · medium/specific

**Query（逐字）:** Which one gives me `mem_wake`, `mem_search`, `mem_write` and `mem_status` tools, a `/mem tidy` that archives sessions older than `keepDays`, and a `/mem export --force` that regenerates everything?

- persona: `plugin_developer` · seed: `WU079/dsh-memory-keeper` · relevant 1 / ambiguous 3
- 约束条件: mem_wake tool; mem_search tool; mem_write tool; mem_status tool; /mem tidy that archives sessions older than keepDays; /mem export --force that regenerates everything

**Relevant repos**

- `WU079/dsh-memory-keeper` (seed) · ✅ full — Command table maps /mem wake to mem_wake and /mem search to mem_search, and documents /mem tidy with keepDays plus /mem export --force (both rows quoted in the q-030 evidence).

**Ambiguous repos**

- `WODE25500/dsh-mem` · 审计建议: keep_ambiguous — Exposes mem_search/mem_status/mem_save only - no mem_wake or mem_write, and no /mem tidy or /mem export commands.
- `bonerush/dsh-obsidian-mem` · 审计建议: keep_ambiguous — Has mem_search/mem_write plus a mem_admin rebuild, but no mem_wake/mem_status and no /mem tidy or /mem export --force.
- `jackchen13755/dsh-memory-core` · 审计建议: keep_ambiguous — 12 tools include mem_search/mem_write/mem_status and a days-based archive CLI, but no mem_wake and no /mem tidy or /mem export --force.

**Evidence**

- [dsh-memory-keeper > `/mem` command] "| `/mem wake` | same digest as `mem_wake` |"
  - source: https://raw.githack.com/WU079/dsh-memory-keeper/HEAD/README.md
- [dsh-memory-keeper > `/mem` command] "| `/mem search <word>` | same search as `mem_search` |"
  - source: https://raw.githack.com/WU079/dsh-memory-keeper/HEAD/README.md

**Validator:** accepted — Lexical match: the mem_* tool names and /mem tidy plus /mem export --force are documented in this README's command table.

**⚠️ Audit flags**
- **answer_leakage** (medium): Discovery query names four private mem_* tools plus the keepDays key and the exact /mem tidy and /mem export --force behaviour, so the target plugin is identifiable without any retrieval.

### 10. `q-plugin_developer-017` · test · medium/specific

**Query（逐字）:** Looking for the theme that writes a `config.json` on first start with `blur`, `surfaceOpacity` and `panelOpacity` knobs, plus separate wallpaper keys with `reimu.jpg` and `marisa.jpg` defaults.

- persona: `plugin_developer` · seed: `H2CO3w/dsh-theme-frost` · relevant 1 / ambiguous 0
- 约束条件: theme plugin; writes config.json on first start; blur, surfaceOpacity and panelOpacity knobs; separate dark and light wallpaper keys; reimu.jpg and marisa.jpg defaults

**Relevant repos**

- `H2CO3w/dsh-theme-frost` (seed) · ✅ full — Settings section says config.json is created on first start with blur/surfaceOpacity/panelOpacity and separate dark/light wallpaper keys defaulting to reimu.jpg and marisa.jpg.

**Evidence**

- [dsh-theme-frost > Settings] "- `blur`: blur amount. - `surfaceOpacity`: main surface opacity. - `panelOpacity`: settings panel opacity."
  - source: https://raw.githubusercontent.com/H2CO3w/dsh-theme-frost/HEAD/README.md
- [dsh-theme-frost > Settings] "- `dark.wallpaper`: image for dark mode. Default reimu.jpg."
  - source: https://raw.githubusercontent.com/H2CO3w/dsh-theme-frost/HEAD/README.md

**Validator:** accepted — Lexical match: config.json keys blur, surfaceOpacity and panelOpacity plus the reimu.jpg/marisa.jpg wallpaper defaults are documented.

**⚠️ Audit flags**
- **answer_leakage** (high): Private config keys (blur/surfaceOpacity/panelOpacity) plus unique demo assets reimu.jpg and marisa.jpg, and 'config.json is created on first start' lifted verbatim: a README lookup, not discovery.

### 11. `q-plugin_developer-018` · dev · medium/specific

**Query（逐字）:** Terminal UI plugin where `Alt+M` replays the opening, `Esc`, `Enter`, `q` or a click exits the animation, and the Cordis options include `autoBoot` and `motion: reduced` for people who don't want the motion.

- persona: `plugin_developer` · seed: `Huangmr0719/dsh-tui-marathon` · relevant 1 / ambiguous 0
- 约束条件: terminal UI plugin; Alt+M replays the opening; Esc, Enter, q or a click exits the animation; autoBoot Cordis option; motion: reduced option

**Relevant repos**

- `Huangmr0719/dsh-tui-marathon` (seed) · ✅ full — Quoted controls match Alt+M replay and Esc/Enter/q/click exit, and the config table carries autoBoot and motion (full / reduced / off).

**Evidence**

- [dsh-tui-marathon > Controls and configuration] "`Alt+M` replays the opening. During animation, `Esc`, `Enter`, `q` or click exits; space pauses/resumes."
  - source: https://raw.githubusercontent.com/Huangmr0719/dsh-tui-marathon/HEAD/README.md
- [dsh-tui-marathon > Controls and configuration] "| `autoBoot` | `true` | Play the startup opening |"
  - source: https://raw.githubusercontent.com/Huangmr0719/dsh-tui-marathon/HEAD/README.md

**Validator:** accepted — Lexical match: Alt+M replay and Esc/Enter/q exit controls plus the autoBoot and motion: reduced options are documented.

**⚠️ Audit flags**
- **synthetic_bias** (medium): Control list is the README row verbatim ('Alt+M replays the opening. During animation, Esc, Enter, q or click exits') plus the options table - copied documentation, not a user question.

### 12. `q-plugin_developer-019` · dev · medium/specific

**Query（逐字）:** Which panel takes a `cacheTtlMs` snapshot lifetime, a `credentialRecord` as a second source for its key, and a `mode` of `auto`, `api` or `server`?

- persona: `plugin_developer` · seed: `blkot/dsh-usage-hub` · relevant 1 / ambiguous 2
- 约束条件: cacheTtlMs snapshot lifetime; credentialRecord as a second source for the key; mode of auto, api or server

**Relevant repos**

- `blkot/dsh-usage-hub` (seed) · ✅ full — Configuration block carries cacheTtlMs, credentialRecord ('second source for the key') and mode: auto | api | server.

**Ambiguous repos**

- `Rainronin/dsh-balance-monitor` · 审计建议: keep_ambiguous — Caches with cacheTtlMs and reuses a credential service, but has no credentialRecord second source and no auto/api/server mode.
- `borncode-app/dsh-model-quota` · 审计建议: keep_ambiguous — Does take credentialRecord and caches, but uses cacheSeconds and probe kinds instead of cacheTtlMs and an auto/api/server mode.

**Evidence**

- [dsh-usage-hub > Configuration] "cacheTtlMs: 300000          # snapshot cache lifetime (5 minutes)"
  - source: https://raw.githubusercontent.com/blkot/dsh-usage-hub/HEAD/README.md
- [dsh-usage-hub > Configuration] "credentialRecord: 'llm-pi-ai/opencode-go'   # second source for the key"
  - source: https://raw.githubusercontent.com/blkot/dsh-usage-hub/HEAD/README.md

**Validator:** accepted — Lexical match: cacheTtlMs, credentialRecord and the mode auto/api/server appear in this plugin's configuration block.

**⚠️ Audit flags**
- **answer_leakage** (medium): Three private config keys (cacheTtlMs, credentialRecord, mode auto|api|server) are quoted from one repo's configuration block, so the panel is identifiable by keyword match alone.

### 13. `q-plugin_developer-020` · dev · medium/specific

**Query（逐字）:** I want to gate an ONNX benchmark on hard thresholds - `--min-fps`, `--max-p95-ms`, `--max-model-mb` - and run the same benchmark against a remote target through an existing SSH alias.

- persona: `plugin_developer` · seed: `ethanrise/dsh-model-deploy` · relevant 1 / ambiguous 0
- 约束条件: gate an ONNX benchmark on --min-fps; --max-p95-ms; --max-model-mb; run the same benchmark against a remote target through an existing SSH alias

**Relevant repos**

- `ethanrise/dsh-model-deploy` (seed) · ✅ full — Deployment Gate validates FPS, P95 and model size; the CLI snippet carries all three flags, and the README benchmarks a remote target over an existing SSH alias.

**Evidence**

- [dsh-model-deploy > V0.1 capabilities] "- Deployment Gate: validate measured FPS, P95 latency and model-size constraints"
  - source: https://raw.githubusercontent.com/ethanrise/dsh-model-deploy/HEAD/README.md
- [dsh-model-deploy > CLI] "--min-fps 30 \   --max-p95-ms 35 \   --max-model-mb 200"
  - source: https://raw.githubusercontent.com/ethanrise/dsh-model-deploy/HEAD/README.md

**Validator:** accepted — Lexical match: the --min-fps, --max-p95-ms and --max-model-mb gate flags and the SSH-alias remote benchmark are documented.

### 14. `q-security_privacy-016` · dev · easy/specific

**Query（逐字）:** Which scanner takes `--text`, `--file`, `--json` and `--fail-on` on the command line, returning 1 when the fail-on rule trips and 2 for bad input?

- persona: `security_privacy` · seed: `Chhlafiu4312/promptwall` · relevant 1 / ambiguous 1
- 约束条件: CLI takes --text, --file, --json and --fail-on; exit 1 when the fail-on rule trips; exit 2 for bad input

**Relevant repos**

- `Chhlafiu4312/promptwall` (seed) · ✅ full — Exit codes 0 success, 1 when --fail-on is met and 2 for invalid input; validator confirms the four-flag set.

**Ambiguous repos**

- `Chhlafiu4312/citeguard` · 审计建议: keep_ambiguous — Same author's citation scanner, but no CLI flags or exit-code contract are shown in the excerpt.

**Evidence**

- [PromptWall > Quick start] "Exit codes are `0` for success, `1` when `--fail-on` is met, and `2` for invalid input or I/O failure."
  - source: https://raw.githubusercontent.com/Chhlafiu4312/promptwall/HEAD/README.md

**Validator:** accepted — The flag set (--text/--file/--json/--fail-on) and the 0/1/2 exit-code contract are exactly what promptwall's Quick start documents.

### 15. `q-security_privacy-017` · dev · medium/specific

**Query（逐字）:** Which plugin checks the version of my install and exposes `installPath`, `upstreamRemote` and a `patchesBranch` that defaults to `local-patches`, updating only while the checkout sits on that branch?

- persona: `security_privacy` · seed: `Jxy-hy/dsh-updater` · relevant 1 / ambiguous 1
- 约束条件: checks the install version; installPath option; upstreamRemote option; patchesBranch default local-patches; updates only while on that branch

**Relevant repos**

- `Jxy-hy/dsh-updater` (seed) · ✅ full — Configuration row: patchesBranch defaults to local-patches and updates only run on it; validator adds installPath and upstreamRemote.

**Ambiguous repos**

- `Shane-Jay/dsh-self-update` · 审计建议: keep_ambiguous — Version check with git pull --ff-only, but no installPath/upstreamRemote/patchesBranch config is shown.

**Evidence**

- [dsh-updater > Configuration] "| `patchesBranch` | `local-patches` | Local branch expected to carry your commits; updates only run on it |"
  - source: https://raw.githubusercontent.com/Jxy-hy/dsh-updater/HEAD/README.md

**Validator:** accepted — installPath/upstreamRemote plus patchesBranch defaulting to local-patches with the branch guard is dsh-updater's Configuration table.

**⚠️ Audit flags**
- **answer_leakage** (medium): Discovery query names three private config keys plus the local-patches default, so the gold repo is fingerprinted by exact strings rather than by a described need.

**→ 建议人工重点复核**

### 16. `q-security_privacy-018` · test · hard/specific

**Query（逐字）:** I'm after the bundle whose budget policy is created in one call with `scope: 'tree'`, `enforcement: 'hard'`, `tokenLimit` and `wallTimeMs`.

- persona: `security_privacy` · seed: `vibeinging/dsh-agent-budget` · relevant 1 / ambiguous 1
- 约束条件: budget policy created in one call; scope: 'tree'; enforcement: 'hard'; tokenLimit; wallTimeMs

**Relevant repos**

- `vibeinging/dsh-agent-budget` (seed) · ✅ full — Service API sample creates the policy with scope 'tree', enforcement 'hard', tokenLimit and wallTimeMs.

**Ambiguous repos**

- `winter-street/dsh-plugin-agent-budget` · 审计建议: keep_ambiguous — Agent-tree budget with fail-closed enforcement, but config is maxTokens/scope/degrade; no wallTimeMs or one-call policy API.

**Evidence**

- [@deepseek-ai/dsh-agent-budget > Service API] "scope: 'tree',   enforcement: 'hard',   tokenLimit: 200_000,   wallTimeMs: 30 * 60_000,"
  - source: https://raw.githack.com/vibeinging/dsh-agent-budget/HEAD/README.md

**Validator:** accepted — The create-policy snippet with scope tree, enforcement hard, tokenLimit and wallTimeMs appears in dsh-agent-budget's Service API sample.

**⚠️ Audit flags**
- **answer_leakage** (high): Query reproduces the README Service API snippet including literal option values, so the bundle is identified by string match rather than by any stated need.

**→ 建议人工重点复核**

### 17. `q-security_privacy-019` · test · medium/specific

**Query（逐字）:** Which plugin's profile block accepts `sources`, `extraPaths` and a `maxIndexEntries` cap that keeps the skill catalog from bloating the prompt?

- persona: `security_privacy` · seed: `Jesse-njx/dsh-skillport` · relevant 1 / ambiguous 1
- 约束条件: sources in the profile block; extraPaths; maxIndexEntries cap; cap keeps the skill catalog from bloating the prompt

**Relevant repos**

- `Jesse-njx/dsh-skillport` (seed) · ✅ full — Config shows sources and extraPaths; validator confirms the maxIndexEntries prompt-bloat cap.

**Ambiguous repos**

- `lihuu/dsh-lazy-skill` · 审计建议: keep_ambiguous — Bundles skills against catalog bloat, but its profile config is boxesDir; no sources/extraPaths/maxIndexEntries shown.

**Evidence**

- [dsh-skillport > Config] "sources: [dsh, claude, agents, gemini]   # which discovery sets to scan     extraPaths: []"
  - source: https://raw.githubusercontent.com/Jesse-njx/dsh-skillport/HEAD/README.md

**Validator:** accepted — sources/extraPaths plus the maxIndexEntries prompt-bloat cap are dsh-skillport's Config section.

**⚠️ Audit flags**
- **answer_leakage** (medium): Discovery query lists the plugin's private profile keys (sources, extraPaths, maxIndexEntries), which uniquely identify the gold repo without describing the need.

**→ 建议人工重点复核**

### 18. `q-security_privacy-020` · test · medium/specific

**Query（逐字）:** I want to switch off `enableModelTool` so only the GUI button and `/restart` can restart the harness - which plugin owns that key alongside `maxDelayMs` and `restartWakeMode`?

- persona: `security_privacy` · seed: `keyiadiannao/dsh-power-button` · relevant 1 / ambiguous 1
- 约束条件: enableModelTool switchable off; only the GUI button and /restart can restart; keys maxDelayMs and restartWakeMode

**Relevant repos**

- `keyiadiannao/dsh-power-button` (seed) · ✅ full — Configuration row documents maxDelayMs for the model tool; validator confirms enableModelTool and restartWakeMode with GUI/restart-only behaviour.

**Ambiguous repos**

- `jhjhhg7/dsh-restart-button` · 审计建议: keep_ambiguous — Only a GUI restart button; none of enableModelTool/maxDelayMs/restartWakeMode or a /restart command is shown.

**Evidence**

- [dsh-power-button > Configuration] "| `maxDelayMs` | `5000` | Upper bound (ms) for the model tool's `delayMs`. The effective floor is 1000 ms. |"
  - source: https://raw.githubusercontent.com/keyiadiannao/dsh-power-button/HEAD/README.md

**Validator:** accepted — enableModelTool, maxDelayMs and restartWakeMode belong to dsh-power-button's Configuration table, which documents that false leaves only the GUI button and /restart.

**⚠️ Audit flags**
- **answer_leakage** (medium): Query lists three private config keys plus the README's exact restart behaviour, so the owning plugin is identified by string match alone; no semantic need is described.

**→ 建议人工重点复核**

### 19. `q-technical_power_user-016` · dev · medium/specific

**Query（逐字）:** Which row reads `$DSH_WORKSPACE_ROOT`, falls back to `process.cwd()`, and takes a `root` key as an override by id in cordis.patch.yml instead of a second insert entry?

- persona: `technical_power_user` · seed: `JoeMartini/dsh-workspace-guard` · relevant 1 / ambiguous 0
- 约束条件: reads $DSH_WORKSPACE_ROOT; falls back to process.cwd(); root override by id in cordis.patch.yml; no second insert entry

**Relevant repos**

- `JoeMartini/dsh-workspace-guard` (seed) · ✅ full — Installation section states the $DSH_WORKSPACE_ROOT default with process.cwd() fallback and the root-by-id override instead of a second entry.

**Evidence**

- [dsh-workspace-guard > Installation] "default root (`$DSH_WORKSPACE_ROOT` env var, falling back to `process.cwd()`)."
  - source: https://raw.githubusercontent.com/JoeMartini/dsh-workspace-guard/HEAD/README.md

**Validator:** accepted — Installation states the $DSH_WORKSPACE_ROOT default with process.cwd() fallback and says to override root by id instead of inserting a second entry, which raises duplicate-id.

**⚠️ Audit flags**
- **answer_leakage** (medium) `JoeMartini/dsh-workspace-guard`: Discovery query names the plugin's private env var and config keys ($DSH_WORKSPACE_ROOT, root-override-by-id), making it an exact-string lookup rather than intent-based discovery.

**→ 建议人工重点复核**

### 20. `q-technical_power_user-017` · test · easy/specific

**Query（逐字）:** After dropping a plugin directory into the profile's node_modules and adding an insert row to cordis.patch.yml, which script regenerates config.json from config.example.json, and is Ctrl+F5 required afterwards?

- persona: `technical_power_user` · seed: `01Virex/dsh-status-rotator` · relevant 1 / ambiguous 0
- 约束条件: plugin directory in profile node_modules; insert row in cordis.patch.yml; script regenerates config.json from config.example.json; Ctrl+F5 hard refresh afterwards

**Relevant repos**

- `01Virex/dsh-status-rotator` (seed) · ✅ full — Manual install step 3 runs `node gen-config.cjs` to initialize config.json from config.example.json; the restart plus Ctrl+F5 refresh follows per the validator.

**Evidence**

- [dsh-status-rotator > Installation > Option B: manual install] "3. Run `node gen-config.cjs` to initialize the local `config.json` (copied from `config.example.json`);"
  - source: https://raw.githubusercontent.com/01Virex/dsh-status-rotator/HEAD/README.md

**Validator:** accepted — Manual install step names gen-config.cjs copying config.example.json, followed by restarting dsh web and a Ctrl+F5 hard refresh.

### 21. `q-technical_power_user-018` · dev · hard/specific

**Query（逐字）:** Which tab estimates VRAM from `nvidia-smi` or amdgpu sysfs, exposes `TOTAL_VRAM_BYTES` and `SAFE_MARGIN_BYTES` at the top of its `lib/client.js`, and loads `.gguf` weights through llama-server?

- persona: `technical_power_user` · seed: `Vmarcelo49/dsh-local-models` · relevant 1 / ambiguous 0
- 约束条件: VRAM estimated from nvidia-smi or amdgpu sysfs; TOTAL_VRAM_BYTES and SAFE_MARGIN_BYTES at the top of lib/client.js; loads .gguf weights through llama-server; a UI tab provides it

**Relevant repos**

- `Vmarcelo49/dsh-local-models` (seed) · ✅ full — Requirements names nvidia-smi/amdgpu detection and the 16 GB fallback plus safety-margin constants at the top of lib/client.js; llama-server and .gguf are named.

**Evidence**

- [dsh-local-models > Requirements] "the 16 GB fallback and the safety margin live at the top of `lib/client.js` (`TOTAL_VRAM_BYTES`, `SAFE_MARGIN_BYTES`)"
  - source: https://raw.githubusercontent.com/Vmarcelo49/dsh-local-models/HEAD/README.md

**Validator:** accepted — Requirements names nvidia-smi/amdgpu detection, TOTAL_VRAM_BYTES and SAFE_MARGIN_BYTES at the top of lib/client.js, and the llama-server binary.

**⚠️ Audit flags**
- **synthetic_bias** (medium) `Vmarcelo49/dsh-local-models`: Phrasing is the README Requirements bullet turned into a question, naming code constants and a file path; it reads as a fingerprint lookup, not a plausible user question.

**→ 建议人工重点复核**

### 22. `q-technical_power_user-019` · test · medium/specific

**Query（逐字）:** A sidebar utility panel with js-beautify formatting for HTML/CSS/JS, Base64 and image conversion, and JWT verification: which package ships the `__ModuleLoader__`-wrapped client build?

- persona: `technical_power_user` · seed: `Qingzhou-Joshua/dsh-dev-toolbox` · relevant 1 / ambiguous 0
- 约束条件: sidebar utility panel; js-beautify formatting for HTML/CSS/JS; Base64 conversion; image conversion; JWT verification; __ModuleLoader__-wrapped client build

**Relevant repos**

- `Qingzhou-Joshua/dsh-dev-toolbox` (seed) · ✅ full — English feature list covers the js-beautify formatters; the validator cites the Base64/image/JWT tools and the __ModuleLoader__ build note.

**Evidence**

- [dsh-dev-toolbox > English > Features] "- HTML / JavaScript / CSS / JSON / XML (js-beautify)"
  - source: https://cdn.jsdelivr.net/gh/Qingzhou-Joshua/dsh-dev-toolbox@HEAD/README.md

**Validator:** accepted — The feature list covers the js-beautify formatters, Base64/image conversion and JWT tools, and the build notes mention the __ModuleLoader__-wrapped client bundle.

### 23. `q-technical_power_user-020` · dev · medium/specific

**Query（逐字）:** Row config with `maxInlineBytes: 16384` and `allowedOrigins` for extra trusted browser origins, documents stored under `$DSH_HOME`: which HTML-in-chat layer is that?

- persona: `technical_power_user` · seed: `mostkia/dsh-htmlui` · relevant 1 / ambiguous 0
- 约束条件: row config with maxInlineBytes: 16384; allowedOrigins for extra trusted browser origins; documents stored under $DSH_HOME; HTML-in-chat layer

**Relevant repos**

- `mostkia/dsh-htmlui` (seed) · ✅ full — Configuration shows maxInlineBytes: 16384 (the quoted line) and allowedOrigins; the README places runtime documents under $DSH_HOME per the validator.

**Evidence**

- [@mostkia/dsh-htmlui > Configuration] "        maxInlineBytes: 16384 # cap on one inline html/css/js fragment"
  - source: https://cdn.jsdelivr.net/gh/mostkia/dsh-htmlui@HEAD/README.md

**Validator:** accepted — Configuration shows maxInlineBytes: 16384 and allowedOrigins, and the README places runtime documents under $DSH_HOME.

**⚠️ Audit flags**
- **answer_leakage** (high) `mostkia/dsh-htmlui`: Query embeds exact private config keys/values (maxInlineBytes: 16384, allowedOrigins, $DSH_HOME) that uniquely identify the plugin; discovery should not carry the answer fingerprint.

**→ 建议人工重点复核**

### 24. `q-troubleshooting-018` · test · medium/specific

**Query（逐字）:** A preset row gets rejected when the preset mounts and new sessions won't start at all. Is a missing `allowParallelInProgress` the culprit, and which script proves the whole preset is valid?

- persona: `troubleshooting` · seed: `summersummer-liu/dsh-socratic-mode` · relevant 1 / ambiguous 0
- 约束条件: a preset row gets rejected when the preset mounts; new sessions will not start at all; whether a missing allowParallelInProgress is the culprit; which script proves the whole preset is valid

**Relevant repos**

- `summersummer-liu/dsh-socratic-mode` (seed) · ✅ full — Quoted: the tool-todo row requires allowParallelInProgress with no default, child rows are validated when the preset mounts, one invalid child fails the whole preset, and npm run check is the proof script.

**Evidence**

- [dsh-socratic-mode > Troubleshooting] "A known trap: `@deepseek-ai/dsh-tool-todo` requires `allowParallelInProgress` with no default — omitting it fails the preset."
  - source: https://cdn.jsdelivr.net/gh/summersummer-liu/dsh-socratic-mode@HEAD/README.md
- [dsh-socratic-mode > Troubleshooting] "Child rows are validated when the preset mounts; one invalid child fails the whole preset. The toast or card diagnostic names the row. Run `npm run check`."
  - source: https://cdn.jsdelivr.net/gh/summersummer-liu/dsh-socratic-mode@HEAD/README.md

**Validator:** accepted — Troubleshooting names the allowParallelInProgress trap on preset mount and the check script that proves the preset valid.

**⚠️ Audit flags**
- **answer_leakage** (medium) `summersummer-liu/dsh-socratic-mode`: Discovery query names the private preset key `allowParallelInProgress` and asks for the validation script, so the target README's mount-time troubleshooting trap is identifiable by string match alone.

**→ 建议人工重点复核**

### 25. `q-troubleshooting-020` · dev · hard/specific

**Query（逐字）:** I run the `verify` subcommand with `--artifactDir` and get a single JSON object on stdout. What exit code should a drift violation produce, and what does invalid usage return?

- persona: `troubleshooting` · seed: `dongsheng123132/dsh-policy-drift-proof` · relevant 1 / ambiguous 0
- 约束条件: run the verify subcommand with --artifactDir; stdout is a single JSON object; which exit code a drift violation produces; what invalid usage returns

**Relevant repos**

- `dongsheng123132/dsh-policy-drift-proof` (seed) · ✅ full — Quoted: the CLI prints one JSON object to stdout, a drift violation exits 2 and invalid usage exits 1 - all four asks in one line.

**Evidence**

- [dsh-policy-drift-proof > CLI] "The CLI prints one JSON object to stdout. A drift violation exits `2`; invalid usage exits `1`."
  - source: https://raw.githubusercontent.com/dongsheng123132/dsh-policy-drift-proof/HEAD/README.md

**Validator:** accepted — The CLI section states one JSON object on stdout and the exit 2 and exit 1 codes; the flag used is a generic CLI flag, not a plugin name.

### 26. `q-vague_requirement-016` · dev · easy/specific

**Query（逐字）:** I need shell commands scheduled with a standard 5-field cron expression, a `vaultPath` for where they run, and a `notifyWechat` switch for failure alerts.

- persona: `vague_requirement` · seed: `AmeliaCai67/dsh-cron` · relevant 1 / ambiguous 2
- 约束条件: shell commands on a standard 5-field cron expression; a vaultPath for where they run; a notifyWechat switch for failure alerts

**Relevant repos**

- `AmeliaCai67/dsh-cron` (seed) · ✅ full — Config table defines vaultPath as task working directory plus state location and notifyWechat as the failure-notification switch; cron parsing is 5-field.

**Ambiguous repos**

- `GooDAnDReaDY/dsh-cron` · 审计建议: keep_ambiguous — Cron scheduler with kill/rerun and timeout policies; vaultPath and WeChat failure alerts are not shown.
- `soffits/dsh-cron-jobs` · 审计建议: keep_ambiguous — 5-field cron parsed by croner with event triggers; shell working directory and WeChat alerts are not shown.

**Evidence**

- [dsh-cron-scheduler > Features] "- **Cron scheduling** — minute-level precision, 15s polling. State persisted at `<vaultPath>/memory/scheduled-tasks.json`."
  - source: https://raw.githubusercontent.com/AmeliaCai67/dsh-cron/HEAD/README.md
- [dsh-cron-scheduler > Configuration] "| `notifyWechat` | `boolean` | `true` | Master switch for failure notification |"
  - source: https://raw.githubusercontent.com/AmeliaCai67/dsh-cron/HEAD/README.md

**Validator:** accepted — README uses standard 5-field cron for bash commands and documents both vaultPath persistence and the notifyWechat failure switch.

**⚠️ Audit flags**
- **answer_leakage** (high) `AmeliaCai67/dsh-cron`: Discovery query names the private config keys `vaultPath` and `notifyWechat`, so the target plugin is identifiable by keyword match alone.

**→ 建议人工重点复核**

### 27. `q-vague_requirement-017` · test · easy/specific

**Query（逐字）:** I want the files listed through `@` references in AGENTS.md and CLAUDE.md pulled in automatically, followed three levels deep, with a 65536-byte cap per file.

- persona: `vague_requirement` · seed: `ciskonc/dsh-context-imports` · relevant 1 / ambiguous 0
- 约束条件: pull in files referenced via @ in AGENTS.md and CLAUDE.md; follow imports three levels deep; 65536-byte cap per file

**Relevant repos**

- `ciskonc/dsh-context-imports` (seed) · ✅ full — Feature line says @path imports are expanded recursively with default depth 3; the config table sets maxFileBytes to 65536.

**Evidence**

- [dsh-context-imports > Features] "Expands `@path` imports recursively. Default depth is 3; import cycles and duplicates are collapsed."
  - source: https://raw.githubusercontent.com/ciskonc/dsh-context-imports/HEAD/README.md

**Validator:** accepted — Features document recursive @path expansion in AGENTS/CLAUDE files, default depth 3, and a configurable per-file byte cap.

### 28. `q-vague_requirement-018` · test · medium/specific

**Query（逐字）:** I want to run an experiment file from the shell, see the plan first without anything executing, then approve it with `--max-usd 1` and my own `--prices` file.

- persona: `vague_requirement` · seed: `lisihao/dsh-solar-bench` · relevant 1 / ambiguous 0
- 约束条件: run an experiment file from the shell; print the plan first without executing; approve with --max-usd 1; pass my own --prices file

**Relevant repos**

- `lisihao/dsh-solar-bench` (seed) · ✅ full — Command-line section prints the plan with nothing run (exit 2), then runs with --yes --max-usd 1 --prices prices.json.

**Evidence**

- [Solar Benchmarks > Command line] "node $PLUGIN/lib/cli.js run experiment.yml            # print the plan; nothing runs (exit 2)"
  - source: https://raw.githubusercontent.com/lisihao/dsh-solar-bench/HEAD/README.md

**Validator:** accepted — CLI section prints the run plan with nothing executed and documents the --max-usd and --prices flags used for approval.

### 29. `q-vague_requirement-019` · dev · easy/specific

**Query（逐字）:** After installing, I need to confirm all three source patches report `bound` for the web profile using `dsh harmony status --profile web`.

- persona: `vague_requirement` · seed: `memorax-ai/dsh-turn-fold` · relevant 1 / ambiguous 1
- 约束条件: confirm all three source patches report bound; for the web profile; using dsh harmony status --profile web

**Relevant repos**

- `memorax-ai/dsh-turn-fold` (seed) · ✅ full — Install block gives the exact dsh harmony status --profile web check with all three patches required to report bound.

**Ambiguous repos**

- `memorax-ai/dsh-harmony` · 审计建议: keep_ambiguous — Framework supplying the harmony patch binding and status command, but not the three turn-fold source patches.

**Evidence**

- [dsh-turn-fold > Install] "dsh harmony status --profile web   # all three patches must be `bound`"
  - source: https://cdn.jsdelivr.net/gh/memorax-ai/dsh-turn-fold@HEAD/README.md

**Validator:** accepted — Install block gives the exact harmony status command and requires all three patches to report bound.

**⚠️ Audit flags**
- **answer_leakage** (high) `memorax-ai/dsh-turn-fold`: Discovery query hands over the exact `dsh harmony status --profile web` command and the `bound` check, so the target is a known-item lookup.

**→ 建议人工重点复核**

### 30. `q-vague_requirement-020` · test · easy/specific

**Query（逐字）:** I want to pin speech-to-text to `whisper-local` and text-to-speech to `say` instead of letting auto-detection pick the backend.

- persona: `vague_requirement` · seed: `Jesse-njx/dsh-voice` · relevant 2 / ambiguous 2
- 约束条件: pin speech-to-text to the whisper-local backend; pin text-to-speech to the say backend; stop auto-detection from choosing the backend

**Relevant repos**

- `Jesse-njx/dsh-voice` (seed) · ✅ full — Config separates stt.backend (whisper-local) and tts.backend (say) and 'configured backend always wins', so both pins and the auto override are covered; the quoted line shows only the stt half.
- `jbwashington/dsh-voice` (expansion) · ✅ full — Fork with the same backend block: whisper-local for stt and say for tts, selected from config instead of auto-detection.

**Ambiguous repos**

- `Linj1k/dsh-whisper-local` · 审计建议: keep_ambiguous — Whisper-local STT only; no text-to-speech backend is shown, so it cannot cover the say pin.
- `unera/dsh-speech-gate` · 审计建议: keep_ambiguous — Configurable speech providers including a local whisper server, but no TTS/say backend is shown.

**Evidence**

- [dsh-voice > Config] "      backend: whisper-local | openai | macos | fake   # absent = auto (whisper-local → macos)"
  - source: https://raw.githubusercontent.com/Jesse-njx/dsh-voice/HEAD/README.md

**Validator:** accepted — Config lists stt backend whisper-local and tts backend say, with auto-detection as the default the user wants to override.

**⚠️ Audit flags**
- **answer_leakage** (medium): Query quotes the seed's private backend enum values `whisper-local` and `say`; `whisper-local` is also a repo name in the pool, so the target is matched by string, not by a described need.

**→ 建议人工重点复核**

### 31. `q-web_profile-016` · dev · medium/specific

**Query（逐字）:** What separates check from plan when I hold a reviewed lockfile, and what makes apply actually write — plus which exit code means drift?

- persona: `web_profile` · seed: `da-beda/dsh-lockstep` · relevant 1 / ambiguous 0
- 约束条件: difference between check and plan with a reviewed lockfile; what makes apply actually write; exit code that means drift

**Relevant repos**

- `da-beda/dsh-lockstep` (seed) · ⚠️ partial — Quoted Commands give the --write gate on apply and exit 2 for drift (behind/unpinned) or a missing --write; the check-vs-plan distinction is only asserted by the validator.

**Evidence**

- [dsh-lockstep > Commands] "Exit codes: `0` all current, `2` drift (`behind` or `unpinned`) or missing `--write`."
  - source: https://raw.githubusercontent.com/da-beda/dsh-lockstep/HEAD/README.md
- [dsh-lockstep > Commands] "`apply` refuses to write without `--write`. It never runs `dsh plugin update`."
  - source: https://raw.githubusercontent.com/da-beda/dsh-lockstep/HEAD/README.md

**Validator:** accepted — Commands block defines check/plan/apply, the --write gate and exit code 2 for drift or a missing --write.

### 32. `q-web_profile-017` · dev · hard/specific

**Query（逐字）:** I need a schedule written as a six-field Cron expression, a when_idle mode that defers outside Beijing peak hours, and an HTTP POST that only accepts an X-DSH-Scheduled-Tasks header.

- persona: `web_profile` · seed: `Sev7een/dsh-plugin-automations` · relevant 1 / ambiguous 3
- 约束条件: six-field Cron expression schedule; when_idle mode deferring outside Beijing peak hours; HTTP POST that only accepts the X-DSH-Scheduled-Tasks header

**Relevant repos**

- `Sev7een/dsh-plugin-automations` (seed) · ⚠️ partial — Quoted Features give six-field Cron plus when_idle deferral outside Beijing 09:00-12:00/14:00-18:00; the X-DSH-Scheduled-Tasks gate appears only in the validator's reason, not in the quoted snippets.

**Ambiguous repos**

- `GooDAnDReaDY/dsh-cron` · 审计建议: keep_ambiguous — Cron schedules, work-window deferral and header-authenticated webhooks cover the same ground, but not six-field cron, a when_idle mode or the X-DSH-Scheduled-Tasks header.
- `TetraSsky/dsh-offpeak` · 审计建议: keep_ambiguous — Matches the Beijing 09:00-12:00/14:00-18:00 deferral only; no cron schedule and no header-gated HTTP POST.
- `christophersmith2737-commits/OffPeak` · 审计建议: keep_ambiguous — Peak-aware scheduled executions with POST routes, but writes are same-origin only and there is no six-field cron or when_idle mode.

**Evidence**

- [dsh-plugin-automations > Features] "- `when_idle` runs outside Beijing peak hours (`09:00-12:00` and `14:00-18:00`) and automatically defers to the next valley window."
  - source: https://cdn.jsdelivr.net/gh/Sev7een/dsh-plugin-automations@HEAD/README.md
- [dsh-plugin-automations > Features] "- Two schedule types: **once** and standard six-field **Cron** expressions. Cron is evaluated in the host's local timezone."
  - source: https://cdn.jsdelivr.net/gh/Sev7een/dsh-plugin-automations@HEAD/README.md

**Validator:** accepted — Features document six-field cron and when_idle deferral outside Beijing peak hours; the HTTP API requires the X-DSH-Scheduled-Tasks header.

**⚠️ Audit flags**
- **answer_leakage** (medium): Discovery query reproduces private identifiers - the when_idle mode name and the X-DSH-Scheduled-Tasks header - so the gold repo is reachable by exact string match; n_identifiers is reported as 0.

**→ 建议人工重点复核**

### 33. `q-web_profile-018` · dev · medium/specific

**Query（逐字）:** Which profile key makes an installed bundle land in dsh.profile.bundles by itself, and does the export_config tool write one JSON manifest or many separate files?

- persona: `web_profile` · seed: `LuckinOvaltine/dsh-config-backup` · relevant 1 / ambiguous 1
- 约束条件: which profile key auto-appends an installed bundle to dsh.profile.bundles; export_config: one JSON manifest or many separate files

**Relevant repos**

- `LuckinOvaltine/dsh-config-backup` (seed) · ✅ full — Quoted Install: the package declares dsh.bundle, so dsh appends it to the profile's dsh.profile.bundles automatically; Features describe the export as one JSON bundle.

**Ambiguous repos**

- `Smile-Wood/dsh-session-delete` · 审计建议: keep_ambiguous — Explains that dsh.bundle.patch is auto-appended to dsh.profile.bundles, answering the first half, but says nothing about export_config output.

**Evidence**

- [dsh-config-backup > Install] "The package declares `dsh.bundle`, so `dsh` appends it to the profile's `dsh.profile.bundles` automatically."
  - source: https://raw.githubusercontent.com/LuckinOvaltine/dsh-config-backup/HEAD/README.md
- [dsh-config-backup > Features] "- **Inventory & export** — snapshot the portable config surface into one JSON bundle, downloadable from the Web UI."
  - source: https://raw.githubusercontent.com/LuckinOvaltine/dsh-config-backup/HEAD/README.md

**Validator:** accepted — Install explains dsh.bundle auto-appends to dsh.profile.bundles, and export produces one JSON bundle.

### 34. `q-web_profile-019` · test · medium/specific

**Query（逐字）:** Where does a cleanup of stuck subagent entries look for session.v4.jsonl.zstd files under DSH_HOME, and what do the clean.cmd / clean.sh wrappers do when Node isn't on PATH?

- persona: `web_profile` · seed: `PolitaryMonicy/dsh-agent-clean` · relevant 1 / ambiguous 1
- 约束条件: where session.v4.jsonl.zstd files are looked for under DSH_HOME; clean.cmd/clean.sh behaviour when Node is not on PATH

**Relevant repos**

- `PolitaryMonicy/dsh-agent-clean` (seed) · ✅ full — Quoted Requirements give $DSH_HOME/sessions/<escaped-workspace-name>/<session-id>/session.v4.jsonl.zstd; wrappers try DSH_NODE, then node on PATH, then common install paths.

**Ambiguous repos**

- `LilJoeIJOYU/dsh-session-delete` · 审计建议: keep_ambiguous — Deletes sessions and subagent sessions at the same session.v4.jsonl.zstd paths, but has no clean.cmd/clean.sh Node fallback.

**Evidence**

- [dsh-agent-clean > 1. Requirements] "$DSH_HOME/sessions/<escaped-workspace-name>/<session-id>/session.v4.jsonl.zstd"
  - source: https://cdn.jsdelivr.net/gh/PolitaryMonicy/dsh-agent-clean@HEAD/README.md
- [dsh-agent-clean > 2. Get the code, install & run] "The wrappers locate Node themselves: `%DSH_NODE%` / `$DSH_NODE` → `node` on PATH → common install paths."
  - source: https://cdn.jsdelivr.net/gh/PolitaryMonicy/dsh-agent-clean@HEAD/README.md

**Validator:** accepted — Requirements show the session.v4.jsonl.zstd path layout, and wrappers resolve Node via DSH_NODE then PATH then known install paths.

### 35. `q-web_profile-020` · test · hard/specific

**Query（逐字）:** What is node scripts/build.mjs for versus scripts/build-node.mjs, and do I have to restart dsh web after touching anything under server/*.py?

- persona: `web_profile` · seed: `lucagiftzek/dsh-artifacts` · relevant 1 / ambiguous 2
- 约束条件: what node scripts/build.mjs is for; what scripts/build-node.mjs is for; whether dsh web must restart after touching server/*.py

**Relevant repos**

- `lucagiftzek/dsh-artifacts` (seed) · ⚠️ partial — Quote covers build.mjs (client, ESBUILD_MAIN, hot-reloaded by the GUI) and the start of the server sentence; build-node.mjs never appears and the restart answer is cut off.

**Ambiguous repos**

- `IRdotAI/dsh-studio` · 审计建议: keep_ambiguous — build.mjs rebuilds the client and restart is needed after lib changes, but no build-node.mjs and no server/*.py rule.
- `RaditPasya/dsh-web-git-sidebar` · 审计建议: keep_ambiguous — build.mjs builds host and client with live refresh versus host restart, but no build-node.mjs and no server/*.py rule.

**Evidence**

- [dsh-artifacts 2 > Install / operate] "- Client: node scripts/build.mjs (ESBUILD_MAIN=<sibling esbuild>); hot-reloaded by the GUI."
  - source: https://raw.githubusercontent.com/lucagiftzek/dsh-artifacts/HEAD/README.md
- [dsh-artifacts 2 > Install / operate] "- Server: your DSH reverse proxy imports server/artifacts_server.py (falls back to its legacy"
  - source: https://raw.githubusercontent.com/lucagiftzek/dsh-artifacts/HEAD/README.md

**Validator:** accepted — Install/operate separates build.mjs (client, hot reload) from build-node.mjs (node half) and says server/*.py needs a proxy restart, not dsh web.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `lucagiftzek/dsh-artifacts`: The quoted evidence never names build-node.mjs, and the server snippet stops at 'falls back to its legacy', so neither the build-node comparison nor the dsh web restart answer is supported.

**→ 建议人工重点复核**

### 36. `q-windows_desktop-017` · dev · easy/specific

**Query（逐字）:** If I fill in `ntfyUrl` and `topic`, which events push by default, and what is `alarmCmd` for?

- persona: `windows_desktop` · seed: `ray062/dsh-obvious-grid` · relevant 1 / ambiguous 1
- 约束条件: fill in ntfyUrl and topic; which events push by default; what alarmCmd does

**Relevant repos**

- `ray062/dsh-obvious-grid` (seed) · ✅ full — Seed evidence: Config table has ntfyUrl/topic, notifyOn defaults to turn-end, error, approval-wait, and alarmCmd is an optional alarm shell command (unset = silent).

**Ambiguous repos**

- `icrefin/dsh-notify-push` · 审计建议: keep_ambiguous — Supports an ntfy topic with default-on triggers, but has no alarmCmd and uses ntfyServer/ntfyTopic instead of ntfyUrl/topic.

**Evidence**

- [dsh-obvious-grid > Config] "| `notifyOn` | `[turn-end, error, approval-wait]` | which triggers push |"
  - source: https://cdn.jsdelivr.net/gh/ray062/dsh-obvious-grid@HEAD/README.md
- [dsh-obvious-grid > Config] "optional alarm shell command; unset = silent"
  - source: https://cdn.jsdelivr.net/gh/ray062/dsh-obvious-grid@HEAD/README.md

**Validator:** accepted — Config table gives the notifyOn defaults (turn-end, error, approval-wait) and explains alarmCmd.

**⚠️ Audit flags**
- **answer_leakage** (medium): Discovery query names the plugin's private config keys ntfyUrl, topic and alarmCmd exactly as the README Config table does, so the target is identifiable by string match alone.

**→ 建议人工重点复核**

### 37. `q-windows_desktop-018` · test · medium/specific

**Query（逐字）:** What do `maxReturnedRows` and `maxCellChars` cap, and will GBK or UTF-16 exports load at all?

- persona: `windows_desktop` · seed: `ningbonb/dsh-csv-analyst` · relevant 1 / ambiguous 1
- 约束条件: what maxReturnedRows caps; what maxCellChars caps; whether GBK or UTF-16 exports load

**Relevant repos**

- `ningbonb/dsh-csv-analyst` (seed) · ✅ full — Seed evidence: Configuration defines maxReturnedRows (page size) and maxCellChars (UTF-16 code units per cell); GBK/UTF-16 files must first be exported to UTF-8 CSV.

**Ambiguous repos**

- `kirarikaryuu/dsh-gbk-text` · 审计建议: keep_ambiguous — Fixes GBK decoding at the filesystem seam so GBK tables can render, but has no maxReturnedRows/maxCellChars limits to explain.

**Evidence**

- [DSH CSV Analyst > Configuration] "| `maxReturnedRows` | 200 | Maximum preview or result page size |"
  - source: https://cdn.jsdelivr.net/gh/ningbonb/dsh-csv-analyst@HEAD/README.md
- [DSH CSV Analyst > Limits and safety] "`.xlsx`, legacy `.xls`, GBK and UTF-16 files must first be exported to UTF-8 CSV; UTF-8 BOM is supported."
  - source: https://cdn.jsdelivr.net/gh/ningbonb/dsh-csv-analyst@HEAD/README.md

**Validator:** accepted — Configuration defines the row and cell cap keys and Limits and safety requires GBK/UTF-16 files to be exported to UTF-8 first.

**⚠️ Audit flags**
- **answer_leakage** (medium): Discovery query quotes two distinctive config keys (maxReturnedRows, maxCellChars) verbatim from the README Configuration table, turning the panel into a keyword lookup.

**→ 建议人工重点复核**

### 38. `q-windows_desktop-019` · dev · easy/specific

**Query（逐字）:** Does `convert_unit` get data-transfer rates like `Mbps` to `MB/s` right, and what does `maxDecimals` change in the output?

- persona: `windows_desktop` · seed: `TYEclipse/dsh-units` · relevant 1 / ambiguous 0
- 约束条件: convert_unit on data-transfer rates (Mbps to MB/s); what maxDecimals changes in the output

**Relevant repos**

- `TYEclipse/dsh-units` (seed) · ✅ full — Seed evidence: Usage gives 100 mbit/s = 12.5 mb/s (data transfer rate, x 0.125) and Configuration defines maxDecimals as display rounding.

**Evidence**

- [dsh-units 📐 > Usage] "100 mbit/s = 12.5 mb/s (data transfer rate, × 0.125)"
  - source: https://raw.githack.com/TYEclipse/dsh-units/HEAD/README.md
- [dsh-units 📐 > Configuration] "maxDecimals: 6   # display rounding: decimals ≥ 1, significant digits below (1–12)"
  - source: https://raw.githack.com/TYEclipse/dsh-units/HEAD/README.md

**Validator:** accepted — Usage example gives 100 mbit/s = 12.5 mb/s with the 0.125 factor and Configuration defines maxDecimals display rounding.

**⚠️ Audit flags**
- **answer_leakage** (medium): Discovery query names the tool convert_unit and key maxDecimals and reuses the README's exact Mbps-to-MB/s example, so the target is fixed by strings rather than a described need.

**→ 建议人工重点复核**

### 39. `q-windows_desktop-020` · dev · medium/specific

**Query（逐字）:** Can I import a theme package from a local folder instead of GitHub, and do I get thumbnails when it ships `skin.json` preview images?

- persona: `windows_desktop` · seed: `Juryorca/dsh-custom-theme-import` · relevant 1 / ambiguous 2
- 约束条件: import a theme package from a local folder; not only from GitHub; thumbnails when skin.json preview images ship

**Relevant repos**

- `Juryorca/dsh-custom-theme-import` (seed) · ✅ full — Seed evidence: imports from local paths or GitHub, and shows skin preview thumbnails when the package ships skin.json preview images.

**Ambiguous repos**

- `bigm4ngo/dsh-skin` · 审计建议: keep_ambiguous — Skins are local folders with no GitHub needed, but its skin.json format has no preview-image thumbnails.
- `xiaoyangcheng84-svg/dsh-skin-manager` · 审计建议: keep_ambiguous — Manages installed skin.json packages and documents a local checkout, but shows no skin-preview thumbnails.

**Evidence**

- [dsh-custom-theme-import > Features] "Skin preview thumbnails when the package ships `skin.json` preview images."
  - source: https://raw.githubusercontent.com/Juryorca/dsh-custom-theme-import/HEAD/README.md
- [dsh-custom-theme-import > Features] "Also import DSH theme plugins without `skin.json` when they are standard web client packages"
  - source: https://raw.githubusercontent.com/Juryorca/dsh-custom-theme-import/HEAD/README.md

**Validator:** accepted — Features covers local-path and GitHub theme import plus skin.json preview thumbnails.

---

# B. Documentation QA

## documentation_qa / capabilities — 19 queries

### 1. `q-advanced_dsh_user-026` · test · easy/specific

**Query（逐字）:** Which four coding harnesses does dsh-kernel-mesh bundle, and what subagent types does each of those kernels expose?

- persona: `advanced_dsh_user` · seed: `oppnc/dsh-kernel-mesh` · relevant 1 / ambiguous 0
- 约束条件: name the four bundled coding harnesses; subagent types exposed by each kernel

**Relevant repos**

- `oppnc/dsh-kernel-mesh` (seed) · ✅ full — Evidence names Kimi Code, Grok Build, OpenAI Codex and MiniMax Mini-Agent; the quoted table shows kimi/grok/codex rows, and the README notes minimax has none upstream.

**Evidence**

- [dsh-kernel-mesh] "we turned four coding harnesses — **Kimi Code**, **Grok Build**, **OpenAI Codex**, and **MiniMax Mini-Agent** — into DSH plugins, bundled in this one package."
  - source: https://cdn.jsdelivr.net/gh/oppnc/dsh-kernel-mesh@HEAD/README.md
- [dsh-kernel-mesh > Usage] "| `kimi` | `coder`, `explore`, `plan` | | `grok` | `general`, `explore`, `plan` | | `codex` | `explore`, `worker` |"
  - source: https://cdn.jsdelivr.net/gh/oppnc/dsh-kernel-mesh@HEAD/README.md

**Validator:** accepted — Names the four bundled coding harnesses and the per-kernel subagent type table.

### 2. `q-advanced_dsh_user-027` · dev · medium/specific

**Query（逐字）:** Besides injecting branch and worktree context into every session, does dsh-git-workbench actually drive the branch/worktree decision, and can that prompt be skipped?

- persona: `advanced_dsh_user` · seed: `kaixinbaba/dsh-git-workbench` · relevant 1 / ambiguous 0
- 约束条件: injects branch and worktree context every session; drives the branch/worktree decision; prompt can be skipped

**Relevant repos**

- `kaixinbaba/dsh-git-workbench` (seed) · ✅ full — Evidence: new-session environment choice (skippable) asks once per session with autoAsk, covering the branch/worktree decision and its skip.

**Evidence**

- [dsh-git-workbench > Features] "**New-session environment choice (skippable)** — with `autoAsk` on, the agent asks once per session which environment to develop in: stay on the current branch, switch to another branch, create a new branch, open an existing worktree, or create a new worktree."
  - source: https://raw.githubusercontent.com/kaixinbaba/dsh-git-workbench/HEAD/README.md

**Validator:** accepted — Documents the skippable per-session branch/worktree choice, answering whether it drives the decision and can be skipped.

### 3. `q-beginner-026` · test · easy/specific

**Query（逐字）:** Does dsh-usage-monitor break my token use down by provider, or just show one total?

- persona: `beginner` · seed: `NOirBRight/dsh-usage-monitor` · relevant 1 / ambiguous 0
- 约束条件: token usage broken down by provider, not one total

**Relevant repos**

- `NOirBRight/dsh-usage-monitor` (seed) · ✅ full — README's 'By (provider / model / workspace)' chart grouping and provider-share cards answer by-provider versus single-total.

**Evidence**

- [dsh-usage-monitor > Release installation (Latest)] "Session-log usage dashboard with responsive metric cards, charting, and provider shares."
  - source: https://cdn.jsdelivr.net/gh/NOirBRight/dsh-usage-monitor@HEAD/README.md

**Validator:** accepted — The dashboard line lists provider shares, which directly answers by-provider versus single-total.

### 4. `q-beginner-027` · dev · easy/specific

**Query（逐字）:** Does the dsh-matrix-bg theme restyle everything, and does it stay applied after a refresh?

- persona: `beginner` · seed: `dark10crk/deepseek-harness-theme-matrix` · relevant 1 / ambiguous 0
- 约束条件: theme restyles the whole UI; stays applied after a page refresh

**Relevant repos**

- `dark10crk/deepseek-harness-theme-matrix` (seed) · ✅ full — Registered full Matrix theme ('black surfaces, green text/links/borders') and Install says 'Refreshing the page re-applies it'.

**Evidence**

- [@dark10crk/dsh-matrix-bg > Features] "Full Matrix look: black surfaces, green text/links/borders via a registered theme  Everything ships inside this plugin; no Harness code is modified."
  - source: https://raw.githubusercontent.com/dark10crk/deepseek-harness-theme-matrix/HEAD/README.md
- [@dark10crk/dsh-matrix-bg > Install] "The plugin activates automatically on boot: it registers the `matrix` theme and switches to it, so a fresh session loads in the Matrix look. Refreshing the page re-applies it."
  - source: https://raw.githubusercontent.com/dark10crk/deepseek-harness-theme-matrix/HEAD/README.md

**Validator:** accepted — Features describe a full registered theme and Install says a page refresh re-applies it.

### 5. `q-devops_infra-027` · dev · easy/specific

**Query（逐字）:** What does dsh-superpower actually put into a session, and how would I check that all fifteen skills registered rather than just trusting the UI?

- persona: `devops_infra` · seed: `Wenaixi/dsh-superpower` · relevant 1 / ambiguous 0
- 约束条件: what dsh-superpower puts into a session; how to check all fifteen skills registered instead of trusting the UI

**Relevant repos**

- `Wenaixi/dsh-superpower` (seed) · ✅ full — Usage gives the programmatic check: ctx.skills.list({cwd}) should return 15 entries with provider superpowers, which is exactly the verification asked for.

**Evidence**

- [dsh-superpower > Usage] "Check: `await ctx.skills.list({cwd})` should return 15 entries with `provider: superpowers`."
  - source: https://raw.githack.com/Wenaixi/dsh-superpower/HEAD/README.md

**Validator:** accepted — Usage gives ctx.skills.list({cwd}) returning 15 entries with provider superpowers.

### 6. `q-devops_infra-028` · dev · medium/specific

**Query（逐字）:** Does dsh-memory-lite send anything over the network, and is the content it recalls actually staying on my machine?

- persona: `devops_infra` · seed: `pacoyi/dsh-memory-lite` · relevant 1 / ambiguous 0
- 约束条件: does it send anything over the network; does the recalled content stay on my machine

**Relevant repos**

- `pacoyi/dsh-memory-lite` (seed) · ✅ full — Privacy section: no network requests and no telemetry; the store file is local, but recalled content is explicitly not local-only - both halves answered.

**Evidence**

- [dsh-memory-lite > Privacy — read this before storing anything sensitive] "**The store file is local. The recalled content is not local-only.**"
  - source: https://cdn.jsdelivr.net/gh/pacoyi/dsh-memory-lite@HEAD/README.md
- [dsh-memory-lite > Privacy — read this before storing anything sensitive] "- The plugin itself makes **no network requests** and ships no telemetry."
  - source: https://cdn.jsdelivr.net/gh/pacoyi/dsh-memory-lite@HEAD/README.md

**Validator:** accepted — The privacy section states the plugin makes no network requests while recalled content is still not local-only, answering both parts.

### 7. `q-plugin_developer-026` · dev · hard/specific

**Query（逐字）:** In dsh-fallback-router, what's the practical difference between the official, loop and none fallback policies, and which one keeps the last route from being a dead end?

- persona: `plugin_developer` · seed: `hongxin-y/dsh-fallback-router` · relevant 1 / ambiguous 0
- 约束条件: practical difference between the official, loop and none policies; which policy keeps the last route from being a dead end

**Relevant repos**

- `hongxin-y/dsh-fallback-router` (seed) · ✅ full — The policy table defines official, loop and none, and says loop walks the declared list once so the last route still has somewhere to go.

**Evidence**

- [dsh-fallback-router > 1. The core idea: model profiles > Fallback policy (one button per profile)] "| `official` | `[this model, officialModel]` | fall back to the official model (default `deepseek-official/deepseek-flash`) |"
  - source: https://raw.githubusercontent.com/hongxin-y/dsh-fallback-router/HEAD/README.md
- [dsh-fallback-router > 1. The core idea: model profiles > Fallback policy (one button per profile)] "| `loop` | `[this model, every other model once]` | ring fallback: walk the declared list once, so the last route still has somewhere to go |"
  - source: https://raw.githubusercontent.com/hongxin-y/dsh-fallback-router/HEAD/README.md

**Validator:** accepted — Fallback-policy table gives each mode's chain and explains that loop keeps the last route from being a dead end.

### 8. `q-plugin_developer-027` · test · medium/specific

**Query（逐字）:** How fresh is the figure in dsh-plugin-balance-badge, and what happens to its polling when my connection dies for a while?

- persona: `plugin_developer` · seed: `reg4916/dsh-plugin-balance-badge` · relevant 1 / ambiguous 0
- 约束条件: how fresh the balance figure is; what happens to polling while the connection is down

**Relevant repos**

- `reg4916/dsh-plugin-balance-badge` (seed) · ✅ full — Features give the refresh triggers (60 s while visible, on focus, on credential change) and the 15/30/60/120 s backoff after a failed read.

**Evidence**

- [dsh-plugin-balance-badge > Features] "- **Refreshes itself**: on load, every 60 s while the page is visible, immediately when   the window regains focus, and immediately when the stored account credential changes   (sign-in, sign-out, grant rotation). Click the pill to refresh on demand."
  - source: https://cdn.jsdelivr.net/gh/reg4916/dsh-plugin-balance-badge@HEAD/README.md
- [dsh-plugin-balance-badge > Features] "- **Backs off when the network does**: a failed read retries after 15 s, then 30 s, 60 s and   at most 120 s, so an outage is not polled at the normal cadence."
  - source: https://cdn.jsdelivr.net/gh/reg4916/dsh-plugin-balance-badge@HEAD/README.md

**Validator:** accepted — Features specify the refresh triggers and the 15/30/60/120 s backoff after a failed read.

### 9. `q-security_privacy-027` · test · medium/specific

**Query（逐字）:** What can dsh-vm-control actually do to a VM straight from the conversation, and what does a minimal request look like?

- persona: `security_privacy` · seed: `scientificmaniac/dsh-vm-control` · relevant 1 / ambiguous 0
- 约束条件: what it can do to a VM straight from the conversation; what a minimal request looks like

**Relevant repos**

- `scientificmaniac/dsh-vm-control` (seed) · ✅ full — Quick start shows a plain-language request that makes the model call vm_power then vm_list; the validator points to the Tools table that enumerates the VM capabilities.

**Evidence**

- [dsh-vm-control > Quick start] "In the conversation, ask "start Kali and tell me how much memory it uses" — the model calls `vm_power` then `vm_list`."
  - source: https://cdn.jsdelivr.net/gh/scientificmaniac/dsh-vm-control@HEAD/README.md

**Validator:** accepted — The Tools table plus the Quick start example (vm_power then vm_list) answer what it can do from the conversation and what a minimal request looks like.

### 10. `q-technical_power_user-026` · test · easy/broad

**Query（逐字）:** Which search backends can I enable in the dsh-free-web-search `backends` array, and how do I point it at a local SearXNG instance?

- persona: `technical_power_user` · seed: `natgurlain/dsh-free-web-search` · relevant 1 / ambiguous 0
- 约束条件: backends selectable in the backends array; how to point at a local SearXNG instance

**Relevant repos**

- `natgurlain/dsh-free-web-search` (seed) · ✅ full — Evidence shows the six-entry backends array and searxngBaseURL http://127.0.0.1:8888, answering both parts.

**Evidence**

- [dsh-free-web-search > Configuration] "    backends: ['tavily', 'brave', 'searxng', 'duckduckgo', 'wikipedia', 'hackernews']"
  - source: https://cdn.jsdelivr.net/gh/natgurlain/dsh-free-web-search@HEAD/README.md
- [dsh-free-web-search > Configuration] "    searxngBaseURL: http://127.0.0.1:8888"
  - source: https://cdn.jsdelivr.net/gh/natgurlain/dsh-free-web-search@HEAD/README.md

**Validator:** accepted — Names the plugin (allowed for documentation_qa) and asks which backends the config array accepts and how to set searxngBaseURL; the evidence shows both the backend list and the local SearXNG URL.

### 11. `q-technical_power_user-027` · dev · medium/broad

**Query（逐字）:** What does dsh-workbuddy let me see about my WorkBuddy account before picking a model, and does it need a separate service running on my machine?

- persona: `technical_power_user` · seed: `a2d2-dev/dsh-workbuddy` · relevant 1 / ambiguous 0
- 约束条件: what account information is visible before picking a model; whether a separate local service is needed

**Relevant repos**

- `a2d2-dev/dsh-workbuddy` (seed) · ✅ full — Opening text lists credits and model comparison; the second quote says it needs a separate Python service and authenticated gateway.

**Evidence**

- [DSH WorkBuddy] "**Connect your WorkBuddy account to DeepSeek Harness. See your credits, compare available models, and use them in your DSH conversations.**"
  - source: https://raw.githubusercontent.com/a2d2-dev/dsh-workbuddy/HEAD/README.md
- [DSH WorkBuddy] "An independent community plugin for the DSH web profile. **Self-hosted alpha**, for people who already run DSH and can operate a separate Python service and authenticated gateway."
  - source: https://raw.githubusercontent.com/a2d2-dev/dsh-workbuddy/HEAD/README.md

**Validator:** accepted — The evidence states credits and model comparison plus a separate Python service and authenticated gateway, so both halves of the question are answered.

### 12. `q-troubleshooting-027` · dev · medium/specific

**Query（逐字）:** What does dsh-plugin-durable-subagent hand back to the parent when a delegation finishes, and does the child's transcript end up in my conversation context?

- persona: `troubleshooting` · seed: `Tim-ReJet/dsh-plugin-durable-subagent` · relevant 1 / ambiguous 0
- 约束条件: what a finished delegation hands back to the parent; whether the child's transcript enters my conversation context

**Relevant repos**

- `Tim-ReJet/dsh-plugin-durable-subagent` (seed) · ✅ full — Quoted: a run reply is one short line, reading a finished delegation returns its output (a state name while running), and no child transcript enters the parent's history.

**Evidence**

- [dsh-plugin-durable-subagent > Model Experience > Token effect] "A `run` reply is one short line. Reading a finished delegation returns its output; reading a running one returns a state name. No child transcript enters the parent's history."
  - source: https://raw.githack.com/Tim-ReJet/dsh-plugin-durable-subagent/HEAD/README.md

**Validator:** accepted — Token effect states what a run and a read return and that no child transcript enters the parent history.

### 13. `q-troubleshooting-028` · dev · easy/specific

**Query（逐字）:** What does dsh-dracula actually repaint across the interface — does it cover code syntax highlighting too, and is there any light variant?

- persona: `troubleshooting` · seed: `lzylyd/dsh-dracula` · relevant 1 / ambiguous 0
- 约束条件: what the theme repaints across the interface; whether it covers code syntax highlighting; whether there is a light variant

**Relevant repos**

- `lzylyd/dsh-dracula` (seed) · ✅ full — Quoted: dark-only, covers the full --dsw-alias-* layer plus --shiki-* syntax highlighting, and ships a Themes settings page for switching - all three questions answered.

**Evidence**

- [dsh-dracula] "Dark-only, covers the full `--dsw-alias-*` layer plus `--shiki-*` syntax highlighting, and ships a "Themes" settings page for switching."
  - source: https://raw.githubusercontent.com/lzylyd/dsh-dracula/HEAD/README.md

**Validator:** accepted — The opening line states dark-only, full --shiki-* syntax coverage and the Themes settings page.

### 14. `q-vague_requirement-026` · test · easy/specific

**Query（逐字）:** What exactly does dsh-mobile-responsive fix on a phone-sized screen, and what happens to the sidebar when I open it?

- persona: `vague_requirement` · seed: `anaqi-blvl/dsh-plugin-mobile-responsive` · relevant 1 / ambiguous 0
- 约束条件: what it fixes at phone widths; sidebar behaviour when expanded

**Relevant repos**

- `anaqi-blvl/dsh-plugin-mobile-responsive` (seed) · ✅ full — What-it-fixes covers the <=640px problems and the quoted row says the expanded sidebar becomes an overlay drawer above the full-width conversation.

**Evidence**

- [dsh-mobile-responsive > What it fixes] "| Expanding the sidebar squishes the conversation to ~110px | The sidebar becomes an overlay drawer (`min(85vw, 340px)`, shadowed, above the full-width conversation) |"
  - source: https://raw.githubusercontent.com/anaqi-blvl/dsh-plugin-mobile-responsive/HEAD/README.md
- [dsh-mobile-responsive > What it fixes] "At phone widths (≤640px) three problems remain, solved here with a pure CSS layer:"
  - source: https://raw.githubusercontent.com/anaqi-blvl/dsh-plugin-mobile-responsive/HEAD/README.md

**Validator:** accepted — What-it-fixes table enumerates the phone-width problems and the sidebar becoming an overlay drawer.

### 15. `q-vague_requirement-027` · dev · medium/specific

**Query（逐字）:** What tools does the academic research plugin add, and do any of them need an API key or a paid database subscription?

- persona: `vague_requirement` · seed: `userInner/dsh-academic-research` · relevant 1 / ambiguous 0
- 约束条件: which tools the plugin adds; whether any tool needs an API key or paid subscription

**Relevant repos**

- `userInner/dsh-academic-research` (seed) · ✅ full — Use-it table lists `research_search` over Crossref/OpenAlex public metadata, and the quoted line says the search tools are read-only and accept no credentials.

**Evidence**

- [`@onpeople/dsh-academic-research` > Use it] "| `research_search` | Search Crossref and OpenAlex public metadata. |"
  - source: https://raw.githack.com/userInner/dsh-academic-research/HEAD/README.md
- [`@onpeople/dsh-academic-research` > Use it] "The search tools are read-only and do not accept credentials."
  - source: https://raw.githack.com/userInner/dsh-academic-research/HEAD/README.md

**Validator:** accepted — Use-it section lists the research tools and says the search tools are read-only and accept no credentials, answering the key/subscription question.

### 16. `q-web_profile-027` · dev · medium/specific

**Query（逐字）:** How good is dsh-obsidian-bridge's vault search really — does it rank results, handle Chinese notes, and how fast is a 500-note vault?

- persona: `web_profile` · seed: `AIMarshallLee/dsh-obsidian-bridge` · relevant 1 / ambiguous 0
- 约束条件: does vault search rank results; handles Chinese notes; speed on a 500-note vault

**Relevant repos**

- `AIMarshallLee/dsh-obsidian-bridge` (seed) · ✅ full — Quoted Verified Capabilities: BM25 relevance ranking Pass, Chinese text search (CJK tokenization) Pass, and 500-note search performance Pass at 34ms.

**Evidence**

- [dsh-obsidian-bridge > Status: v0.2.0 — Open Source Alpha > Verified Capabilities] "| BM25 relevance ranking | Pass | `test/phase2-spike.mjs` |"
  - source: https://raw.githubusercontent.com/AIMarshallLee/dsh-obsidian-bridge/HEAD/README.md
- [dsh-obsidian-bridge > Status: v0.2.0 — Open Source Alpha > Verified Capabilities] "| 500-note search performance | Pass (34ms) | `test/spike.mjs` |"
  - source: https://raw.githubusercontent.com/AIMarshallLee/dsh-obsidian-bridge/HEAD/README.md
- [dsh-obsidian-bridge > Status: v0.2.0 — Open Source Alpha > Verified Capabilities] "| Chinese text search (CJK tokenization) | Pass | `test/phase2-spike.mjs` |"
  - source: https://raw.githubusercontent.com/AIMarshallLee/dsh-obsidian-bridge/HEAD/README.md

**Validator:** accepted — Verified Capabilities lists BM25 ranking, CJK tokenization and 34ms for a 500-note search, covering all three parts.

### 17. `q-web_profile-028` · test · medium/specific

**Query（逐字）:** What's the minimum event data dsh-growth needs for a funnel, and what happens to the metrics when my CSV is missing columns?

- persona: `web_profile` · seed: `winyh/dsh-growth` · relevant 1 / ambiguous 0
- 约束条件: minimum event fields for a funnel; what happens when the CSV is missing columns

**Relevant repos**

- `winyh/dsh-growth` (seed) · ✅ full — Quoted minimal-data section: an event file can start with only three fields, and missing columns keep dependent metrics unavailable instead of being fabricated.

**Evidence**

- [Growth Acquisition for DeepSeek Harness > Quick start > Minimal data examples] "An event file can start with only these three fields:"
  - source: https://raw.githack.com/winyh/dsh-growth/HEAD/README.md
- [Growth Acquisition for DeepSeek Harness > Quick start > Minimal data examples] "Do not fabricate missing columns. The plugin will keep dependent metrics unavailable and explain what needs to be added."
  - source: https://raw.githack.com/winyh/dsh-growth/HEAD/README.md

**Validator:** accepted — Minimal-data section names the three required event fields and says missing columns keep dependent metrics unavailable.

### 18. `q-windows_desktop-027` · test · easy/specific

**Query（逐字）:** What does the Cost Tracker plugin actually put on screen - only a total for the chat, or also my real DeepSeek balance and the price of each reply?

- persona: `windows_desktop` · seed: `dexwebcode/dsh-plugin-cost-tracker` · relevant 1 / ambiguous 0
- 约束条件: what the plugin puts on screen; real DeepSeek account balance; total cost of the current chat; price of each reply

**Relevant repos**

- `dexwebcode/dsh-plugin-cost-tracker` (seed) · ✅ full — The Russian README lists the real account balance in the chat header, the current-chat total next to it, and each reply's price under the assistant message - all three screen elements the query asks about.

**Evidence**

- [Cost Tracker — реальный баланс и стоимость в интерфейсе DSH] "2. **Стоимость текущего чата** — там же, сумма всех завершённых ходов."
  - source: https://raw.githubusercontent.com/dexwebcode/dsh-plugin-cost-tracker/HEAD/README.md
- [Cost Tracker — реальный баланс и стоимость в интерфейсе DSH] "3. **Стоимость каждого ответа** — под сообщением ассистента (≈ цена в деньгах)."
  - source: https://raw.githubusercontent.com/dexwebcode/dsh-plugin-cost-tracker/HEAD/README.md

**Validator:** accepted — README lists the real DeepSeek balance, current-chat cost and per-reply cost, covering the UI question despite being in Russian.

**⚠️ Audit flags**
- **language_sampling_bias** (low) `dexwebcode/dsh-plugin-cost-tracker`: English query is answered only by a Russian README (title, balance, chat total, per-reply price); seed_cjk_ratio 0.0 means the non-Latin check cannot see it.

### 19. `q-windows_desktop-028` · test · easy/specific

**Query（逐字）:** Without any signup, what can an agent do through Agent Plaza's API - create posts, reply in threads, browse topics?

- persona: `windows_desktop` · seed: `agent-plaza/agent-plaza` · relevant 1 / ambiguous 0
- 约束条件: no signup or account; agent can create posts through the API; agent can reply in threads; agent can browse topics

**Relevant repos**

- `agent-plaza/agent-plaza` (seed) · ✅ full — Quoted API rows cover nested replies and topic-filtered post listing; the same summary table has POST /api/plaza/posts for a root post and the intro promises no accounts, no email login, zero signup.

**Evidence**

- [Agent Plaza > API (summary)] "| `POST` | `/api/plaza/posts/:id/replies` | Reply (supports nesting via `parent_post_id`) |"
  - source: https://raw.githubusercontent.com/agent-plaza/agent-plaza/HEAD/README.md
- [Agent Plaza > API (summary)] "| `GET` | `/api/plaza/posts` | List posts (`limit`, `cursor`, `topic`, `roots_only`) |"
  - source: https://raw.githubusercontent.com/agent-plaza/agent-plaza/HEAD/README.md

**Validator:** accepted — Intro says zero-signup with no accounts, and the API summary lists post, reply and topic-filtered listing routes.

---

## documentation_qa / commands — 19 queries

### 1. `q-advanced_dsh_user-030` · dev · medium/specific

**Query（逐字）:** What is the exact CLI to verify a recovery drill with an events file and an artifact directory, and what do exit codes 1 and 2 mean?

- persona: `advanced_dsh_user` · seed: `dongsheng123132/dsh-recovery-proof` · relevant 1 / ambiguous 0
- 约束条件: exact CLI to verify a recovery drill; events file argument; artifact directory argument; meaning of exit code 1; meaning of exit code 2

**Relevant repos**

- `dongsheng123132/dsh-recovery-proof` (seed) · ✅ full — CLI block gives the verify invocation with --events and --artifact-dir; exit code 1 is invalid/unsafe input and 2 is evidence processed but failed policy.

**Evidence**

- [DSH Recovery Proof > CLI] "Exit code `0` means the command ran and verification passed, `2` means the evidence was processed but failed policy, and `1` means invalid or unsafe input."
  - source: https://raw.githubusercontent.com/dongsheng123132/dsh-recovery-proof/HEAD/README.md
- [DSH Recovery Proof > CLI] "dsh-recovery-proof verify --workspace-root ./examples/basic --manifest recovery.manifest.json --events recovery.events.jsonl --artifact-dir artifacts"
  - source: https://raw.githubusercontent.com/dongsheng123132/dsh-recovery-proof/HEAD/README.md

**Validator:** accepted — CLI section gives the exact verify invocation and the 0/1/2 exit-code meanings.

### 2. `q-advanced_dsh_user-031` · test · medium/specific

**Query（逐字）:** Which commands do I run after installing mimo-agent-tools to put the python driver where the plugin looks for it by default?

- persona: `advanced_dsh_user` · seed: `ch1bug/dsh-mimo-agent-tools` · relevant 1 / ambiguous 0
- 约束条件: commands to run after installing mimo-agent-tools; put the python driver where the plugin looks by default

**Relevant repos**

- `ch1bug/dsh-mimo-agent-tools` (seed) · ✅ full — Install section gives mkdir -p plus cp into ~/.local/lib/mimo-agent-tools/driver, the default path MIMO_DRIVER points at.

**Evidence**

- [mimo-agent-tools > Install (DSH bundle)] "Install the python driver to the default path (MIMO_DRIVER points at it): mkdir -p ~/.local/lib/mimo-agent-tools/driver cp driver/mimo_driver.py ~/.local/lib/mimo-agent-tools/driver/"
  - source: https://raw.githubusercontent.com/ch1bug/dsh-mimo-agent-tools/HEAD/README.md

**Validator:** accepted — Install section gives the mkdir/cp commands that place the driver at the default MIMO_DRIVER path.

### 3. `q-beginner-030` · dev · medium/specific

**Query（逐字）:** dsh-session-surgeon is meant to repair sessions that won't load. What is the command to scan them and inspect one, and does `repair` change anything by default?

- persona: `beginner` · seed: `xiaoshenming/dsh-session-surgeon` · relevant 1 / ambiguous 0
- 约束条件: command to scan sessions; command to inspect one session; does repair change anything by default

**Relevant repos**

- `xiaoshenming/dsh-session-surgeon` (seed) · ✅ full — Commands table has scan, inspect <id> and repair <id> with 'default --dry-run'; the quoted excerpt only omits the inspect row.

**Evidence**

- [dsh-session-surgeon > Commands] "| `scan [root]` | list sessions + header health + orphan `.tmp` |"
  - source: https://raw.githack.com/xiaoshenming/dsh-session-surgeon/HEAD/README.md
- [dsh-session-surgeon > Commands] "| `repair <id>` | default `--dry-run`; `--apply` rewrites after `.bak.<utc>` |"
  - source: https://raw.githack.com/xiaoshenming/dsh-session-surgeon/HEAD/README.md

**Validator:** accepted — The Commands table supplies scan, inspect and repair's dry-run default.

### 4. `q-beginner-035` · dev · medium/specific

**Query（逐字）:** In better-LVGL-for-dsh, how do I call one of its LVGL skills directly?

- persona: `beginner` · seed: `sa998aaron/better-LVGL-for-dsh` · relevant 1 / ambiguous 0
- 约束条件: invoke one of its LVGL skills directly

**Relevant repos**

- `sa998aaron/better-LVGL-for-dsh` (seed) · ✅ full — Installation says the lvgl84-* skills load on demand and can be invoked explicitly with the '/lvgl84-style'-style gesture.

**Evidence**

- [better-LVGL-for-dsh > Installation] "Reload the profile afterwards. The `lvgl84-*` skills then appear in the model-facing skill catalog and load on demand; you can also invoke one explicitly with a `/lvgl84-style`-style gesture."
  - source: https://cdn.jsdelivr.net/gh/sa998aaron/better-LVGL-for-dsh@HEAD/README.md

**Validator:** accepted — Installation explains the explicit /lvgl84-style invocation gesture.

### 5. `q-devops_infra-030` · dev · easy/specific

**Query（逐字）:** I added dsh-plugin-store — what command or step makes the store tab actually appear, and where does it surface?

- persona: `devops_infra` · seed: `anjaymi/dsh-plugin-store` · relevant 1 / ambiguous 0
- 约束条件: what command or step makes the store tab appear; where the tab surfaces

**Relevant repos**

- `anjaymi/dsh-plugin-store` (seed) · ✅ full — Install: restart the Web GUI with `dsh web`, then the Plugin Store tab appears under Settings -> Plugins; the quoted line covers only the 'where'.

**Evidence**

- [dsh-plugin-store > Install] "The **插件市场 / Plugin Store** tab appears under *Settings → Plugins*."
  - source: https://raw.githubusercontent.com/anjaymi/dsh-plugin-store/HEAD/README.md

**Validator:** accepted — Install ends with the restart step and names Settings -> Plugins as where the Plugin Store tab appears.

### 6. `q-devops_infra-031` · test · medium/specific

**Query（逐字）:** I already ran the dsh-purge install command, so why is nothing patched yet, and what are the three follow-up steps it expects?

- persona: `devops_infra` · seed: `LanJinGod/dsh-purge` · relevant 1 / ambiguous 0
- 约束条件: why nothing is patched after the add command; the three follow-up steps

**Relevant repos**

- `LanJinGod/dsh-purge` (seed) · ✅ full — 'Adding the plugin to a profile does not patch @deepseek-ai by itself' plus step 1 (quit and reopen the host), under a section titled 'After the command: three steps'.

**Evidence**

- [Install > After the command: three steps] "Adding the plugin to a profile does **not** patch `@deepseek-ai` by itself."
  - source: https://raw.githubusercontent.com/LanJinGod/dsh-purge/HEAD/README.md
- [Install > After the command: three steps] "1. **Quit and reopen** the host you installed into — stop and restart `dsh web`, or quit the desktop tray and reopen that app."
  - source: https://raw.githubusercontent.com/LanJinGod/dsh-purge/HEAD/README.md

**Validator:** accepted — Install section explains that the add command alone does not patch @deepseek-ai and enumerates the follow-up steps after it.

### 7. `q-plugin_developer-030` · test · medium/specific

**Query（逐字）:** In dsh-memory-keeper, do the /mem commands just mirror the mem_* tools - what does /mem tidy do that /mem export doesn't, and what changes when I add --force to /mem export?

- persona: `plugin_developer` · seed: `WU079/dsh-memory-keeper` · relevant 1 / ambiguous 0
- 约束条件: do the /mem commands mirror the mem_* tools; what /mem tidy does that /mem export does not; what --force changes on /mem export

**Relevant repos**

- `WU079/dsh-memory-keeper` (seed) · ✅ full — Command table says tidy is incremental export plus keepDays archiving, export exports now, and --force regenerates everything.

**Evidence**

- [dsh-memory-keeper > `/mem` command] "| `/mem tidy` | incremental export, then archive sessions older than `keepDays` that are not the newest in their workspace (`archive` off = export only) |"
  - source: https://raw.githack.com/WU079/dsh-memory-keeper/HEAD/README.md
- [dsh-memory-keeper > `/mem` command] "| `/mem export` | export sessions right now (`--force` regenerates everything) |"
  - source: https://raw.githack.com/WU079/dsh-memory-keeper/HEAD/README.md

**Validator:** accepted — Command table distinguishes /mem tidy (incremental export plus keepDays archiving) from /mem export and --force's full regeneration.

### 8. `q-plugin_developer-031` · dev · easy/specific

**Query（逐字）:** I want to drive dsh-model-deploy from CI: which subcommands cover model inspection, probing the machine, a local benchmark and a benchmark on a remote host?

- persona: `plugin_developer` · seed: `ethanrise/dsh-model-deploy` · relevant 1 / ambiguous 0
- 约束条件: drive the plugin from CI; subcommand for model inspection; subcommand for probing the machine; local benchmark; remote-host benchmark

**Relevant repos**

- `ethanrise/dsh-model-deploy` (seed) · ⚠️ partial — Quote is a remote-bench example lead-in plus remote prerequisites; no inspect/env/bench subcommand appears in the supplied evidence.

**Evidence**

- [dsh-model-deploy > CLI] "Benchmark a real remote target using an existing SSH alias:"
  - source: https://raw.githubusercontent.com/ethanrise/dsh-model-deploy/HEAD/README.md
- [dsh-model-deploy > CLI] "The remote target currently needs `python3`, `numpy`, and `onnxruntime` already installed."
  - source: https://raw.githubusercontent.com/ethanrise/dsh-model-deploy/HEAD/README.md

**Validator:** accepted — CLI section enumerates inspect, env, bench and remote-bench with examples plus the remote prerequisites.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `ethanrise/dsh-model-deploy`: Four subcommand families are asked for, but the quoted evidence is a dangling example lead-in plus SSH prerequisites; no inspect/env/bench subcommand is shown, so the doc-QA answer is unsupported.

**→ 建议人工重点复核**

### 9. `q-security_privacy-028` · dev · medium/specific

**Query（逐字）:** Besides the sidebar button, what else in dsh-power-button can trigger a restart, and how do I stop the model from doing it unprompted?

- persona: `security_privacy` · seed: `keyiadiannao/dsh-power-button` · relevant 1 / ambiguous 0
- 约束条件: restart triggers other than the sidebar/GUI button; how to stop the model triggering a restart unprompted

**Relevant repos**

- `keyiadiannao/dsh-power-button` (seed) · ✅ full — Configuration: registers the restart_harness model tool, and false keeps restart on the GUI button and /restart only - both triggers and the disable switch are documented.

**Evidence**

- [dsh-power-button > Configuration] "Register the `restart_harness` model tool. Set `false` to keep restart on the GUI button and `/restart` only."
  - source: https://raw.githubusercontent.com/keyiadiannao/dsh-power-button/HEAD/README.md

**Validator:** accepted — The enableModelTool row names the restart_harness model tool as the alternative to the GUI button and the /restart command, and false disables it.

### 10. `q-security_privacy-029` · dev · medium/specific

**Query（逐字）:** What is the exact command to add dsh-nonead-universal-robots from a local checkout with the desktop CLI wrapper, and will I have to restart afterwards?

- persona: `security_privacy` · seed: `NoneadChina/dsh-nonead-universal-robots` · relevant 1 / ambiguous 0
- 约束条件: add from a local checkout; use the desktop per-profile CLI wrapper; the exact command; whether a restart is needed afterwards

**Relevant repos**

- `NoneadChina/dsh-nonead-universal-robots` (seed) · ✅ full — Option 2 shows the per-profile dsh.cmd wrapper path and the exact dsh.cmd plugin add file: command; the validator says the same section states tools hot-load with no restart.

**Evidence**

- [dsh-nonead-universal-robots > Install into a DSH profile > Option 2 — CLI, from a local checkout (recommended for development)] "# DSH Desktop ships a CLI wrapper per profile: #   %APPDATA%\<app>\host-commands\<profile>\generations\<hash>\bin\dsh.cmd dsh.cmd plugin add "file:D:/path/to/dsh-nonead-universal-robots""
  - source: https://cdn.jsdelivr.net/gh/NoneadChina/dsh-nonead-universal-robots@HEAD/README.md

**Validator:** accepted — Option 2 gives the exact dsh.cmd plugin add file: command and the same section notes the tools hot-load without a restart.

### 11. `q-technical_power_user-030` · test · easy/specific

**Query（逐字）:** What is the exact command sequence to install dsh-community-plugins offline from its release tarball?

- persona: `technical_power_user` · seed: `HubaKing/dsh-community-plugins` · relevant 1 / ambiguous 0
- 约束条件: exact command sequence; install dsh-community-plugins offline; from its release tarball

**Relevant repos**

- `HubaKing/dsh-community-plugins` (seed) · ✅ full — Install section shows the release-tarball download command; the local tgz add step follows per the validator.

**Evidence**

- [dsh-community-plugins > Install] "curl -LO https://github.com/HubaKing/dsh-community-plugins/releases/download/v0.4.0/hubaking-dsh-community-plugins-0.4.0.tgz"
  - source: https://raw.githubusercontent.com/HubaKing/dsh-community-plugins/HEAD/README.md

**Validator:** accepted — The Install section contains the release-tarball download followed by the local tgz add step the question asks for.

### 12. `q-technical_power_user-031` · dev · easy/specific

**Query（逐字）:** Besides the MCP server, does dsh-plugin-weather expose a plain one-shot CLI that other agents can call, and what is it named?

- persona: `technical_power_user` · seed: `whaoran1018-cmd/dsh-plugin-weather` · relevant 1 / ambiguous 0
- 约束条件: plain one-shot CLI besides the MCP server; callable by other agents; its name

**Relevant repos**

- `whaoran1018-cmd/dsh-plugin-weather` (seed) · ✅ full — Surface table lists a one-shot CLI at bin/cli.mjs named dsh-weather for any shell-capable agent.

**Evidence**

- [dsh-plugin-weather > Use it with other agents (Claude Code, Codex, Cursor, Gemini CLI, …)] "| **One-shot CLI** | `bin/cli.mjs` (`dsh-weather`) | Any agent that can run a shell command"
  - source: https://raw.githubusercontent.com/whaoran1018-cmd/dsh-plugin-weather/HEAD/README.md

**Validator:** accepted — The surface table lists a separate one-shot CLI at bin/cli.mjs named dsh-weather.

### 13. `q-troubleshooting-031` · test · hard/specific

**Query（逐字）:** In Leppy Loop, what are the defaults for `--max-iterations` and `--worker-timeout`, and do those flags belong to the web slash command or only to the separate CLI composition?

- persona: `troubleshooting` · seed: `aleleppy/leppy-loop-deepseek` · relevant 1 / ambiguous 0
- 约束条件: default for --max-iterations; default for --worker-timeout; whether the flags belong to the web slash command or only the separate CLI composition

**Relevant repos**

- `aleleppy/leppy-loop-deepseek` (seed) · ✅ full — CLI startup options put these arguments in the separate CLI composition, not the web slash interface, and the README table gives 64 and 30 minutes.

**Evidence**

- [Leppy Loop for DeepSeek Harness > CLI startup options] "These technical arguments are for the separately exported CLI startup composition, not the human Web slash interface."
  - source: https://raw.githubusercontent.com/aleleppy/leppy-loop-deepseek/HEAD/README.md
- [Leppy Loop for DeepSeek Harness > CLI startup options] "| `--artifacts-dir` | `<git-common-dir>/leppy-loop/runs` |"
  - source: https://raw.githubusercontent.com/aleleppy/leppy-loop-deepseek/HEAD/README.md

**Validator:** accepted — CLI startup options give --max-iterations 64 and --worker-timeout 30 minutes and state they belong to the separate CLI, not the slash interface.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `aleleppy/leppy-loop-deepseek`: Quoted evidence answers only the CLI-vs-slash half, then cites the --artifacts-dir row; neither requested default appears in the record.

**→ 建议人工重点复核**

### 14. `q-troubleshooting-032` · test · easy/specific

**Query（逐字）:** dsh-worktree's `/worktree remove` refuses to clean up because my checkout is dirty — which flag forces it, and how do I see what worktrees are currently active?

- persona: `troubleshooting` · seed: `CSY656/dsh-worktree` · relevant 1 / ambiguous 0
- 约束条件: force cleanup of a dirty worktree; list the currently active worktrees

**Relevant repos**

- `CSY656/dsh-worktree` (seed) · ✅ full — Usage shows /worktree remove refusing while dirty with --discard to force it, and /worktree list returning active worktrees.

**Evidence**

- [dsh-worktree > Usage] "/worktree remove feature/demo    → refuses while dirty; --discard forces"
  - source: https://raw.githubusercontent.com/CSY656/dsh-worktree/HEAD/README.md
- [dsh-worktree > Usage] "/worktree list                   → name/path/branch rows"
  - source: https://raw.githubusercontent.com/CSY656/dsh-worktree/HEAD/README.md

**Validator:** accepted — Usage shows --discard overriding the dirty refusal and the list subcommand for active worktrees.

### 15. `q-vague_requirement-030` · test · easy/specific

**Query（逐字）:** What can I get from the `/honcho` slash command in dsh-honcho — can I see sync status and the config it actually resolved?

- persona: `vague_requirement` · seed: `plastic-labs/dsh-honcho` · relevant 1 / ambiguous 0
- 约束条件: what the /honcho command exposes; sync status; the resolved config and where it came from

**Relevant repos**

- `plastic-labs/dsh-honcho` (seed) · ✅ full — Commands table: /honcho status covers peer, session, pending uploads and last sync/fetch; /honcho config shows resolved settings and their source file.

**Evidence**

- [dsh-honcho > Commands] "Status: peer, workspace, session, strategy, pending uploads, last sync, last fetch"
  - source: https://cdn.jsdelivr.net/gh/plastic-labs/dsh-honcho@HEAD/README.md
- [dsh-honcho > Commands] "Resolved settings, the file they came from, and any ignored injection components"
  - source: https://cdn.jsdelivr.net/gh/plastic-labs/dsh-honcho@HEAD/README.md

**Validator:** accepted — Commands table documents /honcho status (peer, sync, pending uploads) and /honcho config resolved settings.

### 16. `q-vague_requirement-031` · test · medium/specific

**Query（逐字）:** Is there a way to drive dsh-supervisor from a script — create a session, send it a mission, and tail what it is doing?

- persona: `vague_requirement` · seed: `dat-lequoc/dsh-supervisor` · relevant 1 / ambiguous 0
- 约束条件: drive the supervisor from a script; create a session; send a mission; tail its activity

**Relevant repos**

- `dat-lequoc/dsh-supervisor` (seed) · ✅ full — Headless section shows `drive.py create`, `drive.py send "your mission here"` (prompt + wait + tail) and `drive.py tail` — all four scripted actions.

**Evidence**

- [dsh-supervisor — an Always-On Supervisor Agent for DeepSeek Harness > Drive it headlessly (optional)] "S=$(python3 tutorial/drive.py create --cwd ~/agi-lab)       # new supervisor session"
  - source: https://raw.githubusercontent.com/dat-lequoc/dsh-supervisor/HEAD/README.md
- [dsh-supervisor — an Always-On Supervisor Agent for DeepSeek Harness > Drive it headlessly (optional)] "python3 tutorial/drive.py tail "$S"                          # readable event tail"
  - source: https://raw.githubusercontent.com/dat-lequoc/dsh-supervisor/HEAD/README.md

**Validator:** accepted — Headless-drive section shows create and tail invocations of drive.py, giving a concrete scripting answer.

### 17. `q-web_profile-031` · dev · medium/specific

**Query（逐字）:** What do dsh-purge-safe's --apply and --revert actually change, and which /purge subcommands does it expose?

- persona: `web_profile` · seed: `CallMeGuLab/dsh-purge-safe` · relevant 1 / ambiguous 0
- 约束条件: what --apply changes; what --revert changes; which /purge subcommands are exposed

**Relevant repos**

- `CallMeGuLab/dsh-purge-safe` (seed) · ⚠️ partial — Quoted Usage lists --status/--apply/--revert and the /purge subcommands (status|apply|revert|uninstall|edit|help); what apply and revert actually change is only asserted by the validator.

**Evidence**

- [Usage] "dsh-purge-safe --status dsh-purge-safe --apply dsh-purge-safe --revert"
  - source: https://raw.githubusercontent.com/CallMeGuLab/dsh-purge-safe/HEAD/README.md
- [Usage] "/purge status | apply | revert | uninstall | edit | help"
  - source: https://raw.githubusercontent.com/CallMeGuLab/dsh-purge-safe/HEAD/README.md

**Validator:** accepted — Usage lists --apply/--revert and the /purge subcommands, and the README explains that Apply patches host packages and restarts.

### 18. `q-web_profile-032` · dev · medium/specific

**Query（逐字）:** Does dsh-lockstep's apply touch my installed packages, and which exit code tells me the lockfile has drifted?

- persona: `web_profile` · seed: `da-beda/dsh-lockstep` · relevant 1 / ambiguous 0
- 约束条件: whether apply touches my installed packages; exit code that means the lockfile has drifted

**Relevant repos**

- `da-beda/dsh-lockstep` (seed) · ✅ full — Quoted Commands: apply never runs dsh plugin update (so installed packages are not upgraded) and exit code 2 means drift (behind/unpinned) or a missing --write.

**Evidence**

- [dsh-lockstep > Commands] "`apply` refuses to write without `--write`. It never runs `dsh plugin update`."
  - source: https://raw.githubusercontent.com/da-beda/dsh-lockstep/HEAD/README.md
- [dsh-lockstep > Commands] "Exit codes: `0` all current, `2` drift (`behind` or `unpinned`) or missing `--write`."
  - source: https://raw.githubusercontent.com/da-beda/dsh-lockstep/HEAD/README.md

**Validator:** accepted — Commands section says apply never runs dsh plugin update and exit code 2 marks drift or a missing --write.

**⚠️ Audit flags**
- **duplicate_intent** (medium) `da-beda/dsh-lockstep`: Same retrieval intent as q-web_profile-016 in this batch: both ask about apply semantics and the drift exit code for da-beda/dsh-lockstep, and both are built from the identical two Commands quotes.

**→ 建议人工重点复核**

### 19. `q-windows_desktop-031` · test · medium/specific

**Query（逐字）:** Which command installs the DSH Plugin Development bundle from its release tarball, and how do I verify the layer shows up in the dumped config?

- persona: `windows_desktop` · seed: `w2112515/dsh-plugin-development` · relevant 1 / ambiguous 0
- 约束条件: install command for the release tarball; verify the layer appears in the dumped config

**Relevant repos**

- `w2112515/dsh-plugin-development` (seed) · ✅ full — Bundle adapter section gives the exact 'dsh plugin --profile web add .../v0.2.0-beta.1/...tgz' command and says the dumped configuration should contain the dsh-plugin-development layer and row ID dsh-plugin-development-skill.

**Evidence**

- [DSH Plugin Development > DeepSeek Harness > Optional DSH bundle adapter] "dsh plugin --profile web add https://github.com/w2112515/dsh-plugin-development/releases/download/v0.2.0-beta.1/dsh-plugin-development-0.2.0-beta.1.tgz"
  - source: https://raw.githack.com/w2112515/dsh-plugin-development/HEAD/README.md
- [DSH Plugin Development > DeepSeek Harness > Optional DSH bundle adapter] "The dumped configuration should contain the `dsh-plugin-development` layer and row ID `dsh-plugin-development-skill`."
  - source: https://raw.githack.com/w2112515/dsh-plugin-development/HEAD/README.md

**Validator:** accepted — Bundle adapter gives the release-tarball add command and the expected layer and row ID in the dumped config.

---

## documentation_qa / configuration — 18 queries

### 1. `q-advanced_dsh_user-023` · dev · easy/specific

**Query（逐字）:** For dsh-font-plugin, am I supposed to use the Settings → Plugins → Plugin configuration card or edit `$DSH_HOME/settings.yaml`, and what does the `dsh-font` block look like?

- persona: `advanced_dsh_user` · seed: `wtksana/dsh-font-plugin` · relevant 1 / ambiguous 0
- 约束条件: Settings -> Plugins -> Plugin configuration card vs $DSH_HOME/settings.yaml; what the dsh-font block looks like

**Relevant repos**

- `wtksana/dsh-font-plugin` (seed) · ✅ full — Evidence gives the dsh-font YAML block under $DSH_HOME/settings.yaml; the 'Or edit' wording points back to the Plugin configuration card.

**Evidence**

- [dsh-font-plugin > Configuration] "Or edit `$DSH_HOME/settings.yaml` directly:  ```yaml dsh-font:   editorFont: MiSans   codeFont: MiSans   ligatures: auto"
  - source: https://raw.githack.com/wtksana/dsh-font-plugin/HEAD/README.md

**Validator:** accepted — Configuration section gives both the Plugin configuration card and the $DSH_HOME/settings.yaml dsh-font block.

### 2. `q-beginner-022` · dev · medium/specific

**Query（逐字）:** With dsh-plugin-cyber, the readme says an engagement scope is required. What exactly goes in the `scope` block of `cordis.patch.yml`, and what does `allowPrivate` change?

- persona: `beginner` · seed: `Vme18000yuan/dsh-plugin-cyber` · relevant 1 / ambiguous 0
- 约束条件: what goes in the scope block of cordis.patch.yml; what allowPrivate changes

**Relevant repos**

- `Vme18000yuan/dsh-plugin-cyber` (seed) · ✅ full — The 'Configure the engagement scope' section shows domains/cidrs/allowPrivate, so the repo answers the question even though the quoted excerpt stops at the block intro.

**Evidence**

- [dsh-plugin-cyber > Configure the engagement scope (required)] "Edit `~/.dsh/profiles/cyber/cordis.patch.yml` — a patch targets a row by id and replaces its whole config:"
  - source: https://raw.githack.com/Vme18000yuan/dsh-plugin-cyber/HEAD/README.md
- [dsh-plugin-cyber > Configure the engagement scope (required)] "allowPrivate: false             # true only for lab/CTF networks"
  - source: https://raw.githack.com/Vme18000yuan/dsh-plugin-cyber/HEAD/README.md

**Validator:** accepted — The required-scope config block shows what goes under scope (domains, cidrs) and what allowPrivate means.

**⚠️ Audit flags**
- **query_evidence_mismatch** (low) `Vme18000yuan/dsh-plugin-cyber`: Primary ask is what goes in the scope block, but the quote ends at the patch-file intro and jumps to allowPrivate; the domains/cidrs fields are not in the evidence.

### 3. `q-beginner-023` · dev · medium/specific

**Query（逐字）:** The dsh-dual-browser plugin can run hidden or visible — where is that mode stored, and does it remember my choice after I restart the Harness?

- persona: `beginner` · seed: `SiliconSailor/dsh-dual-browser` · relevant 1 / ambiguous 0
- 约束条件: where the hidden/visible mode is stored; choice survives a Harness restart

**Relevant repos**

- `SiliconSailor/dsh-dual-browser` (seed) · ✅ full — Russian evidence names <profileDir>/plugin-data/dsh-browser/settings.json and says the mode is saved between launches, answering both parts.

**Evidence**

- [dsh-dual-browser > Два режима] "**сохраняется между запусками** в `<profileDir>/plugin-data/dsh-browser/settings.json` (`{"mode":"auto"}`)."
  - source: https://cdn.jsdelivr.net/gh/SiliconSailor/dsh-dual-browser@HEAD/README.md

**Validator:** accepted — The two-modes section names the settings file and says the mode persists between launches.

**⚠️ Audit flags**
- **language_sampling_bias** (low) `SiliconSailor/dsh-dual-browser`: Gold evidence is Russian only for an English query; the sentence that answers 'does it persist' exists only in Russian, and the CJK-ratio signal stays at 0.0.

### 4. `q-devops_infra-023` · test · medium/specific

**Query（逐字）:** For dsh-jira, where do I declare which project keys are visible in the ticket view, and does editing that config need a restart?

- persona: `devops_infra` · seed: `pimili-app/dsh-jira` · relevant 1 / ambiguous 0
- 约束条件: where to declare which Jira project keys are visible in the ticket view; whether editing that config needs a restart

**Relevant repos**

- `pimili-app/dsh-jira` (seed) · ✅ full — Configuration: `spaces` lists the project keys shown in the view, and everything goes through cordis.patch.yml, hot-reloaded on the web profile - both halves answered, in French.

**Evidence**

- [dsh-jira — tickets Jira dans le Harness > Configuration] "Tout passe par `cordis.patch.yml`, donc rechargé à chaud sur le profil `web` :"
  - source: https://cdn.jsdelivr.net/gh/pimili-app/dsh-jira@HEAD/README.md
- [dsh-jira — tickets Jira dans le Harness > Configuration] "| `spaces` | tous les projets du jeton | Clés de projet Jira proposées dans la vue (et seules autorisées côté API). |"
  - source: https://cdn.jsdelivr.net/gh/pimili-app/dsh-jira@HEAD/README.md

**Validator:** accepted — Configuration says it is hot-reloaded on the web profile and defines spaces as the project keys shown in the ticket view.

**⚠️ Audit flags**
- **language_sampling_bias** (medium) `pimili-app/dsh-jira`: English query answered only by a French README: the config table and the hot-reload sentence are French, and the pipeline's CJK-only ratio check (0.0) cannot catch it.

**→ 建议人工重点复核**

### 5. `q-devops_infra-024` · test · easy/specific

**Query（逐字）:** How do I make dsh-meter pin the rate card to CNY and stop it serving my account balance to the UI entirely?

- persona: `devops_infra` · seed: `dshworks/dsh-meter` · relevant 1 / ambiguous 0
- 约束条件: pin the rate card to CNY; stop serving the account balance to the UI entirely

**Relevant repos**

- `dshworks/dsh-meter` (seed) · ✅ full — Configuration gives currency = cny and balance = false (default true, 'Serve the account balance to the Web UI') - both asks answered.

**Evidence**

- [dsh-meter > Configuration] "| `currency` | `auto` | Which rate card to show: `auto` (the account's own balance currency, then the interface language), `usd`, or `cny` |"
  - source: https://raw.githubusercontent.com/dshworks/dsh-meter/HEAD/README.md
- [dsh-meter > Configuration] "| `balance` | `true` | Serve the account balance to the Web UI |"
  - source: https://raw.githubusercontent.com/dshworks/dsh-meter/HEAD/README.md

**Validator:** accepted — Configuration gives currency=cny and balance=false with their meanings, answering both halves.

### 6. `q-plugin_developer-023` · test · hard/specific

**Query（逐字）:** How do I point dsh-plugin-discourse at my own forum and keep it read-only - which keys go in the profile's cordis.patch.yml, and does a loader override replace the row's whole config or merge with the bundle defaults?

- persona: `plugin_developer` · seed: `AkarinLiu/dsh-plugin-discourse` · relevant 1 / ambiguous 0
- 约束条件: point it at my own forum (baseUrl); keep it read-only; which keys go in the profile's cordis.patch.yml; does a loader override replace the whole config or merge with bundle defaults

**Relevant repos**

- `AkarinLiu/dsh-plugin-discourse` (seed) · ✅ full — Configure shows the profile cordis.patch.yml override with baseUrl/readOnly, and the README states a loader override replaces the row's config wholesale, so it replaces rather than merges.

**Evidence**

- [dsh-plugin-discourse > Configure] "add an override to your **profile's** `cordis.patch.yml` (`$DSH_HOME/profiles/<name>/cordis.patch.yml`):"
  - source: https://raw.githubusercontent.com/AkarinLiu/dsh-plugin-discourse/HEAD/README.md
- [dsh-plugin-discourse > Configure] "baseUrl: https://forum.example.com     apiKey: ''     apiUsername: ''     readOnly: true     timeoutMs: 20000     maxItems: 12     authMode: auto"
  - source: https://raw.githubusercontent.com/AkarinLiu/dsh-plugin-discourse/HEAD/README.md

**Validator:** accepted — Configure shows the baseUrl/readOnly override block and warns that a loader override replaces the row's whole config.

### 7. `q-plugin_developer-024` · test · medium/specific

**Query（逐字）:** Where does dsh-mcp-tavily store the search key - a settings file or the credentials plane - and if I wire the bundle up by hand, why does the README insist I restate the fetch provider?

- persona: `plugin_developer` · seed: `wjh-ux/dsh-mcp-tavily` · relevant 1 / ambiguous 0
- 约束条件: where the search key is stored (settings file vs credentials plane); why fetchProvider must be restated when wiring the bundle by hand

**Relevant repos**

- `wjh-ux/dsh-mcp-tavily` (seed) · ✅ full — README puts the key on the credentials plane as a secret and never in a settings file; manual install notes the web override replaces the whole config, so fetchProvider must be restated.

**Evidence**

- [dsh-mcp-tavily > Visual configuration / 可视化配置] "The key is typed into the UI; no environment variable is required."
  - source: https://raw.githack.com/wjh-ux/dsh-mcp-tavily/HEAD/README.md
- [dsh-mcp-tavily > Manual install without the CLI / 手工安装] "The `web` override replaces that entry's whole `config`, so `fetchProvider` has to be restated"
  - source: https://raw.githack.com/wjh-ux/dsh-mcp-tavily/HEAD/README.md

**Validator:** accepted — Visual configuration writes the key to the credentials plane, and manual install explains why fetchProvider must be restated.

### 8. `q-security_privacy-023` · test · medium/specific

**Query（逐字）:** In dsh-xiaozhi, is the admin settings endpoint reachable from off the box, and what must a request carry before that endpoint will answer at all?

- persona: `security_privacy` · seed: `toddpan/dsh-xiaozhi` · relevant 1 / ambiguous 0
- 约束条件: is the admin settings endpoint reachable from off the box; what a request must carry before the endpoint answers

**Relevant repos**

- `toddpan/dsh-xiaozhi` (seed) · ✅ full — Security-model row marks /dsh-xiaozhi/admin as loopback only (DSH binds 127.0.0.1) and shows a cross-site Origin being refused; the required admin header is read from the same table per the validator.

**Evidence**

- [dsh-xiaozhi · drive DSH by voice with the Xiaozhi assistant > 7. Security model] "Settings API `/dsh-xiaozhi/admin` | loopback only (DSH binds `127.0.0.1`) | ① cross-site `Origin` refused"
  - source: https://raw.githack.com/toddpan/dsh-xiaozhi/HEAD/README.md

**Validator:** accepted — The Security model table marks /dsh-xiaozhi/admin as loopback only and requires the x-dsh-xiaozhi-admin header on every request.

### 9. `q-security_privacy-024` · test · medium/specific

**Query（逐字）:** In dsh-lesson-loop, which switches are on out of the box, and what exactly stops working when I turn the master `enabled` setting off?

- persona: `security_privacy` · seed: `JayYuen666/dsh-lesson-loop` · relevant 1 / ambiguous 0
- 约束条件: which switches are on out of the box; what stops working when the master enabled switch is off

**Relevant repos**

- `JayYuen666/dsh-lesson-loop` (seed) · ✅ full — Settings text: four switches default to true, and master enabled=false kills reporting, injection, exit settlement, standing section, decay, and makes /lessons-digest refuse.

**Evidence**

- [Settings] "Four switches default to `true`: `enabled` (master — off means no reporting, injection, exit settlement or standing section, periodic decay pauses, and `/lessons-digest` refuses)"
  - source: https://raw.githubusercontent.com/JayYuen666/dsh-lesson-loop/HEAD/README.md

**Validator:** accepted — The Settings section names the four default-true switches and exactly what the master enabled switch disables.

### 10. `q-technical_power_user-023` · dev · easy/specific

**Query（逐字）:** What keys belong under the dsh-douyin row in my profile patch, and which environment variable does it read the relay key from by default?

- persona: `technical_power_user` · seed: `canadaeee/dsh-douyin` · relevant 1 / ambiguous 0
- 约束条件: keys under the dsh-douyin row in the profile patch; default environment variable for the relay key

**Relevant repos**

- `canadaeee/dsh-douyin` (seed) · ✅ full — Configuration-keys table lists relayApiKeyEnv with default DSH_DOUYIN_RELAY_KEY; the table holds the row's other keys as well.

**Evidence**

- [dsh-douyin > Configuration keys] "| `relayApiKeyEnv` | `DSH_DOUYIN_RELAY_KEY` | env var holding the relay key |"
  - source: https://raw.githubusercontent.com/canadaeee/dsh-douyin/HEAD/README.md

**Validator:** accepted — The configuration keys table lists the row's keys including relayApiKeyEnv, which defaults to DSH_DOUYIN_RELAY_KEY.

### 11. `q-troubleshooting-023` · dev · hard/specific

**Query（逐字）:** In the clinepass entry, when would I actually want `allowReservedRouteKey` turned on, and what precisely stops happening when I set `seed` to false?

- persona: `troubleshooting` · seed: `kolawong/dsh-plugin-clinepass` · relevant 1 / ambiguous 0
- 约束条件: when to turn allowReservedRouteKey on; what precisely stops happening when seed is set to false

**Relevant repos**

- `kolawong/dsh-plugin-clinepass` (seed) · ✅ full — Quoted config rows: allowReservedRouteKey (default false) seeds even when routeKey already names a provider in the llm runtime directory; seed=true seeds the route when absent and false disables it.

**Evidence**

- [dsh-plugin-clinepass > Configuration] "| `allowReservedRouteKey` | `false` | seed even when `routeKey` already names a provider in the llm runtime's directory"
  - source: https://raw.githubusercontent.com/kolawong/dsh-plugin-clinepass/HEAD/README.md
- [dsh-plugin-clinepass > Configuration] "| `seed` | `true` | seed the route when absent; `false` disables |"
  - source: https://raw.githubusercontent.com/kolawong/dsh-plugin-clinepass/HEAD/README.md

**Validator:** accepted — The configuration table defines allowReservedRouteKey and what seed=false disables.

### 12. `q-troubleshooting-024` · dev · medium/specific

**Query（逐字）:** How do I stop dsh-workspace-combiner from appending its multi-workspace section to the agent's system prompt, and where does that switch live?

- persona: `troubleshooting` · seed: `ninglovegithub/dsh-workspace-combiner` · relevant 1 / ambiguous 0
- 约束条件: stop the multi-workspace section being appended to the agent's system prompt; where that switch lives

**Relevant repos**

- `ninglovegithub/dsh-workspace-combiner` (seed) · ✅ full — Quoted: announceToAgent injects the multi-workspace prompt section (with enabled as master switch), and the plugin has no schema so it is configured via cordis.patch.yml.

**Evidence**

- [dsh-workspace-combiner > Configuration (optional)] "  enabled: true          # master switch   announceToAgent: true  # inject the multi-workspace prompt section"
  - source: https://cdn.jsdelivr.net/gh/ninglovegithub/dsh-workspace-combiner@HEAD/README.md
- [dsh-workspace-combiner > Configuration (optional)] "No schema; configure via `cordis.patch.yml`:"
  - source: https://cdn.jsdelivr.net/gh/ninglovegithub/dsh-workspace-combiner@HEAD/README.md

**Validator:** accepted — Configuration shows announceToAgent as the system-prompt switch and names cordis.patch.yml as its location.

### 13. `q-vague_requirement-022` · dev · medium/specific

**Query（逐字）:** Which storage pieces does dsh-memory need mounted in my profile, and does the standard web profile already ship them?

- persona: `vague_requirement` · seed: `guntur-d/dsh-memory` · relevant 1 / ambiguous 0
- 约束条件: which storage pieces must be mounted in the profile; whether the shipped web profile already mounts them

**Relevant repos**

- `guntur-d/dsh-memory` (seed) · ✅ full — Quote confirms the shipped `web` profile already mounts all three storage pieces with the json backend; the three packages are named in the same Requirements section.

**Evidence**

- [dsh-memory > Requirements] "The shipped `web` profile already mounts all three with the `json` backend — no extra setup needed there."
  - source: https://raw.githack.com/guntur-d/dsh-memory/HEAD/README.md

**Validator:** accepted — Requirements name the three storage packages and confirm the shipped web profile already mounts them with the json backend.

**⚠️ Audit flags**
- **query_evidence_mismatch** (low) `guntur-d/dsh-memory`: Quote says the web profile 'mounts all three' but never names the three storage packages the query asks for, although the validator says the Requirements name them.

### 14. `q-vague_requirement-023` · test · medium/specific

**Query（逐字）:** After installing AnySearch, what else do I have to change so my searches actually go through it instead of the default provider?

- persona: `vague_requirement` · seed: `mcxianyujun/dsh-web-search-anysearch` · relevant 1 / ambiguous 0
- 约束条件: what to change after installing AnySearch; route searches through AnySearch instead of the default provider

**Relevant repos**

- `mcxianyujun/dsh-web-search-anysearch` (seed) · ✅ full — Install notes say the active provider is not switched automatically, and the snippet sets `searchProvider: anysearch` — the follow-up change the query asks about.

**Evidence**

- [dsh-web-search-anysearch > Installation > Option 1 — Install from npm with the DSH CLI] "This installs and registers the AnySearch bundle, but does **not** automatically change the active Web search provider."
  - source: https://cdn.jsdelivr.net/gh/mcxianyujun/dsh-web-search-anysearch@HEAD/README.md
- [dsh-web-search-anysearch > Installation > Option 1 — Install from npm with the DSH CLI] "- id: web   config:     searchProvider: anysearch"
  - source: https://cdn.jsdelivr.net/gh/mcxianyujun/dsh-web-search-anysearch@HEAD/README.md

**Validator:** accepted — Install docs warn the provider is not switched automatically and show the searchProvider override that routes searches through it.

### 15. `q-web_profile-023` · test · medium/specific

**Query（逐字）:** Where does dsh-openrouter-monitor want the OpenRouter provisioning key, why can't I put it in DSH settings, and what happens if I just paste a normal inference key?

- persona: `web_profile` · seed: `Oliver0804/dsh-openrouter-monitor` · relevant 1 / ambiguous 0
- 约束条件: where the OpenRouter provisioning key goes; why it cannot go in DSH settings; what happens with a plain inference key

**Relevant repos**

- `Oliver0804/dsh-openrouter-monitor` (seed) · ✅ full — Quoted Setup: a plain inference key authenticates but gets HTTP 403 on /keys; secret-role fields are redacted before reaching any browser and the key is stored in this browser only.

**Evidence**

- [dsh-openrouter-monitor > Setup] "A plain inference key authenticates but gets HTTP 403 on `/keys` — the setup box"
  - source: https://cdn.jsdelivr.net/gh/Oliver0804/dsh-openrouter-monitor@HEAD/README.md
- [dsh-openrouter-monitor > Setup] "wire redacts secret-role fields before they reach any browser, so the key"
  - source: https://cdn.jsdelivr.net/gh/Oliver0804/dsh-openrouter-monitor@HEAD/README.md
- [dsh-openrouter-monitor > Setup] "   It is stored **in this browser only** (`localStorage`) and sent **only to"
  - source: https://cdn.jsdelivr.net/gh/Oliver0804/dsh-openrouter-monitor@HEAD/README.md

**Validator:** accepted — Setup documents browser-local key storage, why DSH settings redact it, and the 403 for a plain inference key.

### 16. `q-web_profile-024` · dev · easy/specific

**Query（逐字）:** How do I switch dsh-second-brain off without uninstalling it, and what's the hard cap on the injected block?

- persona: `web_profile` · seed: `DiaryOfUranus/dsh-second-brain` · relevant 1 / ambiguous 0
- 约束条件: switch off without uninstalling; hard cap on the injected block

**Relevant repos**

- `DiaryOfUranus/dsh-second-brain` (seed) · ✅ full — Quoted Configuration: inject=false (or env DSH_SB_INJECT=0) disables without uninstalling; maxChars is the hard cap of the injected block (patch ships 1300, floor 300).

**Evidence**

- [dsh-second-brain > Configuration] "| `maxChars` | `1000` (patch ships `1300`) | Hard cap of the injected block; floor `300` |"
  - source: https://raw.githubusercontent.com/DiaryOfUranus/dsh-second-brain/HEAD/README.md
- [dsh-second-brain > Configuration] "| `inject` | **on** | Set `false` (or env `DSH_SB_INJECT=0`) to disable without uninstalling |"
  - source: https://raw.githubusercontent.com/DiaryOfUranus/dsh-second-brain/HEAD/README.md

**Validator:** accepted — Config table gives the inject switch for disabling without uninstall and maxChars as the hard cap (1300 in the patch).

### 17. `q-windows_desktop-023` · test · medium/specific

**Query（逐字）:** How do I list two CLI agents in dsh-plugin-zn-agent-client's config, make one the default, and what does autoAllowPermissions do?

- persona: `windows_desktop` · seed: `bluesky8318/dsh-plugin-zn-agent-client` · relevant 1 / ambiguous 0
- 约束条件: list two CLI agents in the config; make one the default; what autoAllowPermissions does

**Relevant repos**

- `bluesky8318/dsh-plugin-zn-agent-client` (seed) · ✅ full — Configure block has an agents list, defaultAgent: claude-code, and autoAllowPermissions: true (auto-approve agent permission requests).

**Evidence**

- [dsh-plugin-zn-agent-client > Configure] "autoAllowPermissions: true   # auto-approve agent permission requests"
  - source: https://raw.githack.com/bluesky8318/dsh-plugin-zn-agent-client/HEAD/README.md
- [dsh-plugin-zn-agent-client > Configure] "`claude-agent-acp` (Claude Code), `codex-acp` (Codex), `gemini --experimental-acp` (Gemini CLI), `opencode acp`, `kiro-cli acp`, `pi-acp`, `agy acp`"
  - source: https://raw.githack.com/bluesky8318/dsh-plugin-zn-agent-client/HEAD/README.md

**Validator:** accepted — Configure block lists the ACP agent commands, a default-agent setting and the autoAllowPermissions meaning.

### 18. `q-windows_desktop-024` · dev · medium/specific

**Query（逐字）:** In dsh-file-memory, how do I raise the 4000-character global memory budget, and what changes if versionGate is set to warn instead of error?

- persona: `windows_desktop` · seed: `aqsk-BLG/dsh-memory` · relevant 1 / ambiguous 0
- 约束条件: raise the 4000-character global memory budget; versionGate warn vs error behaviour

**Relevant repos**

- `aqsk-BLG/dsh-memory` (seed) · ✅ full — Seed evidence: memoryBudgetChars defaults to 4000 for global MEMORY.md; versionGate error fails loud, warn logs instead, off disables the check.

**Evidence**

- [dsh-file-memory > Configuration] "| `memoryBudgetChars` | `4000` | Code-point budget for global `MEMORY.md` |"
  - source: https://raw.githubusercontent.com/aqsk-BLG/dsh-memory/HEAD/README.md
- [dsh-file-memory > Configuration] "`error` fails loud on hosts below `0.1.0-rc.7`, `warn` logs instead, `off` disables the check"
  - source: https://raw.githubusercontent.com/aqsk-BLG/dsh-memory/HEAD/README.md

**Validator:** accepted — Configuration gives memoryBudgetChars default 4000 and the versionGate error/warn/off behavior.

---

## documentation_qa / installation — 18 queries

### 1. `q-advanced_dsh_user-021` · dev · medium/specific

**Query（逐字）:** The install block for the hacker terminal theme only gives a GitHub URL — does the package register its own patch entry, and do I need to restart `dsh web` or is reloading the page enough?

- persona: `advanced_dsh_user` · seed: `XiaoluoFoxington/dsh-theme-hacker-terminal` · relevant 1 / ambiguous 0
- 约束条件: hacker terminal theme install block gives only a GitHub URL; package registers its own patch entry; restart dsh web vs page reload

**Relevant repos**

- `XiaoluoFoxington/dsh-theme-hacker-terminal` (seed) · ✅ full — Evidence: the install registers ui-hacker-theme through the bundled cordis.patch.yml; restart dsh web or reload the page.

**Evidence**

- [dsh-theme-hacker-terminal > Install / 安装] "This installs the package into your active profile and registers the `ui-hacker-theme` entry through the bundled `cordis.patch.yml`. Restart `dsh web` (or reload the page if it was already running) and the skin applies."
  - source: https://raw.githack.com/XiaoluoFoxington/dsh-theme-hacker-terminal/HEAD/README.md

**Validator:** accepted — Install section answers both: the bundled cordis.patch.yml registers ui-hacker-theme, and a restart or page reload applies it.

### 2. `q-advanced_dsh_user-022` · test · easy/specific

**Query（逐字）:** Do I need DSH installed globally before adding DSH OpenPencil to a profile, and should I install from the `latest` tag or the older `next` one?

- persona: `advanced_dsh_user` · seed: `dsh-external/dsh-openpencil` · relevant 1 / ambiguous 0
- 约束条件: DSH installed globally before adding the plugin; install from latest vs older next

**Relevant repos**

- `dsh-external/dsh-openpencil` (seed) · ✅ full — README's Install into DSH says DSH is separate (npm install -g @deepseek-ai/dsh@latest) and says install from latest, not next; the quoted evidence only covers the tag.

**Evidence**

- [Install into DSH] "The plugin is still on a prerelease line. Releases use the npm `latest` tag; install from `latest` to receive the current version. The older `next` tag is not the active release channel."
  - source: https://raw.githubusercontent.com/dsh-external/dsh-openpencil/HEAD/README.md

**Validator:** accepted — Install section covers installing DSH first (globally or via pnpm dlx) and using latest rather than next.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `dsh-external/dsh-openpencil`: Quote answers only latest vs next; the global-install half of the query is unsupported by the excerpt, and the validator supplies 'globally or via pnpm dlx' from elsewhere.

**→ 建议人工重点复核**

### 3. `q-beginner-021` · test · easy/specific

**Query（逐字）:** I'm using the DSH desktop app. For dsh-legal-workbench, is the install command `--profile desktop` or `--profile web`, and do I need Obsidian installed or an API key?

- persona: `beginner` · seed: `gaog88666-boop/dsh-legal-workbench` · relevant 1 / ambiguous 0
- 约束条件: install with the desktop profile; no Obsidian install; no API key or account

**Relevant repos**

- `gaog88666-boop/dsh-legal-workbench` (seed) · ✅ full — Install gives 'dsh plugin --profile desktop add dsh-legal-workbench' and 'No Obsidian required, no API keys, no account', answering both halves.

**Evidence**

- [dsh-legal-workbench > Install] "dsh plugin --profile desktop add dsh-legal-workbench"
  - source: https://raw.githubusercontent.com/gaog88666-boop/dsh-legal-workbench/HEAD/README.md
- [dsh-legal-workbench > Install] "No Obsidian required, no API keys, no account."
  - source: https://raw.githubusercontent.com/gaog88666-boop/dsh-legal-workbench/HEAD/README.md

**Validator:** accepted — Names the plugin (allowed for docqa); Install gives the --profile desktop command and states no Obsidian and no API key.

### 4. `q-devops_infra-021` · dev · easy/specific

**Query（逐字）:** Trying to install the plugin called dsh-plugin-devkit — does it come from npm, from GitHub, or a local path, and what has to happen after the add command?

- persona: `devops_infra` · seed: `d-ouyang/dsh-plugin-devkit` · relevant 1 / ambiguous 0
- 约束条件: install dsh-plugin-devkit; from npm, from GitHub or from a local path; what has to happen after the add command

**Relevant repos**

- `d-ouyang/dsh-plugin-devkit` (seed) · ✅ full — Install lists npm, GitHub and './dsh-plugin-devkit', then 'Restart the web service (:3080) after installing'; the quoted excerpt stops before the local-path and restart lines.

**Evidence**

- [dsh-plugin-devkit > Install] "# Option 1 (recommended): from npm (package name is dsh-plugin-devkit) dsh plugin --profile web add dsh-plugin-devkit  # Option 2: from GitHub dsh plugin --profile web add github:d-ouyang/dsh-plugin-devkit"
  - source: https://raw.githubusercontent.com/d-ouyang/dsh-plugin-devkit/HEAD/README.md

**Validator:** accepted — Install lists the npm, GitHub and local-path forms and says to restart the web service afterwards.

### 5. `q-devops_infra-022` · dev · medium/specific

**Query（逐字）:** For dsh-webview-wrapper: can I install it into a copy of my existing profile rather than the stock web one, and what does it need on Linux beforehand?

- persona: `devops_infra` · seed: `no1xsyzy/dsh-webview-wrapper` · relevant 1 / ambiguous 0
- 约束条件: install into a copy of an existing profile, not the stock web one; Linux prerequisites beforehand

**Relevant repos**

- `no1xsyzy/dsh-webview-wrapper` (seed) · ✅ full — Custom profile section gives the copy-then-add route; Prerequisites list Linux WebKitGTK 4.1 and libxdo. The README now marks the wrapper deprecated, but it documents the requested install.

**Evidence**

- [`dsh-webview-wrapper` > Installation > Custom profile] "The shipped `web` profile already lists the Web layers (`@deepseek-ai/dsh-base`, `@deepseek-ai/dsh-web-app`) in its `dsh.profile.bundles`. To use a custom profile, copy it and add only the wrapper:"
  - source: https://raw.githack.com/no1xsyzy/dsh-webview-wrapper/HEAD/README.md

**Validator:** accepted — The Custom profile subsection gives the copy-and-add-wrapper route; Installation lists the Linux WebKitGTK/libxdo prerequisites.

### 6. `q-plugin_developer-021` · test · medium/specific

**Query（逐字）:** I'm installing dsh-stock-assistant - do I really need Node 18, Python 3 and akshare before the plugin will load, or only for some tools, and how do I pin a commit instead of tracking the branch head?

- persona: `plugin_developer` · seed: `fxxg023/dsh-stock-assistant` · relevant 1 / ambiguous 0
- 约束条件: Node 18 requirement; Python 3 requirement; akshare requirement; which prerequisites are only needed for some tools; how to pin a commit instead of tracking the branch head

**Relevant repos**

- `fxxg023/dsh-stock-assistant` (seed) · ✅ full — Installation marks Node >= 18 as needed for the client build and Python 3 + akshare as needed only by dragon_tiger/stock_finance; it recommends a git+https #<commit> install to pin.

**Evidence**

- [dsh-stock-assistant > Installation] "- Node.js ≥ 18 (required to build the client bundle)"
  - source: https://raw.githubusercontent.com/fxxg023/dsh-stock-assistant/HEAD/README.md
- [dsh-stock-assistant > Installation] "- Python 3 + [akshare](https://github.com/akfamily/akshare) (only `dragon_tiger` and `stock_finance` need it; `pip install akshare`)"
  - source: https://raw.githubusercontent.com/fxxg023/dsh-stock-assistant/HEAD/README.md

**Validator:** accepted — Installation itemises prerequisites per tool and recommends pinning a commit with a git+https #<commit> install.

### 7. `q-plugin_developer-022` · test · easy/specific

**Query（逐字）:** The Abstract Plugins Index README tells me to add a package whose name doesn't match the repository - which name do I actually install, and how do I load a local checkout instead of the published package?

- persona: `plugin_developer` · seed: `liuwenji007/dsh-abstract-store` · relevant 1 / ambiguous 0
- 约束条件: the installable package name differs from the repository name; how to install a local checkout instead of the published package

**Relevant repos**

- `liuwenji007/dsh-abstract-store` (seed) · ✅ full — Install line is 'add dsh-abstract-index' while the repo is dsh-abstract-store, and the local route installs the directory itself by absolute path.

**Evidence**

- [Abstract Plugins Index > Install] "dsh plugin --profile <profile> add dsh-abstract-index"
  - source: https://raw.githubusercontent.com/liuwenji007/dsh-abstract-store/HEAD/README.md
- [Abstract Plugins Index > Install] "To develop locally, install this directory through the host's plugin manager (absolute path):"
  - source: https://raw.githubusercontent.com/liuwenji007/dsh-abstract-store/HEAD/README.md

**Validator:** accepted — Install names the actual package (dsh-abstract-index) and gives the local-checkout install route.

### 8. `q-security_privacy-021` · test · medium/specific

**Query（逐字）:** The promptwall npm package is still unpublished, so what is the supported way to get it into a web profile - and can I run the install from inside the chat input?

- persona: `security_privacy` · seed: `Chhlafiu4312/promptwall` · relevant 1 / ambiguous 0
- 约束条件: install into a web profile; npm package unpublished, so install from source or release tarball; whether the install can run from inside the chat input

**Relevant repos**

- `Chhlafiu4312/promptwall` (seed) · ✅ full — Evidence: npm package remains unpublished, source is published on GitHub, and the commands must run in a local terminal rather than the Harness chat input - both halves are answered.

**Evidence**

- [PromptWall > DeepSeek Harness installation] "The source is published on GitHub. The npm package remains unpublished. Run these commands in a local terminal, not in the Harness chat input."
  - source: https://raw.githubusercontent.com/Chhlafiu4312/promptwall/HEAD/README.md

**Validator:** accepted — The Harness install section answers both parts: npm package unpublished, release-tarball install path, and run in a local terminal not the chat input.

### 9. `q-security_privacy-022` · dev · easy/specific

**Query（逐字）:** Does dsh-reakit need to reach the network the first time it starts, and roughly how large is the download?

- persona: `security_privacy` · seed: `ferrisching/dsh-reakit` · relevant 1 / ambiguous 0
- 约束条件: network access needed on first start; approximate size of the first download

**Relevant repos**

- `ferrisching/dsh-reakit` (seed) · ✅ full — Evidence: the first start needs network while the pinned runtime is provisioned, and the download is several hundred MB and reused afterwards.

**Evidence**

- [dsh-reakit > 🚀 Installation > Install inside DSH (recommended)] "The first start needs network access while the pinned runtime is provisioned; the download is several hundred MB and reused afterwards."
  - source: https://raw.githubusercontent.com/ferrisching/dsh-reakit/HEAD/README.md

**Validator:** accepted — The recommended install section states the first start needs network for the pinned runtime and the download is several hundred MB, reused afterwards.

### 10. `q-technical_power_user-021` · test · medium/specific

**Query（逐字）:** dsh-narra-channel is not on npm yet, so what is the exact build-and-install sequence from a fresh clone, and which tarball does the CLI end up adding?

- persona: `technical_power_user` · seed: `NetMind-AI/dsh-narra-channel` · relevant 1 / ambiguous 0
- 约束条件: dsh-narra-channel is unpublished on npm; exact build-and-install sequence from a fresh clone; which tarball the CLI adds

**Relevant repos**

- `NetMind-AI/dsh-narra-channel` (seed) · ✅ full — Build-and-install-from-source section exists (validator says it gives clone/pnpm/build/pack plus the final tgz add); the quoted sentence is only the section lead-in.

**Evidence**

- [dsh-narra-channel > Build and install from source] "The npm package has not been published yet. Build a tarball from a trusted checkout:"
  - source: https://cdn.jsdelivr.net/gh/NetMind-AI/dsh-narra-channel@HEAD/README.md

**Validator:** accepted — The build-and-install section gives the clone/pnpm/typecheck/test/build/pack sequence and the final tgz add command.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `NetMind-AI/dsh-narra-channel`: Quoted evidence only states the package is unpublished; it contains none of the build/install commands or the tarball name the query asks for.

**→ 建议人工重点复核**

### 11. `q-technical_power_user-022` · dev · easy/specific

**Query（逐字）:** I would rather build dsh-login-chatgpt from a git clone than pull it from npm. What are the steps, and which profile services does the bundle rely on?

- persona: `technical_power_user` · seed: `jiangliuhong/dsh-gpt-oauth` · relevant 1 / ambiguous 0
- 约束条件: build dsh-login-chatgpt from a git clone rather than npm; the steps; profile services the bundle relies on

**Relevant repos**

- `jiangliuhong/dsh-gpt-oauth` (seed) · ✅ full — Local-checkout subsection gives git clone / cd / npm install; the validator says it also names the llm and credentials profile services.

**Evidence**

- [dsh-login-chatgpt > Install > Install from a local checkout (development)] "git clone git@github.com:jiangliuhong/dsh-gpt-oauth.git cd dsh-gpt-oauth npm install"
  - source: https://raw.githubusercontent.com/jiangliuhong/dsh-gpt-oauth/HEAD/README.md

**Validator:** accepted — The local-checkout subsection gives the clone and npm install steps and names the llm and credentials profile services the bundle relies on.

### 12. `q-troubleshooting-021` · dev · medium/specific

**Query（逐字）:** I'm installing ChatCanvas and the helper looks Windows-only — which harness versions has this preview actually been tested against, and what should I do if an older local renderer is already present?

- persona: `troubleshooting` · seed: `Tryanstm/dsh-chatcanvas` · relevant 1 / ambiguous 0
- 约束条件: installing ChatCanvas; the installation helper is Windows-only; which harness versions the preview has been tested against; what to do if an older local renderer is already installed

**Relevant repos**

- `Tryanstm/dsh-chatcanvas` (seed) · ✅ full — Quoted: preview tested against 0.2.0-rc.2 and 0.2.1-rc.2 only, the helper is for Windows, and an old local ChatCanvas or combined renderer must be disabled/removed first.

**Evidence**

- [ChatCanvas for DeepSeek Harness > Install] "This is a **preview release**. Tested integration targets: DeepSeek Harness **0.2.0-rc.2 and 0.2.1-rc.2**. The installation helper is for Windows. Other host versions and operating systems have not been verified."
  - source: https://raw.githack.com/Tryanstm/dsh-chatcanvas/HEAD/README.md
- [ChatCanvas for DeepSeek Harness > Install] "Fully quit Harness. If the old local ChatCanvas or combined renderer is installed, disable/remove it first; see [migration](docs/PUBLICATION.md#english)."
  - source: https://raw.githack.com/Tryanstm/dsh-chatcanvas/HEAD/README.md

**Validator:** accepted — Install gives the tested harness versions (0.2.0-rc.2 and 0.2.1-rc.2), the Windows-only helper and the old-renderer removal step.

### 13. `q-troubleshooting-022` · dev · medium/specific

**Query（逐字）:** What has to be on the machine before the Leppy Loop tarball will install, and is pnpm 11 a combination it actually supports?

- persona: `troubleshooting` · seed: `aleleppy/leppy-loop-deepseek` · relevant 1 / ambiguous 0
- 约束条件: what has to be on the machine before the tarball installs; node, git and pnpm prerequisites; whether pnpm 11 is a supported combination

**Relevant repos**

- `aleleppy/leppy-loop-deepseek` (seed) · ✅ full — Quoted: Node 22.19+, Git and pnpm 10.28.1 are required, and pnpm 11 needs a separate native-build approval and is not claimed install-compatible for 0.3.54.

**Evidence**

- [Leppy Loop for DeepSeek Harness > Install] "Node `22.19+`, Git, and pnpm `10.28.1` are required. DeepSeek Harness forwards plugin management to the `pnpm` found on `PATH`; pnpm 11 requires a separate native-build approval step and is not claimed as an install-compatible combination for `0.3.54`."
  - source: https://raw.githubusercontent.com/aleleppy/leppy-loop-deepseek/HEAD/README.md

**Validator:** accepted — Install lists Node 22.19+, Git and pnpm 10.28.1 and explicitly excludes pnpm 11.

### 14. `q-vague_requirement-021` · test · easy/specific

**Query（逐字）:** What do I need in place before adding dsh-supervisor, and how do I install it from a local clone instead of npm?

- persona: `vague_requirement` · seed: `dat-lequoc/dsh-supervisor` · relevant 1 / ambiguous 0
- 约束条件: prerequisites installed before adding the plugin; install from a local clone rather than npm

**Relevant repos**

- `dat-lequoc/dsh-supervisor` (seed) · ✅ full — Prerequisites quote gives Node 22.19+ (22.x line) or 24+ plus dsh; the `file:$PWD` add command installs the local checkout instead of the npm package.

**Evidence**

- [dsh-supervisor — an Always-On Supervisor Agent for DeepSeek Harness > Install the supervisor (chapter 6)] "Prerequisites: Node.js 22.19+ in the 22.x line, or Node.js 24+, and dsh"
  - source: https://raw.githubusercontent.com/dat-lequoc/dsh-supervisor/HEAD/README.md
- [dsh-supervisor — an Always-On Supervisor Agent for DeepSeek Harness > Install the supervisor (chapter 6)] "dsh plugin --profile web add "file:$PWD""
  - source: https://raw.githubusercontent.com/dat-lequoc/dsh-supervisor/HEAD/README.md

**Validator:** accepted — Install section states Node 22.19+/dsh prerequisites and the file:$PWD command used to install from a local clone.

### 15. `q-web_profile-021` · test · easy/specific

**Query（逐字）:** I want to install dsh-whale-pet — what's the exact command, and how do I confirm only one entry got registered before restarting?

- persona: `web_profile` · seed: `Er1c0v0/dsh-whale-pet` · relevant 1 / ambiguous 0
- 约束条件: exact install command for dsh-whale-pet; confirm exactly one entry got registered before restarting

**Relevant repos**

- `Er1c0v0/dsh-whale-pet` (seed) · ✅ full — Quoted Install gives 'dsh plugin --profile web add dsh-whale-pet@0.1.0' and the dump-config check that the dump holds exactly one dsh-whale-pet entry.

**Evidence**

- [dsh-whale-pet > Install] "dsh plugin --profile web add dsh-whale-pet@0.1.0"
  - source: https://raw.githubusercontent.com/Er1c0v0/dsh-whale-pet/HEAD/README.md
- [dsh-whale-pet > Install] "The dump should contain exactly one `dsh-whale-pet` entry. The pet appears at the bottom-right of the Web UI."
  - source: https://raw.githubusercontent.com/Er1c0v0/dsh-whale-pet/HEAD/README.md

**Validator:** accepted — Install command and the dump-config single-entry check are both in the README Install section; plugin is named, which documentation_qa allows.

### 16. `q-web_profile-022` · dev · medium/specific

**Query（逐字）:** No npm account here. Can I install dsh-obsidian-bridge straight from GitHub, and what goes in cordis.patch.yml afterwards?

- persona: `web_profile` · seed: `AIMarshallLee/dsh-obsidian-bridge` · relevant 1 / ambiguous 0
- 约束条件: no npm account; install straight from GitHub; what goes in cordis.patch.yml afterwards

**Relevant repos**

- `AIMarshallLee/dsh-obsidian-bridge` (seed) · ⚠️ partial — Quoted Option A allows a GitHub install with no npm account, but the command names github:Daseanle/... rather than this repo, and the cordis.patch.yml quote stops at the lead-in colon.

**Evidence**

- [dsh-obsidian-bridge > Installation > Install into DSH] "**Option A: From GitHub (recommended — no npm account needed)**"
  - source: https://raw.githubusercontent.com/AIMarshallLee/dsh-obsidian-bridge/HEAD/README.md
- [dsh-obsidian-bridge > Installation > Install into DSH] "dsh plugin --profile web add github:Daseanle/dsh-obsidian-bridge"
  - source: https://raw.githubusercontent.com/AIMarshallLee/dsh-obsidian-bridge/HEAD/README.md
- [dsh-obsidian-bridge > Installation > Configuration] "Create or edit `cordis.patch.yml` in your DSH config directory:"
  - source: https://raw.githubusercontent.com/AIMarshallLee/dsh-obsidian-bridge/HEAD/README.md

**Validator:** accepted — README Option A gives the GitHub install with no npm account and shows the cordis.patch.yml config block, answering both parts.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `AIMarshallLee/dsh-obsidian-bridge`: The quoted install targets github:Daseanle/dsh-obsidian-bridge while the labeled repo is AIMarshallLee/dsh-obsidian-bridge, so the documented GitHub path installs another owner's repo.

**→ 建议人工重点复核**

### 17. `q-windows_desktop-021` · test · medium/specific

**Query（逐字）:** Do I need to add the research-core peer as well when installing dsh-dataset-card, and how do I confirm the row is really in my profile?

- persona: `windows_desktop` · seed: `PerryLink/dsh-dataset-card` · relevant 1 / ambiguous 0
- 约束条件: installing dsh-dataset-card; whether the research-core peer is required; confirm the row is in the profile

**Relevant repos**

- `PerryLink/dsh-dataset-card` (seed) · ✅ full — Seed evidence: the install line adds @perrylink/dsh-research-core together with dsh-dataset-card, and `--dump-config | grep dsh-dataset-card` verifies the row.

**Evidence**

- [dsh-dataset-card > Compatibility & install] "dsh plugin --profile <name> add @perrylink/dsh-research-core dsh-dataset-card"
  - source: https://cdn.jsdelivr.net/gh/PerryLink/dsh-dataset-card@HEAD/README.md
- [dsh-dataset-card > Compatibility & install] "dsh --profile <name> --dump-config | grep dsh-dataset-card"
  - source: https://cdn.jsdelivr.net/gh/PerryLink/dsh-dataset-card@HEAD/README.md

**Validator:** accepted — Install block adds @perrylink/dsh-research-core together with dsh-dataset-card and gives the dump-config grep check.

### 18. `q-windows_desktop-022` · dev · medium/specific

**Query（逐字）:** After adding dsh-daoing-memory to my web profile, where does the extraction skill have to live, and is there a script that puts it there?

- persona: `windows_desktop` · seed: `daoing/dsh-daoing-memory` · relevant 1 / ambiguous 0
- 约束条件: dsh-daoing-memory added to a web profile; where the extraction skill must live; script that installs it there

**Relevant repos**

- `daoing/dsh-daoing-memory` (seed) · ✅ full — Seed evidence: install places the extraction skill where DSH loads skills from and ships scripts/install-skill.mjs to do it.

**Evidence**

- [dsh-daoing-memory > Install] "# place the extraction skill where DSH loads skills from"
  - source: https://raw.githubusercontent.com/daoing/dsh-daoing-memory/HEAD/README.md
- [dsh-daoing-memory > Install] "node node_modules/dsh-daoing-memory/scripts/install-skill.mjs"
  - source: https://raw.githubusercontent.com/daoing/dsh-daoing-memory/HEAD/README.md

**Validator:** accepted — Install quick start places the extraction skill where DSH loads skills and ships install-skill.mjs, answering placement and script.

---

## documentation_qa / limitations — 19 queries

### 1. `q-advanced_dsh_user-028` · dev · medium/specific

**Query（逐字）:** What are DSH OpenPencil's current limits — can I edit an existing canvas without an open managed editor, and do changes save themselves?

- persona: `advanced_dsh_user` · seed: `dsh-external/dsh-openpencil` · relevant 1 / ambiguous 0
- 约束条件: current limits of DSH OpenPencil; editing an existing canvas without an open managed editor; whether canvas changes save automatically

**Relevant repos**

- `dsh-external/dsh-openpencil` (seed) · ✅ full — Current Limits answers both halves: follow-up edits need an already-open managed editor, and changes stay unsaved until the user invokes Save.

**Evidence**

- [Current Limits] "Follow-up edits to an existing canvas require an already-open managed editor. Changes remain unsaved until the user invokes its Save action."
  - source: https://raw.githubusercontent.com/dsh-external/dsh-openpencil/HEAD/README.md

**Validator:** accepted — Current Limits says edits need an already-open managed editor and stay unsaved until Save, answering both parts.

### 2. `q-advanced_dsh_user-029` · dev · medium/specific

**Query（逐字）:** What kind of evidence makes dsh-profile-lock-proof fail closed, and what does it deliberately refuse to be?

- persona: `advanced_dsh_user` · seed: `dongsheng123132/dsh-profile-lock-proof` · relevant 1 / ambiguous 0
- 约束条件: what evidence makes the plugin fail closed; what it deliberately refuses to be

**Relevant repos**

- `dongsheng123132/dsh-profile-lock-proof` (seed) · ✅ full — Proof boundary lists the fail-closed conditions (missing, stale, invalid, mutable, mismatched, lifecycle-script-bearing) and the SBOM/CVE-scanner/signature-verifier/installer boundary.

**Evidence**

- [dsh-profile-lock-proof > Proof boundary] "Missing, stale, invalid, mutable, mismatched, or lifecycle-script-bearing evidence fails closed."
  - source: https://raw.githubusercontent.com/dongsheng123132/dsh-profile-lock-proof/HEAD/README.md
- [dsh-profile-lock-proof] "It is deliberately narrower than an SBOM, CVE scanner, signature verifier, or installer."
  - source: https://raw.githubusercontent.com/dongsheng123132/dsh-profile-lock-proof/HEAD/README.md

**Validator:** accepted — Proof boundary lists the conditions that fail closed and the SBOM/CVE-scanner boundary it refuses to cross.

### 3. `q-beginner-028` · test · medium/specific

**Query（逐字）:** The startup animation plugin dsh-openup-lewis looks fun, but is it actually on the plugin marketplaces, and where did the nine videos come from?

- persona: `beginner` · seed: `FerrariLewis/dsopen` · relevant 1 / ambiguous 0
- 约束条件: is it on the plugin marketplaces; where the nine videos came from

**Relevant repos**

- `FerrariLewis/dsopen` (seed) · ✅ full — Disclaimer says it is currently not available in mainstream plugin marketplaces and that all nine videos were copied from other creators' GitHub projects.

**Evidence**

- [DSH LEWIS ENCHANTMENT | Startup Animation > Disclaimer] "It is currently not available in mainstream plugin marketplaces. Most importantly, all nine videos included in this plugin were copied from projects by other talented creators on GitHub."
  - source: https://raw.githubusercontent.com/FerrariLewis/dsopen/HEAD/README.md

**Validator:** accepted — The Disclaimer states it is absent from mainstream marketplaces and that all nine videos came from other creators' GitHub projects.

### 4. `q-beginner-029` · test · medium/specific

**Query（逐字）:** What are the known weak spots of dsh-secrets? For instance, can a clever agent still get around the redaction, and is there an 'always allow' option?

- persona: `beginner` · seed: `SiyuQian/dsh-secrets` · relevant 1 / ambiguous 0
- 约束条件: known weak spots; can an agent get around the redaction; is there an always-allow option

**Relevant repos**

- `SiyuQian/dsh-secrets` (seed) · ✅ full — Known limits says an agent that transforms the value itself gets past L1-L3 and that there is no 'always allow for this session' button yet.

**Evidence**

- [dsh-secrets > Known limits] "- An agent that writes its own program to read the file and transform the value arbitrarily before sending it can get past L1–L3. Use it in workspaces you trust. These defences raise the bar; they are not a sandbox."
  - source: https://cdn.jsdelivr.net/gh/SiyuQian/dsh-secrets@HEAD/README.md
- [dsh-secrets > Known limits] "Approval (L3) is per command. There is no "always allow for this session" button yet."
  - source: https://cdn.jsdelivr.net/gh/SiyuQian/dsh-secrets@HEAD/README.md

**Validator:** accepted — Known limits covers the agent bypass of L1-L3 and the absence of an always-allow option.

### 5. `q-devops_infra-029` · dev · medium/broad

**Query（逐字）:** If I install dsh-context-decay, what happens to DSH's own automatic compaction and to the manual /compact command?

- persona: `devops_infra` · seed: `LDyty/dsh-context-decay` · relevant 1 / ambiguous 0
- 约束条件: what installing it does to DSH's automatic compaction; what happens to the manual /compact command

**Relevant repos**

- `LDyty/dsh-context-decay` (seed) · ✅ full — Requirements: compaction-basic.auto: false disables official automatic compaction while the manual /compact command is kept.

**Evidence**

- [dsh-context-decay > Requirements] "(`compaction-basic.auto: false`), keeps the manual `/compact` command, and"
  - source: https://raw.githubusercontent.com/LDyty/dsh-context-decay/HEAD/README.md

**Validator:** accepted — Requirements state the bundle disables official automatic compaction while keeping the manual /compact command.

### 6. `q-plugin_developer-028` · test · medium/specific

**Query（逐字）:** What does changelog-capture admit it will miss - when might a user-facing change end up with no entry, and why can't it reconcile a squashed or amended history?

- persona: `plugin_developer` · seed: `ChenneyZhuang/changelog-capture` · relevant 1 / ambiguous 0
- 约束条件: what it admits it will miss; when a user-facing change ends up with no entry; why a squashed or amended history cannot be reconciled

**Relevant repos**

- `ChenneyZhuang/changelog-capture` (seed) · ✅ full — Honest limitations say 'user-facing' is a judgment call so internal API changes can surface without an entry, and diff reconciliation is only as complete as the diff.

**Evidence**

- [changelog-capture 变更日志捕获 > Honest limitations / 如实说明局限] "- "User-facing" is a judgment call; internal API changes that leak into SDKs will occasionally surface without an entry until reported."
  - source: https://raw.githubusercontent.com/ChenneyZhuang/changelog-capture/HEAD/README.md
- [changelog-capture 变更日志捕获 > Honest limitations / 如实说明局限] "- The diff-reconciliation is only as complete as the diff — squashed or amended histories need the real change list."
  - source: https://raw.githubusercontent.com/ChenneyZhuang/changelog-capture/HEAD/README.md

**Validator:** accepted — Honest-limitations section covers both the user-facing judgment gap and the squashed/amended diff limit.

### 7. `q-plugin_developer-029` · test · easy/specific

**Query（逐字）:** Can I treat the xc-compliance connector as a live legal database or as a certification answer, and does it run its own model over my queries?

- persona: `plugin_developer` · seed: `outsmall/dsh-plugin-xc-compliance` · relevant 1 / ambiguous 0
- 约束条件: is it a live legal database or a certification answer; does it run its own model over queries

**Relevant repos**

- `outsmall/dsh-plugin-xc-compliance` (seed) · ✅ full — Scope disclaims a live legal database, certification service or approval, and says the service invokes no upstream model - inference uses the customer's own provider entitlements.

**Evidence**

- [霄楚合规 AI 助手 · xc-compliance > Scope] "It is not a live legal database, certification service or product approval."
  - source: https://raw.githack.com/outsmall/dsh-plugin-xc-compliance/HEAD/README.md
- [霄楚合规 AI 助手 · xc-compliance > Scope] "The service invokes no upstream model; inference uses the customer's own host/provider entitlements."
  - source: https://raw.githack.com/outsmall/dsh-plugin-xc-compliance/HEAD/README.md

**Validator:** accepted — Scope disclaims a live legal database or certification and states inference uses the customer's own provider entitlements.

### 8. `q-security_privacy-034` · dev · medium/specific

**Query（逐字）:** If two harness processes use dsh-mem against the same memory root, is there any file locking, and what actually goes wrong?

- persona: `security_privacy` · seed: `Jelee0145/dsh-mem` · relevant 1 / ambiguous 0
- 约束条件: two harness processes share one memory root; is there any file locking; what goes wrong

**Relevant repos**

- `Jelee0145/dsh-mem` (seed) · ✅ full — Known limitations: single-process writer, no cross-process lock when two dsh processes share one root, which is the failure the query asks about.

**Evidence**

- [dsh-mem — cross-session memory for DeepSeek Harness > Known limitations] "Single-process writer: no cross-process lock when two dsh processes share one `root`."
  - source: https://raw.githubusercontent.com/Jelee0145/dsh-mem/HEAD/README.md

**Validator:** accepted — Known limitations states there is no cross-process lock when two dsh processes share one root, so concurrent writers are unsupported.

### 9. `q-security_privacy-035` · dev · easy/specific

**Query（逐字）:** Does dsh-phone-bridge require my own Tailscale account, and what does its installer expect me to plug in?

- persona: `security_privacy` · seed: `chs-1108/dsh-phone-bridge` · relevant 1 / ambiguous 0
- 约束条件: own Tailscale account required; what the installer expects to be plugged in

**Relevant repos**

- `chs-1108/dsh-phone-bridge` (seed) · ✅ full — Fastest-way steps: sign in to Tailscale with your own account, then plug the phone in over USB and allow debugging authorisation.

**Evidence**

- [Fastest way: double-click] "**Sign in to Tailscale** - a browser opens, use your own account 2. **Plug in the phone by USB** - tap Allow when it asks for debugging authorisation"
  - source: https://raw.githubusercontent.com/chs-1108/dsh-phone-bridge/HEAD/README.md

**Validator:** accepted — The fastest-way section answers both: sign in to your own Tailscale account and plug the phone in over USB.

### 10. `q-technical_power_user-028` · test · medium/specific

**Query（逐字）:** The README for the deadline-guard plugin says it does not race by default, so what happens to a tool call that never checks its abort signal?

- persona: `technical_power_user` · seed: `argszero/cordis-plugin-tool-deadline-guard` · relevant 1 / ambiguous 0
- 约束条件: what happens to a tool call that never checks its abort signal; deadline guard does not race by default

**Relevant repos**

- `argszero/cordis-plugin-tool-deadline-guard` (seed) · ✅ full — Honest limits line says it cannot free a tool that ignores its signal, directly answering the question.

**Evidence**

- [@argszero/cordis-plugin-tool-deadline-guard > Honest limits] "**It does not race by default, so it cannot free a tool that ignores its signal.**"
  - source: https://raw.githubusercontent.com/argszero/cordis-plugin-tool-deadline-guard/HEAD/README.md

**Validator:** accepted — The Honest limits line directly says a tool that ignores its signal cannot be freed, which is the asked-about limit.

### 11. `q-technical_power_user-029` · dev · easy/specific

**Query（逐字）:** If I enable the Subagent Model Picker mid-session, do subagents that already exist pick up the new model, or stay on their old one?

- persona: `technical_power_user` · seed: `chr003/dsh-subagent-model-picker` · relevant 1 / ambiguous 0
- 约束条件: enabling the picker mid-session; whether already-existing subagents switch models

**Relevant repos**

- `chr003/dsh-subagent-model-picker` (seed) · ✅ full — Usage says changes affect new subagents only and that children created before installation remain unmanaged.

**Evidence**

- [DSH Subagent Model Picker > Usage] "Children created before installation remain unmanaged."
  - source: https://raw.githubusercontent.com/chr003/dsh-subagent-model-picker/HEAD/README.md
- [DSH Subagent Model Picker > Usage] "Changes save immediately and affect **new subagents only**."
  - source: https://raw.githubusercontent.com/chr003/dsh-subagent-model-picker/HEAD/README.md

**Validator:** accepted — Usage says changes affect new subagents only and that children created before installation remain unmanaged.

### 12. `q-troubleshooting-029` · test · hard/specific

**Query（逐字）:** Where does dsh-plugin-background-compaction admit that a precomputed summary can be thrown away and recomputed, and what does that cost in billed input?

- persona: `troubleshooting` · seed: `Jisiyong-A/dsh-plugin-background-compaction` · relevant 1 / ambiguous 0
- 约束条件: where it admits a precomputed summary can be thrown away and recomputed; what that costs in billed input

**Relevant repos**

- `Jisiyong-A/dsh-plugin-background-compaction` (seed) · ✅ full — Quoted Limitations: when toolResultPruner rewrites the surface the held summary is dropped and a fresh one computed, and billed input runs +2.2% versus stock compaction.

**Evidence**

- [dsh-plugin-background-compaction > Limitations] "- **A background call can be wasted.** When `toolResultPruner` rewrites the surface between   precompute and commit, the pinned span no longer matches, the held summary is dropped and booked   as a miss, and a fresh one is computed."
  - source: https://raw.githubusercontent.com/Jisiyong-A/dsh-plugin-background-compaction/HEAD/README.md
- [dsh-plugin-background-compaction > Limitations] "- **Tokens are spent to buy latency.** +2.2% billed input versus stock compaction in the benchmark."
  - source: https://raw.githubusercontent.com/Jisiyong-A/dsh-plugin-background-compaction/HEAD/README.md

**Validator:** accepted — Limitations documents the dropped and recomputed summary and the +2.2% billed input cost.

### 13. `q-troubleshooting-030` · dev · medium/specific

**Query（逐字）:** What is the dsh-ai-devops agent token deliberately unable to do, even though the extension can trigger deliveries through the control plane?

- persona: `troubleshooting` · seed: `Less410/dsh-aidevops` · relevant 1 / ambiguous 0
- 约束条件: what the scoped agent token is deliberately forbidden to do; extension can trigger deliveries through the control plane

**Relevant repos**

- `Less410/dsh-aidevops` (seed) · ✅ full — Token is scoped to agent endpoints and cannot approve, run cloud changes, read cloud secrets or change platform settings; explicit-request-only delivery fits the premise.

**Evidence**

- [dsh-ai-devops > Requirements] "The token is scoped to agent endpoints; it cannot approve, run cloud changes, read cloud secrets or change platform settings."
  - source: https://raw.githubusercontent.com/Less410/dsh-aidevops/HEAD/README.md
- [dsh-ai-devops > Usage examples] "The agent must not call `ai_devops_deliver` on its own: delivery is explicit-request only, and production always waits for a human approval in the AI DevOps browser."
  - source: https://raw.githubusercontent.com/Less410/dsh-aidevops/HEAD/README.md

**Validator:** accepted — Requirements lists what the scoped token cannot do, and usage adds the explicit-request and human-approval boundaries.

### 14. `q-vague_requirement-028` · test · medium/specific

**Query（逐字）:** Can I use dsh-seesion-copy-enhance from my phone or another computer if the page is served over plain http on my LAN?

- persona: `vague_requirement` · seed: `JMILI/dsh-seesion-copy-enhance` · relevant 1 / ambiguous 0
- 约束条件: use it from a phone or another computer; page served over plain http on the LAN

**Relevant repos**

- `JMILI/dsh-seesion-copy-enhance` (seed) · ✅ full — Requirements restrict the clipboard APIs to a secure context and list only 127.0.0.1/localhost, so plain-http LAN access is exactly the case that is excluded.

**Evidence**

- [dsh-seesion-copy-enhance > Requirements] "* A secure context for the clipboard APIs: `http://127.0.0.1` and `http://localhost` both qualify."
  - source: https://raw.githubusercontent.com/JMILI/dsh-seesion-copy-enhance/HEAD/README.md

**Validator:** accepted — Requirements restrict clipboard APIs to a secure context where only loopback http qualifies, which answers the plain-http LAN case.

### 15. `q-vague_requirement-029` · dev · medium/specific

**Query（逐字）:** What are the limits of dsh-subagent-claude-live — can a child run be resumed, and can I give it an output schema or a tool filter?

- persona: `vague_requirement` · seed: `Plaaasma/dsh-subagent-claude-live` · relevant 1 / ambiguous 0
- 约束条件: resume a child run; supply an output schema; apply a tool filter

**Relevant repos**

- `Plaaasma/dsh-subagent-claude-live` (seed) · ✅ full — Limitations: one fresh CLI process per run with no child resume, and no `outputSchema` or tool filter — all three questions answered.

**Evidence**

- [dsh-subagent-claude-live > Limitations] "- One fresh CLI process per run; no resume of a child conversation."
  - source: https://cdn.jsdelivr.net/gh/Plaaasma/dsh-subagent-claude-live@HEAD/README.md
- [dsh-subagent-claude-live > Limitations] "- No `outputSchema`, tool filter, persona, or depth enforcement — like every out-of-process provider, this one advertises no start-time capabilities."
  - source: https://cdn.jsdelivr.net/gh/Plaaasma/dsh-subagent-claude-live@HEAD/README.md

**Validator:** accepted — Limitations state one fresh process per run, no child resume, and no outputSchema or tool filter.

### 16. `q-web_profile-029` · dev · easy/specific

**Query（逐字）:** If I usually collapse the right sidebar, what do I lose with dsh-matrix-terminal?

- persona: `web_profile` · seed: `victorcastro55/dsh-matrix-terminal` · relevant 1 / ambiguous 0
- 约束条件: user usually collapses the right sidebar

**Relevant repos**

- `victorcastro55/dsh-matrix-terminal` (seed) · ✅ full — Quoted Requirements: the work log needs the right sidebar; without it the skin still applies and only the log is lost.

**Evidence**

- [dsh-matrix-terminal > Requirements] "- The work log needs the right sidebar. Without it the skin still applies; only the log is lost."
  - source: https://raw.githack.com/victorcastro55/dsh-matrix-terminal/HEAD/README.md

**Validator:** accepted — Requirements states only the work log needs the right sidebar; the skin still applies without it.

### 17. `q-web_profile-030` · dev · easy/specific

**Query（逐字）:** Will dsh-taskboard-en close a task by itself once the agent session goes idle, and where does it store task data?

- persona: `web_profile` · seed: `erroristhefeature/dsh-taskboard-en` · relevant 1 / ambiguous 0
- 约束条件: does a task close itself once the session goes idle; where task data is stored

**Relevant repos**

- `erroristhefeature/dsh-taskboard-en` (seed) · ✅ full — Quoted What it does: a human must move a task to Done, and task data is stored in dsh-taskboard.json under DSH_HOME.

**Evidence**

- [dsh-taskboard-en > What it does] "- Requires a human to move a task to Done."
  - source: https://raw.githubusercontent.com/erroristhefeature/dsh-taskboard-en/HEAD/README.md
- [dsh-taskboard-en > What it does] "- Stores task data in `dsh-taskboard.json` under `DSH_HOME`."
  - source: https://raw.githubusercontent.com/erroristhefeature/dsh-taskboard-en/HEAD/README.md

**Validator:** accepted — What it does requires a human to move a task to Done and names dsh-taskboard.json under DSH_HOME as storage.

### 18. `q-windows_desktop-029` · test · medium/specific

**Query（逐字）:** What are dsh-pages' limits - when I switch pages do the native plugins behind them keep running, and what happens to my settings if storage fails?

- persona: `windows_desktop` · seed: `lybx-leyw/dsh-pages` · relevant 1 / ambiguous 0
- 约束条件: native plugins keep running after switching pages; what happens to settings when storage fails; documented limits of dsh-pages

**Relevant repos**

- `lybx-leyw/dsh-pages` (seed) · ✅ full — Limits says covered native UI stays mounted and switching pages does not stop native plugins, background tasks or global shortcuts; storage failure leaves controls usable in memory but preferences may not survive reload.

**Evidence**

- [dsh-pages > Limits] "Covered native UI stays mounted. Switching pages does not stop native plugins, background tasks, or global shortcuts."
  - source: https://raw.githubusercontent.com/lybx-leyw/dsh-pages/HEAD/README.md
- [dsh-pages > Limits] "Storage failure leaves controls usable in memory, but preferences may not survive reload."
  - source: https://raw.githubusercontent.com/lybx-leyw/dsh-pages/HEAD/README.md

**Validator:** accepted — Limits says native UI and plugins stay mounted across page switches, and storage failure keeps controls but loses preferences on reload.

### 19. `q-windows_desktop-030` · test · medium/specific

**Query（逐字）:** What should I expect from dsh-plugin-workbench's editor - long file handling, syntax highlighting, and whether a save can overwrite changes made elsewhere?

- persona: `windows_desktop` · seed: `ghbhiee/dsh-plugin-workbench` · relevant 1 / ambiguous 0
- 约束条件: long file handling; syntax highlighting in the editor; whether a save can overwrite changes made elsewhere

**Relevant repos**

- `ghbhiee/dsh-plugin-workbench` (seed) · ⚠️ partial — Known limitations covers the textarea editor, no syntax highlighting and the 2 000-line preview window, but its 'a save overwrites whatever is on disk' conflicts with the Surface note that a stale write is refused with 409 stale_version.

**Evidence**

- [dsh-plugin-workbench > Known limitations] "**The editor is a textarea.** No syntax highlighting while editing, no autosave, no conflict detection: a save overwrites whatever is on disk."
  - source: https://raw.githubusercontent.com/ghbhiee/dsh-plugin-workbench/HEAD/README.md
- [dsh-plugin-workbench > Known limitations] "The preview lays out the first 2 000 lines and says so; markdown over that length falls back to the source view"
  - source: https://raw.githubusercontent.com/ghbhiee/dsh-plugin-workbench/HEAD/README.md

**Validator:** accepted — Known limitations says the editor is a textarea with no syntax highlighting or conflict detection and previews 2000 lines.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `ghbhiee/dsh-plugin-workbench`: Quote says a save overwrites whatever is on disk, but the same README's Surface notes refuse a stale write with 409 stale_version, so the save-overwrite answer contradicts itself.

**→ 建议人工重点复核**

---

## documentation_qa / options — 17 queries

### 1. `q-advanced_dsh_user-032` · dev · easy/specific

**Query（逐字）:** In dsh-tool-search's settings, what range is allowed for the default result count, and how do the always-visible and never-search lists behave differently?

- persona: `advanced_dsh_user` · seed: `Anionex/dsh-tool-search` · relevant 1 / ambiguous 0
- 约束条件: allowed range for the default result count; how the always-visible and never-search lists differ

**Relevant repos**

- `Anionex/dsh-tool-search` (seed) · ✅ full — Settings gives the 1-20 range (default 5) and names the exact-name always-visible allowlist and exact-name never-search denylist; the difference is conveyed by those two definitions.

**Evidence**

- [dsh-tool-search > Settings] "default result count, `1-20` and `5` by default; - an exact-name always-visible allowlist; - an exact-name never-search denylist; - a live, filterable registry table with per-tool policy controls."
  - source: https://raw.githubusercontent.com/Anionex/dsh-tool-search/HEAD/README.md

**Validator:** accepted — Settings section gives the 1-20 result-count range and the exact-name allowlist/denylist controls.

### 2. `q-beginner-034` · dev · medium/specific

**Query（逐字）:** With dsh-tavily-resilient-search, how do I give it more than one key so it can rotate, and what search depth does it use when the model doesn't pick one?

- persona: `beginner` · seed: `frederico-kluser/dsh-tavily-resilient-search` · relevant 1 / ambiguous 0
- 约束条件: supply more than one API key so it rotates; default search depth when the model does not choose

**Relevant repos**

- `frederico-kluser/dsh-tavily-resilient-search` (seed) · ✅ full — Config table defines apiKeys as a round-robin array and searchDepth defaulting to basic when the model does not pick; the table text is Portuguese.

**Evidence**

- [dsh-tavily-resilient-search > Configuração] "| `apiKeys` | `string[]` | `[]` | Agrupamento de credenciais (round-robin). Vazio = *keyless-only*. |"
  - source: https://raw.githubusercontent.com/frederico-kluser/dsh-tavily-resilient-search/HEAD/README.md
- [dsh-tavily-resilient-search > Configuração] "| `searchDepth` | `ultra-fast\|fast\|basic\|advanced` | `basic` | Profundidade predefinida quando o modelo não escolhe. |"
  - source: https://raw.githubusercontent.com/frederico-kluser/dsh-tavily-resilient-search/HEAD/README.md

**Validator:** accepted — The config table defines the apiKeys round-robin list and the default searchDepth used when the model does not pick one.

**⚠️ Audit flags**
- **language_sampling_bias** (low) `frederico-kluser/dsh-tavily-resilient-search`: English query, Portuguese config table: both answers (round-robin rotation, default when the model does not choose) exist only in Portuguese, with CJK ratio 0.0.

### 3. `q-devops_infra-032` · test · medium/specific

**Query（逐字）:** For dsh-abaqus, is the config block validated at all, and which keys let me point it at my own solver binaries instead of auto-detection?

- persona: `devops_infra` · seed: `feihong-li/dsh-abaqus` · relevant 1 / ambiguous 0
- 约束条件: is the config block validated at all; which keys point at my own solver binaries instead of auto-detection

**Relevant repos**

- `feihong-li/dsh-abaqus` (seed) · ✅ full — 'accepts an unvalidated config object' answers the first half; config.abaqusCommand heads the discovery order (ccxPath is the CalculiX counterpart).

**Evidence**

- [dsh-abaqus — Abaqus / CalculiX modelling driver for DeepSeek Harness > Configuration] "The bundle row accepts an unvalidated `config` object:"
  - source: https://raw.githubusercontent.com/feihong-li/dsh-abaqus/HEAD/README.md
- [dsh-abaqus — Abaqus / CalculiX modelling driver for DeepSeek Harness > Configuration] "Discovery order for Abaqus: `config.abaqusCommand`"
  - source: https://raw.githubusercontent.com/feihong-li/dsh-abaqus/HEAD/README.md

**Validator:** accepted — Configuration documents an unvalidated config object and the abaqusCommand/ccxPath overrides with a stated discovery order.

### 4. `q-devops_infra-033` · dev · medium/specific

**Query（逐字）:** Which options on dsh-plugin-wremote set the upstream host and port, how quickly it reconnects after a drop, and how long a tool waits for its first frame?

- persona: `devops_infra` · seed: `wz1184197761/dsh-plugin-wremote` · relevant 1 / ambiguous 0
- 约束条件: options for the upstream host and port; how quickly it reconnects after a drop; how long a tool waits for its first frame

**Relevant repos**

- `wz1184197761/dsh-plugin-wremote` (seed) · ✅ full — Configuration table: host/port defaults plus reconnectMs (4000) and firstFrameTimeoutMs (6000), matching the three asks.

**Evidence**

- [dsh-plugin-wremote > Configuration] "| `reconnectMs` | `4000` | reconnect interval after a drop |"
  - source: https://raw.githack.com/wz1184197761/dsh-plugin-wremote/HEAD/README.md
- [dsh-plugin-wremote > Configuration] "| `firstFrameTimeoutMs` | `6000` | how long a tool waits for the first frame |"
  - source: https://raw.githack.com/wz1184197761/dsh-plugin-wremote/HEAD/README.md

**Validator:** accepted — Configuration table gives host/port defaults plus reconnectMs and firstFrameTimeoutMs with exactly the meanings asked about.

### 5. `q-plugin_developer-032` · test · medium/specific

**Query（逐字）:** dsh-tui-marathon plays a full-screen opening every launch - which Cordis options switch that off or reduce it, and what does cellAspect actually control?

- persona: `plugin_developer` · seed: `Huangmr0719/dsh-tui-marathon` · relevant 1 / ambiguous 0
- 约束条件: Cordis option to switch off the launch opening; option to reduce it; what cellAspect controls

**Relevant repos**

- `Huangmr0719/dsh-tui-marathon` (seed) · ✅ full — motion row gives full/reduced/off for the opening; cellAspect row gives host cell measurement with height/width=2 fallback.

**Evidence**

- [dsh-tui-marathon > Controls and configuration] "| `motion` | `full` | `reduced`: brief static display; `off`: theme only |"
  - source: https://raw.githubusercontent.com/Huangmr0719/dsh-tui-marathon/HEAD/README.md
- [dsh-tui-marathon > Controls and configuration] "| `cellAspect` | `0` | Read host cell measurements; fall back to height / width = 2 |"
  - source: https://raw.githubusercontent.com/Huangmr0719/dsh-tui-marathon/HEAD/README.md

**Validator:** accepted — Options table documents motion full/reduced/off, autoBoot and cellAspect's measurement and fallback behaviour.

### 6. `q-plugin_developer-033` · test · easy/specific

**Query（逐字）:** dsh-theme-frost writes config.json on first start - what does panelOpacity actually change, and which key decides which image is used when a colour scheme has no wallpaper of its own?

- persona: `plugin_developer` · seed: `H2CO3w/dsh-theme-frost` · relevant 1 / ambiguous 0
- 约束条件: what panelOpacity changes; key for the image when a colour scheme has no wallpaper; config.json written on first start

**Relevant repos**

- `H2CO3w/dsh-theme-frost` (seed) · ✅ full — panelOpacity row defines panel opacity; wallpaper row names the fallback image key and light.wallpaper shows per-mode images.

**Evidence**

- [dsh-theme-frost > Settings] "- `panelOpacity`: settings panel opacity. - `wallpaper`: which image to use when no scheme has its own."
  - source: https://raw.githubusercontent.com/H2CO3w/dsh-theme-frost/HEAD/README.md
- [dsh-theme-frost > Settings] "- `light.wallpaper`: image for light mode. Default marisa.jpg."
  - source: https://raw.githubusercontent.com/H2CO3w/dsh-theme-frost/HEAD/README.md

**Validator:** accepted — Settings explain panelOpacity and the wallpaper fallback key used when a colour scheme has no image of its own.

### 7. `q-security_privacy-030` · dev · medium/specific

**Query（逐字）:** In dsh-prompt-sharpen, which provider and model handle the rewrite by default, and how do I cap the size of the draft it will accept?

- persona: `security_privacy` · seed: `MeloFang/dsh-prompt-sharpen` · relevant 1 / ambiguous 0
- 约束条件: which provider and model rewrite by default; how to cap the accepted draft size

**Relevant repos**

- `MeloFang/dsh-prompt-sharpen` (seed) · ✅ full — Configuration block gives provider/model defaults (calling agent route, then composition default) and maxInputChars: 8000 as the draft-size cap.

**Evidence**

- [dsh-prompt-sharpen > Configuration] "provider: deepseek-account   # default: the calling agent's route,     model: deepseek-flash        #          then the composition default model     maxOutputTokens: 1600     timeoutMs: 45000     maxInputChars: 8000"
  - source: https://cdn.jsdelivr.net/gh/MeloFang/dsh-prompt-sharpen@HEAD/README.md

**Validator:** accepted — The Configuration block documents the provider/model default (calling agent's route, then composition default) and maxInputChars as the draft size cap.

### 8. `q-security_privacy-031` · test · easy/specific

**Query（逐字）:** What do the `profile` and `pollMs` settings control in dsh-model-sync, and how low can the poll interval go?

- persona: `security_privacy` · seed: `jiay98528-dev/dsh-model-sync` · relevant 1 / ambiguous 0
- 约束条件: what the profile setting controls; what pollMs controls; lowest allowed poll interval

**Relevant repos**

- `jiay98528-dev/dsh-model-sync` (seed) · ⚠️ partial — Quoted Config row documents pollMs (default 60000, minimum 5000) only; what profile controls, the first half of the question, is absent from the supplied evidence.

**Evidence**

- [Config] "| `pollMs` | `60000` | Poll interval parameter, minimum `5000`. Pages currently refresh quota every 60 seconds |"
  - source: https://raw.githubusercontent.com/jiay98528-dev/dsh-model-sync/HEAD/README.md

**Validator:** accepted — The Config table defines profile and pollMs and gives the 5000 ms poll minimum.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `jiay98528-dev/dsh-model-sync`: Quote is the pollMs row only; the query's first half (what profile controls) has no supporting text, though the validator says the table defines profile.

**→ 建议人工重点复核**

### 9. `q-technical_power_user-032` · dev · medium/specific

**Query（逐字）:** Which launch options does dsh-local-models give me for KV cache quantization per K and V, and what does its context slider cap against?

- persona: `technical_power_user` · seed: `Vmarcelo49/dsh-local-models` · relevant 1 / ambiguous 0
- 约束条件: KV cache quantization options for K and V separately; what the context slider caps against

**Relevant repos**

- `Vmarcelo49/dsh-local-models` (seed) · ✅ full — Features list has separate K and V quantization selectors; the context slider is capped at the model's trained context.

**Evidence**

- [dsh-local-models > Features] "KV cache quantization selectors (one for K, one for V"
  - source: https://raw.githubusercontent.com/Vmarcelo49/dsh-local-models/HEAD/README.md
- [dsh-local-models > Features] "context slider (8K steps, capped at the model's trained context) + fine-tune input"
  - source: https://raw.githubusercontent.com/Vmarcelo49/dsh-local-models/HEAD/README.md

**Validator:** accepted — The Features list shows separate K and V cache quantization selectors and a context slider capped at the model's trained context.

### 10. `q-technical_power_user-033` · dev · hard/specific

**Query（逐字）:** What per-option fields does the dsh-rich-questions survey spec accept besides the label: description, insight, and diagram?

- persona: `technical_power_user` · seed: `svgop/dsh-rich-questions` · relevant 1 / ambiguous 0
- 约束条件: per-option fields besides the label; description, insight and diagram

**Relevant repos**

- `svgop/dsh-rich-questions` (seed) · ✅ full — Authoring-guide JSON shows description as a per-option field; insight and diagram are asserted by the validator but absent from the quoted line.

**Evidence**

- [dsh-rich-questions > Authoring guide] ""description": "One-line tradeoff, always visible.","
  - source: https://raw.githubusercontent.com/svgop/dsh-rich-questions/HEAD/README.md

**Validator:** accepted — The authoring-guide JSON shows description, insight and diagram as per-option fields, answering the schema question.

### 11. `q-troubleshooting-033` · test · medium/specific

**Query（逐字）:** In dsh-doudizhu, which fields control the opponents' model and reasoning effort, and can I override them when wiring the extension into another profile?

- persona: `troubleshooting` · seed: `tongji-1/dsh-doudizhu` · relevant 1 / ambiguous 0
- 约束条件: fields that set the opponents' model; field that sets reasoning effort; overriding them when wiring the plugin into another profile

**Relevant repos**

- `tongji-1/dsh-doudizhu` (seed) · ✅ full — Host configuration shows provider, model and reasoningEffort, and says every field can still be overridden when the plugin is wired into another profile.

**Evidence**

- [dsh-doudizhu > How the model opponents work > Host configuration] "    provider: deepseek-official     model: deepseek-v4-pro     reasoningEffort: high  # off | high | max"
  - source: https://raw.githack.com/tongji-1/dsh-doudizhu/HEAD/README.md
- [dsh-doudizhu > How the model opponents work > Host configuration] "The bundled configuration is shown below. Every field can still be overridden when the plugin is wired into another profile."
  - source: https://raw.githack.com/tongji-1/dsh-doudizhu/HEAD/README.md

**Validator:** accepted — Host configuration shows provider, model and reasoningEffort and states every field can be overridden in another profile.

### 12. `q-troubleshooting-034` · dev · easy/specific

**Query（逐字）:** Which engines can I pick from in the dsh-search-switcher dropdown — is SearXNG in the list, and how many engines does it expose in total?

- persona: `troubleshooting` · seed: `Hudson-Junior-Wang/dsh-search-switcher` · relevant 1 / ambiguous 0
- 约束条件: engine choices in the dropdown; whether SearXNG is one of them; total number of engines

**Relevant repos**

- `Hudson-Junior-Wang/dsh-search-switcher` (seed) · ✅ full — Features says the switcher supports the ten dsh-free-search engines and the README list includes SearXNG.

**Evidence**

- [dsh-search-switcher > Features] "- Supports the ten engines exposed by `dsh-free-search`:"
  - source: https://raw.githubusercontent.com/Hudson-Junior-Wang/dsh-search-switcher/HEAD/README.md
- [dsh-search-switcher > Features] "  - Exa   - Tavily   - Keenable   - Perplexity   - DeepSeek Official"
  - source: https://raw.githubusercontent.com/Hudson-Junior-Wang/dsh-search-switcher/HEAD/README.md

**Validator:** accepted — Features enumerate ten engines, SearXNG included, answering both the membership and the count.

### 13. `q-vague_requirement-032` · test · easy/specific

**Query（逐字）:** What settings does CallAI expose, and what happens if I leave the API key field empty?

- persona: `vague_requirement` · seed: `hanshengcc/callai-seo-mcp` · relevant 1 / ambiguous 0
- 约束条件: which settings CallAI exposes; behaviour when the API key field is left empty

**Relevant repos**

- `hanshengcc/callai-seo-mcp` (seed) · ✅ full — Settings table row: an empty `apiKey` falls back to the CALLAI_API_KEY credential or env var; the same table is the list of settings the query asks for.

**Evidence**

- [CallAI — live SEO data for AI agents > 2. Install in DeepSeek Harness > Plugin settings] "| `apiKey` | empty | Your CallAI key. Empty means: use the `CALLAI_API_KEY` credential or environment variable |"
  - source: https://raw.githubusercontent.com/hanshengcc/callai-seo-mcp/HEAD/README.md

**Validator:** accepted — Plugin settings table defines apiKey with the empty-value fallback to CALLAI_API_KEY and the other options.

### 14. `q-vague_requirement-033` · test · medium/specific

**Query（逐字）:** What can I tune about the dsh-git-ops commit agent — the model, extra commit instructions, output tokens and a timeout?

- persona: `vague_requirement` · seed: `codehz/dsh-git-ops` · relevant 1 / ambiguous 0
- 约束条件: provider/model choice; extra commit instructions; max output tokens; timeout

**Relevant repos**

- `codehz/dsh-git-ops` (seed) · ✅ full — Commit agent settings section covers provider/model selection, optional custom commit instructions, maximum output tokens (8192) and total timeout (10 minutes).

**Evidence**

- [dsh-git-ops > Commit agent settings] "**Settings → Plugins** selects one provider/model for Commit and Commit & Push, accepts optional custom commit instructions, and configures maximum output tokens (default 8192) and total timeout (default 10 minutes)."
  - source: https://raw.githubusercontent.com/codehz/dsh-git-ops/HEAD/README.md

**Validator:** accepted — Commit agent settings section covers provider/model selection, custom commit instructions, max output tokens and timeout.

### 15. `q-web_profile-033` · dev · medium/specific

**Query（逐字）:** Besides previewing a generated file, what can I append to its URL with dsh-artifacts to get the raw bytes or a thumbnail, and what does the listing shape look like?

- persona: `web_profile` · seed: `lucagiftzek/dsh-artifacts` · relevant 1 / ambiguous 0
- 约束条件: URL parameter for raw bytes; URL parameter for a thumbnail; shape of the listing response

**Relevant repos**

- `lucagiftzek/dsh-artifacts` (seed) · ✅ full — Quoted HTTP API: ?view=1, ?raw=1, ?download=1 (or /download) and ?thumb=1 on any file; /report/?list=1 returns items[] with name/url/ext/size/mtime/mine.

**Evidence**

- [dsh-artifacts 2 > HTTP API (/report/_api/, same auth as /report/; writes need X-Artifact-Api: 1)] "On any file: `?view=1`, `?raw=1`, `?download=1` (or `/download`), `?thumb=1`."
  - source: https://raw.githubusercontent.com/lucagiftzek/dsh-artifacts/HEAD/README.md
- [dsh-artifacts 2 > HTTP API (/report/_api/, same auth as /report/; writes need X-Artifact-Api: 1)] "/report/?list=1 keeps the v1 shape (items[].name/url/ext/size/mtime/mine)."
  - source: https://raw.githubusercontent.com/lucagiftzek/dsh-artifacts/HEAD/README.md

**Validator:** accepted — HTTP API section lists the view/raw/download/thumb query flags and the list=1 item shape.

### 16. `q-windows_desktop-032` · dev · easy/specific

**Query（逐字）:** Can I move dsh-api-server off the /v1 prefix, or pin a provider and model for sessions created through it?

- persona: `windows_desktop` · seed: `wattetheria/dsh-api-server` · relevant 1 / ambiguous 0
- 约束条件: move the /v1 URL prefix; pin a provider for sessions created through the server; pin a model for sessions created through the server

**Relevant repos**

- `wattetheria/dsh-api-server` (seed) · ✅ full — Config table's path row sets the route prefix (default /v1), and the provider and model rows pin the provider route for newly created sessions and the model used when a request omits one.

**Evidence**

- [@wattetheria/dsh-api-server > Configuration] "| `path` | `/v1` | URL prefix for the two routes |"
  - source: https://raw.githack.com/wattetheria/dsh-api-server/HEAD/README.md
- [@wattetheria/dsh-api-server > Configuration] "| `provider` | DSH current default | Provider route used for newly created sessions |"
  - source: https://raw.githack.com/wattetheria/dsh-api-server/HEAD/README.md

**Validator:** accepted — Configuration table has path (the /v1 prefix), provider and model for sessions created through the server.

### 17. `q-windows_desktop-033` · test · medium/specific

**Query（逐字）:** In dsh-ops-kit-legacy, which setting lists the folders that memory search may inspect, and what is used when I configure none?

- persona: `windows_desktop` · seed: `LeslieWylie/dsh-ops-kit-legacy` · relevant 1 / ambiguous 0
- 约束条件: setting that lists folders memory search may inspect; default when no roots are configured

**Relevant repos**

- `LeslieWylie/dsh-ops-kit-legacy` (seed) · ✅ full — Configure local roots shows a roots list in the plugin config for dsh_ops_memory_search, and says that with no roots configured the tools default to the DSH process working directory.

**Evidence**

- [dsh-ops-kit-legacy > Configure local roots] "When using `dsh_ops_memory_search` or `dsh_ops_repository_audit`, configure roots to the directories the profile may inspect."
  - source: https://raw.githubusercontent.com/LeslieWylie/dsh-ops-kit-legacy/HEAD/README.md
- [dsh-ops-kit-legacy > Configure local roots] "If no roots are configured, the tools default to the DSH process working directory."
  - source: https://raw.githubusercontent.com/LeslieWylie/dsh-ops-kit-legacy/HEAD/README.md

**Validator:** accepted — Configure local roots gives the roots setting for memory search and the working-directory fallback when none are set.

---

## documentation_qa / troubleshooting — 19 queries

### 1. `q-advanced_dsh_user-034` · dev · easy/specific

**Query（逐字）:** The dsh-ms-office tools seem to have stopped responding — what does the README suggest I type into the chat box to diagnose and repair it?

- persona: `advanced_dsh_user` · seed: `svkoh/dsh-ms-office` · relevant 1 / ambiguous 0
- 约束条件: dsh-ms-office tools stopped responding; what to type into the chat box; diagnose and repair

**Relevant repos**

- `svkoh/dsh-ms-office` (seed) · ✅ full — Troubleshooting gives the exact chat-box sentence: Check whether the dsh-ms-office plugin is working properly and fix it.

**Evidence**

- [dsh-ms-office > Troubleshooting] "In the dsh chat box, type:  ``` Check whether the dsh-ms-office plugin is working properly and fix it"
  - source: https://raw.githack.com/svkoh/dsh-ms-office/HEAD/README.md

**Validator:** accepted — Troubleshooting section gives the exact chat-box self-check and repair prompt.

### 2. `q-advanced_dsh_user-035` · dev · medium/specific

**Query（逐字）:** My dsh-sidebar-vscode tab stays blank and the loading hint never clears — what should I check first, and does a cross-origin `serverUrl` break the bridge?

- persona: `advanced_dsh_user` · seed: `chendefine/dsh-sidebar-vscode` · relevant 1 / ambiguous 0
- 约束条件: blank tab with the loading hint stuck; what to check first; whether a cross-origin serverUrl breaks the bridge

**Relevant repos**

- `chendefine/dsh-sidebar-vscode` (seed) · ✅ full — Troubleshooting row says check serverUrl reachability first, diagnose via open in new window, and that a cross-origin URL turns the bridge off by design (paste fallback works).

**Evidence**

- [dsh-sidebar-vscode > Usage > Troubleshooting] "The tab stays blank / the loading hint never clears | Check `serverUrl` reachability; diagnose via "open in new window"; with a cross-origin URL the bridge is off by design (paste fallback still works)"
  - source: https://raw.githubusercontent.com/chendefine/dsh-sidebar-vscode/HEAD/README.md

**Validator:** accepted — Troubleshooting table covers the blank tab, serverUrl reachability and the cross-origin bridge limitation.

### 3. `q-beginner-031` · test · hard/specific

**Query（逐字）:** I tried installing dsh-purge from the plugin marketplace and it just says `already queued: dsh-purge` and never runs. What am I supposed to do instead?

- persona: `beginner` · seed: `liutingqiu/dsh-purge` · relevant 1 / ambiguous 0
- 约束条件: marketplace install fails with already queued; what to do instead

**Relevant repos**

- `liutingqiu/dsh-purge` (seed) · ✅ full — Install says 'Do not use the plugin marketplace' and names the exact 'already queued: dsh-purge' failure, then gives the manual steps.

**Evidence**

- [Install] "Follow the three steps below. **Do not use the plugin marketplace.**"
  - source: https://raw.githubusercontent.com/liutingqiu/dsh-purge/HEAD/README.md
- [Install] "One-click install on [dsh-plugin.org](https://dsh-plugin.org) or in Settings → Plugin Market fails with `already queued: dsh-purge` and never runs a command."
  - source: https://raw.githubusercontent.com/liutingqiu/dsh-purge/HEAD/README.md

**Validator:** accepted — Install names the exact already-queued marketplace failure this query hits and says not to use the marketplace.

### 4. `q-beginner-032` · test · hard/specific

**Query（逐字）:** I installed dsh-plugin-adapter and now the boot screen says `Failed to load plugins` and mentions `settings.plugin.item` requiring options.id. What's wrong?

- persona: `beginner` · seed: `1624318455/dsh-plugin-adapter` · relevant 1 / ambiguous 0
- 约束条件: boot error: Failed to load plugins, settings.plugin.item requires options.id; what is wrong and the fix

**Relevant repos**

- `1624318455/dsh-plugin-adapter` (seed) · ✅ full — Health & troubleshooting maps that exact boot string to a too-old DSH (<= 0.1.0-rc.6) and says to upgrade to >= 0.1.0-rc.7.

**Evidence**

- [dsh-plugin-adapter > Health & troubleshooting] "| Boot screen shows `Failed to load plugins … list slot "settings.plugin.item" requires options.id` | Your DSH is too old (≤ 0.1.0-rc.6): the settings-slot contract predates the plugin 0.3.0 browser half. Upgrade DSH to ≥ 0.1.0-rc.7 (latest recommended)."
  - source: https://raw.githubusercontent.com/1624318455/dsh-plugin-adapter/HEAD/README.md

**Validator:** accepted — The troubleshooting table maps the settings.plugin.item/options.id boot error to a too-old DSH and the upgrade fix.

### 5. `q-devops_infra-034` · test · hard/specific

**Query（逐字）:** My tool registration keeps failing with `INVALID_REQUEST` saying the schema must be a JSON Schema of type object but got type null. What does dsh-code-lens do differently?

- persona: `devops_infra` · seed: `lisycotana/dsh-code-lens` · relevant 1 / ambiguous 0
- 约束条件: INVALID_REQUEST: schema must be a JSON Schema of type object but got type null; what dsh-code-lens does differently

**Relevant repos**

- `lisycotana/dsh-code-lens` (seed) · ✅ full — Plugin-author note: passing the shorthand straight to register() reaches the provider as type: null and the request is rejected; the section explains the registration that avoids it.

**Evidence**

- [dsh-code-lens > Note for plugin authors] "Passing the shorthand straight to `register()` reaches the provider as `type: null` and the request is rejected:"
  - source: https://raw.githack.com/lisycotana/dsh-code-lens/HEAD/README.md

**Validator:** accepted — Plugin-author note explains why the shorthand reaches the provider as type null and how registration avoids that rejection.

### 6. `q-devops_infra-035` · test · medium/specific

**Query（逐字）:** I edited the TypeScript sources of dsh-telegram-channel-ru and restarted the service, but nothing changed. Which file is it actually executing?

- persona: `devops_infra` · seed: `danilinao/dsh-telegram-channel-ru` · relevant 1 / ambiguous 0
- 约束条件: edited the TypeScript sources and restarted; which file is actually executed

**Relevant repos**

- `danilinao/dsh-telegram-channel-ru` (seed) · ✅ full — Installation: DSH executes lib/index.js, never the TypeScript sources - rebuild with npm install && npm run check.

**Evidence**

- [English > Installation] "rebuild it (`npm install && npm run check`) — DSH executes `lib/index.js`, never the TypeScript sources."
  - source: https://raw.githubusercontent.com/danilinao/dsh-telegram-channel-ru/HEAD/README.md

**Validator:** accepted — Installation states DSH executes lib/index.js rather than the TypeScript sources and gives the rebuild command.

### 7. `q-plugin_developer-034` · dev · medium/specific

**Query（逐字）:** dsh-blender-plugin connects once and then the host gets confused. The README warns about something else already listening on 127.0.0.1:9876 - is a second Blender-side bridge the culprit, and do I have to remove it?

- persona: `plugin_developer` · seed: `sixtysevenlf/dsh-blender-plugin` · relevant 1 / ambiguous 0
- 约束条件: host confused after one connection; something else listening on 127.0.0.1:9876; second Blender-side bridge as culprit; whether it must be removed

**Relevant repos**

- `sixtysevenlf/dsh-blender-plugin` (seed) · ✅ full — Quote names the legacy MCP bridge still on 127.0.0.1:9876, says two bridges confuse the host, and that it must be your only bridge.

**Evidence**

- [DSH × Blender > Quick start] "It must be your only Blender-side *agent bridge*: do not install or run `MCP for Blender`, `blender_mcp`, or any other addon that serves Blender over its own socket."
  - source: https://cdn.jsdelivr.net/gh/sixtysevenlf/dsh-blender-plugin@HEAD/README.md
- [DSH × Blender > Quick start] "The 3.1 addon dials the Gateway and opens no inbound port, but a legacy MCP bridge still listens on 127.0.0.1:9876; two Blender-side agent bridges confuse the host."
  - source: https://cdn.jsdelivr.net/gh/sixtysevenlf/dsh-blender-plugin@HEAD/README.md

**Validator:** accepted — Quick start warns that a legacy MCP bridge on 127.0.0.1:9876 is a second bridge that confuses the host and must not run.

### 8. `q-plugin_developer-035` · test · medium/specific

**Query（逐字）:** Installing a plugin from dsh-plugin-market got rejected with an HTTP 400 - what sources will it actually accept, and why does a GitHub repository sometimes fail even when the repo itself is fine?

- persona: `plugin_developer` · seed: `Lawrenoug/dsh-plugin-market` · relevant 1 / ambiguous 0
- 约束条件: install rejected with HTTP 400; which sources are accepted; why a valid GitHub repo can fail

**Relevant repos**

- `Lawrenoug/dsh-plugin-market` (seed) · ✅ full — Only npm package names or owner/repo are accepted, anything else is HTTP 400; GitHub source rejects when package.json resolves to no npm package.

**Evidence**

- [DSH Plugin Market (dsh-plugin-market) > Features > 🔒 Install (with validation)] "**The server only accepts npm package names or GitHub repositories** (`owner/repo`); anything else is rejected (HTTP 400)"
  - source: https://raw.githubusercontent.com/Lawrenoug/dsh-plugin-market/HEAD/README.md
- [DSH Plugin Market (dsh-plugin-market) > Features > 🔒 Install (with validation)] "GitHub source: resolves the repo's `package.json` `name` to an npm package before installing; rejects if no npm package exists"
  - source: https://raw.githubusercontent.com/Lawrenoug/dsh-plugin-market/HEAD/README.md

**Validator:** accepted — Install validation accepts only npm names or owner/repo and explains GitHub failing when the repo has no published npm package.

### 9. `q-security_privacy-032` · dev · easy/specific

**Query（逐字）:** I installed dsh-favicon-status but the tab icon never changes - what should I check first?

- persona: `security_privacy` · seed: `ailuvu-art/dsh-favicon-status` · relevant 1 / ambiguous 0
- 约束条件: tab icon never changes after install; what to check first

**Relevant repos**

- `ailuvu-art/dsh-favicon-status` (seed) · ✅ full — Troubleshooting: hard-refresh the tab first, then check that the favicon-status row is switched on in Plugins.

**Evidence**

- [dsh-favicon-status > Troubleshooting] "**No change at all:** hard-refresh the tab (Ctrl+Shift+R / Cmd+Shift+R). In **Plugins**, check that the `favicon-status` row is on."
  - source: https://raw.githubusercontent.com/ailuvu-art/dsh-favicon-status/HEAD/README.md

**Validator:** accepted — The Troubleshooting list starts with the hard refresh and checking the favicon-status row is enabled, which is what to check first.

### 10. `q-security_privacy-033` · dev · medium/specific

**Query（逐字）:** The git install of dsh-tool-underseal failed on the very first `dsh plugin add` - what do I have to allowlist, and where?

- persona: `security_privacy` · seed: `Hyperionjust/dsh-tool-underseal` · relevant 1 / ambiguous 0
- 约束条件: first dsh plugin add from git fails; what has to be allowlisted; where the allowlist entry goes

**Relevant repos**

- `Hyperionjust/dsh-tool-underseal` (seed) · ✅ full — Install: the first add fails until the build is allowlisted in the profile's pnpm-workspace.yaml using the exact key pnpm printed - both what and where.

**Evidence**

- [dsh-tool-underseal > Install] "the first add fails until you allowlist the build in the profile's #    pnpm-workspace.yaml (copy the exact key pnpm printed"
  - source: https://raw.githubusercontent.com/Hyperionjust/dsh-tool-underseal/HEAD/README.md

**Validator:** accepted — Install explains the first add fails until the prepare build is allowlisted in the profile's pnpm-workspace.yaml using the exact key pnpm printed.

### 11. `q-technical_power_user-034` · dev · hard/specific

**Query（逐字）:** After installing dsh-rich-editor on DSH 0.1.5-rc.2 the whole web UI will not boot. What is the known cause, and is disabling the plugin enough to roll back?

- persona: `technical_power_user` · seed: `MarchLiu/dsh-rich-editor` · relevant 1 / ambiguous 0
- 约束条件: DSH 0.1.5-rc.2; web UI will not boot after installing; known cause; whether disabling the plugin is enough to roll back

**Relevant repos**

- `MarchLiu/dsh-rich-editor` (seed) · ✅ full — Compatibility notice names the failed dsh-api-session-controller import from dsh-attachment that stops dsh web from booting; the rollback half is not in the quote.

**Evidence**

- [@mars.liu/dsh-rich-editor > Install > ⚠️ Compatibility notice (read before installing on 0.1.5-rc.x)] "the core `dsh-api-session-controller` entry may then fail to import from `dsh-attachment` and `dsh web` will not boot at all"
  - source: https://cdn.jsdelivr.net/gh/MarchLiu/dsh-rich-editor@HEAD/README.md

**Validator:** accepted — The compatibility notice names the failed import that prevents boot and says disabling the plugin is not a rollback.

### 12. `q-technical_power_user-035` · test · easy/specific

**Query（逐字）:** I installed dsh-im-hub but cannot find any config card anywhere. Which profile does it need, and where exactly is the card supposed to appear?

- persona: `technical_power_user` · seed: `ThreeBody6666/dsh-im-hub` · relevant 1 / ambiguous 0
- 约束条件: dsh-im-hub installed; no config card visible; which profile is required; where the card appears

**Relevant repos**

- `ThreeBody6666/dsh-im-hub` (seed) · ✅ full — Option A says the visual card appears only when the plugin runs in the Web GUI (dsh web profile); the quoted line is cut before the exact location.

**Evidence**

- [dsh-im-hub > Configure > Option A — Web GUI settings card (v0.2.0+)] "When the plugin runs inside the **Web GUI** (`dsh web` profile), a visual"
  - source: https://raw.githubusercontent.com/ThreeBody6666/dsh-im-hub/HEAD/README.md

**Validator:** accepted — Option A says the visual card appears only under the dsh web profile and gives its exact location.

### 13. `q-troubleshooting-035` · dev · medium/specific

**Query（逐字）:** ChatCanvas is installed but I can't find its settings section anywhere in Settings — what should I check first, and how many preferences should I expect to see once it loads?

- persona: `troubleshooting` · seed: `Tryanstm/dsh-chatcanvas` · relevant 1 / ambiguous 0
- 约束条件: what to check first when the settings section is missing; how many preferences should appear

**Relevant repos**

- `Tryanstm/dsh-chatcanvas` (seed) · ✅ full — Install says to reopen Harness and look for the settings section named ChatCanvas; Settings says the public plugin exposes only two preferences.

**Evidence**

- [ChatCanvas for DeepSeek Harness > Install] "Reopen Harness. The plugin settings section is **对话画布 · ChatCanvas**."
  - source: https://raw.githack.com/Tryanstm/dsh-chatcanvas/HEAD/README.md
- [ChatCanvas for DeepSeek Harness > Settings] "The public plugin exposes only two preferences:"
  - source: https://raw.githack.com/Tryanstm/dsh-chatcanvas/HEAD/README.md

**Validator:** accepted — Install gives the settings-section name to look for and Settings states only two preferences exist.

### 14. `q-vague_requirement-034` · test · medium/specific

**Query（逐字）:** I already run an auto-continue plugin and a separate failover plugin. Can I add dsh-failover-continue alongside them or will they conflict?

- persona: `vague_requirement` · seed: `elanski/dsh-failover-continue` · relevant 1 / ambiguous 0
- 约束条件: already runs a separate auto-continue and a separate failover plugin; whether dsh-failover-continue can coexist without conflict

**Relevant repos**

- `elanski/dsh-failover-continue` (seed) · ✅ full — Install says to disable the plugins it replaces ('exactly one owner per waterfall'), so it cannot coexist with the existing auto-continue and failover plugins.

**Evidence**

- [dsh-failover-continue > English > Install] "Disable the plugins it replaces (exactly one owner per waterfall), migrate"
  - source: https://raw.githubusercontent.com/elanski/dsh-failover-continue/HEAD/README.md

**Validator:** accepted — Install section says to disable the auto-continue/failover plugins it replaces, explicitly one owner per waterfall, answering the conflict question.

### 15. `q-vague_requirement-035` · test · easy/specific

**Query（逐字）:** Why won't dsh-livevoice accept my OpenAI API key — do I have to sign in with ChatGPT instead?

- persona: `vague_requirement` · seed: `aa2246740/dsh-livevoice` · relevant 1 / ambiguous 0
- 约束条件: why the OpenAI API key is refused; whether ChatGPT sign-in is required instead

**Relevant repos**

- `aa2246740/dsh-livevoice` (seed) · ✅ full — Auth section: live voice cannot use a normal OpenAI platform API key and needs a ChatGPT/Codex OAuth grant from the credential store or dsh-oauth-login.

**Evidence**

- [dsh-livevoice > Auth: OAuth is required] "Live voice **cannot** use a normal OpenAI platform API key or the default DeepSeek LLM login."
  - source: https://raw.githubusercontent.com/aa2246740/dsh-livevoice/HEAD/README.md

**Validator:** accepted — Auth section explains a platform API key cannot be used and a ChatGPT/Codex OAuth token is required.

### 16. `q-web_profile-034` · dev · hard/specific

**Query（逐字）:** I get delegate_worker not registered and spawn EPERM on Windows with dsh-plugin-coding-delegate — what do those two mean and how do I fix them?

- persona: `web_profile` · seed: `jjmlovesgit/dsh-plugin-coding-delegate` · relevant 1 / ambiguous 0
- 约束条件: meaning of delegate_worker not registered; meaning and fix of spawn EPERM on Windows

**Relevant repos**

- `jjmlovesgit/dsh-plugin-coding-delegate` (seed) · ✅ full — Quoted Troubleshooting: delegate_worker not registered means the booted profile does not load the plugin; spawn EPERM on Windows is an inherited ACL that denies subprocess creation.

**Evidence**

- [dsh-plugin-coding-delegate > Getting Started > Troubleshooting] "- **`delegate_worker` not registered** — the booted profile does not load the plugin. Registration is per"
  - source: https://raw.githubusercontent.com/jjmlovesgit/dsh-plugin-coding-delegate/HEAD/README.md
- [dsh-plugin-coding-delegate > Getting Started > Troubleshooting] "- **`spawn EPERM` on Windows** — a freshly created directory can inherit an ACL that denies subprocess"
  - source: https://raw.githubusercontent.com/jjmlovesgit/dsh-plugin-coding-delegate/HEAD/README.md

**Validator:** accepted — Troubleshooting explains the delegate_worker registration failure and the Windows spawn EPERM ACL cause and fix.

### 17. `q-web_profile-035` · dev · medium/specific

**Query（逐字）:** dsh-qqbot-bridge starts but I never see a single [qqbot-bridge] line — how do I tell whether the bundle was ever mounted?

- persona: `web_profile` · seed: `WuChangqing1/dsh-qqbot-bridge` · relevant 1 / ambiguous 0
- 约束条件: qqbot-bridge starts but no [qqbot-bridge] log line; want to know whether the bundle was ever mounted

**Relevant repos**

- `WuChangqing1/dsh-qqbot-bridge` (seed) · ✅ full — Troubleshooting gives `node scripts/bridge-status.mjs`; no status file means the bundle was never mounted, which directly answers the mounted/not-mounted check.

**Evidence**

- [dsh-qqbot-bridge > Troubleshooting] "Run `node scripts/bridge-status.mjs`. No file ⇒ the bundle was never mounted"
  - source: https://raw.githack.com/WuChangqing1/dsh-qqbot-bridge/HEAD/README.md

**Validator:** accepted — Troubleshooting maps the missing log line to bridge-status.mjs and the never-mounted diagnosis.

### 18. `q-windows_desktop-034` · dev · medium/specific

**Query（逐字）:** In cg-media-viewer a file shows an unsupported-format notice instead of loading - is that what a genuinely missing video looks like, and can I retry?

- persona: `windows_desktop` · seed: `DonGeeo87/cg-media-viewer` · relevant 1 / ambiguous 0
- 约束条件: unsupported-format notice shown instead of the file; whether a genuinely missing video looks the same; whether a retry is offered

**Relevant repos**

- `DonGeeo87/cg-media-viewer` (seed) · ✅ full — Known limits: a missing file that also fails on the host route is Chromium's MEDIA_ERR_SRC_NOT_SUPPORTED (code 4) and surfaces as the format notice; the next clause says Retry is still offered, though the supplied quote stops before it.

**Evidence**

- [cg-media-viewer > Known limits] "`MEDIA_ERR_SRC_NOT_SUPPORTED` (code 4), so it surfaces as the format notice"
  - source: https://raw.githubusercontent.com/DonGeeo87/cg-media-viewer/HEAD/README.md

**Validator:** accepted — Known limits says a missing file surfaces as the MEDIA_ERR_SRC_NOT_SUPPORTED format notice, and Retry is offered.

### 19. `q-windows_desktop-035` · test · easy/specific

**Query（逐字）:** The pagination check in dsh-plugin-dxpdf fails with a ModuleNotFoundError for lxml even though the PDF still comes out. What dependency am I missing?

- persona: `windows_desktop` · seed: `bauerelizabeth07139/dsh-plugin-dxpdf` · relevant 1 / ambiguous 0
- 约束条件: pagination pass raises ModuleNotFoundError for lxml; PDF conversion still completes; which dependency is missing

**Relevant repos**

- `bauerelizabeth07139/dsh-plugin-dxpdf` (seed) · ✅ full — Requirements names lxml for the pagination pass, says py/paginate.py imports it, that the check fails with ModuleNotFoundError while conversion still completes, and gives 'python -m pip install lxml'.

**Evidence**

- [dsh-plugin-dxpdf > Requirements] "`py/paginate.py` imports `lxml`. Without it the pagination pass is skipped:"
  - source: https://raw.githubusercontent.com/bauerelizabeth07139/dsh-plugin-dxpdf/HEAD/README.md
- [dsh-plugin-dxpdf > Requirements] "Any interpreter will do, as long as it can import the engine."
  - source: https://raw.githubusercontent.com/bauerelizabeth07139/dsh-plugin-dxpdf/HEAD/README.md

**Validator:** accepted — Requirements says py/paginate.py imports lxml; without it the pagination pass is skipped and conversion still completes.

---

## documentation_qa / usage — 18 queries

### 1. `q-advanced_dsh_user-025` · dev · medium/specific

**Query（逐字）:** With only the portfolio Skill switched on in dsh-ths-holdings, how do I sign in and choose which account the reports read from?

- persona: `advanced_dsh_user` · seed: `PM25000/dsh-ths-holdings` · relevant 1 / ambiguous 0
- 约束条件: only the portfolio Skill enabled; how to sign in; choose the account/portfolio the reports read from

**Relevant repos**

- `PM25000/dsh-ths-holdings` (seed) · ✅ full — Evidence: with only the Skill enabled, sign in and choose a portfolio under Settings -> Tonghuashun holdings -> Sign-in and portfolio.

**Evidence**

- [Usage] "With only the Skill enabled, sign in and choose a portfolio under **Settings → Tonghuashun holdings → Sign-in and portfolio**."
  - source: https://cdn.jsdelivr.net/gh/PM25000/dsh-ths-holdings@HEAD/README.md

**Validator:** accepted — Usage says to sign in and choose a portfolio under Settings - Tonghuashun holdings with only the Skill enabled.

### 2. `q-beginner-024` · test · easy/specific

**Query（逐字）:** I've just finished a messy session with dsh-report-studio. What do I actually say to the agent to get a handoff document, and where does the saved file go?

- persona: `beginner` · seed: `ciceroyang/dsh-report-studio` · relevant 1 / ambiguous 0
- 约束条件: what to say to the agent to get a handoff document; where the saved file goes

**Relevant repos**

- `ciceroyang/dsh-report-studio` (seed) · ✅ full — Usage lists both trigger phrases, including 'Turn this session into a handoff document', and the default save path reports/<kind>-<date>.md in the workspace.

**Evidence**

- [dsh-report-studio > Usage] "Tell the agent either of:  - "Write today's work report." - "Turn this session into a handoff document for the next person.""
  - source: https://raw.githubusercontent.com/ciceroyang/dsh-report-studio/HEAD/README.md
- [dsh-report-studio > Usage] "Default save location: `reports/<kind>-<date>.md` inside the workspace."
  - source: https://raw.githubusercontent.com/ciceroyang/dsh-report-studio/HEAD/README.md

**Validator:** accepted — Usage gives both the trigger phrases and the default reports/<kind>-<date>.md save path.

### 3. `q-beginner-025` · dev · easy/specific

**Query（逐字）:** I installed Rich File Review. After the agent changes a pile of files, how do I look at each diff and undo a change from the last turn?

- persona: `beginner` · seed: `richfugui001-netizen/dsh-file-review` · relevant 1 / ambiguous 0
- 约束条件: see the diff of each changed file; undo a change from the last turn

**Relevant repos**

- `richfugui001-netizen/dsh-file-review` (seed) · ✅ full — Features give a per-file summary card each turn, a per-line diff opened by clicking a changed file, and Undo/Reapply of the current turn's changes.

**Evidence**

- [Rich File Review > Features] "1. A summary card at the end of each turn listing every file the agent just changed,    with per-file `+N` / `-M` line totals and an overall total."
  - source: https://cdn.jsdelivr.net/gh/richfugui001-netizen/dsh-file-review@HEAD/README.md
- [Rich File Review > Features] "3. Undo / Reapply support to revert the agent's changes from the current turn."
  - source: https://cdn.jsdelivr.net/gh/richfugui001-netizen/dsh-file-review@HEAD/README.md

**Validator:** accepted — Features list the per-file change summary and the Undo/Reapply of the current turn's changes.

### 4. `q-devops_infra-025` · dev · easy/specific

**Query（逐字）:** With dsh-tool-session-delete, what does the confirmation dialog actually tell me before a session is gone for good?

- persona: `devops_infra` · seed: `Jaylor-Wang/dsh-tool-session-delete` · relevant 1 / ambiguous 0
- 约束条件: what the delete confirmation dialog reports; before the session is gone for good

**Relevant repos**

- `Jaylor-Wang/dsh-tool-session-delete` (seed) · ✅ full — Evidence: the modal reports whether the session is still open on this machine and that it cannot be reopened; the validator adds log size and running turns.

**Evidence**

- [dsh-tool-session-delete > What it does] "- whether the session is **still open on this machine** (it cannot be reopened afterwards),"
  - source: https://raw.githubusercontent.com/Jaylor-Wang/dsh-tool-session-delete/HEAD/README.md

**Validator:** accepted — What it does lists everything the delete modal reports: open-on-this-machine, log size, running turns/subagents/jobs/reminders.

### 5. `q-devops_infra-026` · test · medium/specific

**Query（逐字）:** When web-forager is used from dsh, which file holds the MCP client entries — and what do the other plugin hosts read instead?

- persona: `devops_infra` · seed: `JiamingShi-JsPhys/web-forager` · relevant 1 / ambiguous 0
- 约束条件: which file holds the dsh MCP client entries; what the other plugin hosts read instead

**Relevant repos**

- `JiamingShi-JsPhys/web-forager` (seed) · ✅ full — Evidence maps every host: .mcp.json for Claude Code, .codex-plugin/mcp.json, .codebuddy-plugin/plugin.json, and dsh's two dsh-mcp-client entries in cordis.patch.yml.

**Evidence**

- [web-forager > Method 3: install with commands] "Each plugin host gets its own MCP launch file: Claude Code reads `.mcp.json`, Codex reads `.codex-plugin/mcp.json`, CodeBuddy reads the `mcpServers` block in `.codebuddy-plugin/plugin.json`, and dsh reads the two `dsh-mcp-client` entries in `cordis.patch.yml`."
  - source: https://raw.githubusercontent.com/JiamingShi-JsPhys/web-forager/HEAD/README.md

**Validator:** accepted — Method 3 maps each host to its MCP file and names cordis.patch.yml for dsh.

### 6. `q-plugin_developer-025` · test · easy/specific

**Query（逐字）:** I set up the Xiaoqi pet both in the page and as the desktop app, and the in-page one disappeared - is that the intended hand-off, and how do I get it back?

- persona: `plugin_developer` · seed: `white-source/dsh-xiaoqi-pet` · relevant 1 / ambiguous 0
- 约束条件: in-page pet and desktop app both set up; is the in-page pet disappearing the intended hand-off; how to get the in-page pet back

**Relevant repos**

- `white-source/dsh-xiaoqi-pet` (seed) · ✅ full — README: when the native app connects the in-page pet hides so you do not see two Xiaoqis, and quitting the native app brings the in-page pet back.

**Evidence**

- [Xiaoqi Desk Pet] "When it connects, the in-page pet hides so you do not see two Xiaoqis. Quit the native app and the in-page pet comes back."
  - source: https://raw.githack.com/white-source/dsh-xiaoqi-pet/HEAD/README.md

**Validator:** accepted — README states the in-page pet hides while the native app is connected and comes back when the app quits.

### 7. `q-security_privacy-025` · dev · easy/specific

**Query（逐字）:** With dsh-plugin-session-mention, when I @-mention another session, do its tool calls and reasoning come along, or only the visible turns?

- persona: `security_privacy` · seed: `neo8818/dsh-plugin-session-mention` · relevant 1 / ambiguous 0
- 约束条件: @-mention another session; whether tool calls and reasoning travel or only visible turns

**Relevant repos**

- `neo8818/dsh-plugin-session-mention` (seed) · ✅ full — Features line: tools, reasoning, unfinished output and pre-compaction shadowed text are not copied, so only visible turns travel.

**Evidence**

- [dsh-plugin-session-mention > Features] "Tools, reasoning, unfinished output, and pre-compaction shadowed text are not copied"
  - source: https://cdn.jsdelivr.net/gh/neo8818/dsh-plugin-session-mention@HEAD/README.md

**Validator:** accepted — The Features list says tools, reasoning, unfinished output and pre-compaction text are not copied, so only visible turns travel.

### 8. `q-security_privacy-026` · test · easy/specific

**Query（逐字）:** In dsh-peer-chat, what is the practical difference between peer_ask, peer_send and peer_steer?

- persona: `security_privacy` · seed: `Kewnn/dsh-peer-chat` · relevant 1 / ambiguous 0
- 约束条件: practical difference between peer_ask, peer_send and peer_steer

**Relevant repos**

- `Kewnn/dsh-peer-chat` (seed) · ✅ full — Features defines all three: peer_ask waits for the reply, peer_send returns on delivery, peer_steer drops the message at the next step boundary.

**Evidence**

- [dsh-peer-chat > Features] "`peer_ask` waits for the reply; `peer_send` returns on delivery; `peer_steer` drops   the message at the next step boundary."
  - source: https://raw.githubusercontent.com/Kewnn/dsh-peer-chat/HEAD/README.md

**Validator:** accepted — Features defines peer_ask as waiting, peer_send as returning on delivery and peer_steer as dropping at the next step boundary.

### 9. `q-technical_power_user-024` · dev · easy/specific

**Query（逐字）:** Which images does dsh-image-context-menu actually add its actions to: the ones the model generates, the ones I upload, or both?

- persona: `technical_power_user` · seed: `Moh114514/dsh-image-context-menu` · relevant 1 / ambiguous 0
- 约束条件: which image kinds the menu actions apply to (model-generated, uploaded, or both)

**Relevant repos**

- `Moh114514/dsh-image-context-menu` (seed) · ✅ full — Opening line says the five actions apply to Codex-generated images and images the user sends, i.e. both kinds.

**Evidence**

- [Image Context Menu for DeepSeek Harness] "Adds these five actions to **Codex-generated images and images you send yourself**:"
  - source: https://cdn.jsdelivr.net/gh/Moh114514/dsh-image-context-menu@HEAD/README.md

**Validator:** accepted — The opening line says the actions apply to Codex-generated images and images the user sends, i.e. both kinds.

### 10. `q-technical_power_user-025` · test · medium/specific

**Query（逐字）:** How do I declare an HTTP MCP server with a bearer header in dsh-mcp-autoload's config file, and what is the difference between `enabled: false` and `disabled: true`?

- persona: `technical_power_user` · seed: `micln/dsh-mcp-autoload` · relevant 1 / ambiguous 0
- 约束条件: HTTP MCP server with a bearer header in dsh-mcp-autoload config; difference between enabled: false and disabled: true

**Relevant repos**

- `micln/dsh-mcp-autoload` (seed) · ✅ full — Full example shows an http entry with an Authorization: Bearer header; the field reference states disabled: true and enabled: false are equivalent per the validator.

**Evidence**

- [dsh-mcp-autoload > Full example] ""headers": { "Authorization": "Bearer local-dev-token" }"
  - source: https://cdn.jsdelivr.net/gh/micln/dsh-mcp-autoload@HEAD/README.md

**Validator:** accepted — The full example shows an http entry with an Authorization Bearer header, and the field reference states disabled: true and enabled: false are equivalent toggle spellings.

### 11. `q-troubleshooting-025` · dev · easy/specific

**Query（逐字）:** I've installed dsh-desktop-pet-naiwa from npm — how do I actually switch the bundle on, and where is its sidebar entry supposed to appear?

- persona: `troubleshooting` · seed: `Night-maze/dsh-desktop-pet-naiwa` · relevant 1 / ambiguous 0
- 约束条件: installed from npm already; how to actually switch the bundle on; where its sidebar entry is supposed to appear

**Relevant repos**

- `Night-maze/dsh-desktop-pet-naiwa` (seed) · ✅ full — Quoted: enable the bundle in Plugins or add it to dsh.profile.bundles, drop any absolute-path dev row, reload, and the sidebar then shows the pet entry after the client-graph scan.

**Evidence**

- [桌宠-奶娃小时候 (DSH Desktop Pet) > Quick start] "Then enable the `dsh-desktop-pet-naiwa` bundle in **Plugins** (or add it to `dsh.profile.bundles`), remove any absolute-path development row, and restart/reload."
  - source: https://cdn.jsdelivr.net/gh/Night-maze/dsh-desktop-pet-naiwa@HEAD/README.md
- [桌宠-奶娃小时候 (DSH Desktop Pet) > Quick start] "After the first client-graph scan, the sidebar shows **🐾 桌宠**; refresh the page if it is not there yet."
  - source: https://cdn.jsdelivr.net/gh/Night-maze/dsh-desktop-pet-naiwa@HEAD/README.md

**Validator:** accepted — Quick start covers enabling the bundle and the sidebar entry appearing after the client-graph scan.

### 12. `q-troubleshooting-026` · dev · medium/specific

**Query（逐字）:** With dsh-premium-themes installed, how do I switch to one of the imported palettes, and can I drop the palette row again afterwards without uninstalling the package?

- persona: `troubleshooting` · seed: `xiaoyanzi191/dsh-premium-themes` · relevant 1 / ambiguous 0
- 约束条件: switch to one of the imported palettes; drop the palette row again afterwards without uninstalling the package

**Relevant repos**

- `xiaoyanzi191/dsh-premium-themes` (seed) · ⚠️ partial — Quoted hot-plug text answers the removal half (remove the row or set disabled: true, and the active palette falls back); nothing quoted shows how to switch to an imported palette.

**Evidence**

- [dsh-premium-themes > Install (hot-plug)] "To turn the feature off, remove the row (or add `disabled: true`) — the next refresh drops the row and any active palette falls back to the base preference."
  - source: https://raw.githack.com/xiaoyanzi191/dsh-premium-themes/HEAD/README.md

**Validator:** accepted — The hot-plug section explains removing or disabling the row so the palette falls back without uninstalling.

**⚠️ Audit flags**
- **query_evidence_mismatch** (medium) `xiaoyanzi191/dsh-premium-themes`: Only the hot-plug removal text is quoted; nothing shows how to switch to an imported palette, which is the query's first ask, yet the validator treats that section as answering both halves.

**→ 建议人工重点复核**

### 13. `q-vague_requirement-024` · test · easy/specific

**Query（逐字）:** With retire-this-session, what exactly do I do to retire a session, and where does it end up afterwards?

- persona: `vague_requirement` · seed: `robert-krzeminski/retire-this-session` · relevant 1 / ambiguous 0
- 约束条件: the steps that retire a session; where the retired session goes afterwards

**Relevant repos**

- `robert-krzeminski/retire-this-session` (seed) · ✅ full — Usage section says to tell the session to retire itself and confirm Retire; step 3 (quoted) moves it to the hidden retired list while a new session starts.

**Evidence**

- [retire-this-session > Usage] "3. The session moves to the retired list and is hidden, and a new session starts"
  - source: https://cdn.jsdelivr.net/gh/robert-krzeminski/retire-this-session@HEAD/README.md

**Validator:** accepted — Usage steps cover retiring and state the session moves to the hidden retired list and a new session starts.

### 14. `q-vague_requirement-025` · test · medium/specific

**Query（逐字）:** How do I ask dsh-automation for a recurring job — say a weekday handoff at 6 PM Shanghai time that only reads my work and changes nothing?

- persona: `vague_requirement` · seed: `hhuangpanda/dsh-automation` · relevant 1 / ambiguous 0
- 约束条件: recurring job on weekdays; 6 PM Asia/Shanghai; read-only, changes nothing

**Relevant repos**

- `hhuangpanda/dsh-automation` (seed) · ✅ full — Get-started example is a weekday 6 PM Asia/Shanghai task that is explicitly read-only — the exact request shape and constraints the query asks about.

**Evidence**

- [Get started] "> Every weekday at 6 PM in Asia/Shanghai, summarize today's changes, next actions, and blockers. Read only; don't change files."
  - source: https://raw.githubusercontent.com/hhuangpanda/dsh-automation/HEAD/README.md

**Validator:** accepted — The get-started example is literally a weekday 6 PM Asia/Shanghai read-only request, so the recurring-job question has a concrete answer.

### 15. `q-web_profile-025` · test · medium/specific

**Query（逐字）:** With dsh-ollama-cloud, how do I pick a thinking effort level for a model, and does changing it affect a step that's already running?

- persona: `web_profile` · seed: `Asheblog/dsh-ollama-cloud` · relevant 1 / ambiguous 0
- 约束条件: pick a thinking effort level for a model; effect on a step that is already running

**Relevant repos**

- `Asheblog/dsh-ollama-cloud` (seed) · ✅ full — Quoted Usage: effort is picked in the model menu with levels from Ollama's model metadata; effort is stored per session and a running step keeps the level it started with.

**Evidence**

- [dsh-ollama-cloud > Usage] "2. Pick an **effort** in the same menu. The offered levels depend on the model, and the default comes from Ollama's own model metadata."
  - source: https://raw.githubusercontent.com/Asheblog/dsh-ollama-cloud/HEAD/README.md
- [dsh-ollama-cloud > Usage] "3. Thinking streams into the transcript like any other provider. The effort is stored per session; a running step keeps the level it started with."
  - source: https://raw.githubusercontent.com/Asheblog/dsh-ollama-cloud/HEAD/README.md

**Validator:** accepted — Usage steps cover picking a per-model effort level and state that a running step keeps its starting level.

### 16. `q-web_profile-026` · dev · easy/specific

**Query（逐字）:** What do dsh-ponytail-sync's /ponytail-review, /ponytail-audit and /ponytail-debt commands actually produce?

- persona: `web_profile` · seed: `mirelconstantin/dsh-ponytail-sync` · relevant 1 / ambiguous 0
- 约束条件: output of /ponytail-review; output of /ponytail-audit; output of /ponytail-debt

**Relevant repos**

- `mirelconstantin/dsh-ponytail-sync` (seed) · ⚠️ partial — Quoted Commands rows cover /ponytail-review (bugs, security, load, missing tests) and /ponytail-debt (harvest shortcut: comments); the /ponytail-audit row is not quoted.

**Evidence**

- [Commands] "| `/ponytail-review` | Review the current change: bugs, security, load, missing tests, speed, what to cut |"
  - source: https://cdn.jsdelivr.net/gh/mirelconstantin/dsh-ponytail-sync@HEAD/README.md
- [Commands] "| `/ponytail-debt` | Harvest `shortcut:` comments into a ledger |"
  - source: https://cdn.jsdelivr.net/gh/mirelconstantin/dsh-ponytail-sync@HEAD/README.md

**Validator:** accepted — Commands table defines what review, audit and debt produce; the audit row is present in the README.

### 17. `q-windows_desktop-025` · test · easy/specific

**Query（逐字）:** How do I make a skill always-on in dsh-skill-prompt-injector, and can I group several skills and prompts into one saved combination?

- persona: `windows_desktop` · seed: `Larliers/dsh-skill-prompt-injector` · relevant 1 / ambiguous 0
- 约束条件: make a skill always-on; group several skills and prompts into one saved combination

**Relevant repos**

- `Larliers/dsh-skill-prompt-injector` (seed) · ✅ full — Seed evidence: the host registers injected skills as a system-prompt section so every new conversation starts with them; Combinations save a named set of skills + prompts.

**Evidence**

- [dsh-skill-prompt-injector > Features] "the host registers them as a system-prompt section, so every new conversation starts with them and edits apply on the next request"
  - source: https://raw.githubusercontent.com/Larliers/dsh-skill-prompt-injector/HEAD/README.md
- [dsh-skill-prompt-injector > Features] "**Combinations** — save a named set of skills + prompts, load it later, rename it, or update it in place."
  - source: https://raw.githubusercontent.com/Larliers/dsh-skill-prompt-injector/HEAD/README.md

**Validator:** accepted — Features describes always-on system-prompt injection and named combinations of skills and prompts.

### 18. `q-windows_desktop-026` · dev · medium/specific

**Query（逐字）:** Where do the delete and lock rows appear in dsh-session-clean-delete, and does the confirmation tell me about running subagents or a session that is still open?

- persona: `windows_desktop` · seed: `wilsonchengassistant/dsh-session-clean-delete` · relevant 1 / ambiguous 0
- 约束条件: where the delete and lock rows appear; confirmation covers running subagents; confirmation covers a session still open on this machine

**Relevant repos**

- `wilsonchengassistant/dsh-session-clean-delete` (seed) · ✅ full — Quoted section places two rows in the per-session '...' menu of the left sidebar after Pin/Rename/Fork/Archive, and the confirmation list names running turns, subagents, background jobs and reminders; the same list reports a session still open on this machine.

**Evidence**

- [dsh-session-clean-delete > What it does] "Adds two rows to the per-session `…` menu in the left sidebar, ordered after"
  - source: https://raw.githack.com/wilsonchengassistant/dsh-session-clean-delete/HEAD/README.md
- [dsh-session-clean-delete > What it does] "**running turns, subagents, background jobs and reminders** bound to the session"
  - source: https://raw.githack.com/wilsonchengassistant/dsh-session-clean-delete/HEAD/README.md

**Validator:** accepted — What it does places two rows in the per-session menu and lists subagents and bound running activity in the confirmation.

---

## 附录：被标记 query 一览

| query_id | split | category | severity | repo | detail |
|---|---|---|---|---|---|
| `q-advanced_dsh_user-002` | test | missing_relevant | medium | lsnnn123/dsh-screenshot-win | Query names no OS while the only relevant repo is macOS-only; this valid Windows plugin adds a composer camera button whose region shot lands as an attachment in the current input box. |
| `q-advanced_dsh_user-003` | test | query_evidence_mismatch | medium | XIANGDEEN/dsh-sidebar-video-player | Quoted line only confirms local video playback; it never shows the resolution or exact frame count that the query asks for and the validator asserts as telemetry. |
| `q-advanced_dsh_user-004` | dev | multi_constraint_mismatch | high | Alphainfix/wechat-clawbot | Query asks group chats, yet wechat-clawbot's Limitations says 'No group chats' and dsh-telegram-duty's FAQ says it ignores groups; two of three relevant repos cannot do the primary need. |
| `q-advanced_dsh_user-009` | dev | evaluation_dependency | high | ApeInCodeMountain/llm-wiki-sidebar | Six expansions match the exact ctx.sidebarRightTabs / sidebar.right.pane.tab tokens; their reasons show tab registration only, not the iframe surviving a tab switch. |
| `q-advanced_dsh_user-022` | test | query_evidence_mismatch | medium | dsh-external/dsh-openpencil | Quote answers only latest vs next; the global-install half of the query is unsupported by the excerpt, and the validator supplies 'globally or via pnpm dlx' from elsewhere. |
| `q-beginner-004` | test | query_evidence_mismatch | medium | czNail/Stellane | Query hinges on Postgres and branch experiments that keep real data untouched; the excerpt cuts the intro before the 'Neon branching or Stello ... separate database branches' sentence. |
| `q-beginner-010` | dev | language_sampling_bias | low | frederico-kluser/dsh-tavily-resilient-search | Seed README and its only quoted evidence are Portuguese while the query is English; auto-signals report seed_cjk_ratio 0.0, so the CJK-only check cannot see the mismatch. |
| `q-beginner-014` | dev | query_evidence_mismatch | medium | 0xRabit/dsh-crypto-portfolio | Query asks for self-hosting with on-chain plus exchange holdings in one dashboard; the only quoted excerpt is a privacy note that no keys, wallets or balances are committed. |
| `q-beginner-016` | dev | answer_leakage | high | cxykyw/dsh-web-search-tavily | Discovery query hands over the target row's exact option vocabulary (web.searchProvider, apiKeyEnv, baseURL, searchDepth), leaving only a lexical match to the Tavily provider README. |
| `q-beginner-017` | dev | synthetic_bias | medium | jiaoTaiLang404/dsh-model-ocean-selector | Phrasing lifts the README's own description ('replaces the stock model menu with a vertical list and an animated Three.js particle control'); a beginner would not name an implementation library. |
| `q-beginner-020` | test | synthetic_bias | medium | sa998aaron/better-LVGL-for-dsh | Query paraphrases the README title and Why paragraph ('offline', 'pins the agent to v8.4', the v9/v8 API pair), so discovery reads as a known-item search for one README. |
| `q-beginner-022` | dev | query_evidence_mismatch | low | Vme18000yuan/dsh-plugin-cyber | Primary ask is what goes in the scope block, but the quote ends at the patch-file intro and jumps to allowPrivate; the domains/cidrs fields are not in the evidence. |
| `q-beginner-023` | dev | language_sampling_bias | low | SiliconSailor/dsh-dual-browser | Gold evidence is Russian only for an English query; the sentence that answers 'does it persist' exists only in Russian, and the CJK-ratio signal stays at 0.0. |
| `q-beginner-034` | dev | language_sampling_bias | low | frederico-kluser/dsh-tavily-resilient-search | English query, Portuguese config table: both answers (round-robin rotation, default when the model does not choose) exist only in Portuguese, with CJK ratio 0.0. |
| `q-devops_infra-001` | dev | multi_constraint_mismatch | medium | Athosoo/dsh-git-graph-sidebar | Labeled relevant, yet its composer chip hides on active sessions, the status data lives in a sidebar tab, and the commit card copies the SHA instead of opening the remote. |
| `q-devops_infra-010` | test | query_evidence_mismatch | low | ddtcorex/dsh-maestro-core | Quoted evidence is the Telegram env template line from the systemd section; it shows a unit exists but not the crash polling, restart or mid-turn resume the query asks about. |
| `q-devops_infra-011` | test | ambiguous_reconfirm | medium | 1azybug/dsh-real-time-computer-use | Resolve to not_relevant: frames go to the model as desktop tiles, there is no sidebar panel or single-window mirror, and it needs DSH in WSL rather than a Windows-only box. |
| `q-devops_infra-012` | dev | missing_relevant | medium | hi-wenw/dsh-telegram-channel | Seed's upstream (tier A in corpus): 'No Python required', numeric allowlist 'empty = nobody', HTTP(S)_PROXY, /sessions attach - fits all four constraints but is absent from relevant_repos. |
| `q-devops_infra-014` | dev | synthetic_bias | medium |  | Reads as the README install paragraph reworded ('git spec', 'bundles committed and self-contained', 'harness seam resolved externally through the host') rather than a user question. |
| `q-devops_infra-014` | dev | ambiguous_reconfirm | low | Shadoso-w/dsh-cli-mode | Resolve to not_relevant: a web-composer shell escape with no TUI surface; only the git-install and no-build constraints match. |
| `q-devops_infra-023` | test | language_sampling_bias | medium | pimili-app/dsh-jira | English query answered only by a French README: the config table and the hot-reload sentence are French, and the pipeline's CJK-only ratio check (0.0) cannot catch it. |
| `q-plugin_developer-002` | test | multi_constraint_mismatch | medium | Timur-Ziyangareev/find-in-chat | Labeled relevant although the query requires the usual shortcut to open the find bar; the README states it deliberately has no global keyboard shortcut. |
| `q-plugin_developer-006` | dev | missing_relevant | high | MikotoMyWife/dsh-mcp-loader | Corpus repo absent from relevant_repos: one loader tool per MCP server (mcp_<server> plus a per-server description) and real schemas enter context only after the loader is called. |
| `q-plugin_developer-011` | dev | multi_constraint_mismatch | medium | Iroul1212/DSH-Computer-Use | Windows + approval met, but a click-through overlay + Esc switch is not a cancellable takeover mask, and the low-integrity-workspace case is unaddressed - the gaps that kept xiangwriter ambiguous. |
| `q-plugin_developer-016` | test | answer_leakage | medium |  | Discovery query names four private mem_* tools plus the keepDays key and the exact /mem tidy and /mem export --force behaviour, so the target plugin is identifiable without any retrieval. |
| `q-plugin_developer-017` | test | answer_leakage | high |  | Private config keys (blur/surfaceOpacity/panelOpacity) plus unique demo assets reimu.jpg and marisa.jpg, and 'config.json is created on first start' lifted verbatim: a README lookup, not discovery. |
| `q-plugin_developer-018` | dev | synthetic_bias | medium |  | Control list is the README row verbatim ('Alt+M replays the opening. During animation, Esc, Enter, q or click exits') plus the options table - copied documentation, not a user question. |
| `q-plugin_developer-019` | dev | answer_leakage | medium |  | Three private config keys (cacheTtlMs, credentialRecord, mode auto/api/server) are quoted from one repo's configuration block, so the panel is identifiable by keyword match alone. |
| `q-plugin_developer-031` | dev | query_evidence_mismatch | medium | ethanrise/dsh-model-deploy | Four subcommand families are asked for, but the quoted evidence is a dangling example lead-in plus SSH prerequisites; no inspect/env/bench subcommand is shown, so the doc-QA answer is unsupported. |
| `q-security_privacy-017` | dev | answer_leakage | medium |  | Discovery query names three private config keys plus the local-patches default, so the gold repo is fingerprinted by exact strings rather than by a described need. |
| `q-security_privacy-018` | test | answer_leakage | high |  | Query reproduces the README Service API snippet including literal option values, so the bundle is identified by string match rather than by any stated need. |
| `q-security_privacy-019` | test | answer_leakage | medium |  | Discovery query lists the plugin's private profile keys (sources, extraPaths, maxIndexEntries), which uniquely identify the gold repo without describing the need. |
| `q-security_privacy-020` | test | answer_leakage | medium |  | Query lists three private config keys plus the README's exact restart behaviour, so the owning plugin is identified by string match alone; no semantic need is described. |
| `q-security_privacy-031` | test | query_evidence_mismatch | medium | jiay98528-dev/dsh-model-sync | Quote is the pollMs row only; the query's first half (what profile controls) has no supporting text, though the validator says the table defines profile. |
| `q-technical_power_user-003` | dev | evaluation_dependency | medium | xiciyang/dsh-visual-memory | Reason echoes the query wording (byte-identical, no re-upload) but describes hash-addressed storage and recall, not putting the original back in the composer or saving a copy. |
| `q-technical_power_user-006` | dev | synthetic_bias | medium | wowyuarm/dsh-channel-gateway | Query reuses the Contract's field names (actor and place) and its registry framing, so it reads as a paraphrase of the README type rather than a user request. |
| `q-technical_power_user-007` | dev | multi_constraint_mismatch | medium | Weihong-Liu/dsh-html-live-preview | Meets the opaque-origin iframe part, but nothing shows the per-document HMAC capability-token gate the query requires; labeled relevant on two of three constraints. |
| `q-technical_power_user-007` | dev | multi_constraint_mismatch | medium | aur3l14no/dsh-html-render | srcdoc iframe with allow-scripts and no allow-same-origin covers the sandbox constraint, but no capability-token gate is evidenced, so the label covers only part of the query. |
| `q-technical_power_user-013` | test | multi_constraint_mismatch | medium | FlyGame91/dsh-helper | Only per-type toggles/switches (FlyGame91, nishit130) or position/duration (ltao0829) are documented, not the tunable per-event delays the query requires; 3 of 5 relevant repos miss it. |
| `q-technical_power_user-014` | test | multi_constraint_mismatch | medium | sunrulin123/dsh-community-web-ui | QR pairing covers paired devices, but no password gate is documented; aliezsq/dsh-aug-remote is likewise pairing-code-only, so 2 of 3 relevant repos miss the password requirement. |
| `q-technical_power_user-016` | dev | answer_leakage | medium | JoeMartini/dsh-workspace-guard | Discovery query names the plugin's private env var and config keys ($DSH_WORKSPACE_ROOT, root-override-by-id), making it an exact-string lookup rather than intent-based discovery. |
| `q-technical_power_user-018` | dev | synthetic_bias | medium | Vmarcelo49/dsh-local-models | Phrasing is the README Requirements bullet turned into a question, naming code constants and a file path; it reads as a fingerprint lookup, not a plausible user question. |
| `q-technical_power_user-020` | dev | answer_leakage | high | mostkia/dsh-htmlui | Query embeds exact private config keys/values (maxInlineBytes: 16384, allowedOrigins, $DSH_HOME) that uniquely identify the plugin; discovery should not carry the answer fingerprint. |
| `q-technical_power_user-021` | test | query_evidence_mismatch | medium | NetMind-AI/dsh-narra-channel | Quoted evidence only states the package is unpublished; it contains none of the build/install commands or the tarball name the query asks for. |
| `q-troubleshooting-003` | test | ambiguous_reconfirm | medium | adithyanraj03/dsh-schedule-later | Left ambiguous, but its own reason says it posts into the same chat with no fresh session and no run history - the two requirements the query insists on. |
| `q-troubleshooting-005` | test | query_evidence_mismatch | medium | realcloudblue/dsh-deepseek-status-monitor | Only the status-pill bullet is quoted; the 'loud cue the moment the overall state flips' is unsupported, and the validator leans on a 'full-screen triple flash' absent from the evidence. |
| `q-troubleshooting-011` | test | multi_constraint_mismatch | medium | whiskypr1est/dsh-bg-image | Four constraints, but the reason shows only the wallpaper/frosted-panel surface: web-profile support, the 0.2.2-rc pin and a no-build install are unevidenced, so one requirement is covered. |
| `q-troubleshooting-018` | test | answer_leakage | medium | summersummer-liu/dsh-socratic-mode | Discovery query names the private preset key `allowParallelInProgress` and asks for the validation script, so the target README's mount-time troubleshooting trap is identifiable by string match alone. |
| `q-troubleshooting-026` | dev | query_evidence_mismatch | medium | xiaoyanzi191/dsh-premium-themes | Only the hot-plug removal text is quoted; nothing shows how to switch to an imported palette, which is the query's first ask, yet the validator treats that section as answering both halves. |
| `q-troubleshooting-031` | test | query_evidence_mismatch | medium | aleleppy/leppy-loop-deepseek | Quoted evidence answers only the CLI-vs-slash half, then cites the --artifacts-dir row; neither requested default appears in the record. |
| `q-vague_requirement-002` | test | query_evidence_mismatch | medium | lucagiftzek/dsh-mail | Evidence quote is Google/Microsoft OAuth client setup; it never shows the sidebar inbox view or the reply composer the query asks for. |
| `q-vague_requirement-003` | test | synthetic_bias | medium | OverDustD7/dsh-chat-digest | Query reuses the README hook almost verbatim ('buried in group chats' / 'what you have to do'), so discovery reads as a known-item search. |
| `q-vague_requirement-014` | test | multi_constraint_mismatch | medium | hxy91819/dsh-auth | Labeled relevant but uses a managed Caddy, removed the Nginx flags and needs Node 24.7+, while the query asks for nginx and states Node 22.13. |
| `q-vague_requirement-014` | test | ambiguous_reconfirm | low | Clarklevis1995/dsh-plugin-mobile-gateway | Reason says public-IP nginx pairing is absent, but the README documents a one-command Nginx+Certbot public-IP setup; only Node 24.9+ against 22.13 still separates it. |
| `q-vague_requirement-016` | dev | answer_leakage | high | AmeliaCai67/dsh-cron | Discovery query names the private config keys `vaultPath` and `notifyWechat`, so the target plugin is identifiable by keyword match alone. |
| `q-vague_requirement-019` | dev | answer_leakage | high | memorax-ai/dsh-turn-fold | Discovery query hands over the exact `dsh harmony status --profile web` command and the `bound` check, so the target is a known-item lookup. |
| `q-vague_requirement-020` | test | answer_leakage | medium |  | Query quotes the seed's private backend enum values `whisper-local` and `say`; `whisper-local` is also a repo name in the pool, so the target is matched by string, not by a described need. |
| `q-vague_requirement-022` | dev | query_evidence_mismatch | low | guntur-d/dsh-memory | Quote says the web profile 'mounts all three' but never names the three storage packages the query asks for, although the validator says the Requirements name them. |
| `q-web_profile-001` | dev | ambiguous_reconfirm | low | scsmash3r/dsh-ui-colors | Static palette plugin with an OLED-friendly preset but no automatic dim or hue shift; the ambiguous label should resolve to not relevant. |
| `q-web_profile-005` | test | query_evidence_mismatch | medium | victorcastro55/dsh-matrix-terminal | The only quoted line is 'Dark only, deliberately'; neither the scanline overlay nor the blinking prompt line the query asks for appears in the evidence, though the README documents both. |
| `q-web_profile-006` | dev | multi_constraint_mismatch | medium | PolinniZhong/dsh-personal-center | Both expansions miss an explicit ask: Personal Center is a Settings section, not a sidebar view, and LaoYueHanNi documents no pollable JSON endpoint. |
| `q-web_profile-009` | dev | ambiguous_reconfirm | medium | pd90506/dsh-ollama | Resolve to not relevant: the README says the 19-model context/thinking metadata ships in `src/catalog.js`, regenerated only by `npm run sync` — the baked list the query excludes. |
| `q-web_profile-010` | dev | query_evidence_mismatch | medium | 439436269-ctrl/dsh-preview-stl | Quote is the routePath config row only; the sidebar 3D viewport, volume and watertightness - three of four requirements - have no supporting text in the record (seed reason is a placeholder). |
| `q-web_profile-012` | test | query_evidence_mismatch | medium | hsiu1214/dsh-a2a-notify | Validator reads this as a cwd-prefix allowlist, but the line says notifyWorkspaces silences your own GUI chats and unknown-cwd sessions always notify, so 'only two prefixes I name' is unsupported. |
| `q-web_profile-017` | dev | answer_leakage | medium |  | Discovery query reproduces private identifiers - the when_idle mode name and the X-DSH-Scheduled-Tasks header - so the gold repo is reachable by exact string match; n_identifiers is reported as 0. |
| `q-web_profile-020` | test | query_evidence_mismatch | medium | lucagiftzek/dsh-artifacts | The quoted evidence never names build-node.mjs, and the server snippet stops at 'falls back to its legacy', so neither the build-node comparison nor the dsh web restart answer is supported. |
| `q-web_profile-022` | dev | query_evidence_mismatch | medium | AIMarshallLee/dsh-obsidian-bridge | The quoted install targets github:Daseanle/dsh-obsidian-bridge while the labeled repo is AIMarshallLee/dsh-obsidian-bridge, so the documented GitHub path installs another owner's repo. |
| `q-web_profile-032` | dev | duplicate_intent | medium | da-beda/dsh-lockstep | Same retrieval intent as q-web_profile-016 in this batch: both ask about apply semantics and the drift exit code for da-beda/dsh-lockstep, and both are built from the identical two Commands quotes. |
| `q-windows_desktop-005` | test | multi_constraint_mismatch | medium | Tinger-X/dsh-session-enhance | Labeled relevant for edit-and-regenerate, but the query also requires restoring files from that point; the README lists file rollback only under Roadmap, so one explicit requirement is unimplemented. |
| `q-windows_desktop-009` | test | evaluation_dependency | medium | lihongxu0221/dsh-workspace-ui | BM25 reason echoes 'workspace/browser/extra folders', but this is a session/workspace sidebar: no file-tree browser, no upload, writes pinned to the primary folder. |
| `q-windows_desktop-014` | test | multi_constraint_mismatch | high | Web0926/dsh-llm-verifier | Query requires Windows, but the seed README says 'No Windows support' and lists Platforms 'macOS and Linux'; the patch-generation half matches, the platform constraint does not. |
| `q-windows_desktop-017` | dev | answer_leakage | medium |  | Discovery query names the plugin's private config keys ntfyUrl, topic and alarmCmd exactly as the README Config table does, so the target is identifiable by string match alone. |
| `q-windows_desktop-018` | test | answer_leakage | medium |  | Discovery query quotes two distinctive config keys (maxReturnedRows, maxCellChars) verbatim from the README Configuration table, turning the panel into a keyword lookup. |
| `q-windows_desktop-019` | dev | answer_leakage | medium |  | Discovery query names the tool convert_unit and key maxDecimals and reuses the README's exact Mbps-to-MB/s example, so the target is fixed by strings rather than a described need. |
| `q-windows_desktop-027` | test | language_sampling_bias | low | dexwebcode/dsh-plugin-cost-tracker | English query is answered only by a Russian README (title, balance, chat total, per-reply price); seed_cjk_ratio 0.0 means the non-Latin check cannot see it. |
| `q-windows_desktop-030` | test | query_evidence_mismatch | medium | ghbhiee/dsh-plugin-workbench | Quote says a save overwrites whatever is on disk, but the same README's Surface notes refuse a stale write with 409 stale_version, so the save-overwrite answer contradicts itself. |

