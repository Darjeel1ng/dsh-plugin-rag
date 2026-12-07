# Phase 4B paired analysis

## Step 1 — facts that entered the prompt only under v2

- gained: **10** facts across 7 questions
- of those, answered correctly with citation: **7**

| question | fact | repo | literal | answered |
|---|---|---|---|---|
| d4b_docqa_01 | F1 | Anionex/dsh-tool-search | `1-20` | yes |
| d4b_docqa_01 | F2 | Anionex/dsh-tool-search | `0.1.2` | no |
| d4b_docqa_06 | F2 | jjmlovesgit/dsh-plugin-coding-delegate | `spawn EPERM` | yes |
| d4b_docqa_07 | F2 | chs-1108/dsh-phone-bridge | `dsh plugin --profile desktop add "D:\path\to\phone-bridge-plugin-1.1.2` | no |
| d4b_docqa_08 | F1 | AIMarshallLee/dsh-obsidian-bridge | `dsh plugin --profile web add github:Daseanle/dsh-obsidian-bridge` | yes |
| d4b_docqa_08 | F2 | AIMarshallLee/dsh-obsidian-bridge | `dsh plugin --profile web add dsh-obsidian-bridge` | no |
| d4b_cmp_01 | F1 | wannanbigpig/dsh-usage-stats | `dsh plugin --profile web add ./dsh-usage-stats` | yes |
| d4b_cmp_01 | F2 | Tastelessor/dsh-usage-stats | `dsh plugin --profile web add dsh-token-usage` | yes |
| d4b_cmp_05 | F1 | karoc/dsh-proxy | `dsh plugin --profile web add @karoc/dsh-proxy` | yes |
| d4b_part_04 | F1 | nmindz/stupid-comments | `stupid-comments check` | yes |

## Facts that left the prompt under v2

- lost: **5** facts; of those 3 had been answered under v1

| question | fact | repo | literal | answered under v1 |
|---|---|---|---|---|
| d4b_docqa_03 | F1 | kolawong/dsh-plugin-clinepass | `allowReservedRouteKey` | yes |
| d4b_docqa_03 | F2 | kolawong/dsh-plugin-clinepass | `INVALID_CREDENTIAL` | no |
| d4b_docqa_13 | F2 | richfugui001-netizen/dsh-file-review | `rich-file-review:diff` | yes |
| d4b_part_01 | F1 | lucagiftzek/dsh-mail | `POP3` | yes |
| d4b_part_02 | F1 | charonpi/dsh-mail | `mail_send` | no |

## Regressed questions — what the new selector dropped

### d4b_disc_04 (v1 1.0 → v2 0.0)

