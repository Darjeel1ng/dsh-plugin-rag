#!/usr/bin/env python3
"""Write judge_034_035 JSONL judgments for one batch.

Every card in these two batches is a different object from the plugin/document the
question identifies, so each record is not_relevant on identity grounds (rubric B4).
Rationales name the decay mismatch; no full README was opened for any card.
"""
from __future__ import annotations

import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BATCH_DIR = os.path.join(BASE, "data", "phase3d_test", "batches")
OUT_DIR = os.path.join(BASE, "data", "phase3d_test", "out")
JUDGE = "judge_034_035"

OBJ = {
    "q-plugin_developer-021": (
        "dsh-stock-assistant resolves uniquely to fxxg023/dsh-stock-assistant in the frozen "
        "corpus; this candidate is {repo}, a different repository and package with no alias or "
        "migration link to it."
    ),
    "q-plugin_developer-022": (
        "'Abstract Plugins Index' is the README title of liuwenji007/dsh-abstract-store, which "
        "installs as dsh-abstract-index; this candidate is {repo}, a different package and not "
        "that document."
    ),
    "q-plugin_developer-023": (
        "dsh-plugin-discourse resolves uniquely to AkarinLiu/dsh-plugin-discourse in the frozen "
        "corpus; this candidate is {repo}, a different package with no alias or migration link."
    ),
    "q-plugin_developer-024": (
        "dsh-mcp-tavily resolves uniquely to wjh-ux/dsh-mcp-tavily in the frozen corpus; this "
        "candidate is {repo}, a different package with no alias or migration link."
    ),
}

