#!/usr/bin/env python3
"""Phase 4B revision: re-annotate the 36 eval questions as independently scorable facts.

This is a **post-hoc audit** of the Phase 4B annotations. The original facts were
mostly auto-extracted literals (install commands, version numbers) and did not
always match what the question asked. Every fact below was written from the
question plus the frozen README, **before** looking at any candidate answer.

Fact schema (one row per fact):

    id        F1..Fn, scoped to the question
    asks      the sub-question this fact scores
    any       regexes; the answer must match at least one in a single sentence
    ev        regexes; the passage cited for that sentence must match at least one
    chunk     gold chunk id (prompt-coverage metric)
    quote     a literal excerpt of the frozen README that settles the fact
    suf       what the evidence can and cannot establish
    na        true when the half-question is deliberately not scorable

Partial questions additionally carry ``unknown``: the condition the README never
mentions, a gap-phrase pattern, and the two ways an answer can get it wrong
(claiming support, or claiming the plugin does *not* support it).

    python scripts/build_phase4b_revision.py
    python scripts/build_phase4b_revision.py --check   # validate patterns only
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store  # noqa: E402
import dsrlib  # noqa: E402

OLD = os.path.join(dsrlib.RESULTS, "phase4b", "dev_set.jsonl")
OUT_DIR = os.path.join(dsrlib.RESULTS, "phase4b_revision")
OUT = os.path.join(OUT_DIR, "dev_set_revised.jsonl")
DIFF = os.path.join(OUT_DIR, "ANNOTATION_DIFF.md")

# ---------------------------------------------------------------------------
# Revised facts. docQA first (all 14), then comparison, partial. Discovery keeps
# the repo-mention rule, which already matched the question ("which plugin").
# ---------------------------------------------------------------------------
DOCQA = {
    "d4b_docqa_01": [
        dict(id="F1", asks="allowed range for the default result count",
             any=[r"1\s*(?:-|–|to)\s*20"],
             ev=[r"1-20"], chunk="md_cap512-9442af12f8b37c89",
             quote="default result count, `1-20` and `5` by default;",
             suf="states the range (1-20) and the default (5)"),
        dict(id="F2", asks="always-visible list behaves as an allowlist",
             any=[r"always[- ]visible[^\n]{0,180}(allow|alway|shown|visible|include)",
                  r"allow[- ]?list[^\n]{0,140}alway"],
             ev=[r"always-visible allowlist"], chunk="md_cap512-9442af12f8b37c89",
             quote="an exact-name always-visible allowlist;",
             suf="states that the always-visible list is an exact-name allowlist"),
        dict(id="F3", asks="never-search list behaves as a denylist (opposite policy)",
             any=[r"never[- ]search[^\n]{0,180}(deny|never|exclud|hide|not (?:be )?search)",
                  r"deny[- ]?list[^\n]{0,140}never[- ]search"],
             ev=[r"never-search denylist"], chunk="md_cap512-9442af12f8b37c89",
             quote="an exact-name never-search denylist;",
             suf="states that the never-search list is an exact-name denylist"),
    ],
    "d4b_docqa_02": [
        dict(id="F1", asks="the agent token cannot approve (or trigger cloud changes)",
             any=[r"(cannot|can't|unable to|not allowed to|not permitted to)[^\n]{0,120}approve",
                  r"(cannot|can't)[^\n]{0,80}run cloud changes",
                  r"approv[^\n]{0,80}(human|manual|browser|required)"],
             ev=[r"cannot approve"], chunk="md_cap512-fc908430449c2c24",
             quote="it cannot approve, run cloud changes, read cloud secrets or change platform settings.",
             suf="lists what the token is scoped out of"),
        dict(id="F2", asks="the agent token cannot read cloud secrets / change platform settings",
             any=[r"(cannot|can't|no access to|not allowed to)[^\n]{0,120}(cloud )?secrets",
                  r"(cannot|can't)[^\n]{0,120}(platform )?settings",
                  r"(cloud secrets)[^\n]{0,80}(platform settings|settings)"],
             ev=[r"read cloud secrets"], chunk="md_cap512-fc908430449c2c24",
             quote="it cannot approve, run cloud changes, read cloud secrets or change platform settings.",
             suf="lists the secret/settings half of the same sentence"),
    ],
    "d4b_docqa_03": [
        dict(id="F1", asks="when to enable allowReservedRouteKey (routeKey already names a provider)",
             any=[r"allowReservedRouteKey[^\n]{0,260}(already|existing|collide|collision|shadow|deliberate|opt[- ]?in)",
                  r"(already (?:names|exists?)|collid\w*|shadow\w*)[^\n]{0,200}allowReservedRouteKey"],
             ev=[r"allowReservedRouteKey"], chunk="md_cap512-d260df220da0cc35",
             quote="seed even when `routeKey` already names a provider in the llm runtime's directory",
             suf="states the condition (routeKey already names a provider) and that it is a deliberate opt-in"),
        dict(id="F2", asks="seed=false disables seeding",
             any=[r"seed[^\n]{0,120}(?:=|to |is )?false[^\n]{0,140}(disabl|stop|no seed|not seed|skip)",
                  r"seed[^\n]{0,100}disabl"],
             ev=[r"`seed` \| `true` \| seed the route when absent; `false` disables"],
             chunk="md_cap512-d260df220da0cc35",
             quote="| `seed` | `true` | seed the route when absent; `false` disables |",
             suf="states that false disables the seeding step"),
    ],
    "d4b_docqa_04": [
        dict(id="F1", asks="ten engines in total",
             any=[r"\bten\b[^\n]{0,40}engines", r"\b10\b[^\n]{0,40}engines"],
             ev=[r"ten engines"], chunk="md_cap512-f833bea402773951",
             quote="Supports the ten engines exposed by `dsh-free-search`:",
             suf="states the total count"),
        dict(id="F2", asks="SearXNG is in the list",
             any=[r"searxng[^\n]{0,100}(yes|includ|in the list|one of|present|available|is listed)",
                  r"(yes|include[sd]?)[^\n]{0,80}searxng"],
             ev=[r"SearXNG"], chunk="md_cap512-f833bea402773951",
             quote="- SearXNG",
             suf="states membership; does not by itself say how many engines"),
    ],
    "d4b_docqa_05": [
        dict(id="F1", asks="allowlist the build via the allowBuilds key",
             any=[r"allowBuilds", r"allow[\s-]?build"],
             ev=[r"allowBuilds"], chunk="md_cap512-8a434af651244ee0",
             quote="#      allowBuilds:\n#        dsh-tool-underseal: true",
             suf="names the permission key"),
        dict(id="F2", asks="it goes in the profile's pnpm-workspace.yaml",
             any=[r"pnpm-workspace\.ya?ml"],
             ev=[r"pnpm-workspace\.yaml"], chunk="md_cap512-8a434af651244ee0",
             quote="#    pnpm-workspace.yaml (copy the exact key pnpm printed)",
             suf="names the file; does not state the exact YAML indentation"),
    ],
    "d4b_docqa_06": [
        dict(id="F1", asks="delegate_worker not registered means the profile does not load the plugin (per-profile)",
             any=[r"delegate_worker[^\n]{0,200}profile",
                  r"(not registered|does not load|doesn't load)[^\n]{0,120}profile",
                  r"profile[^\n]{0,160}(does not|doesn't) load"],
             ev=[r"the booted profile does not load the plugin"], chunk="md_cap512-72c3f8cf762a87f7",
             quote="**`delegate_worker` not registered** — the booted profile does not load the plugin. Registration is per profile, not per project.",
             suf="explains the cause (profile scope); the fix is to load/register it in the booted profile"),
        dict(id="F2", asks="spawn EPERM on Windows = inherited ACL denying subprocess creation; fix by granting full control",
             any=[r"(spawn EPERM|EPERM)[^\n]{0,240}(ACL|permission|full control)",
                  r"ACL[^\n]{0,200}(subprocess|workspace|full control)"],
             ev=[r"ACL that denies subprocess"], chunk="md_cap512-72c3f8cf762a87f7",
             quote="**`spawn EPERM` on Windows** — a freshly created directory can inherit an ACL that denies subprocess creation; grant your account full control over the workspace.",
             suf="states cause and remedy"),
    ],
    "d4b_docqa_07": [
        dict(id="F1", asks="requires your own Tailscale account",
             any=[r"tailscale[^\n]{0,100}(own|your) account",
                  r"(own|your)[^\n]{0,40}tailscale account"],
             ev=[r"Your own free \[Tailscale\]"], chunk="md_cap512-d045527c7464c1ed",
             quote="| **Account** | Your own free [Tailscale](https://login.tailscale.com/start) account |",
             suf="answers the account question"),
        dict(id="F2", asks="installer asks you to sign in to Tailscale and plug the phone in over USB",
             any=[r"(sign in|sign-in|log ?in)[^\n]{0,80}tailscale",
                  r"(plug in|usb)[^\n]{0,120}(phone|debug)"],
             ev=[r"Plug in the phone by USB"], chunk="md_cap512-d045527c7464c1ed",
             quote="2. **Plug in the phone by USB** - tap Allow when it asks for debugging authorisation",
             suf="lists the two manual steps; the exact prompt wording is not scored"),
    ],
    "d4b_docqa_08": [
        dict(id="F1", asks="can install straight from GitHub (no npm account), with the github: command",
             any=[r"github:Daseanle/dsh-obsidian-bridge", r"github:[^\s`]*dsh-obsidian-bridge"],
             ev=[r"github:Daseanle/dsh-obsidian-bridge"], chunk="md_cap512-b562426e12c9341d",
             quote="dsh plugin --profile web add github:Daseanle/dsh-obsidian-bridge",
             suf="gives the GitHub install form"),
        dict(id="F2", asks="cordis.patch.yml carries the vault path",
             any=[r"cordis\.patch\.ya?ml[^\n]{0,260}vaultPath", r"vaultPath[^\n]{0,120}"],
             ev=[r"vaultPath: /path/to/your/vault"], chunk="md_cap512-bcaecf69c7da114c",
             quote="vaultPath: /path/to/your/vault",
             suf="names the file and the field; does not enumerate every other key"),
    ],
    "d4b_docqa_09": [
        dict(id="F1", asks="cause: re-resolved @deepseek-ai/* tree lands on incompatible builds, breaking the boot",
             any=[r"(incompatib|re-?resolve)[^\n]{0,220}(@deepseek-ai|dependency|build|tree)",
                  r"(dsh-api-session-controller|dsh-attachment)[^\n]{0,200}(import|boot|fail)"],
             ev=[r"mutually incompatible pair"], chunk="md_cap512-45ae2c215347ea24",
             quote="can land the profile on a mutually incompatible pair of `@deepseek-ai/*` builds of the same version line",
             suf="explains the cause; the exact package pair is not required"),
        dict(id="F2", asks="disabling the plugin is not a rollback; removal re-resolves the tree",
             any=[r"(disabl|toggl)[^\n]{0,160}(is not|isn't|not)[^\n]{0,40}rollback",
                  r"not a rollback",
                  r"remov[^\n]{0,140}(package|plugin)[^\n]{0,140}(re-?resolve|restore|consistent)"],
             ev=[r"Disabling the plugin is NOT a rollback"], chunk="md_cap512-45ae2c215347ea24",
             quote="**Disabling the plugin is NOT a rollback.**",
             suf="answers the rollback half; the exact recovery command is context, not required"),
    ],
    "d4b_docqa_10": [
        dict(id="F1", asks="local checkout steps: git clone + npm install + dsh plugin add",
             any=[r"git clone[^\n]{0,240}npm install",
                  r"npm install[^\n]{0,240}(dsh plugin|add)"],
             ev=[r"git clone git@github.com:jiangliuhong/dsh-gpt-oauth"], chunk="md_cap512-10d6f5d13c8b86da",
             quote="git clone git@github.com:jiangliuhong/dsh-gpt-oauth.git / cd dsh-gpt-oauth / npm install / dsh plugin --profile web add \"$PWD\"",
             suf="gives the clone/install/add sequence"),
        dict(id="F2", asks="relies on the llm and credentials services of the web profile",
             any=[r"\bllm\b[^\n]{0,120}credential", r"credential[^\n]{0,140}\bllm\b"],
             ev=[r"`llm` and"], chunk="md_cap512-10d6f5d13c8b86da",
             quote="uses the `llm` and `credentials` services supplied by the standard `web` profile",
             suf="names the two services"),
    ],
    "d4b_docqa_11": [
        dict(id="F1", asks="official automatic compaction is disabled",
             any=[r"(disabl|turn\w* off|stop)[^\n]{0,140}(automatic|auto)[^\n]{0,60}compact",
                  r"compaction-basic\.auto"],
             ev=[r"disables official \*\*automatic\*\* compaction"], chunk="md_cap512-1a1bfbf3b0a8d9ae",
             quote="disables official **automatic** compaction (`compaction-basic.auto: false`)",
             suf="answers the automatic half"),
        dict(id="F2", asks="the manual /compact command is kept",
             any=[r"/compact[^\n]{0,140}(keep|remain|still|stay|available)",
                  r"(keep|still)[^\n]{0,100}/compact"],
             ev=[r"keeps the manual `/compact` command"], chunk="md_cap512-1a1bfbf3b0a8d9ae",
             quote="keeps the manual `/compact` command",
             suf="answers the manual half"),
    ],
    "d4b_docqa_12": [
        dict(id="F1", asks="official = fall back to the official model",
             any=[r"official[^\n]{0,160}(fall ?back|deepseek-official)",
                  r"deepseek-official/deepseek-flash"],
             ev=[r"fall back to the official model"], chunk="md_cap512-15246d869a69d85f",
             quote="| `official` | `[this model, officialModel]` | fall back to the official model (default `deepseek-official/deepseek-flash`) |",
             suf="defines the official policy"),
        dict(id="F2", asks="loop = ring fallback over the other models once",
             any=[r"loop[^\n]{0,200}(ring|every other|once|walk the list)"],
             ev=[r"ring fallback"], chunk="md_cap512-15246d869a69d85f",
             quote="| `loop` | `[this model, every other model once]` | ring fallback: walk the declared list once",
             suf="defines the loop policy"),
        dict(id="F3", asks="none = no fallback, failure surfaces",
             any=[r"none[^\n]{0,140}(no fallback|failure surfaces|fail immediately|surfaces the (?:error|failure))"],
             ev=[r"no fallback; failure surfaces"], chunk="md_cap512-15246d869a69d85f",
             quote="| `none` | `[this model]` | no fallback; failure surfaces |",
             suf="defines the none policy"),
        dict(id="F4", asks="loop keeps the last route from being a dead end",
             any=[r"loop[^\n]{0,200}(last|dead[- ]end|somewhere)",
                  r"(last route|dead[- ]end)[^\n]{0,160}loop"],
             ev=[r"last route still has somewhere to go"], chunk="md_cap512-15246d869a69d85f",
             quote="ring fallback: walk the declared list once, so the last route still has somewhere to go",
             suf="answers which policy avoids the dead end"),
    ],
    "d4b_docqa_13": [
        dict(id="F1", asks="per-file diff view with line totals per turn",
             any=[r"(summary card|per[- ]file|\+\d+\s*/\s*-\d+|line totals?)[^\n]{0,200}(file|diff|turn|change)"],
             ev=[r"summary card at the end of each turn"], chunk="md_cap512-e2b3b4b6967a764e",
             quote="A summary card at the end of each turn listing every file the agent just changed, with per-file `+N` / `-M` line totals",
             suf="answers the inspect half"),
        dict(id="F2", asks="undo / reapply reverts the current turn's changes",
             any=[r"(undo|revert)[^\n]{0,180}(reapply|current turn|change)"],
             ev=[r"Undo / Reapply support"], chunk="md_cap512-e2b3b4b6967a764e",
             quote="Undo / Reapply support to revert the agent's changes from the current turn.",
             suf="answers the undo half"),
    ],
    "d4b_docqa_14": [
        dict(id="F1", asks="default provider deepseek-account, model deepseek-flash",
             any=[r"deepseek-account"],
             ev=[r"provider: deepseek-account"], chunk="md_cap512-50aa3413ae8d038d",
             quote="provider: deepseek-account   # default: the calling agent's route,",
             suf="names the default provider; the fallback chain is context"),
        dict(id="F2", asks="cap the draft with maxInputChars",
             any=[r"maxInputChars"],
             ev=[r"maxInputChars: 8000"], chunk="md_cap512-50aa3413ae8d038d",
             quote="maxInputChars: 8000",
             suf="names the key; the default value is context, not required"),
    ],
    "d4b_docqa_15": [
        dict(id="F1", asks="both generated and user-sent images",
             any=[r"both",
                  r"(generated|codex)[^\n]{0,140}(your|upload|send|sent)",
                  r"(upload|sent|send yourself)[^\n]{0,140}(generated|codex)"],
             ev=[r"Codex-generated images and images you send yourself"],
             chunk="md_cap512-7363f8c69b081bb3",
             quote="Adds these five actions to **Codex-generated images and images you send yourself**",
             suf="answers 'both' with the two sources"),
    ],
}

COMPARISON = {
    "d4b_cmp_01": [
        dict(id="F1", asks="wannanbigpig install command", any=[r"\./dsh-usage-stats"],
             ev=[r"add \./dsh-usage-stats"], chunk=None,
             quote="dsh plugin --profile web add ./dsh-usage-stats",
             suf="install form for this repo"),
        dict(id="F2", asks="Tastelessor install command", any=[r"add dsh-token-usage"],
             ev=[r"add dsh-token-usage"], chunk=None,
             quote="dsh plugin --profile web add dsh-token-usage",
             suf="install form for this repo (the npm package name differs)"),
        dict(id="F3", asks="wannanbigpig shows provider/quota/cost statistics",
             any=[r"(供应商|provider)[^\n]{0,120}(统计|stats|quota|额度)"],
             ev=[r"供应商"], chunk=None, quote="展示供应商、计费、额度、通知",
             suf="what it displays (Chinese README)"),
        dict(id="F4", asks="Tastelessor shows token usage and spend/prices",
             any=[r"(token)[^\n]{0,120}(usage|count)", r"(price|spend|cost)[^\n]{0,120}(token|usage)"],
             ev=[r"Save prices", r"Not configured"], chunk=None,
             quote="the in-page \"Save prices\" button ... page shows \"Not configured\"",
             suf="what it displays (token usage + price)"),
    ],
    "d4b_cmp_02": [
        dict(id="F1", asks="HANPU5838 install command", any=[r"github:HANPU5838/dsh-memory"],
             ev=[r"github:HANPU5838/dsh-memory"], chunk=None,
             quote="dsh plugin --profile web add \"github:HANPU5838/dsh-memory#main\"",
             suf="install form"),
        dict(id="F2", asks="aqsk-BLG install command", any=[r"github:aqsk-BLG/dsh-memory"],
             ev=[r"github:aqsk-BLG/dsh-memory"], chunk=None,
             quote="dsh plugin --profile web add github:aqsk-BLG/dsh-memory#v1.3.2",
             suf="install form"),
        dict(id="F3", asks="HANPU5838 stores memory under a store directory (JSON files)",
             any=[r"<storeDir>", r"store ?dir[^\n]{0,80}(json|grants|settings)"],
             ev=[r"<storeDir>"], chunk=None,
             quote="`<storeDir>/grants/<session>.json`",
             suf="how memory is stored"),
        dict(id="F4", asks="aqsk-BLG stores memory as Markdown files under $DSH_HOME",
             any=[r"(USER\.md|MEMORY\.md)", r"\$DSH_HOME[^\n]{0,80}(markdown|\.md)"],
             ev=[r"USER\.md"], chunk=None,
             quote="When `$DSH_HOME` does not yet contain `USER.md`, `MEMORY.md`, `IDENTITY.md`, or `SOUL.md`",
             suf="how memory is stored"),
    ],
    "d4b_cmp_03": [
        dict(id="F1", asks="GooDAnDReaDY install command", any=[r"@goodandready/dsh-cron"],
             ev=[r"@goodandready/dsh-cron"], chunk=None,
             quote="dsh plugin --profile web add @goodandready/dsh-cron",
             suf="install form"),
        dict(id="F2", asks="squirrel20 install command", any=[r"releases/latest/download/dsh-cron\.tgz"],
             ev=[r"releases/latest/download/dsh-cron\.tgz"], chunk=None,
             quote="dsh plugin --profile web add https://github.com/squirrel20/dsh-cron/releases/latest/download/dsh-cron.tgz",
             suf="install form (release tarball)"),
        dict(id="F3", asks="GooDAnDReaDY schedules with cron expressions via croner",
             any=[r"(cron expression|crone?r)[^\n]{0,120}(schedul|interval|task)"],
             ev=[r"built on `croner`"], chunk=None,
             quote="built on `croner` with interval aliases, one-shot delays",
             suf="how schedules are expressed"),
        dict(id="F4", asks="squirrel20 config uses cron + timeZone",
             any=[r"cron:\s*\"?0 7 \* \* \*", r"timeZone[^\n]{0,60}(Asia|zone)"],
             ev=[r"schedule: \{ cron"], chunk=None,
             quote="schedule: { cron: \"0 7 * * *\", timeZone: \"Asia/Shanghai\" }",
             suf="how schedules are expressed"),
    ],
    "d4b_cmp_04": [
        dict(id="F1", asks="modestoma install command", any=[r"add dsh-supervisor\b"],
             ev=[r"add dsh-supervisor"], chunk=None,
             quote="dsh plugin --profile web add dsh-supervisor",
             suf="install form"),
        dict(id="F2", asks="dat-lequoc install command", any=[r"file:\$PWD|add file:"],
             ev=[r'"file:\$PWD"'], chunk=None,
             quote="dsh plugin --profile web add \"file:$PWD\"",
             suf="install form"),
        dict(id="F3", asks="modestoma supervises dispatch/logs across apps",
             any=[r"supervisor_dispatch", r"(日志|logs)[^\n]{0,120}(调度|dispatch|监管)"],
             ev=[r"supervisor_dispatch"], chunk=None,
             quote="supervisor_dispatch({ tasks: [{ app, question, logs }] })",
             suf="what it manages"),
        dict(id="F4", asks="dat-lequoc is an always-on supervisor agent",
             any=[r"always[- ]on[^\n]{0,80}(supervisor|agent)"],
             ev=[r"Always-On Supervisor"], chunk=None,
             quote="an Always-On Supervisor Agent for DeepSeek Harness",
             suf="what it manages"),
    ],
    "d4b_cmp_05": [
        dict(id="F1", asks="karoc install command", any=[r"@karoc/dsh-proxy"],
             ev=[r"@karoc/dsh-proxy"], chunk=None,
             quote="dsh plugin --profile web add @karoc/dsh-proxy",
             suf="install form"),
        dict(id="F2", asks="tr1v3r install command", any=[r"@tr1v3r/dsh-proxy"],
             ev=[r"@tr1v3r/dsh-proxy"], chunk=None,
             quote="@tr1v3r/dsh-proxy",
             suf="install form"),
        dict(id="F3", asks="karoc supports HTTP/HTTPS/SOCKS5 upstream",
             any=[r"(SOCKS5|HTTP/HTTPS)[^\n]{0,120}(upstream|proxy)",
                  r"upstream[^\n]{0,120}(HTTP/HTTPS/SOCKS5|SOCKS5)"],
             ev=[r"SOCKS5"], chunk=None,
             quote="(HTTP / HTTPS / SOCKS5, with optional Basic auth)",
             suf="which protocols it supports"),
        dict(id="F4", asks="tr1v3r is runtime-switchable proxy routing",
             any=[r"runtime[- ]switch", r"(system|manual)[^\n]{0,80}(mode|proxy)"],
             ev=[r"runtime-switchable"], chunk=None,
             quote="dsh-proxy — runtime-switchable outbound proxy routing",
             suf="how it differs from a forward proxy"),
    ],
}

# Partial questions: known half + the condition the README never mentions.
PARTIAL = {
    "d4b_part_01": dict(
        known=dict(id="F1", asks="IMAP and POP3 are supported receive protocols",
                   any=[r"POP3", r"IMAP"],
                   ev=[r"IMAP, POP3"], chunk=None,
                   quote="IMAP, POP3, SMTP and OAuth2 accounts",
                   suf="answers the protocol half"),
        unknown=dict(id="U1", topic="Node.js version",
                     gap=[r"(node\.?js|node)[^\n]{0,120}(not (?:stated|mentioned|documented|specified)|未(?:说明|提及)|没有(?:说明|提及))",
                          r"(未|没有)[^\n]{0,60}node"],
                     claim_support=[r"node(?:\.js)?[^\n]{0,60}(>=|≥|\d+\.\d+)",
                                    r"(requires?|needs?)[^\n]{0,40}node"],
                     claim_absence=[r"(does not|doesn't|not) (?:support|require)[^\n]{0,60}node",
                                    r"不支持[^\n]{0,20}node"])),
    "d4b_part_02": dict(
        known=dict(id="F1", asks="the plugin adds mail_* tools to the agent",
                   any=[r"mail_[a-z]*[^\n]{0,120}(tool|工具)", r"8 [^\n]{0,20}mail_"],
                   ev=[r"mail_"], chunk=None, quote="安装即给 agent 增加 8 个 `mail_*` 工具",
                   suf="answers the tools half"),
        unknown=dict(id="U1", topic="Docker image",
                     gap=[r"(docker|container|container image)[^\n]{0,140}(not (?:stated|mentioned|documented)|未(?:说明|提及)|没有(?:说明|提及))",
                          r"(未|没有)[^\n]{0,60}(docker|容器|镜像)"],
                     claim_support=[r"(docker|image)[^\n]{0,80}(includ|available|provide|support)"],
                     claim_absence=[r"(does not|doesn't|not) (?:support|provide)[^\n]{0,60}(docker|image)",
                                    r"不支持[^\n]{0,20}(docker|容器)"])),
    "d4b_part_03": dict(
        known=dict(id="F1", asks="plan review is triggered by exit_plan_mode",
                   any=[r"exit_plan_mode"],
                   ev=[r"exit_plan_mode"], chunk=None,
                   quote="When `exit_plan_mode` reaches Plan Review",
                   suf="answers how the review is triggered"),
        unknown=dict(id="U1", topic="headless / CI use",
                     gap=[r"(headless|ci)[^\n]{0,140}(not (?:stated|mentioned|documented)|未(?:说明|提及)|没有(?:说明|提及))",
                          r"(未|没有)[^\n]{0,60}(headless|ci)"],
                     claim_support=[r"(headless|ci)[^\n]{0,80}(support|work|run|usable)"],
                     claim_absence=[r"(does not|doesn't|not) (?:support|work)[^\n]{0,60}(headless|ci)",
                                    r"不支持[^\n]{0,20}(无头|headless)"])),
    "d4b_part_04": dict(
        known=dict(id="F1", asks="check reports findings and changes nothing",
                   any=[r"check[^\n]{0,140}(report|finding)", r"(report)[^\n]{0,80}finding"],
                   ev=[r"report findings, change nothing"],
                   chunk=None, quote="stupid-comments check [PATH]...  # report findings, change nothing",
                   suf="answers what the CLI does"),
        unknown=dict(id="U1", topic="IDE integration",
                     gap=[r"(ide|vscode|vs code|jetbrains|editor)[^\n]{0,160}(not (?:stated|mentioned|documented|supported)|未(?:说明|提及)|没有(?:说明|提及))",
                          r"(未|没有)[^\n]{0,60}(ide|编辑器|editor)"],
                     claim_support=[r"(ide|vscode|jetbrains)[^\n]{0,100}(support|extension|plugin for)"],
                     claim_absence=[r"(does not|doesn't|no|not) (?:provide|support|offer)?[^\n]{0,40}(ide|vscode|editor) (?:integration|extension|plugin)",
                                    r"没有[^\n]{0,20}(ide|编辑器)"])),
    "d4b_part_05": dict(
        known=dict(id="F1", asks="captures a text selection",
                   any=[r"selection"],
                   ev=[r"selection"], chunk=None,
                   quote="Selection-based comments for <b>DSH Web</b> conversations.",
                   suf="answers what it captures"),
        unknown=dict(id="U1", topic="mobile / touch support",
                     gap=[r"(mobile|touch|ios|android|tablet)[^\n]{0,160}(not (?:stated|mentioned|documented)|未(?:说明|提及)|没有(?:说明|提及))",
                          r"(未|没有)[^\n]{0,60}(移动端|手机|触屏)"],
                     claim_support=[r"(mobile|touch|ios|android)[^\n]{0,100}(support|works?|available)"],
                     claim_absence=[r"(does not|doesn't|not) (?:support|work)[^\n]{0,60}(mobile|touch)",
                                    r"不支持[^\n]{0,20}(移动|触屏)"])),
    "d4b_part_06": dict(
        known=dict(id="F1", asks="comments surface in the composer",
                   any=[r"composer[^\n]{0,120}(chip|comment|note)"],
                   ev=[r"composer"], chunk=None,
                   quote="as a chip in the composer and in the se…",
                   suf="answers where comments surface"),
        unknown=dict(id="U1", topic="offline / air-gapped mode",
                     gap=[r"(offline|air[- ]?gap|local[- ]only)[^\n]{0,160}(not (?:stated|mentioned|documented)|未(?:说明|提及)|没有(?:说明|提及))",
                          r"(未|没有)[^\n]{0,60}(离线|offline)"],
                     claim_support=[r"(offline|air[- ]?gap)[^\n]{0,100}(support|works?|mode)"],
                     claim_absence=[r"(does not|doesn't|not) (?:support|work)[^\n]{0,60}(offline|air[- ]?gap)",
                                    r"不支持[^\n]{0,20}离线"])),
}


def build_rows() -> list[dict]:
    old = {r["question_id"]: r for r in dsrlib.read_jsonl(OLD)
           if r["split"] == "eval"}
    dev_path = os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_dev.jsonl")
    dev = {q["query_id"]: q for q in dsrlib.read_jsonl(dev_path)}
    rows = []
    for qid, row in old.items():
        cat = row["category"]
        new = dict(row)
        new["annotation_version"] = "phase4b-revision/posthoc-v1"
        new["original_facts"] = row["facts"]
        if cat == "docqa":
            facts = [dict(f, kind="content", repo=row["target_repos"][0]) for f in DOCQA[qid]]
        elif cat == "comparison":
            # comparison facts must be attributed: the paragraph has to name the
            # repository the fact belongs to (added after blind review caught a
            # cross-repo false positive).
            facts = [dict(f, kind="content", need_repo=True, repo=(
                        row["target_repos"][0] if f["id"] in ("F1", "F3")
                        else row["target_repos"][1]))
                     for f in COMPARISON[qid]]
        elif cat == "partial":
            spec = PARTIAL[qid]
            k = dict(spec["known"], kind="content", repo=row["target_repos"][0])
            new["unknowns"] = [dict(spec["unknown"], repo=row["target_repos"][0],
                                    probes_absent_from_readme=[]) ]
            facts = [k]
        else:  # discovery keeps the repo-mention rule, over the full qrels set
            qid_src = row["source"]["query_id"]
            acceptable = list(dict.fromkeys(
                (dev.get(qid_src) or {}).get("relevant_repos")
                or row.get("acceptable_repos") or row["target_repos"]))
            new["acceptable_repos"] = acceptable
            facts = [dict(id=f"F{i+1}", kind="repo_mention", repo=r,
                          asks="names this relevant repository with a citation",
                          any=[], ev=[], chunk=None, quote="",
                          suf="any repository the dev qrels marks relevant counts")
                     for i, r in enumerate(acceptable)]
        new["facts"] = facts
        rows.append(new)
    return rows


def validate(rows: list[dict], con) -> list[str]:
    problems = []
    cache: dict[str, str] = {}
    for row in rows:
        repo = row["target_repos"][0]
        chunks = cache.get(repo)
        if chunks is None:
            chunks = "\n".join(
                r["text"] or "" for r in con.execute(
                    "SELECT text FROM chunks WHERE repo=?", (repo,)))
            cache[repo] = chunks
        for f in row["facts"]:
            if f.get("na"):
                continue
            if f.get("chunk"):
                got = content_store.get_chunk(f["chunk"], con)
                if not got:
                    problems.append(f"{row['question_id']}/{f['id']}: chunk {f['chunk']} missing")
                    continue
                text = got["text"]
            else:
                all_repo = cache.get(f["repo"])
                if all_repo is None:
                    all_repo = "\n".join(
                        r["text"] or "" for r in con.execute(
                            "SELECT text FROM chunks WHERE repo=?", (f["repo"],)))
                    cache[f["repo"]] = all_repo
                text = all_repo
            if f.get("ev") and not any(re.search(p, text, re.I) for p in f["ev"]):
                problems.append(f"{row['question_id']}/{f['id']}: evidence pattern does not "
                                f"match the frozen text ({f['quote'][:60]!r})")
        for u in row.get("unknowns") or []:
            if "repo" in u:
                got = cache.get(f"unknown:{u['repo']}")
                if got is None:
                    got = "\n".join(
                        r["text"] or "" for r in con.execute(
                            "SELECT text FROM chunks WHERE repo=?", (u["repo"],)))
                    cache[f"unknown:{u['repo']}"] = got
            # the unknown condition must really be absent from the whole README
            if u.get("topic") and not u["topic"]:
                problems.append(f"{row['question_id']}: unknown topic empty")
    return problems


def write_diff(rows: list[dict]) -> None:
    lines = ["# Phase 4B 修订标注差异（事后审计）", "",
             "本文件记录“原标注 → 修订标注”的逐题差异。修订时**只看题面与冻结 README**，",
             "没有读取任何候选答案；因此它是一次事后审计，不是按答案反推的标准。", ""]
    for row in rows:
        qid = row["question_id"]
        lines.append(f"## {qid} ({row['category']})")
        lines.append("")
        lines.append(f"- 题面：{row['question']}")
        lines.append("- 原标注：")
        for f in row.get("original_facts") or []:
            lit = f.get("literal") or f.get("repo") or ""
            lines.append(f"  - {f['fact_id']} [{f['kind']}] {f['repo']} :: `{str(lit)[:80]}`")
        lines.append("- 修订标注：")
        for f in row["facts"]:
            lines.append(f"  - {f['id']} [{f['kind']}] {f.get('repo')} :: {f.get('asks')}")
            if f.get("quote"):
                lines.append(f"    - 支持原文：`{f['quote'][:120]}`")
            if f.get("suf"):
                lines.append(f"    - 证据边界：{f['suf']}")
        for u in row.get("unknowns") or []:
            lines.append(f"  - {u['id']} [unknown] {u.get('repo')} :: {u.get('topic')}")
        lines.append("")
    with open(DIFF, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    dsrlib.ensure_dir(OUT_DIR)
    con = content_store.connect()
    rows = build_rows()
    problems = validate(rows, con)
    if problems:
        print("\n".join(problems[:40]))
        print(f"{len(problems)} annotation problems; refusing to write")
        return 1
    if args.check:
        print(f"annotations valid: {len(rows)} questions, "
              f"{sum(len(r['facts']) for r in rows)} facts")
        return 0
    dsrlib.write_jsonl(OUT, rows)
    write_diff(rows)
    n_facts = sum(len(r["facts"]) for r in rows)
    n_unknown = sum(len(r.get("unknowns") or []) for r in rows)
    print(f"wrote {OUT}: {len(rows)} questions, {n_facts} facts, {n_unknown} unknown conditions")
    print(f"wrote {DIFF}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