- question: Which scanner takes `--text`, `--file`, `--json` and `--fail-on` on the command line, returning 1 when the fail-on rule trips and 2 for bad input?
- v1 passages: [1] metapeka/dsh-modern-web-guidance (🧰 What you get), [2] Chhlafiu4312/promptwall (PromptWall > What you get), [3] PensiveFei/dsh-secure-audit (dsh-secure-audit > Usage > Scan text for injection), [4] Eligahyu/dsh-sentinel-scanner (English > CLI reference)
- v2 passages: [1] metapeka/dsh-modern-web-guidance (🚀 Install), [2] Chhlafiu4312/promptwall (PromptWall > DeepSeek Harness installation), [3] PensiveFei/dsh-secure-audit (dsh-secure-audit > Configuration > Pluggable model classi, [4] Eligahyu/dsh-sentinel-scanner (English > Installation and quick start > Install as a D, [5] kabaliGamer-Dev2/s-eidos (S-Eidos > Quick start > From the command line), [6] JohnXu22786/adversarial-review (gavel-review > dsh (DeepSeek Harness) integration > Ma
  - missed fact F1 (Chhlafiu4312/promptwall): model_misread

### d4b_docqa_04 (v1 0.5 → v2 0.0)

- question: Which engines can I pick from in the dsh-search-switcher dropdown — is SearXNG in the list, and how many engines does it expose in total?
- v1 passages: [1] Hudson-Junior-Wang/dsh-search-switcher (dsh-search-switcher), [2] Hudson-Junior-Wang/dsh-search-switcher (dsh-search-switcher > Requirements > Compatibi, [3] Hudson-Junior-Wang/dsh-search-switcher (dsh-search-switcher > Requirements > Blocked-n
- v2 passages: [1] Hudson-Junior-Wang/dsh-search-switcher (dsh-search-switcher > Requirements > Blocked-n, [2] Hudson-Junior-Wang/dsh-search-switcher (dsh-search-switcher > Requirements > Compatibi, [3] Hudson-Junior-Wang/dsh-search-switcher (dsh-search-switcher)
  - missed fact F1 (Hudson-Junior-Wang/dsh-search-switcher): model_misread
  - missed fact F2 (Hudson-Junior-Wang/dsh-search-switcher): model_misread

### d4b_docqa_07 (v1 0.5 → v2 0.0)

- question: Does dsh-phone-bridge require my own Tailscale account, and what does its installer expect me to plug in?
- v1 passages: [1] chs-1108/dsh-phone-bridge ((preamble)), [2] tihuzushi/dsh-phone-bridge ((preamble)), [3] chs-1108/dsh-phone-bridge (⬇️ Download), [4] tihuzushi/dsh-phone-bridge (DSH Phone Bridge > 项目分两个仓库), [5] tihuzushi/dsh-phone-bridge (DSH Phone Bridge > 从零开始配置（照着做完就能用） > 第 1 步：电脑装 Tailscale（先, [6] chs-1108/dsh-phone-bridge (Download and install > ⚠️ You must change the listen addres
- v2 passages: [1] chs-1108/dsh-phone-bridge (Manual install), [2] tihuzushi/dsh-phone-bridge (DSH Phone Bridge > 从零开始配置（照着做完就能用） > 第 1 步：电脑装 Tailscale（先, [3] chs-1108/dsh-phone-bridge (Requirements), [4] chs-1108/dsh-phone-bridge (Install (other ways) > One-click deploy), [5] chs-1108/dsh-phone-bridge (Download and install > Without the APK)
  - missed fact F1 (chs-1108/dsh-phone-bridge): model_misread
  - missed fact F2 (chs-1108/dsh-phone-bridge): model_misread

### d4b_docqa_13 (v1 1.0 → v2 0.0)

- question: I installed Rich File Review. After the agent changes a pile of files, how do I look at each diff and undo a change from the last turn?
- v1 passages: [1] richfugui001-netizen/dsh-file-review ((preamble)), [2] cirelir/dsh-change-review (dsh-change-review > 🚀 Usage), [3] ChiffonOwO/dsh-diff-review (dsh-diff-review), [4] sujingkpo/dsh-change-review-live (dsh-change-review-live > 🚀 Usage)
- v2 passages: [1] richfugui001-netizen/dsh-file-review (Rich File Review > Quick start > 0. Add rich-fil, [2] cirelir/dsh-change-review (dsh-change-review > 🚀 Usage), [3] ChiffonOwO/dsh-diff-review (dsh-diff-review), [4] sujingkpo/dsh-change-review-live (dsh-change-review-live > 🚀 Usage), [5] wuxiangru915/dsh-review-loop (dsh-review-loop)
  - missed fact F1 (richfugui001-netizen/dsh-file-review): model_misread
  - missed fact F2 (richfugui001-netizen/dsh-file-review): passage_not_in_context

### d4b_cmp_02 (v1 0.5 → v2 0.0)

- question: Compare HANPU5838/dsh-memory and aqsk-BLG/dsh-memory: how does each one store memory, and how is each configured?
- v1 passages: [1] aqsk-BLG/dsh-memory (dsh-file-memory), [2] aqsk-BLG/dsh-memory (dsh-file-memory > Install or remove), [3] aqsk-BLG/dsh-memory (dsh-file-memory > Install or remove), [4] aqsk-BLG/dsh-memory (dsh-file-memory > Coexistence with other plugins and models), [5] aqsk-BLG/dsh-memory (dsh-file-memory > Migrating from v1.0.x), [6] aqsk-BLG/dsh-memory (dsh-file-memory > Workspace authority)
- v2 passages: [1] aqsk-BLG/dsh-memory (dsh-file-memory > Install or remove), [2] aqsk-BLG/dsh-memory (dsh-file-memory > Install or remove), [3] aqsk-BLG/dsh-memory (dsh-file-memory > Configuration), [4] aqsk-BLG/dsh-memory (dsh-file-memory > Settings card), [5] aqsk-BLG/dsh-memory (dsh-file-memory > Requirements and provenance)
  - missed fact F1 (HANPU5838/dsh-memory): repo_not_retrieved
  - missed fact F2 (aqsk-BLG/dsh-memory): model_misread

### d4b_part_01 (v1 1.0 → v2 0.0)

- question: For lucagiftzek/dsh-mail: which receive protocols are supported, and does it support Node.js version?
- v1 passages: [1] lucagiftzek/dsh-mail (dsh-mail), [2] lucagiftzek/dsh-mail (dsh-mail > What is in version 0.2 (phases 1 to 4 of v2)), [3] lucagiftzek/dsh-mail (dsh-mail > What is in version 0.2 (phases 1 to 4 of v2)), [4] lucagiftzek/dsh-mail (dsh-mail > Accounts), [5] lucagiftzek/dsh-mail (dsh-mail > Accounts)
- v2 passages: [1] lucagiftzek/dsh-mail (dsh-mail > Install), [2] lucagiftzek/dsh-mail (dsh-mail > Accounts > Google and Microsoft (OAuth2)), [3] lucagiftzek/dsh-mail (dsh-mail > Accounts), [4] lucagiftzek/dsh-mail (dsh-mail > Accounts)
  - missed fact F1 (lucagiftzek/dsh-mail): passage_not_in_context

## Error classes

| class | v1 | v2 |
|---|---:|---:|
| repo_not_retrieved | 5 | 5 |
| passage_not_in_context | 15 | 9 |
| model_misread | 10 | 14 |

| question | cat | v1 F | v2 F | v1 error classes | v2 error classes |
|---|---|---:|---:|---|---|
| d4b_disc_01 | discovery | 0.5 | 0.5 | passage_not_in_context | passage_not_in_context |
| d4b_disc_02 | discovery | 1.0 | 1.0 | - | - |
| d4b_disc_03 | discovery | 1.0 | 1.0 | - | - |
| d4b_disc_04 | discovery | 1.0 | 0.0 | - | model_misread |
| d4b_disc_05 | discovery | 0.5 | 1.0 | model_misread | - |
| d4b_disc_06 | discovery | 1.0 | 1.0 | - | - |
| d4b_disc_07 | discovery | 0.0 | 0.0 | repo_not_retrieved | repo_not_retrieved |
| d4b_disc_08 | discovery | 0.0 | 0.0 | repo_not_retrieved | repo_not_retrieved |
| d4b_disc_09 | discovery | 1.0 | 1.0 | - | - |
| d4b_disc_10 | discovery | 0.5 | 0.5 | passage_not_in_context | passage_not_in_context |
| d4b_disc_11 | discovery | 0.0 | 0.0 | repo_not_retrieved | repo_not_retrieved |
| d4b_docqa_01 | docqa | 0.0 | 0.5 | passage_not_in_context | model_misread |
| d4b_docqa_02 | docqa | 0.0 | 0.0 | passage_not_in_context | passage_not_in_context |
| d4b_docqa_03 | docqa | 0.5 | 0.5 | model_misread | passage_not_in_context |
| d4b_docqa_04 | docqa | 0.5 | 0.0 | model_misread | model_misread |
| d4b_docqa_05 | docqa | 0.5 | 0.5 | model_misread | model_misread |
| d4b_docqa_06 | docqa | 0.0 | 1.0 | model_misread, passage_not_in_context | - |
| d4b_docqa_07 | docqa | 0.5 | 0.0 | passage_not_in_context | model_misread |
| d4b_docqa_08 | docqa | 0.0 | 0.5 | passage_not_in_context | model_misread |
| d4b_docqa_09 | docqa | 1.0 | 1.0 | - | - |
| d4b_docqa_10 | docqa | 0.5 | 0.5 | model_misread | model_misread |
| d4b_docqa_11 | docqa | 1.0 | 1.0 | - | - |
| d4b_docqa_12 | docqa | 1.0 | 1.0 | - | - |
| d4b_docqa_13 | docqa | 1.0 | 0.0 | - | model_misread, passage_not_in_context |
| d4b_docqa_14 | docqa | 0.0 | 0.0 | model_misread | model_misread |
| d4b_cmp_01 | comparison | 0.0 | 1.0 | passage_not_in_context | - |
| d4b_cmp_02 | comparison | 0.5 | 0.0 | repo_not_retrieved | model_misread, repo_not_retrieved |
| d4b_cmp_03 | comparison | 0.5 | 0.5 | passage_not_in_context | passage_not_in_context |
| d4b_cmp_04 | comparison | 0.5 | 0.5 | repo_not_retrieved | repo_not_retrieved |
| d4b_cmp_05 | comparison | 0.0 | 0.5 | model_misread, passage_not_in_context | model_misread |
| d4b_part_01 | partial | 1.0 | 0.0 | - | passage_not_in_context |
| d4b_part_02 | partial | 0.0 | 0.0 | model_misread | passage_not_in_context |
| d4b_part_03 | partial | 1.0 | 1.0 | - | - |
| d4b_part_04 | partial | 0.0 | 1.0 | passage_not_in_context | - |
| d4b_part_05 | partial | 1.0 | 1.0 | - | - |
| d4b_part_06 | partial | 1.0 | 1.0 | - | - |