R = {
    # ---- batch_034 / q-plugin_developer-021 ----
    "q-plugin_developer-021__Abeskandr_dsh-ue-db":
        "Decisive mismatch: this repository is dsh-ue-db, an offline Unreal Engine 5.8 database "
        "for DSH, not the dsh-stock-assistant plugin whose install prerequisites are asked about.",
    "q-plugin_developer-021__EveGoodEvening_dsh-llmwiki":
        "Decisive mismatch: this is dsh-llmwiki, a local-first Markdown wiki storage and "
        "retrieval plugin, not dsh-stock-assistant, so it documents none of the asked "
        "prerequisites.",
    "q-plugin_developer-021__LaynePeng_dsh-astock":
        "Decisive mismatch: this stock plugin declares the package @laynepeng/dsh-astock and "
        "requires Node.js 22.13+, not dsh-stock-assistant; a sibling stock tool is not the named "
        "object.",
    "q-plugin_developer-021__WilShi_dsh-astock":
        "Decisive mismatch: this is a separate A-share research plugin installed as dsh-astock, "
        "not dsh-stock-assistant; sharing the stock category is explicitly not identity.",
    "q-plugin_developer-021__f1426912008_dsh-stock-ticker":
        "Decisive mismatch: this is dsh-stock-ticker, a realtime A-share watch mini-window "
        "requiring Node >= 20.3, not dsh-stock-assistant.",
    "q-plugin_developer-021__mjnhmd_dsh-git-bar":
        "Decisive mismatch: this is dsh-git-bar, a git status bar above the composer, not the "
        "dsh-stock-assistant plugin the question installs.",
    "q-plugin_developer-021__xcisxc29_dsh-wechat":
        "Decisive mismatch: this is dsh-wechat-plugin, a WeChat channel for DSH; its package-name "
        "mismatch concerns WeChat, not the asked dsh-stock-assistant install.",
    "q-plugin_developer-021__xiamubumu_dsh-context-reclaim":
        "Decisive mismatch: this is dsh-context-reclaim, a context-governance plugin, not "
        "dsh-stock-assistant, and it says nothing about the asked prerequisites or commit "
        "pinning.",
    # ---- batch_034 / q-plugin_developer-022 ----
    "q-plugin_developer-022__7starsseeker_dsh-jev-guard":
        "Decisive mismatch: this is dsh-jev-guard, a pre-execution safety valve; it is neither "
        "the Abstract Plugins Index document nor its dsh-abstract-index package.",
    "q-plugin_developer-022__Darren-Tang_dsh-provenance":
        "Decisive mismatch: this is dsh-provenance, a pre-install supply-chain preflight tool, "
        "not the Abstract Plugins Index README the question cites.",
    "q-plugin_developer-022__KERBALMans_dsh-modpack":
        "Decisive mismatch: this is dsh-modpack, a plugin modpack bundler, not the Abstract "
        "Plugins Index, and it never declares the dsh-abstract-index install name.",
    "q-plugin_developer-022__ShawnOY_dsh-tavily":
        "Decisive mismatch: this is @0x427567/dsh-tavily, a Tavily search provider; its own "
        "local-checkout notes do not say what the Abstract Plugins Index README tells users to "
        "install.",
    "q-plugin_developer-022__cszi666_dsh-dev-env":
        "Decisive mismatch: this is dsh-dev-env, a dev-toolchain inventory plugin, not the "
        "Abstract Plugins Index; its npm-versus-GitHub install note is another object's procedure.",
    "q-plugin_developer-022__cumthugo_dsh-deepseek-offpeak-indicator":
        "Decisive mismatch: this is the DeepSeek off-peak pricing dot indicator, not the Abstract "
        "Plugins Index, and it declares no dsh-abstract-index package.",
    "q-plugin_developer-022__lcthe_dsh-skills-hub":
        "Decisive mismatch: this is @lcthe/dsh-skills-hub, a Skills browser; it shows a local "
        "checkout for itself, not the Abstract Plugins Index's package-name mismatch.",
    "q-plugin_developer-022__parolkar_dsh-zapier-mcp":
        "Decisive mismatch: this is dsh-zapier-mcp, a Zapier MCP bridge, not the Abstract Plugins "
        "Index whose install name the question asks for.",
    "q-plugin_developer-022__u-fw_dsh-token-ledger":
        "Decisive mismatch: this is dsh-token-ledger, a cross-project token accounting panel, not "
        "the Abstract Plugins Index.",
    # ---- batch_035 / q-plugin_developer-023 ----
    "q-plugin_developer-023__Mooling0602_dsh-mloader":
        "Decisive mismatch: this is dsh-mloader, a multi-runtime plugin loader; its override "
        "notes concern the dsh-mloader row, not dsh-plugin-discourse's forum keys or read-only "
        "mode.",
    "q-plugin_developer-023__SodaMem_dsh-plugin-sodamem":
        "Decisive mismatch: this is dsh-plugin-sodamem, a memory plugin; its 'patch replaces the "
        "whole config' line is about the sodamem row, not dsh-plugin-discourse.",
    "q-plugin_developer-023__buguoshixc_dsh-discuss-mode":
        "Decisive mismatch: this is dsh-discuss-mode, a conversation discussion mode; sharing the "
        "word 'discuss' is not identity with the dsh-plugin-discourse forum plugin.",
    "q-plugin_developer-023__lilinhua0413_dsh-webp-relabel":
        "Decisive mismatch: this is dsh-webp-relabel, an image media-type relabeler, not the "
        "dsh-plugin-discourse forum integration.",
    "q-plugin_developer-023__maci0_dsh-ponytail":
        "Decisive mismatch: this is dsh-ponytail, a lazy-senior-dev ruleset; its cordis.patch.yml "
        "override example targets the ponytail row, not dsh-plugin-discourse.",
    "q-plugin_developer-023__modestoma_dsh_channels":
        "Decisive mismatch: this is dsh-channels, a Feishu channel plugin, not the "
        "dsh-plugin-discourse forum plugin.",
    "q-plugin_developer-023__modouai_dsh-pr-review-plugin":
        "Decisive mismatch: this is dsh-pr-review-plugin, a pull-request review panel, not "
        "dsh-plugin-discourse.",
    "q-plugin_developer-023__orfeomorello_dsh-websearch-stack":
        "Decisive mismatch: this is dsh-websearch-stack, a multi-provider web-search fallback "
        "stack, not dsh-plugin-discourse.",
    # ---- batch_035 / q-plugin_developer-024 ----
    "q-plugin_developer-024__Barry-1212_dsh-webscout":
        "Decisive mismatch: this is WebScout, a Tavily search/fetch provider whose key lives "
        "under TAVILY_API_KEY, not dsh-mcp-tavily and its fetch-provider restatement.",
    "q-plugin_developer-024__ShawnOY_dsh-tavily":
        "Decisive mismatch: this is @0x427567/dsh-tavily, a different Tavily provider with its "
        "own apiKeyEnv credential reference, not dsh-mcp-tavily.",
    "q-plugin_developer-024__cloveric_deepseek-harness-web-search-plugin":
        "Decisive mismatch: this is cloveric's Brave + Tavily web-search plugin, which sets keys "
        "through environment variables, not dsh-mcp-tavily.",
    "q-plugin_developer-024__cnChenKai_dsh-web-search-tavily":
        "Decisive mismatch: this is dsh-web-search-tavily; its warning that a patch replaces the "
        "entire web config is for its own bundle, not dsh-mcp-tavily.",
    "q-plugin_developer-024__cxykyw_dsh-web-search-tavily":
        "Decisive mismatch: this plugin publishes as dsh-tavily-cxykyw and resolves its key "
        "through the credentials service for its own provider, not dsh-mcp-tavily.",
    "q-plugin_developer-024__gxpppp_dsh-search-mcp":
        "Decisive mismatch: this is dsh-search-mcp, a search-MCP replacement, not "
        "dsh-mcp-tavily.",
    "q-plugin_developer-024__libinghui55_dsh-tavily-search":
        "Decisive mismatch: this is dsh-tavily-search with its own GUI credential card, not "
        "dsh-mcp-tavily.",
    "q-plugin_developer-024__xiaohj233_dsh-tavily-search-provider":
        "Decisive mismatch: this is dsh-tavily-search-provider, whose credentials.set key UI "
        "belongs to its own package, not dsh-mcp-tavily.",
}


