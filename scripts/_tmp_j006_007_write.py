#!/usr/bin/env python3
"""Build the two judgment files for judge_006_007 (batch_006, batch_007).

Judgments come from reading the blind cards plus frozen-README probes; quotes are
resolved to the chunk that literally contains them before writing.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store  # noqa: E402
import phase3c_judging as J  # noqa: E402

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(D, "data", "phase3d_test", "out")
BATCH = os.path.join(D, "data", "phase3d_test", "batches")
JUDGE = "judge_006_007"

C5 = [
    ("approval requests reach me when no browser or desktop client is connected",
     "delivery happens with no client attached (auto mode claims the request)"),
    ("delivery goes to a private topic", "topic/chat is private chat or a private forum topic"),
    ("authenticated with an access token", "a bot/app token authorises the push"),
    ("the pushes are rate-limited", "no documented cap on approval pushes"),
    ("only delivered when nobody is watching", "notice still sent while a desktop client answers"),
]
C2 = [
    ("a subcommand lists only programs that no Windows installer manages",
     "no such subcommand documented"),
    ("`method --output scan.json` dumps how the scan itself works",
     "no such command documented"),
]
C3 = [
    ("`maxDiffChars` is an override in `cordis.patch.yml`", "key not documented"),
    ("`maxLogEntries` caps commits per history page", "key not documented"),
    ("their defaults are stated", "no defaults given"),
]


def cons(specs, statuses, notes):
    return [{"constraint": c, "status": s, "note": n}
            for (c, _), s, n in zip(specs, statuses, notes)]


def ev(repo, quotes):
    """Resolve each quote to the chunk that contains it."""
    out = []
    for q in quotes:
        hit = None
        for s in content_store.repo_sections(repo):
            body = content_store.get_chunk(s["chunk_id"])
            if body and J.norm(q) in J.norm(body["text"]):
                hit = {"chunk_id": s["chunk_id"], "heading_path": s["heading_path"],
                       "quote": q}
                break
        if not hit:
            raise SystemExit(f"quote not located in {repo}: {q[:60]}")
        out.append(hit)
    return out


def nr(pair_id, query_id, repo, rationale, specs=C5, note="docs a different capability"):
    return {
        "schema": "phase3d-judgment/v1", "pair_id": pair_id, "query_id": query_id,
        "repo": repo, "label": "not_relevant", "rationale": rationale,
        "constraints": cons(specs, ["missing"] * len(specs),
                            [s[1] for s in specs]),
        "object": (None if query_id == "q-advanced_dsh_user-013" else
                   {"scope": "ambiguous", "match": "different", "note": note}),
        "evidence": [], "context_used": "excerpt", "judge": JUDGE,
    }


B6 = [
    nr("q-advanced_dsh_user-013__Andy8647_dsh-auto-approval", "q-advanced_dsh_user-013",
       "Andy8647/dsh-auto-approval",
       "Automode is a fourth permission preset whose LLM classifier answers approvals itself; the README documents no forwarding of approval requests to a topic or token."),
    nr("q-advanced_dsh_user-013__Asheep233_dsh-channels", "q-advanced_dsh_user-013",
       "Asheep233/dsh-channels",
       "A Discord-style channel IM plugin with a loopback HTTP/MCP bridge; its Bearer token and per-member rate caps cover channel messages, and no approval delivery is documented.",
       note="channel messaging, not approval forwarding"),
    {
        "schema": "phase3d-judgment/v1",
        "pair_id": "q-advanced_dsh_user-013__CaptainPersia-66_dsh-telegram-bridge",
        "query_id": "q-advanced_dsh_user-013",
        "repo": "CaptainPersia-66/dsh-telegram-bridge",
        "label": "partially_relevant",
        "rationale": "The bridge posts approvals into a private forum topic per session, uses a bot access token, and in the default auto mode claims a request only when no browser/desktop client is connected; rate limiting of approval pushes is not documented and a notice still goes out for approvals answered in the desktop UI.",
        "constraints": cons(C5,
                            ["satisfied", "satisfied", "satisfied", "unconfirmed", "missing"],
                            ["auto mode: 'With no connected client, the bridge **claims** the request and waits for your tap.'",
                             "approvals are posted into the session's forum topic in a private supergroup",
                             "bot token via botToken / tokenRef: TELEGRAM_BOT_TOKEN",
                             "only a parenthetical 'rate limit' in the API-client architecture is stated",
                             "notifications.onApproval defaults true, so desktop-answered approvals still produce a notice"]),
        "object": None,
        "evidence": ev("CaptainPersia-66/dsh-telegram-bridge", [
            "With no connected client, the bridge **claims** the request and waits for your tap.",
            "The row default is `tokenRef: TELEGRAM_BOT_TOKEN`.",
            "Turn notifications, approvals, and questions for a bound Session are posted   into its topic.",
        ]),
        "context_used": "full_readme", "judge": JUDGE,
    },
    nr("q-advanced_dsh_user-013__Mineuchi-code_dsh-statusbar", "q-advanced_dsh_user-013",
       "Mineuchi-code/dsh-statusbar",
       "The README documents a bottom status bar with provider balance chips and an internet radio player, not approval delivery."),
    nr("q-advanced_dsh_user-013__StyxNether_dsh-auto-approval-plugin", "q-advanced_dsh_user-013",
       "StyxNether/dsh-auto-approval-plugin",
       "A middle permission tier whose automated answerer approves harmless commands and asks the user for the rest; no push of approvals to a remote topic is documented."),
    nr("q-advanced_dsh_user-013__WinterOne-hub_dsh-plugin-pulse", "q-advanced_dsh_user-013",
       "WinterOne-hub/dsh-plugin-pulse",
       "A community plugin leaderboard and feature-request board; unrelated to approval delivery."),
    nr("q-advanced_dsh_user-013__jimorsm_dsh-browser-view", "q-advanced_dsh_user-013",
       "jimorsm/dsh-browser-view",
       "A CDP-driven live browser view in the Web GUI sidebar; it transports frames, not approval requests."),
    {
        "schema": "phase3d-judgment/v1",
        "pair_id": "q-advanced_dsh_user-013__modestoma_dsh_channels",
        "query_id": "q-advanced_dsh_user-013",
        "repo": "modestoma/dsh_channels",
        "label": "partially_relevant",
        "rationale": "The Feishu channel plugin listens to the host approval/request event and posts an independent approval decision card into the same (private-chat or group) topic, authenticated with the Feishu app credentials; rate limiting and a nobody-is-watching filter are not documented.",
        "constraints": cons(C5,
                            ["satisfied", "satisfied", "satisfied", "missing", "unconfirmed"],
                            ["approval cards are posted into the topic for approval/request events",
                             "private-chat topics ('私聊话题') and group topics carry the card",
                             "Feishu appId/appSecret credentials authenticate the bot's sends",
                             "no rate limit on approval card delivery is stated",
                             "cards are posted whenever an approval is requested, with no browser-presence condition"]),
        "object": None,
        "evidence": ev("modestoma/dsh_channels", [
            "插件监听主机 `approval/request` 事件，在同一话题里**新发一张独立审批决策卡**",
            "插件以 `prepend: true` 注册为宿主 `approval/request` 瀑布的应答者",
        ]),
        "context_used": "full_readme", "judge": JUDGE,
    },
    nr("q-advanced_dsh_user-013__perlied03_dsh-approval-auto-review", "q-advanced_dsh_user-013",
       "perlied03/dsh-approval-auto-review",
       "A Guardian reviewer returns an automatic approval decision for each request; it replaces the human answer instead of pushing approvals to a topic."),
    {
        "schema": "phase3d-judgment/v1",
        "pair_id": "q-advanced_dsh_user-013__rainfish-home_dsh-mobi-web",
        "query_id": "q-advanced_dsh_user-013",
        "repo": "rainfish-home/dsh-mobi-web",
        "label": "not_relevant",
        "rationale": "mobi-web is itself a phone browser client: pending approvals reach it through the page's SSE stream, which contradicts the stated condition that no browser is connected to the host.",
        "constraints": cons(C5, ["missing"] * 5, [s[1] for s in C5]),
        "object": None,
        "evidence": ev("rainfish-home/dsh-mobi-web", [
            "A phone-first web client for **DeepSeek Harness**, served by a sidecar gateway that runs *inside* the harness process.",
        ]),
        "context_used": "excerpt", "judge": JUDGE,
    },
    nr("q-advanced_dsh_user-013__windwhiterain_dsh-model-proxy", "q-advanced_dsh_user-013",
       "windwhiterain/dsh-model-proxy",
       "Per-model outbound proxy routing for model calls; unrelated to approvals."),
    {
        "schema": "phase3d-judgment/v1",
        "pair_id": "q-advanced_dsh_user-013__wxjgit_permission-popup",
        "query_id": "q-advanced_dsh_user-013",
        "repo": "wxjgit/permission-popup",
        "label": "not_relevant",
        "rationale": "The plugin surfaces pending approvals as corner cards inside the DSH Web UI and can raise a desktop notification while the tab is hidden, so it requires the browser page rather than pushing to a topic with no browser connected.",
        "constraints": cons(C5, ["missing"] * 5, [s[1] for s in C5]),
        "object": None,
        "evidence": ev("wxjgit/permission-popup", [
            "It surfaces pending permission approvals from current and background sessions as corner cards, so you can allow or reject a request without navigating back to its conversation.",
        ]),
        "context_used": "excerpt", "judge": JUDGE,
    },
]

B6 += [
    nr("q-advanced_dsh_user-018__1420079678-ctrl_agent-body", "q-advanced_dsh_user-018",
       "1420079678-ctrl/agent-body",
       "Agent-Body gates tool-schema prompt tokens and models plugins as organs/nerve impulses; it has no Windows program inventory or CLI subcommands.",
       specs=C2),
    nr("q-advanced_dsh_user-018__7starsseeker_dsh-fact-check", "q-advanced_dsh_user-018",
       "7starsseeker/dsh-fact-check",
       "A fact-checking skill that verifies claims against the open web; no program-inventory subcommand.",
       specs=C2),
    nr("q-advanced_dsh_user-018__Eligahyu_dsh-sentinel-scanner", "q-advanced_dsh_user-018",
       "Eligahyu/dsh-sentinel-scanner",
       "A static/dynamic security scanner for DSH plugin source with a CLI reference, but it scans plugin code and documents no subcommand that lists unmanaged Windows programs or a method --output scan.json dump.",
       specs=C2),
    nr("q-advanced_dsh_user-018__Lornatang_dsh-codex-security", "q-advanced_dsh_user-018",
       "Lornatang/dsh-codex-security",
       "A code-security review workbench; its scan.json is the sealed artifact of a repository scan, not a `method --output` dump of the scan technique.",
       specs=C2),
    nr("q-advanced_dsh_user-018__cszi666_dsh-dev-env", "q-advanced_dsh_user-018",
       "cszi666/dsh-dev-env",
       "A Windows dev-tool catalog with winget/pip/npm install plans and probes; it exposes agent tools and an HTTP API, not the subcommand that lists only programs no Windows installer manages.",
       specs=C2),
    nr("q-advanced_dsh_user-018__hisence999_dsh-computer-use", "q-advanced_dsh_user-018",
       "hisence999/dsh-computer-use",
       "A Windows desktop-control plugin (screenshots, mouse/keyboard); no program inventory or CLI subcommands.",
       specs=C2),
    nr("q-advanced_dsh_user-018__kun2-5code_dsh-plugin-installer", "q-advanced_dsh_user-018",
       "kun2-5code/dsh-plugin-installer",
       "Installs and removes DSH profile plugins from the Web GUI; it manages plugins, not Windows programs.",
       specs=C2),
    nr("q-advanced_dsh_user-018__maoqizhen_dsh-pc-manager", "q-advanced_dsh_user-018",
       "maoqizhen/dsh-pc-manager",
       "A system monitor and junk-cleanup plugin whose installed-app inventory (pc_apps_list) is a documented M3 stub and which exposes tools, not the unmanaged-programs subcommand.",
       specs=C2),
    nr("q-advanced_dsh_user-018__shaoshi20_dshscan", "q-advanced_dsh_user-018",
       "shaoshi20/dshscan",
       "A security scanner for DSH plugins with static rules and a JSON report; no Windows program listing.",
       specs=C2),
    nr("q-advanced_dsh_user-018__thegabopacheco-sudo_dsh-plugin-secrets-scanner", "q-advanced_dsh_user-018",
       "thegabopacheco-sudo/dsh-plugin-secrets-scanner",
       "A local secrets/credential scanner; unrelated to installed Windows programs.",
       specs=C2),
    nr("q-advanced_dsh_user-018__tuoLuoSuan_dsh-skill-center", "q-advanced_dsh_user-018",
       "tuoLuoSuan/dsh-skill-center",
       "A skill browser for DSH; it installs and lists skills, not Windows programs.",
       specs=C2),
    nr("q-advanced_dsh_user-018__wulun811_dsh-plugin-vet", "q-advanced_dsh_user-018",
       "wulun811/dsh-plugin-vet",
       "A trust pipeline that statically scans plugin source and runs an LLM audit protocol; it never lists installed Windows programs.",
       specs=C2),
]

B7 = [
    ("Asaiuta/dsh-forge", "Retrieval and edit tooling (fuzzy find/grep, tree-sitter symbols, dependency tracing) configured through DSH_FORGE_* environment variables; no maxDiffChars or maxLogEntries keys."),
    ("ChuanTianML/prompt-for-me", "Ghost suggestions and next-message drafting for the composer; no git history settings."),
    ("Sombrer0-1/dsh-git-dashboard", "A read-only Git workspace dashboard whose cordis.patch.yml config lists maxStatusBytes, maxNumstatBytes, maxFiles, maxBranches and maxDiffBytes, but not maxDiffChars or maxLogEntries."),
    ("William20100221/dsh-context-graph", "Remembers past conversations as a graph with on/share/build/map commands; no diff or commit-history limits."),
    ("alanhaskey/dsh-gitmate", "A Git panel whose cordis.patch.yml keys are messageLanguage, messageStyle, maxPromptBytes and maxDiffBytes; maxDiffChars and maxLogEntries do not exist here."),
    ("drscrewdriver/dsh-patch-edit-plus", "An apply_patch tool for unified/Codex diffs; no diff-size or history-page keys."),
    ("hunan36/dsh-git-flow", "Branch/commit/push tooling whose diff cap is messageMaxDiffBytes (65536), not maxDiffChars, and which documents no maxLogEntries or commits-per-page setting."),
    ("little-traincar/dsh-comm", "A serial/TCP/UDP debug assistant where maxLogEntries (2000) caps the log entries retained per link, not commits per git history page."),
    ("meimiaoji-creator/meow-file-view", "A file viewer panel with maxBytes/maxImageBytes config; no maxDiffChars or maxLogEntries."),
    ("navid-kianfar/dsh-memory", "Persistent per-project memory with a memory config row; no diff-text or commit-history keys."),
    ("s3yf1337/dsh-easyvision", "An image/vision plugin; no git diff or commit-history configuration."),
    ("studyzy/dsh-suggest-prompt", "Suggests the next prompt from the AI reply; its patch-layer fields concern the suggestion model, not maxDiffChars or maxLogEntries."),
]
B7 = [nr(f"q-advanced_dsh_user-019__{r.replace('/', '_')}", "q-advanced_dsh_user-019", r, why, specs=C3)
      for r, why in B7]
for rec in B6 + B7:
    if rec["query_id"] != "q-advanced_dsh_user-013":
        rec["context_used"] = "full_readme"
for rec in B7:
    rec["object"] = {"scope": "ambiguous", "match": "different",
                     "note": "git/config sibling; the asked keys belong to a different package"}
for r in B6:
    if r["pair_id"] == "q-advanced_dsh_user-018__little-traincar_dsh-comm":
        pass
# dsh-comm is in batch_007, not batch_006
B6 = [r for r in B6 if "dsh-comm" not in r["repo"]]
for rec in B7:
    if rec["repo"] == "little-traincar/dsh-comm":
        rec["evidence"] = ev("little-traincar/dsh-comm",
                             ["maxLogEntries: 2000        # 每条链路保留的条数上限"])


def write(path, records):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def finish(records, bid):
    for rec in records:
        rec["batch_id"] = bid
        rec["status"] = "ok"
    order = ("schema", "pair_id", "query_id", "repo", "label", "rationale",
             "constraints", "object", "evidence", "context_used", "judge",
             "batch_id", "status")
    return [{k: rec[k] for k in order} for rec in records]


def main() -> int:
    os.makedirs(OUTDIR, exist_ok=True)
    b6, b7 = finish(B6, "batch_006"), finish(B7, "batch_007")
    write(os.path.join(OUTDIR, "batch_006.jsonl"), b6)
    write(os.path.join(OUTDIR, "batch_007.jsonl"), b7)
    for bid, recs in (("006", b6), ("007", b7)):
        cards = {c["pair_id"]: c for c in
                 json.load(open(os.path.join(BATCH, f"batch_{bid}.json"), encoding="utf-8"))["cards"]}
        print(f"batch_{bid}: {len(recs)} records / {len(cards)} cards")
        seen = set()
        for r in recs:
            seen.add(r["pair_id"])
            assert r["pair_id"] in cards, r["pair_id"]
            print("   ", r["label"], r["pair_id"])
        missing = set(cards) - seen
        print("    missing:", missing or "none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
