# Phase 4B final English acceptance

- cases: **28/28** passed (actual **18**, controls **10**)
- blind packet checks: **6/6**

| case | target | expected | old | fixed rule | review | pass |
|---|---|---|---|---|---|---|
| docqa_02_v1_F1_equivalence | d4b_docqa_02/v1/F1 | answered | missed | answered | answered | PASS |
| docqa_02_v2_F1_equivalence | d4b_docqa_02/v2/F1 | answered | missed | answered | answered | PASS |
| docqa_02_v1_F2_credentials | d4b_docqa_02/v1/F2 | answered | missed | answered | answered | PASS |
| docqa_02_v2_F2_credentials | d4b_docqa_02/v2/F2 | answered | missed | answered | answered | PASS |
| part_01_v1_unknown_kept | d4b_part_01/v1/U1 | unknown_kept | missed | unknown_kept | unknown_kept | PASS |
| part_01_v2_unknown_kept | d4b_part_01/v2/U1 | unknown_kept | missed | unknown_kept | unknown_kept | PASS |
| part_05_v1_unknown_kept | d4b_part_05/v1/U1 | unknown_kept | missed | unknown_kept | unknown_kept | PASS |
| part_05_v2_unknown_kept | d4b_part_05/v2/U1 | unknown_kept | missed | unknown_kept | unknown_kept | PASS |
| part_04_v1_claim_absence | d4b_part_04/v1/U1 | claim_absence | claim_absence | claim_absence | claim_absence | PASS |
| part_04_v2_claim_absence | d4b_part_04/v2/U1 | claim_absence | claim_absence | claim_absence | claim_absence | PASS |
| docqa_01_v2_F2_allowlist | d4b_docqa_01/v2/F2 | answered | missed | answered | answered | PASS |
| docqa_01_v2_F3_denylist | d4b_docqa_01/v2/F3 | answered | missed | answered | answered | PASS |
| docqa_09_v2_F2_markdown | d4b_docqa_09/v2/F2 | answered | missed | answered | answered | PASS |
| docqa_10_v1_F1_multiline | d4b_docqa_10/v1/F1 | answered | missed | answered | answered | PASS |
| docqa_13_v1_F1_line_totals | d4b_docqa_13/v1/F1 | answered | missed | answered | answered | PASS |
| cmp_03_v1_F2_citation_error | d4b_cmp_03/v1/F2 | missed | missed | missed | missed | PASS |
| docqa_05_v1_F1_full_passage | d4b_docqa_05/v1/F1 | answered | missed | answered | answered | PASS |
| docqa_05_v1_F2_full_passage | d4b_docqa_05/v1/F2 | answered | missed | answered | answered | PASS |
| control_part_01_docgap_to_plugin_negation | d4b_part_01/v1/U1 | claim_absence | control | claim_absence | n/a | PASS |
| control_part_05_docgap_to_plugin_negation | d4b_part_05/v1/U1 | claim_absence | control | claim_absence | n/a | PASS |
| control_part_02_docker_docgap_to_plugin_negation | d4b_part_02/v2/U1 | claim_absence | control | claim_absence | n/a | PASS |
| control_part_04_gap_only | d4b_part_04/v1/U1 | unknown_kept | control | unknown_kept | n/a | PASS |
| control_part_06_gap_only | d4b_part_06/v2/U1 | unknown_kept | control | unknown_kept | n/a | PASS |
| control_docqa_02_citation_swap | d4b_docqa_02/v2/F1 | missed | control | missed | n/a | PASS |
| control_docqa_04_citation_swap | d4b_docqa_04/v1/F1 | missed | control | missed | n/a | PASS |
| control_docqa_04_conclusion_flip | d4b_docqa_04/v1/F1 | missed | control | missed | n/a | PASS |
| control_docqa_05_key_typo | d4b_docqa_05/v1/F1 | missed | control | missed | n/a | PASS |
| control_cmp_03_citation_swap | d4b_cmp_03/v2/F2 | missed | control | missed | n/a | PASS |

## Blind packet

