#!/usr/bin/env python3
"""Temp builder for batch_074 judgments.

Every evidence quote is verified verbatim against the repo's frozen README and
against the claimed chunk before the JSONL is written.
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402

BATCH = os.path.join("data", "phase3c", "batches", "batch_074.json")
OUT = os.path.join("data", "phase3c", "out", "batch_074.jsonl")
WS_RE = re.compile(r"\s+")
JUDGE = "deepseek-flash"

C_PREFIX = "Move the endpoint off the /v1 prefix"
C_PIN = "Pin a provider and model for sessions created through the endpoint"
C_MISSING = "The unsupported-format notice also appears for a genuinely missing video"
C_RETRY = "The user can retry the load"


def st(constraint, status, note):
    return {"constraint": constraint, "status": status, "note": note}


RECORDS = [
    # ------------------------------------------------------------------ q-032
    {
        "pair_id": "q-windows_desktop-032__paulalesius_dsh-openai-api",
        "repo": "paulalesius/dsh-openai-api",
        "label": "partially_relevant",
        "rationale": (
            "The Configuration table exposes `provider` (\"The provider route created sessions use\") "
            "and a default `model`, so a provider and model can be pinned for sessions created through "
            "the endpoint. But the config table has no path/prefix key and the documented routes are "
            "fixed at `/v1/models` and `/v1/chat/completions`, so moving off `/v1` is not supported."
        ),
        "constraints": [
            st(C_PREFIX, "missing",
               "No path or base-path key exists; the config table lists only model, provider, apiKeys and cwd, and the routes are documented as /v1/models and /v1/chat/completions."),
            st(C_PIN, "satisfied",
               "`provider` sets the route created sessions use and `model` sets the default model id."),
        ],
        "evidence": [
            ("md_cap512-7c4813ce294d4dc1", "| `provider` | host default | The provider route created sessions use. |"),
            ("md_cap512-7c4813ce294d4dc1", "| `model` | `default` | The model id advertised at `/v1/models`. A request's `model` (absent, or this id) → the host's default model selection; any other id is passed through to the session. |"),
        ],
        "context_used": "full_readme",
    },
    {
        "pair_id": "q-windows_desktop-032__DDDMUC_dsh-provider-hub",
        "repo": "DDDMUC/dsh-provider-hub",
        "label": "not_relevant",
        "rationale": (
            "This plugin only expands the provider list: it writes provider presets and API keys into "
            "Settings → Models (58 presets, 2908 models) and never exposes an OpenAI-compatible HTTP "
            "endpoint, so there is no `/v1` prefix to move and no per-session provider/model pinning for "
            "endpoint sessions to configure."
        ),
        "constraints": [
            st(C_PREFIX, "missing", "No HTTP endpoint is exposed, so no route prefix exists."),
            st(C_PIN, "missing", "Provider presets are added to the Settings dropdown; nothing creates or routes API sessions."),
        ],
        "evidence": [],
        "context_used": "excerpt",
    },
    {
        "pair_id": "q-windows_desktop-032__bojansandhaus_jev-lcm-dsh-compaction",
        "repo": "bojansandhaus/jev-lcm-dsh-compaction",
        "label": "not_relevant",
        "rationale": (
            "The bundle is a DSH context-compaction plugin (thresholdRatio, retainRatio, maxTokens, SQLite "
            "archive); its `jev_provider` and base-URL settings configure the plugin's own Jev summarisation "
            "engine, not an OpenAI-compatible server, so neither a route prefix nor provider/model pinning "
            "for API-created sessions exists here."
        ),
        "constraints": [
            st(C_PREFIX, "missing", "No OpenAI-compatible endpoint is implemented; the provider settings belong to the compaction engine."),
            st(C_PIN, "missing", "Provider/model settings select the Jev engine route, not sessions created through an API server."),
        ],
        "evidence": [],
        "context_used": "excerpt",
    },
    {
        "pair_id": "q-windows_desktop-032__JerryLiu369_agent-web-search",
        "repo": "JerryLiu369/agent-web-search",
        "label": "not_relevant",
        "rationale": (
            "An agent-native web-search provider/MCP server (DDGS, Exa, Parallel, Brave) configured with "
            "`AGENT_WEB_SEARCH_*` variables; it publishes no OpenAI-compatible chat endpoint, so the `/v1` "
            "prefix question and provider/model pinning for endpoint sessions do not apply to it."
        ),
        "constraints": [
            st(C_PREFIX, "missing", "The product is web search; no chat endpoint or prefix setting is documented."),
            st(C_PIN, "missing", "Search providers are selected per request, not a provider/model pinned for API-created sessions."),
        ],
        "evidence": [],
        "context_used": "excerpt",
    },
    {
        "pair_id": "q-windows_desktop-032__antonio-mastropaolo_dsh-model-hub",
        "repo": "antonio-mastropaolo/dsh-model-hub",
        "label": "not_relevant",
        "rationale": (
            "Adds a Settings → Models \"Model hub\" (provider accounts, cost ledger, GPU-server panel, "
            "`dsh-hub` CLI). Its only `/v1/chat/completions` reference tells you to add an external GPU "
            "server's OpenAI-compatible route to DSH; the plugin exposes no endpoint of its own, so neither "
            "requested option is documented."
        ),
        "constraints": [
            st(C_PREFIX, "missing", "No endpoint of its own and no path/prefix setting; the `/v1` paths belong to the optional external GPU server."),
            st(C_PIN, "missing", "Model selection is a Settings/ledger/GPU-panel concern, not per-session routing of API requests."),
        ],
        "evidence": [],
        "context_used": "excerpt",
    },
    {
        "pair_id": "q-windows_desktop-032__wangzhongyang_dsh-endpoint",
        "repo": "wangzhongyang/dsh-endpoint",
        "label": "partially_relevant",
        "rationale": (
            "Documents an OpenAI-compatible endpoint with `provider/model` model ids, a Settings-page "
            "\"Default model\" and a \"Model aliases\" map, so provider and model can be pinned per request. "
            "The Settings page has no path or prefix field and the API is fixed at `/v1/models` and "
            "`/v1/chat/completions`, so moving off `/v1` is not offered."
        ),
        "constraints": [
            st(C_PREFIX, "missing",
               "No path/prefix setting on the Settings page; the HTTP API is documented at /v1/models and /v1/chat/completions and the listener can only be rebound on address/port."),
            st(C_PIN, "satisfied",
               "Model ids are `provider/model`, a Default model applies when `model` is omitted, and aliases map client names onto provider/model ids."),
        ],
        "evidence": [
            ("md_cap512-7f229c5c3278453a", "Model ids are `provider/model`, e.g. `opencode-go/deepseek-v4.1-flash`."),
            ("md_cap512-7f229c5c3278453a", "| `POST` | `/v1/chat/completions` | streaming and non-streaming |"),
            ("md_cap512-36b919572c2cc295", "| Default model | used when a request omits `model` |"),
        ],
        "context_used": "full_readme",
    },
    # ------------------------------------------------------------------ q-034
    {
        "pair_id": "q-windows_desktop-034__439436269-ctrl_dsh-media-preview",
        "repo": "439436269-ctrl/dsh-media-preview",
        "label": "partially_relevant",
        "rationale": (
            "Explains the format-notice path for its own previewer (playback depends on the browser's codecs; "
            "`.mkv`/AVI usually do not decode) and that the body reports loaded/failed, but it says nothing "
            "about a genuinely missing file producing the same notice and offers no Retry control, leaving "
            "the decisive conditions unstated."
        ),
        "constraints": [
            st(C_MISSING, "unconfirmed",
               "Only codec-driven failures are described; no missing-file or error-code mapping is given."),
            st(C_RETRY, "missing",
               "No Retry control or retry guidance; only `loaded` / `failed` is reported to the preview owner."),
        ],
        "evidence": [
            ("md_cap512-664e27a0e719d7fe", "Playback depends on the browser's own codecs, not on this plugin."),
            ("md_cap512-77a59928e78b2a88", "The body reports `loaded` / `failed` back to the document preview owner so the tab's loading state settles."),
        ],
        "context_used": "full_readme",
    },
    {
        "pair_id": "q-windows_desktop-034__439436269-ctrl_dsh-preview-media",
        "repo": "439436269-ctrl/dsh-preview-media",
        "label": "partially_relevant",
        "rationale": (
            "The canonical rename of the same previewer: playback depends on the browser's codecs and the "
            "body reports loaded/failed, but the README never says whether a genuinely missing video surfaces "
            "as the same format notice and documents no Retry control, so the decisive conditions remain "
            "unstated."
        ),
        "constraints": [
            st(C_MISSING, "unconfirmed",
               "Codec limits are documented, but there is no statement about a missing file's notice."),
            st(C_RETRY, "missing",
               "No Retry control or retry guidance is documented."),
        ],
        "evidence": [
            ("md_cap512-e84c7488e44bba83", "Playback depends on the browser's own codecs, not on this plugin."),
            ("md_cap512-91829044d19832e3", "The body reports `loaded` / `failed` back to the document preview owner so the tab's loading state settles."),
        ],
        "context_used": "full_readme",
    },
    {
        "pair_id": "q-windows_desktop-034__Crosery_dsh-viewer",
        "repo": "Crosery/dsh-viewer",
        "label": "partially_relevant",
        "rationale": (
            "Documents a `display_file` viewer with `<video>`/`<audio>` players and a Known-limitations entry "
            "that no transcoding happens (a refused codec falls back to the `<video>` fallback text), but it "
            "gives no error mapping for a genuinely missing file and no retry, so the troubleshooting "
            "question is only partly covered."
        ),
        "constraints": [
            st(C_MISSING, "unconfirmed",
               "Codec refusals fall back to fallback text, but no missing-file behaviour or error code is described."),
            st(C_RETRY, "missing", "No Retry action or retry guidance appears in the README."),
        ],
        "evidence": [
            ("md_cap512-fea49d175dbb4e3d", "- No transcoding: a codec the browser refuses (ProRes in a `.mov`) falls back to the `<video>` fallback text."),
            ("md_cap512-18ad3586faa82936", "Anything else still gets a card with its type, size and an open link — there is no kind that renders nothing."),
        ],
        "context_used": "full_readme",
    },
    {
        "pair_id": "q-windows_desktop-034__chiphoton_DeepSeek-Harness-Video-Director",
        "repo": "chiphoton/DeepSeek-Harness-Video-Director",
        "label": "not_relevant",
        "rationale": (
            "A node-based video-production director (vd-nodes, ComfyUI/MiniMax-H3 workflows, media editor): "
            "its audio/video previews belong to editing workflows, and it never documents the sidebar's "
            "unsupported-format notice, missing-file behaviour or a retry, so it does not address the "
            "troubleshooting need."
        ),
        "constraints": [
            st(C_MISSING, "missing", "No preview-error semantics are documented; the only 'unsupported' text is about skipped batch-input files."),
            st(C_RETRY, "missing", "No retry for a failed media load is documented."),
        ],
        "evidence": [],
        "context_used": "excerpt",
    },
    {
        "pair_id": "q-windows_desktop-034__wilsonchengassistant_dsh-media-web-preview",
        "repo": "wilsonchengassistant/dsh-media-web-preview",
        "label": "partially_relevant",
        "rationale": (
            "Documents the range-capable `/api/media` route and the format path (an unsupported codec shows "
            "an explicit message and a download link rather than failing silently), but it never says "
            "whether a genuinely missing file produces that same notice and documents no retry."
        ),
        "constraints": [
            st(C_MISSING, "unconfirmed",
               "Unsupported codecs are covered explicitly; missing-file behaviour is not mentioned."),
            st(C_RETRY, "missing",
               "No Retry control; the documented remedy is the download link."),
        ],
        "evidence": [
            ("md_cap512-215d5fec5df3177c", "When a codec is unsupported the player shows an explicit message and the download link rather than failing silently."),
            ("md_cap512-f7aa78f29ac1c3c0", "Preview is not available for this file type yet."),
        ],
        "context_used": "full_readme",
    },
    {
        "pair_id": "q-windows_desktop-034__Aisland-SJL_dsh-usage",
        "repo": "Aisland-SJL/dsh-usage",
        "label": "not_relevant",
        "rationale": (
            "A balance/usage dashboard (floating dock, heatmap, token-cost panel). Its `unsupported-format` "
            "text is a per-session reason code in usage aggregation for unreadable session logs, not a media "
            "viewer's format error, so it shares vocabulary only and offers neither the notice semantics nor "
            "a retry."
        ),
        "constraints": [
            st(C_MISSING, "missing", "The plugin has no media preview or file viewer at all."),
            st(C_RETRY, "missing", "No media retry exists; the only refresh is re-querying usage figures."),
        ],
        "evidence": [
            ("md_cap512-d93922a2b077ce03", "Unreadable sessions no longer block the rest of the aggregation."),
        ],
        "context_used": "excerpt",
    },
    {
        "pair_id": "q-windows_desktop-034__lvxianchao_dsh-video-preview",
        "repo": "lvxianchao/dsh-video-preview",
        "label": "partially_relevant",
        "rationale": (
            "Documents \"Readable failures — an unsupported codec or container says so instead of showing a "
            "blank player\" and that a vanished session 404s, so format failures are described; but it never "
            "says whether a genuinely missing file yields the same notice and documents no retry, leaving "
            "the decisive condition unstated."
        ),
        "constraints": [
            st(C_MISSING, "unconfirmed",
               "A vanished session 404s and unsupported codecs are reported, but missing-file-as-format-notice is not stated."),
            st(C_RETRY, "missing", "No Retry control or retry guidance is documented."),
        ],
        "evidence": [
            ("md_cap512-6a160bed877e8ac2", "- **Readable failures** — an unsupported codec or container says so instead of showing a blank player."),
            ("md_cap512-8bdf070e4e3c6f68", "Previewing files from a live session always resolves; a vanished session 404s"),
        ],
        "context_used": "full_readme",
    },
]


def norm(s):
    return WS_RE.sub(" ", s or "").strip()


def main(write=False):
    with open(BATCH, "r", encoding="utf-8") as fh:
        cards = json.load(fh)["cards"]
    by_pair = {c["pair_id"]: c for c in cards}

    con = cs.connect()
    problems = []
    seen = set()
    out_rows = []
    for rec in RECORDS:
        pid = rec["pair_id"]
        if pid not in by_pair:
            problems.append(f"unknown pair_id: {pid}")
            continue
        if pid in seen:
            problems.append(f"duplicate pair_id: {pid}")
        seen.add(pid)
        card = by_pair[pid]
        if card["repo"] != rec["repo"]:
            problems.append(f"{pid}: repo mismatch {card['repo']} != {rec['repo']}")
        readme = (cs.get_repo(card["repo"], con) or {}).get("readme") or ""
        ev_out = []
        for chunk_id, quote in rec["evidence"]:
            q = norm(quote)
            if not (12 <= len(q) <= 400):
                problems.append(f"{pid}: quote len {len(q)}: {q[:80]}")
            if q not in norm(readme):
                problems.append(f"{pid}: NOT IN README: {q[:90]}")
            crow = cs.get_chunk(chunk_id, con)
            if not crow:
                problems.append(f"{pid}: chunk not found {chunk_id}")
                heading = ""
            else:
                heading = crow["heading_path"]
                if q not in norm(crow["text"]):
                    problems.append(f"{pid}: NOT IN CHUNK {chunk_id}: {q[:90]}")
            ev_out.append({"chunk_id": chunk_id, "heading_path": heading, "quote": quote})
        row = {
            "schema": "phase3c-judgment/v1",
            "pair_id": pid,
            "label": rec["label"],
            "rationale": rec["rationale"],
            "constraints": rec["constraints"],
            "evidence": ev_out if rec["label"] in ("relevant", "partially_relevant", "not_relevant") else [],
            "context_used": rec["context_used"],
            "judge": JUDGE,
        }
        if not (8 <= len(row["rationale"]) <= 400):
            problems.append(f"{pid}: rationale len {len(row['rationale'])}")
        out_rows.append(row)
    con.close()

    missing = [p for p in by_pair if p not in seen]
    if missing:
        problems.append(f"missing cards: {missing}")

    print(f"records={len(out_rows)} cards={len(cards)}")
    for r in out_rows:
        print(f"  {r['label']:<19} {r['pair_id']}  ev={len(r['evidence'])} rat={len(r['rationale'])}")
    if problems:
        print("\nPROBLEMS:")
        for p in problems:
            print("  -", p)
        return 1
    print("\nall quotes verified against frozen README + chunk")

    if write:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
            for r in out_rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"wrote {OUT} ({len(out_rows)} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main(write="--write" in sys.argv))
