#!/usr/bin/env python3
"""Batch-046 judge: build data/phase3c/out/batch_046.jsonl and self-validate.

Validation mirrors scripts/phase3c_judging.py::_validate and verify_quote:
  - one record per card, pair_id verbatim, schema literal, label in LABELS
  - rationale >= 8 chars
  - positive labels carry evidence with non-empty quotes
  - quotes are >= 12 chars, appear verbatim in the frozen README and in the chunk
  - constraint statuses in {satisfied, missing, unconfirmed}
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BATCH = os.path.join(HERE, "data", "phase3c", "batches", "batch_046.json")
OUT = os.path.join(HERE, "data", "phase3c", "out", "batch_046.jsonl")
JUDGE = "deepseek-flash"
SCHEMA = "phase3c-judgment/v1"
WS = re.compile(r"\s+")


def norm(s):
    return WS.sub(" ", s or "").strip()


def ev(chunk_id, heading_path, quote):
    return {"chunk_id": chunk_id, "heading_path": heading_path, "quote": quote}


def rec(pair_id, label, rationale, constraints, evidence, context_used):
    return {
        "schema": SCHEMA,
        "pair_id": pair_id,
        "label": label,
        "rationale": rationale,
        "constraints": constraints,
        "evidence": evidence,
        "context_used": context_used,
        "judge": JUDGE,
    }


C = {}  # shorthand for constraint

RECORDS = [
    # ---------------------------------------------------- q-troubleshooting-010
    rec(
        "q-troubleshooting-010__387617119_mimo-voice-report",
        "not_relevant",
        "A MiMo TTS plugin that speaks a completion notice and rewrites the last assistant "
        "message into one or two spoken sentences; nothing rewrites reasoning paragraphs into "
        "the chat history, and the README describes no summary model reverting to the "
        "deployment default on restart.",
        [
            {"constraint": "A component rewrites each finished reasoning paragraph into the chat history",
             "status": "missing",
             "note": "The summary step only converts the last assistant message into 1-2 speakable sentences for audio and pops up a bubble; it never writes into the chat history."},
            {"constraint": "Explains why the chosen summary model falls back to the deployment default when the host restarts",
             "status": "missing",
             "note": "`summaryModel` is a config key, but no restart fallback to a deployment default is documented."},
        ],
        [],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-010__Theflippy978_dsh-auto-rename",
        "not_relevant",
        "An automatic conversation-naming plugin: its reasoning handling only switches the title "
        "model's reasoning effort and raises its token cap; nothing rewrites reasoning paragraphs "
        "into the chat history, and no summary model reverting to the deployment default on "
        "restart is documented.",
        [
            {"constraint": "A component rewrites each finished reasoning paragraph into the chat history",
             "status": "missing",
             "note": "The only output is a conversation title; the reasoning material concerns the title model's effort level and 4096-token cap."},
            {"constraint": "Explains why the chosen summary model falls back to the deployment default when the host restarts",
             "status": "missing",
             "note": "Config is written through the host settings service; no summary-model default-on-restart behaviour is described."},
        ],
        [],
        "full_readme",
    ),
    # ---------------------------------------------------- q-troubleshooting-013
    rec(
        "q-troubleshooting-013__drscrewdriver_dsh-union-search",
        "partially_relevant",
        "Multi-engine keyless search suits the blocked network and the web profile, but the README "
        "puts engine choice in the settings-page dropdown, a `/union-search-engine` chat picker "
        "(a slash command) and a local browser switcher page, with no composer control - the exact "
        "interaction the user excluded.",
        [
            {"constraint": "Switch search engines from the composer, without opening Settings or typing a slash command",
             "status": "missing",
             "note": "Switching happens in the settings-page dropdown, the `/union-search-engine` popup command, or the tools/ local switcher page."},
            {"constraint": "Offers multiple search backends to hop between",
             "status": "satisfied",
             "note": "Multiple free keyless engines plus paid search APIs, with automatic fallback."},
            {"constraint": "Runs in the DSH web profile",
             "status": "satisfied",
             "note": "Registers a search provider into the web profile's ctx.web seam."},
            {"constraint": "Works on Node 20",
             "status": "unconfirmed",
             "note": "No Node minimum is stated; Node 24+ appears only as advice for proxy environment variables."},
        ],
        [ev("md_cap512-edb6a9f9ff3265ac", "dsh-union-search > English > Features",
            "**Popup Switch Command** — Type `/union-search-engine` in the chat: a picker opens with all engines; click one to switch (equivalent to the settings page + save)")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-013__DDDMUC_dsh-free-search",
        "partially_relevant",
        "A keyless multi-engine provider (41 engines with fallback) for the web profile, but "
        "switching is the settings-page dropdown, the `/free-search-engine` chat picker or a "
        "sidebar panel - all outside the composer, and the popup picker is the slash command the "
        "user rules out.",
        [
            {"constraint": "Switch search engines from the composer, without opening Settings or typing a slash command",
             "status": "missing",
             "note": "Switching is the settings-page dropdown, the `/free-search-engine` popup command, or the sidebar panel."},
            {"constraint": "Offers multiple search backends to hop between",
             "status": "satisfied",
             "note": "41 selectable engines, free keyless ones by default, with automatic fallback."},
            {"constraint": "Runs in the DSH web profile",
             "status": "satisfied",
             "note": "Registers a search provider into the web profile's ctx.web seam and mounts a settings card."},
            {"constraint": "Works on Node 20",
             "status": "unconfirmed",
             "note": "No Node minimum is stated; the README pins a DSH (engines.dsh) range instead."},
        ],
        [ev("md_cap512-d5baee183119d8a2", "dsh-free-search > English > Features > Engines and switching",
            "**Popup Switch Command** — Type `/free-search-engine` in the chat: a picker opens with all engines; click one to switch (equivalent to the settings page + save).")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-013__vidgewong_dsh-omniloop",
        "not_relevant",
        "It routes agent-loop engines (Claude Code, Codex, Pi, dsh's built-in loop) per session and "
        "does offer a composer picker, but those are execution engines, not web search backends: "
        "the plugin registers no search provider and never mentions search backends or blocked hosts.",
        [
            {"constraint": "Offers multiple web search backends to hop between",
             "status": "missing",
             "note": "The engines are agent loop runtimes, not search providers."},
            {"constraint": "Switch search engines from the composer",
             "status": "missing",
             "note": "The composer picker chooses an agent loop engine per session, not a search engine."},
            {"constraint": "Runs in the DSH web profile",
             "status": "satisfied",
             "note": "Install and removal commands target the web profile."},
            {"constraint": "Works on Node 20",
             "status": "unconfirmed",
             "note": "No Node minimum is stated."},
        ],
        [ev("md_cap512-8cc0ea4e37e8c575", "dsh-omniloop",
            "Pick an engine the way you pick a model: in the composer, when you start a session.")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-013__liustack_modsearch",
        "partially_relevant",
        "Keyless multi-engine search with automatic failover fits a network that blocks backends, "
        "but the engine pick is made in the Plugins-sidebar settings card or with `modsearch config "
        "set ...`, and the skill chooses engines itself; the README documents no composer picker.",
        [
            {"constraint": "Switch search engines from the composer, without opening Settings or typing a slash command",
             "status": "missing",
             "note": "Engine preference is set in the Plugins settings card or config file, and a skill selects the engine per query."},
            {"constraint": "Offers multiple search backends to hop between",
             "status": "satisfied",
             "note": "Eight engines, three keyless with zero setup, automatic failover across all configured engines."},
            {"constraint": "Runs in the DSH web profile",
             "status": "satisfied",
             "note": "Installs into the dsh web profile and its native search row runs on the engine chain."},
            {"constraint": "Works on Node 20",
             "status": "unconfirmed",
             "note": "No Node minimum is stated."},
        ],
        [ev("md_cap512-3b5c6503ba66cb86", "Installation",
            "Open **Plugins** in the dsh sidebar and pick `@liustack/modsearch`: pick the preferred engine, fill in an API key or a self-hosted endpoint, tick which engines join failover, hit save and it takes effect.")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-013__Gaozx1_dsh-web-search-engine",
        "partially_relevant",
        "Multi-engine keyless search for the web profile, but the engine picker is the Settings -> "
        "Search page, and the browser-fetch engines are documented as needing Node >= 22's built-in "
        "WebSocket, so neither the composer requirement nor the Node 20 environment is met.",
        [
            {"constraint": "Switch search engines from the composer, without opening Settings or typing a slash command",
             "status": "missing",
             "note": "The README's control is the Settings -> Search page: tick engines, reorder them, save."},
            {"constraint": "Offers multiple search backends to hop between",
             "status": "satisfied",
             "note": "Bing, DuckDuckGo, Mojeek, Google and Brave, merged or ordered fallback."},
            {"constraint": "Runs in the DSH web profile",
             "status": "satisfied",
             "note": "Registers provider web-search-multi into ctx.web and points the profile's searchProvider at it."},
            {"constraint": "Works on Node 20",
             "status": "missing",
             "note": "Browser fetching drives Chrome/Edge over the built-in WebSocket that only Node >= 22 provides."},
        ],
        [ev("md_cap512-82541f309fffdeb8", "dsh-web-search-engine > 它做什么",
            "- **设置页**：设置 → 搜索，勾选引擎、调顺序、填代理与凭据，保存即生效。"),
         ev("md_cap512-b983d979a5bbac86", "dsh-web-search-engine > 浏览器取数",
            "用 Node ≥ 22 内置的 `WebSocket`")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-013__skyhome000_dsh-free-web",
        "not_relevant",
        "A single search source: it scrapes Bing's public result page, falls back to its RSS view, "
        "then to a headless Chrome render. The composer button switches Web off/Smart/Always mode "
        "rather than choosing between backends, so there is no engine roster to hop across.",
        [
            {"constraint": "Offers multiple search backends to hop between",
             "status": "missing",
             "note": "One search source (Bing) with transport fallbacks; engine mode Auto/HTTP/Chrome selects a fetch route, not a backend."},
            {"constraint": "Switch search engines from the composer",
             "status": "missing",
             "note": "The composer toggle picks the per-session web mode (off/smart/always)."},
            {"constraint": "Runs in the DSH web profile",
             "status": "satisfied",
             "note": "Registers WebSearchProvider id free-web into ctx.web."},
            {"constraint": "Works on Node 20",
             "status": "satisfied",
             "note": "States Node.js 20+ on the host."},
        ],
        [ev("md_cap512-99144f7db81e0d5b", "dsh-free-web",
            "adds a per-session **Web off / Smart / Always** toggle next to the composer's permission control")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-013__MYCF711_dsh-websearch-direct",
        "partially_relevant",
        "Keyless multi-source search and fetch for the web profile, but engine/entry choice lives in "
        "a Settings -> Plugins card (which no longer renders on DSH >= 0.1.7) or in a hand-edited "
        "ui-config.json followed by a restart; there is no composer control, and the repo is archived.",
        [
            {"constraint": "Switch search engines from the composer, without opening Settings or typing a slash command",
             "status": "missing",
             "note": "Entries are switched in the plugin's settings card, or by editing ui-config.json / POSTing to its config route."},
            {"constraint": "Offers multiple search backends to hop between",
             "status": "satisfied",
             "note": "Engines are logical sources (GitHub/npm/HuggingFace/web search Bing, Baidu, DuckDuckGo) with route fallbacks."},
            {"constraint": "Runs in the DSH web profile",
             "status": "satisfied",
             "note": "Mounts a settings card and config HTTP route in the dsh web UI."},
            {"constraint": "Works on Node 20",
             "status": "unconfirmed",
             "note": "No Node minimum is stated."},
        ],
        [ev("md_cap512-a5ac69ddbaeb9dd5", "dsh-websearch-direct",
            "**v0.4 起内置设置卡片**：dsh Web UI → 设置 → 插件 → 「联网搜索（直连优先）」")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-013__scientificmaniac_dsh-ssh-vault",
        "not_relevant",
        "An SSH vault for agent remote-host access (Windows-only, DPAPI-protected); it registers SSH "
        "tools and a settings page for hosts, not a web search provider, and has no engines or "
        "composer control to switch between.",
        [
            {"constraint": "Offers multiple search backends to hop between",
             "status": "missing",
             "note": "No search provider at all; the plugin is about SSH hosts."},
            {"constraint": "Switch search engines from the composer",
             "status": "missing",
             "note": "Only SSH host management and model-facing SSH tools."},
        ],
        [],
        "excerpt",
    ),
    rec(
        "q-troubleshooting-013__DarlingC_dsh-freesearch",
        "partially_relevant",
        "A keyless multi-engine free-search plugin with automatic fallback, but switching is the "
        "settings-page dropdown or the `/free-search-engine` popup slash command; no composer "
        "control is documented, so the interaction the user asked for is absent.",
        [
            {"constraint": "Switch search engines from the composer, without opening Settings or typing a slash command",
             "status": "missing",
             "note": "Switching is the settings-page dropdown or the `/free-search-engine` popup command."},
            {"constraint": "Offers multiple search backends to hop between",
             "status": "satisfied",
             "note": "Multiple free engines plus optional paid engines, with unified automatic fallback."},
            {"constraint": "Runs in the DSH web profile",
             "status": "satisfied",
             "note": "Registers a WebSearchProvider into the ctx.web seam and mounts a settings card."},
            {"constraint": "Works on Node 20",
             "status": "unconfirmed",
             "note": "No Node minimum is stated; Node 24+ appears only as advice for proxy environment variables."},
        ],
        [ev("md_cap512-6cb3c9d3cdc0d051", "@darlingc/dsh-freesearch > English > Features",
            "**Popup Switch Command** — Type `/free-search-engine` in the chat: a picker opens with all engines; click one to switch (equivalent to the settings page + save)")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-013__d86e_dsh-doctor",
        "not_relevant",
        "A self-healing watchdog for the web profile: boot recovery, tool-error capture and "
        "stuck-session nudges. It registers no search provider, has no engines to switch, and adds "
        "no composer control.",
        [
            {"constraint": "Offers multiple search backends to hop between",
             "status": "missing",
             "note": "The plugin watches and repairs dsh web; it is not a search provider."},
            {"constraint": "Switch search engines from the composer",
             "status": "missing",
             "note": "No composer/search UI is documented."},
        ],
        [],
        "excerpt",
    ),
    rec(
        "q-troubleshooting-013__gausszhou_dsh-web-search-local",
        "partially_relevant",
        "Keyless multi-engine search for the web profile, but engine choice is per-call model tool "
        "arguments (`web_search_engine` with `engine`/`engines`) or a `cordis.patch.yml` config "
        "value; the README documents no composer picker.",
        [
            {"constraint": "Switch search engines from the composer, without opening Settings or typing a slash command",
             "status": "missing",
             "note": "The model picks an engine per call through the web_search_engine tool, or the profile config sets the default chain."},
            {"constraint": "Offers multiple search backends to hop between",
             "status": "satisfied",
             "note": "SearXNG, Google, DuckDuckGo, Mojeek, Bing, Baidu, Sogou and 360 in three merged layers."},
            {"constraint": "Runs in the DSH web profile",
             "status": "satisfied",
             "note": "Registers local-multi/local-fetch providers and switches the web profile to them."},
            {"constraint": "Works on Node 20",
             "status": "unconfirmed",
             "note": "No Node minimum is stated."},
        ],
        [ev("md_cap512-bfed53580be1f650", "dsh-web-search-local > Model-specified engine",
            "The model can steer which engine a search uses, per call, two ways:")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-013__ishanshmalviya5_dsh-local-plugins",
        "not_relevant",
        "A plugin-development tool that keeps edited plugin checkouts as local git repos and deploys "
        "committed snapshots by symlink swap; it provides no search provider or engine selection, "
        "and its compatibility table requires Node 26 and refuses Windows.",
        [
            {"constraint": "Offers multiple search backends to hop between",
             "status": "missing",
             "note": "The plugin customizes/deploys plugins; it registers no search provider."},
            {"constraint": "Switch search engines from the composer",
             "status": "missing",
             "note": "Only plugin add/update/apply controls are documented."},
            {"constraint": "Works on Node 20",
             "status": "missing",
             "note": "Compatibility table: supported on Node 26, Node 22/24 is outside range, Windows is not supported."},
        ],
        [],
        "excerpt",
    ),
    # ---------------------------------------------------- q-troubleshooting-020
    rec(
        "q-troubleshooting-020__Daphne999_dsh-drift",
        "not_relevant",
        "Drift detection is its subject, but it exposes three model tools (drift_baseline, "
        "drift_check, drift_list) that print newly gained capabilities; the README has no `verify` "
        "subcommand, no `--artifactDir`, no stdout JSON contract and no exit-code table (only a "
        "test run's exit 0).",
        [
            {"constraint": "A `verify` subcommand that writes beneath `--artifactDir`",
             "status": "missing",
             "note": "Only the drift_* model tools and a baseline JSON file are described; no CLI."},
            {"constraint": "Exit code a drift violation should produce",
             "status": "missing",
             "note": "Results are printed as a text report; no exit-code contract is given."},
            {"constraint": "Exit code for invalid usage",
             "status": "missing",
             "note": "Not documented."},
        ],
        [],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-020__feely0208_dsh-fix-verify",
        "not_relevant",
        "A fix-verification comparer (`dsh-fix-verify --before ... --after ...`) with its own 0/1/2 "
        "exit codes: 1 for remaining findings or regressions and 2 for bad arguments/directories. It "
        "has no `verify` subcommand, no `--artifactDir` and no drift verdict, so its table answers a "
        "different CLI.",
        [
            {"constraint": "A `verify` subcommand that writes beneath `--artifactDir`",
             "status": "missing",
             "note": "Its CLI takes --before/--after snapshots; no verify subcommand or artifact directory."},
            {"constraint": "Exit code a drift violation should produce",
             "status": "missing",
             "note": "Its codes describe fix/remaining/regression buckets, not a drift verdict."},
            {"constraint": "Exit code for invalid usage of that verify CLI",
             "status": "missing",
             "note": "Exit 2 is documented only for dsh-fix-verify's own argument errors."},
        ],
        [],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-020__Ke-wood_dsh-workflow-kit",
        "not_relevant",
        "An agent-collaboration methodology kit; its `checks/verify.py` validates a task "
        "`verdict.json` and documents 0/1/2/3 (pass, invalid verdict, rejection, self-check failure). "
        "There is no `verify --artifactDir` command, no JSON-on-stdout contract and no drift "
        "verification.",
        [
            {"constraint": "A `verify` subcommand that writes beneath `--artifactDir`",
             "status": "missing",
             "note": "verify.py takes a verdict.json path; `artifacts` is a field inside the verdict, not a CLI flag."},
            {"constraint": "Exit code a drift violation should produce",
             "status": "missing",
             "note": "Its codes score a task verdict (invalid / rejected / self-check failed), not drift evidence."},
            {"constraint": "Exit code for invalid usage",
             "status": "missing",
             "note": "Not documented."},
        ],
        [],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-020__Mizumic_dsh-system-fingerprint",
        "not_relevant",
        "A session-header model-checkpoint badge that probes system_fingerprint and stores endpoint "
        "and response metadata; it documents no `verify` subcommand, `--artifactDir` or exit codes, "
        "and the drift judgement it references lives in the separate driftmon repository.",
        [
            {"constraint": "A `verify` subcommand that writes beneath `--artifactDir`",
             "status": "missing",
             "note": "The plugin is a UI badge plus response-metadata store; no verifier CLI."},
            {"constraint": "Exit code a drift violation should produce",
             "status": "missing",
             "note": "Drift judgement is delegated to the separate driftmon repo; no exit codes here."},
            {"constraint": "Exit code for invalid usage",
             "status": "missing",
             "note": "Not documented."},
        ],
        [],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-020__dongsheng123132_dsh-deployment-rollback-proof",
        "partially_relevant",
        "The right kind of verifier - `verify` plus an explicit workspace-relative `artifactDir` - "
        "but the README gives no stdout JSON shape and no exit codes at all, so neither the code for "
        "a failed verification nor the code for invalid usage can be answered.",
        [
            {"constraint": "A `verify` subcommand that writes beneath `--artifactDir`",
             "status": "satisfied",
             "note": "`verify examples/rolled-back.json`; the verifier writes only beneath the workspace-relative artifactDir."},
            {"constraint": "Single JSON object on stdout",
             "status": "missing",
             "note": "The report format and stream are not described."},
            {"constraint": "Exit code a drift violation should produce",
             "status": "missing",
             "note": "No exit-code contract appears anywhere in the README."},
            {"constraint": "Exit code for invalid usage",
             "status": "missing",
             "note": "Not documented."},
        ],
        [ev("md_cap512-253a62959d6b09b4", "DSH Deployment Rollback Proof > Use",
            "The DSH verifier writes only beneath an explicit workspace-relative `artifactDir`, rejects path escape/symlinks, creates a content-addressed report exclusively, and verifies it by read-back.")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-020__PerryLink_dsh-plugin-doctor",
        "not_relevant",
        "A plugin-health scanner (`doctor.mjs --repo ... --json -`) whose 0-6 exit-code contract "
        "covers plugin defects (1), usage errors (2) and degraded runs (6). It is not a "
        "`verify --artifactDir` drift/evidence verifier, so its contract answers a different command.",
        [
            {"constraint": "A `verify` subcommand that writes beneath `--artifactDir`",
             "status": "missing",
             "note": "The CLI is doctor.mjs --repo, with --json - for stdout; there is no verify subcommand."},
            {"constraint": "Exit code a drift violation should produce",
             "status": "missing",
             "note": "Exit 1 means a plugin defect; no drift or evidence verdict is defined."},
            {"constraint": "Exit code for invalid usage of that verify CLI",
             "status": "missing",
             "note": "Exit 2 is a usage error for doctor.mjs, not for the user's verify CLI."},
        ],
        [],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-020__dongsheng123132_dsh-surface-contract-proof",
        "partially_relevant",
        "The same `verify ... --artifactDir` CLI is documented and a failed verification exits 2, but "
        "the README only says exit 2 \"means failed or invalid evidence\" and never gives a separate "
        "code for invalid usage (bad flags), which is the second half of the question.",
        [
            {"constraint": "A `verify` subcommand that writes beneath `--artifactDir`",
             "status": "satisfied",
             "note": "`verify --workspace . --manifest contract.json --artifactDir artifacts` is documented verbatim."},
            {"constraint": "Single JSON object on stdout",
             "status": "unconfirmed",
             "note": "Reports and atomic read-back are mentioned, but a single JSON object on stdout is not stated."},
            {"constraint": "Exit code a drift violation should produce",
             "status": "satisfied",
             "note": "Exit 2 means failed verification."},
            {"constraint": "Exit code for invalid usage",
             "status": "missing",
             "note": "Invalid evidence is a data/verification failure; no code for bad command-line usage is given."},
        ],
        [ev("md_cap512-de99dda6810bcf7a", "dsh-surface-contract-proof > CLI",
            "Exit `0` means verified; exit `2` means failed or invalid evidence.")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-020__liuwenji007_dsh-trust-check",
        "not_relevant",
        "A static capability-disclosure scanner for plugin directories (`npx dsh-trust-check --dir "
        "... --json`); with `--exit-code` it maps scan outcomes to 0/1/2/3 and bad arguments to 1, "
        "but it has no `verify` subcommand, no `--artifactDir` and no drift verdict.",
        [
            {"constraint": "A `verify` subcommand that writes beneath `--artifactDir`",
             "status": "missing",
             "note": "The CLI audits plugin directories; there is no verify subcommand or artifact directory."},
            {"constraint": "Exit code a drift violation should produce",
             "status": "missing",
             "note": "Exit 2 means a red line found by the static scan, not a drift verification."},
            {"constraint": "Exit code for invalid usage of that verify CLI",
             "status": "missing",
             "note": "Exit 1 on bad arguments belongs to dsh-trust-check, not to the user's verify CLI."},
        ],
        [],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-020__dongsheng123132_dsh-audit-bundle",
        "relevant",
        "Exactly the CLI described: `verify ... --artifactDir artifacts` emits one JSON object, a "
        "failed audit verdict exits 2 and invalid usage exits 1, so both exit codes the question asks "
        "about are documented.",
        [
            {"constraint": "A `verify` subcommand that writes beneath `--artifactDir`",
             "status": "satisfied",
             "note": "`node bin/dsh-audit-bundle.mjs verify ... --artifactDir artifacts` is the documented invocation."},
            {"constraint": "Single JSON object on stdout",
             "status": "satisfied",
             "note": "The CLI emits one JSON object."},
            {"constraint": "Exit code a drift violation should produce",
             "status": "satisfied",
             "note": "A failed audit verdict (the drift/violation case) exits 2."},
            {"constraint": "Exit code for invalid usage",
             "status": "satisfied",
             "note": "Invalid usage exits 1."},
        ],
        [ev("md_cap512-5b1cab712fd169b2", "dsh-audit-bundle > Contract",
            "The CLI emits one JSON object. A failed audit verdict exits `2`; invalid usage exits `1`.")],
        "full_readme",
    ),
    rec(
        "q-troubleshooting-020__fromluli_dsh-advisor-mode",
        "not_relevant",
        "An advisor-mode agent preset whose `scripts/verify.mjs` is a read-only install health check "
        "(exit 1 when a check fails); it is not an artifact/drift verifier and documents no `verify "
        "--artifactDir` command or usage-error code.",
        [
            {"constraint": "A `verify` subcommand that writes beneath `--artifactDir`",
             "status": "missing",
             "note": "verify.mjs is an install health check with no artifact directory."},
            {"constraint": "Exit code a drift violation should produce",
             "status": "missing",
             "note": "Exit 1 means a failed install check, not a drift verdict."},
            {"constraint": "Exit code for invalid usage",
             "status": "missing",
             "note": "Not documented."},
        ],
        [],
        "full_readme",
    ),
]


def main() -> int:
    cards = json.load(open(BATCH, encoding="utf-8"))["cards"]
    want = [c["pair_id"] for c in cards]
    got = [r["pair_id"] for r in RECORDS]
    assert got == want, ("pair_id order/count mismatch",
                         len(got), len(want),
                         [p for p in want if p not in got],
                         [p for p in got if p not in want])

    con = cs.connect()
    readmes = {}
    errors = []
    labels = {"relevant": 0, "partially_relevant": 0, "not_relevant": 0, "ambiguous": 0}
    for r in RECORDS:
        card = next(c for c in cards if c["pair_id"] == r["pair_id"])
        labels[r["label"]] += 1
        if len(r["rationale"]) < 8 or len(r["rationale"]) > 400:
            errors.append((r["pair_id"], "rationale_len", len(r["rationale"])))
        if r["label"] in ("relevant", "partially_relevant") and not r["evidence"]:
            errors.append((r["pair_id"], "positive_without_evidence"))
        for c in r["constraints"]:
            if c["status"] not in ("satisfied", "missing", "unconfirmed"):
                errors.append((r["pair_id"], "bad_status", c["status"]))
        repo = card["repo"]
        if repo not in readmes:
            readmes[repo] = ((cs.get_repo(repo, con) or {}).get("readme") or "")
        readme_n = norm(readmes[repo])
        for e in r["evidence"]:
            q = norm(e["quote"])
            if not (12 <= len(q) <= 400):
                errors.append((r["pair_id"], "quote_len", len(q)))
            if q not in readme_n:
                errors.append((r["pair_id"], "quote_not_in_readme", e["quote"][:60]))
            crow = cs.get_chunk(e["chunk_id"], con)
            if not crow:
                errors.append((r["pair_id"], "missing_chunk", e["chunk_id"]))
            elif q not in norm(crow["text"]):
                errors.append((r["pair_id"], "quote_not_in_chunk", e["chunk_id"]))
            if crow and e["heading_path"] != crow["heading_path"]:
                errors.append((r["pair_id"], "heading_mismatch", (e["heading_path"], crow["heading_path"])))
    con.close()

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        for r in RECORDS:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    # re-read what was written
    lines = open(OUT, encoding="utf-8").read().splitlines()
    assert len(lines) == len(cards), (len(lines), len(cards))
    for line in lines:
        json.loads(line)
    print(f"wrote {OUT}: {len(lines)} records")
    print("labels:", labels)
    if errors:
        print("ERRORS:")
        for e in errors:
            print("  ", e)
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