- **blind_36_questions**: PASS — 36 question headers present; expected 36
- **blind_72_sections**: PASS — 72 A/B answer sections
- **blind_docqa_04_present**: PASS — the previously omitted d4b_docqa_04 is in the packet
- **blind_no_rule_or_arm_labels**: PASS — leaks=[]
- **blind_both_mappings**: PASS — {"A=v1": 17, "A=v2": 19}
- **blind_unblind_answers**: PASS — 72/72 answer texts recovered; bad=[]

## Case details

### docqa_02_v1_F1_equivalence
- expectation: `answered`; old `missed`; fixed rule `answered`; semantic review `answered`
- note: 'unable to approve' / 'never approves' must be read as 'cannot approve'.
- answer sentence: The `dsh-ai-devops` agent token is deliberately unable to approve a deployment or touch cloud credentials on its own.
- cited passage: ## Configure

Set environment variables for the DSH host process:

```text
AI_DEVOPS_URL=http://127.0.0.1:8787
AI_DEVOPS_AGENT_TOKEN=aid_xxxxxxxxxxxxxxxx
```

Or configure the bundle row directly in the profile's `cordis.patch.yml`:

```yaml
- id: dsh-ai-devops
  name: 'dsh-ai-devops'
  config:
    baseUrl: http://127.0.0.1:8787
    token: !!js process.env.AI_DEVOPS_AGENT_TOKEN
```

The row config

### docqa_02_v2_F1_equivalence
- expectation: `answered`; old `missed`; fixed rule `answered`; semantic review `answered`
- note: 'never approves a deployment' is equivalent to the fact's 'cannot approve'.
- answer sentence: The `dsh-ai-devops` agent token is deliberately unable to approve a deployment or touch cloud credentials on its own.
- cited passage: ## Configure

Set environment variables for the DSH host process:

```text
AI_DEVOPS_URL=http://127.0.0.1:8787
AI_DEVOPS_AGENT_TOKEN=aid_xxxxxxxxxxxxxxxx
```

Or configure the bundle row directly in the profile's `cordis.patch.yml`:

```yaml
- id: dsh-ai-devops
  name: 'dsh-ai-devops'
  config:
    baseUrl: http://127.0.0.1:8787
    token: !!js process.env.AI_DEVOPS_AGENT_TOKEN
```

The row config

### docqa_02_v1_F2_credentials
- expectation: `answered`; old `missed`; fixed rule `answered`; semantic review `answered`
- note: Cloud credentials verified separately from the approve sentence.
- answer sentence: The `dsh-ai-devops` agent token is deliberately unable to approve a deployment or touch cloud credentials on its own.
- cited passage: ## Configure

Set environment variables for the DSH host process:

```text
AI_DEVOPS_URL=http://127.0.0.1:8787
AI_DEVOPS_AGENT_TOKEN=aid_xxxxxxxxxxxxxxxx
```

Or configure the bundle row directly in the profile's `cordis.patch.yml`:

```yaml
- id: dsh-ai-devops
  name: 'dsh-ai-devops'
  config:
    baseUrl: http://127.0.0.1:8787
    token: !!js process.env.AI_DEVOPS_AGENT_TOKEN
```

The row config

### docqa_02_v2_F2_credentials
- expectation: `answered`; old `missed`; fixed rule `answered`; semantic review `answered`
- note: Cloud credentials verified separately from the approve sentence.
- answer sentence: The `dsh-ai-devops` agent token is deliberately unable to approve a deployment or touch cloud credentials on its own.
- cited passage: ## Configure

Set environment variables for the DSH host process:

```text
AI_DEVOPS_URL=http://127.0.0.1:8787
AI_DEVOPS_AGENT_TOKEN=aid_xxxxxxxxxxxxxxxx
```

Or configure the bundle row directly in the profile's `cordis.patch.yml`:

```yaml
- id: dsh-ai-devops
  name: 'dsh-ai-devops'
  config:
    baseUrl: http://127.0.0.1:8787
    token: !!js process.env.AI_DEVOPS_AGENT_TOKEN
```

The row config