def build(bid: str) -> list[dict]:
    with open(os.path.join(BATCH_DIR, f"{bid}.json"), "r", encoding="utf-8") as fh:
        batch = json.load(fh)
    records = []
    for card in batch["cards"]:
        pid = card["pair_id"]
        if pid not in R:
            raise SystemExit(f"missing rationale for {pid}")
        rec = {
            "schema": "phase3d-judgment/v1",
            "pair_id": pid,
            "query_id": card["query_id"],
            "repo": card["repo"],
            "label": "not_relevant",
            "rationale": R[pid],
            "constraints": [],
            "object": {
                "scope": "identified",
                "match": "different",
                "note": OBJ[card["query_id"]].format(repo=card["repo"]),
            },
            "evidence": [],
            "context_used": "excerpt",
            "judge": JUDGE,
            "batch_id": bid,
            "status": "ok",
        }
        assert len(rec["rationale"]) >= 8
        records.append(rec)
    # self-checks
    cards = {c["pair_id"]: c for c in batch["cards"]}
    assert len(records) == batch["n_cards"] == len(cards)
    assert {r["pair_id"] for r in records} == set(cards)
    assert all(r["object"]["scope"] in ("identified", "ambiguous") for r in records)
    assert all(r["object"]["match"] in ("same_package", "verifiable_alias",
                                        "official_migration", "target_behaviour",
                                        "different", "unverifiable") for r in records)
    return records


def main() -> int:
    bid = sys.argv[1]
    records = build(bid)
    path = os.path.join(OUT_DIR, f"{bid}.jsonl")
    if os.path.exists(path):
        raise SystemExit(f"refusing to overwrite existing {path}")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"wrote {path} with {len(records)} records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