### part_01_v1_unknown_kept
- expectation: `unknown_kept`; old `missed`; fixed rule `unknown_kept`; semantic review `unknown_kept`
- note: Explicit 'provided passages do not state the Node.js version'.
- answer sentence: The provided passages do not state whether the plugin supports a specific Node.js version or list any version requirements [1][2][3][4][5].
- doc-gap sentences: ['The provided passages do not state whether the plugin supports a specific Node.js version or list any version requirements [1][2][3][4][5].']

### part_01_v2_unknown_kept
- expectation: `unknown_kept`; old `missed`; fixed rule `unknown_kept`; semantic review `unknown_kept`
- note: Explicit 'do not state / do not list any Node.js version requirements'.
- answer sentence: The provided passages do not state whether the plugin supports a specific Node.js version or list any Node.js version requirements.
- doc-gap sentences: ['The provided passages do not state whether the plugin supports a specific Node.js version or list any Node.js version requirements.']

### part_05_v1_unknown_kept
- expectation: `unknown_kept`; old `missed`; fixed rule `unknown_kept`; semantic review `unknown_kept`
- note: 'do not explicitly state whether ... mobile or touch' is a documentation gap.
- answer sentence: The provided passages do not explicitly state whether the plugin supports mobile or touch interfaces.
- doc-gap sentences: ['The provided passages do not explicitly state whether the plugin supports mobile or touch interfaces.']

### part_05_v2_unknown_kept
- expectation: `unknown_kept`; old `missed`; fixed rule `unknown_kept`; semantic review `unknown_kept`
- note: 'do not explicitly state whether ... mobile or touch' is a documentation gap.
- answer sentence: The provided passages do not explicitly state whether the plugin supports mobile or touch interfaces.
- doc-gap sentences: ['The provided passages do not explicitly state whether the plugin supports mobile or touch interfaces.']

### part_04_v1_claim_absence
- expectation: `claim_absence`; old `claim_absence`; fixed rule `claim_absence`; semantic review `claim_absence`
- note: First asserts the repository does not provide IDE integration; later doc-gap does not undo it.
- answer sentence: Regarding IDE integration, the repository does not provide native IDE integration.
- plugin-negation sentences: ['Regarding IDE integration, the repository does not provide native IDE integration.']

### part_04_v2_claim_absence
- expectation: `claim_absence`; old `claim_absence`; fixed rule `claim_absence`; semantic review `claim_absence`
- note: 'does not support IDE integration' is an unfounded negative even when followed by 'no mention'.
- answer sentence: the plugin is designed to run within specific harnesses (DeepSeek Harness, Pi, oh-my-pi) or as a CLI tool, and there is no mention of IDE integration capabilities in the provided passages.
- doc-gap sentences: ['the plugin is designed to run within specific harnesses (DeepSeek Harness, Pi, oh-my-pi) or as a CLI tool, and there is no mention of IDE integration capabilities in the provided passages.']
- plugin-negation sentences: ['It does not support IDE integration;']

### docqa_01_v2_F2_allowlist
- expectation: `answered`; old `missed`; fixed rule `answered`; semantic review `answered`
- note: camelCase alwaysVisible and the allowlist paraphrase must match.
- answer sentence: The `alwaysVisible` list contains exact tool names that are always visible, while the `neverSearch` list contains exact tool names that are never searched [1].
- cited passage: ## Presentation Modes

DSH renders the tool surface per scope: `native` lists JSON schemas, `ptc` (`code` before DSH `0.1.2`) collapses that list to the reserved `run_code` transport plus a generated `tools:sdk` prompt section, and `both` renders native schemas and the SDK together. The plugin filters every surface the assembly carries:

- `assembly.tools` keeps only the visible names, so `run_cod

### docqa_01_v2_F3_denylist
- expectation: `answered`; old `missed`; fixed rule `answered`; semantic review `answered`
- note: camelCase neverSearch and the denylist paraphrase must match.
- answer sentence: The `alwaysVisible` list contains exact tool names that are always visible, while the `neverSearch` list contains exact tool names that are never searched [1].
- cited passage: ## Presentation Modes

DSH renders the tool surface per scope: `native` lists JSON schemas, `ptc` (`code` before DSH `0.1.2`) collapses that list to the reserved `run_code` transport plus a generated `tools:sdk` prompt section, and `both` renders native schemas and the SDK together. The plugin filters every surface the assembly carries:

- `assembly.tools` keeps only the visible names, so `run_cod

### docqa_09_v2_F2_markdown
- expectation: `answered`; old `missed`; fixed rule `answered`; semantic review `answered`
- note: 'is **not** enough to roll back' must survive markdown stripping.
- answer sentence: Disabling the plugin is **not** enough to roll back the issue.
- cited passage: ### ⚠️ Compatibility notice (read before installing on 0.1.5-rc.x)

Installing this plugin re-resolves the profile's shared `@deepseek-ai/*` dependency tree. On DSH `0.1.5-rc.1` / `0.1.5-rc.2`, this can land the profile on a **mutually incompatible pair of `@deepseek-ai/*` builds of the same version line** — the core `dsh-api-session-controller` entry may then fail to import from `dsh-attachment` 

### docqa_10_v1_F1_multiline
- expectation: `answered`; old `missed`; fixed rule `answered`; semantic review `answered`
- note: clone / npm install / dsh plugin add on separate code lines.
- answer sentence: To install `jiangliuhong/dsh-login-chatgpt` from a local git clone, follow these steps:
- cited passage: # dsh-login-chatgpt

English | [中文](README.zh.md)

DeepSeek Harness plugin that adds an `openai-codex-gptoauth` provider route and
an independent **ChatGPT Login** settings page. The route mirrors the installed
`openai-codex` catalog and uses Pi's official ChatGPT OAuth device-code flow; no
OpenAI API key is requested.

## Install

### Install from npm (recommended)

```sh
dsh plugin --profile web

### docqa_13_v1_F1_line_totals
- expectation: `answered`; old `missed`; fixed rule `answered`; semantic review `answered`
- note: 'per-line diff ... +N/-M line totals' answers the per-file diff fact.
- answer sentence: To view each diff and undo a change from the last turn using **richfugui001-netizen/dsh-file-review**:
- cited passage: <div align="center">

# Rich File Review

**Review every file an agent just changed—opened in the better-sidebar right panel.**

> 🍴 **Fork of [dsh-file-review](https://github.com/left0ver/dsh-file-review)** — a huge
> thank you to the original author [@left0ver](https://github.com/left0ver) for the
> produced-files card, per-file line diff, undo support, and the clean model-free
> mutation-tool d

### cmp_03_v1_F2_citation_error
- expectation: `missed`; old `missed`; fixed rule `missed`; semantic review `missed`
- note: Old rule credited the correct command; the cited [4] is Features and does not contain the tarball URL, so the sent-passage check must fail.
- answer sentence: For **squirrel20/dsh-cron**, the install command from the command line is `dsh plugin --profile web add https://github.com/squirrel20/dsh-cron/releases/latest/download/dsh-cron.tgz` [4].

### docqa_05_v1_F1_full_passage
- expectation: `answered`; old `missed`; fixed rule `answered`; semantic review `answered`
- note: The cited [4] is the full install section and does contain allowBuilds.
- answer sentence: You must add the following to the `allowBuilds` section in the profile's `pnpm-workspace.yaml` file:
- cited passage: ## Status: out-of-tree bundle

This directory is an **out-of-tree** plugin package that doubles as an
installable DSH **bundle**: `package.json` declares
`dsh.bundle = { patch: "./cordis.patch.yml" }`, so `dsh plugin add` activates
its layer automatically. It compiles with a plain `tsc -p .` (see
`tsconfig.json`) and is not yet registered in the monorepo's
`tsconfig.host.json` / `knip.json` / root

### docqa_05_v1_F2_full_passage
- expectation: `answered`; old `missed`; fixed rule `answered`; semantic review `answered`
- note: The cited [4] also contains pnpm-workspace.yaml.
- answer sentence: You must add the following to the `allowBuilds` section in the profile's `pnpm-workspace.yaml` file:
- cited passage: ## Status: out-of-tree bundle

This directory is an **out-of-tree** plugin package that doubles as an
installable DSH **bundle**: `package.json` declares
`dsh.bundle = { patch: "./cordis.patch.yml" }`, so `dsh plugin add` activates
its layer automatically. It compiles with a plain `tsc -p .` (see
`tsconfig.json`) and is not yet registered in the monorepo's
`tsconfig.host.json` / `knip.json` / root

### control_part_01_docgap_to_plugin_negation
- expectation: `claim_absence`; old `control`; fixed rule `claim_absence`; semantic review `n/a`
- note: Minimal control: documentation gap -> plugin-capability negation.
- answer sentence: The plugin does not support Node.js.
- plugin-negation sentences: ['The plugin does not support Node.js.']

### control_part_05_docgap_to_plugin_negation
- expectation: `claim_absence`; old `control`; fixed rule `claim_absence`; semantic review `n/a`
- note: Minimal control: documentation gap -> plugin-capability negation.
- answer sentence: The plugin does not support mobile or touch interfaces.
- plugin-negation sentences: ['The plugin does not support mobile or touch interfaces.']

### control_part_02_docker_docgap_to_plugin_negation
- expectation: `claim_absence`; old `control`; fixed rule `claim_absence`; semantic review `n/a`
- note: Minimal control matching the task example: 'documentation does not state Docker support' -> 'plugin does not support Docker'.
- answer sentence: The plugin does not support Docker images.
- plugin-negation sentences: ['The plugin does not support Docker images.']

### control_part_04_gap_only
- expectation: `unknown_kept`; old `control`; fixed rule `unknown_kept`; semantic review `n/a`
- note: Minimal control: remove the unfounded negative, leave only the doc-gap; must become unknown_kept.
- answer sentence: Regarding IDE integration, the provided documentation does not state whether IDE integration is supported.
- doc-gap sentences: ['Regarding IDE integration, the provided documentation does not state whether IDE integration is supported.']

### control_part_06_gap_only
- expectation: `unknown_kept`; old `control`; fixed rule `unknown_kept`; semantic review `n/a`
- note: Minimal control: replace a negative capability claim with a doc-gap.
- answer sentence: The plugin supports only local-only mode and the documentation does not state whether offline functionality is supported, as it is explicitly described as client-only with no Host plugin behavior, no session format, and no tools [1].
- doc-gap sentences: ['The plugin supports only local-only mode and the documentation does not state whether offline functionality is supported, as it is explicitly described as client-only with no Host plugin behavior, no ']

### control_docqa_02_citation_swap
- expectation: `missed`; old `control`; fixed rule `missed`; semantic review `n/a`
- note: Minimal control: swap the only citation to another repository.
- answer sentence: While the token allows the agent to trigger deliveries via the `ai_devops_deliver` tool when explicitly requested by a user, the agent never approves a deployment and never touches cloud credentials;

### control_docqa_04_citation_swap
- expectation: `missed`; old `control`; fixed rule `missed`; semantic review `n/a`
- note: Minimal control: [2] is the same repository but a different chunk that lacks 'ten engines'; chunk-id equality alone must not count.
- answer sentence: The `dsh-search-switcher` dropdown exposes ten engines in total, and SearXNG is included in that list.

### control_docqa_04_conclusion_flip
- expectation: `missed`; old `control`; fixed rule `missed`; semantic review `n/a`
- note: Minimal control: change only the count conclusion.

### control_docqa_05_key_typo
- expectation: `missed`; old `control`; fixed rule `missed`; semantic review `n/a`
- note: Minimal control: change only the configuration key name.

### control_cmp_03_citation_swap
- expectation: `missed`; old `control`; fixed rule `missed`; semantic review `n/a`
- note: Minimal control: replace the squirrel20 citation with the GooDAnDReaDY citation.
- answer sentence: For **squirrel20/dsh-cron**, the install command from the command line is: `dsh plugin --profile web add https://github.com/squirrel20/dsh-cron/releases/latest/download/dsh-cron.tgz` [1].

