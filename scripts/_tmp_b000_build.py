#!/usr/bin/env python3
"""Build data/phase3c/backfill/out/backfill_000.jsonl from verified README spans.

Each evidence entry names a chunk and two literal anchors; the quote is sliced
out of the frozen chunk text, so it is verbatim by construction. Every quote is
then re-checked against the whitespace-normalised README and chunk text with the
same rules the phase3c ingester applies (norm(quote) in norm(readme),
norm(quote) in norm(chunk), 12..400 chars).
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402

WS_RE = re.compile(r"\s+")
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BATCH = os.path.join(BASE, "data", "phase3c", "backfill", "batches", "backfill_000.json")
OUT = os.path.join(BASE, "data", "phase3c", "backfill", "out", "backfill_000.jsonl")


def norm(s: str) -> str:
    return WS_RE.sub(" ", s or "").strip()


# pair_id -> (rationale, [(chunk_id, start_anchor, end_anchor), ...])
SPEC: dict[str, tuple[str, list[tuple[str, str, str]]]] = {
    "q-advanced_dsh_user-009__jimorsm_dsh-browser-view": (
        "The Interface seats table places the tab body in the keyed `sidebar.right.pane.tab` seat and says the tab type is registered with `ctx.sidebarRightTabs.register`; Known limits adds that switching chips keeps the body mounted (`keepMounted`), so the socket survives a tab switch.",
        [
            ("md_cap512-0d1ccc2512f3179f",
             "| `sidebar.right.pane.tab` | keyed, session | the tab body |",
             "| `sidebar.right.pane.tab` | keyed, session | the tab body |"),
            ("md_cap512-0d1ccc2512f3179f",
             "The tab type is registered with",
             "and opened with `ctx.sidebarRight.openTabIn`."),
            ("md_cap512-549fd8fdde594852",
             "Switching chips keeps the body mounted",
             "the frame still waits for the next change."),
        ],
    ),
    "q-advanced_dsh_user-009__ApeInCodeMountain_llm-wiki-sidebar": (
        "The table under 'How it plugs into the built-in sidebar' documents the browse + lint tab as page type `llm-wiki` registered via `ctx.sidebarRightTabs.register`, with its body in the keyed `sidebar.right.pane.tab` seat - the tab-type registration the question describes.",
        [
            ("md_cap512-2c66dac8749858e5",
             "| Browse + lint tab |",
             "`sidebar.right.pane.tab` seat |"),
        ],
    ),
    "q-advanced_dsh_user-009__wyzh0117_dsh-notebook": (
        "The 'Where the page lives' section spells out the two-phase registration: the body into the keyed slot `sidebar.right.pane.tab` under `key: 'dsh-notebook'`, then the tab type into `ctx.sidebarRightTabs.register(...)`, exactly the seat/type pair the question asks about.",
        [
            ("md_cap512-9d89c381fa209ea1",
             "1. the tab **body** into the keyed slot",
             "description, icon }] })`."),
        ],
    ),
    "q-advanced_dsh_user-009__SyaJask_dsh-2sidebar": (
        "README says the client registers a sidebar tab type via `ctx.sidebarRightTabs` and its body through the `sidebar.right.pane.tab` slot, and that `keepMounted: true` keeps the body alive across tab switches, so the tree state survives - both halves of the request.",
        [
            ("md_cap512-1c64d1b450eeab9d",
             "The client registers a sidebar tab **type**",
             "through `sidebar.right.pane.tab.title`"),
            ("md_cap512-1c64d1b450eeab9d",
             "`cordis.patch.yml` inserts one profile row",
             "so the tree state survives."),
        ],
    ),
    "q-advanced_dsh_user-009__ice-ai-lab_dsh-plugin-pi-ui": (
        "Under 'The explorer as a right-column tab type' the README says `ctx.sidebarRightTabs.register(...)` claims the `files` kind at `extension` priority and that the keyed `sidebar.right.pane.tab` seat supplies the body under the type's own id - a plugin-registered right-column tab type.",
        [
            ("md_cap512-594a73f0c0381a25",
             "`ctx.sidebarRightTabs.register(...)` claims",
             "supplies the body under this type's own id."),
        ],
    ),
    "q-advanced_dsh_user-009__Wilyte_dsh-codegraph-search": (
        "The client half registers a tab type on `ctx.sidebarRightTabs` (kind `search`) and renders its body into the keyed `sidebar.right.pane.tab` seat; the Usage section adds that switching tabs preserves results, scroll position and expansion state.",
        [
            ("md_cap512-7b4c54bb1ca8cbc5",
             "**Client half** (`lib/client.js`) registers a tab type on",
             "and contributes a guide-page entry."),
            ("md_cap512-34ff5632d3b8723e",
             "Switching tabs no longer re-runs the search",
             "expansion state are preserved."),
        ],
    ),
    "q-advanced_dsh_user-010__snailium_dsh-command-context-trim": (
        "README derives the trigger as `min(contextWindow x thresholdRatio, messageBudget - headroomTokens)` and states compaction's policy is read at composition time inside a preset isolate realm, so a plugin cannot retune it at runtime; `/context-tune preset` instead clones the session preset, replaces only `compaction-basic`'s config and appends the row to the profile patch.",
        [
            ("md_cap512-cdd03b88091c4f8a",
             "The ratio cannot move it alone",
             "so a plugin cannot retune it at runtime."),
            ("md_cap512-dc3d54dd3cfcd875",
             "It clones the preset the session is using",
             "and appends a marker-delimited row to the profile patch:"),
        ],
    ),
    "q-advanced_dsh_user-010__Senguk520_dsh-multitask": (
        "README explains this preset's compaction instance sits in an isolated group (`isolate`), out of reach of a host patch, so the per-model policies are written into the compaction row at composition; to move the trigger it points at the Settings card or `multitask.compaction` in the profile.",
        [
            ("md_cap512-25ac87c83e8cc451",
             "The budget comes from this package because this preset's compaction instance",
             "not the source of the defaults."),
            ("md_cap512-25ac87c83e8cc451",
             "To change it, use this card",
             "or write `multitask.compaction` in the profile."),
        ],
    ),
    "q-advanced_dsh_user-010__snylonue_dsh-context-policy": (
        "README replaces the global `compaction-basic` entry through its own `cordis.patch.yml` and warns that DSH's presets declare their own isolated compaction service whose children must be replaced; the `thresholdRatio` row documents the trigger fraction of the context window that moves compaction.",
        [
            ("md_cap512-076f04d087d26f61",
             "The bundle applies [cordis.patch.yml]",
             "replace those children as described below."),
            ("md_cap512-d2cf2039337f24f5",
             "| `thresholdRatio` |",
             "greater than 0 and at most 1. |"),
        ],
    ),
    "q-advanced_dsh_user-010__kuanfu0430_dsh-compaction-tune": (
        "README offers a composer control that sets the automatic-compaction trigger as a percent (30-80) or an absolute token threshold, stored under `kuanfu-compaction-tune` in `$DSH_HOME/settings.yaml`; it notes the official engine exposes only a static `thresholdRatio` in plugin YAML, so a host-row patch cannot move it.",
        [
            ("md_cap512-cdd710bd15dc6d6c",
             "Adds a composer control",
             "takes effect on the next agent step."),
            ("md_cap512-5974c3dff7f90c49",
             "Official `@deepseek-ai/dsh-compaction-basic`",
             "does not register `/compact`."),
        ],
    ),
    "q-advanced_dsh_user-014__ggfgfgf-on_dsh-voice-dialog": (
        "README documents both halves: continuous dictation transcribed through DSH speech-to-text, and read-aloud that synthesizes Edge TTS and streams it over SSE; the default SenseVoice provider runs on this machine and the Privacy section states no API keys are used, so nothing needs exporting.",
        [
            ("md_cap512-62d09c2583367e3a",
             "**Continuous dictation.**",
             "transcribes it through DSH speech-to-text."),
            ("md_cap512-62d09c2583367e3a",
             "**Read-aloud while listening.**",
             "and streams it over SSE."),
        ],
    ),
    "q-advanced_dsh_user-014__aaaadrop_dsh-voice-kit": (
        "README documents voice input that records and transcribes host-side (Web Speech API or a host-side OpenAI-compatible service) and read-aloud with three engines; cloud TTS and recognition share one credential, and key status shows only 'saved / not set', so one stored key serves both.",
        [
            ("md_cap512-0c6132b69edc4884",
             "🎤 **Voice input**",
             "what you already typed)."),
            ("md_cap512-de93463e2622055a",
             "Cloud TTS and recognition share **one credential**",
             "read-aloud needs nothing more."),
        ],
    ),
    "q-advanced_dsh_user-015__0xshawn_dsh-dev-plugins": (
        "README says a background Session notifies even while the page is focused, while the Session open in the page notifies only while the page is hidden or the window is unfocused, and that notifications appear only after the browser grants permission, which the page asks for once on first click.",
        [
            ("md_cap512-9de8ef04054b7235",
             "A background Session's completion or failure notifies",
             "gated by the main view."),
            ("md_cap512-61b816e48aefdace",
             "Notifications appear only while the page is hidden or the window is unfocused,",
             "and only after the browser grants notification permission."),
        ],
    ),
    "q-advanced_dsh_user-015__malko_dsh-malko-prefs": (
        "README documents per-type sound plus system notifications behind an opt-in master switch (**Enable notifications**, default off, the browser asks once) and a 'Notify in the foreground' setting that, when off, fires only when the tab is not visible and focused; sounds default to 'No sound'.",
        [
            ("md_cap512-85b6100faab0a54b",
             "**System notifications** — settings are grouped by notification type.",
             "and one global **Volume**."),
            ("md_cap512-85b6100faab0a54b",
             "**Sound** (per type)",
             "defaults are silent on a fresh install)."),
        ],
    ),
    "q-advanced_dsh_user-015__pd90506_dsh-web-notification": (
        "README says notifications fire only while the page is hidden or unfocused, arrive as real Notification Center banners with sound when the browser allows it, and that the client fires a `Notification` only when permission is granted.",
        [
            ("md_cap512-4237b3cd8d3a25d8",
             "Notifications fire **only while the page is hidden or unfocused**",
             "the GUI's own UI already tells you)."),
            ("md_cap512-4237b3cd8d3a25d8",
             "on macOS these arrive as real Notification Center banners",
             "allow it."),
            ("md_cap512-d19245bafbaf190b",
             "It fires a `Notification` only when permission is granted",
             "and the page is not visible."),
        ],
    ),
    "q-advanced_dsh_user-015__lixiangzhong_dsh-notify": (
        "README's Behaviour section says a banner appears only while you are elsewhere, because a focused, visible window already shows the question card, and that the alert sound follows the macOS notification settings for DeepSeek Harness - a sound plus a system notification for sessions you are not reading.",
        [
            ("md_cap512-e8aa62351632e85a",
             "**Only while you are elsewhere.**",
             "so nothing pops up then."),
            ("md_cap512-e8aa62351632e85a",
             "**Follows your copy and system settings.**",
             "for DeepSeek Harness."),
        ],
    ),
    "q-advanced_dsh_user-015__vilicvane_dsh-plugin-web-notify": (
        "README lists a Chime that 'plays a short two-tone sound along with the notification', a no-interruptions rule (no notification while the page is focused on the finished/asking session) and permission requested on the first click inside the page, granted once.",
        [
            ("md_cap512-8c1213d2d7ef2a32",
             "**No interruptions**",
             "you already see it."),
            ("md_cap512-8c1213d2d7ef2a32",
             "**Chime** — plays a short two-tone sound",
             "at least once)."),
            ("md_cap512-8c1213d2d7ef2a32",
             "**Permission on first click**",
             "grant it once and you are done."),
        ],
    ),
    "q-advanced_dsh_user-016__syncended_deepseek-harness-messenger": (
        "The 'Configure manually' section gives the `messenger` row to edit in `$DSH_HOME/profiles/web/cordis.patch.yml` with `tokenRef: TELEGRAM_BOT_TOKEN` and an `allowedChatIds` list, and explains that `tokenRef` holds only the reserved credential reference whose secret lives in the DSH credential store.",
        [
            ("md_cap512-ee79cd92dcc93b2f",
             "The same settings can be supplied",
             "(normally `~/.dsh/profiles/web/cordis.patch.yml`)."),
            ("md_cap512-ee79cd92dcc93b2f",
             "- id: messenger",
             "- '123456789'"),
            ("md_cap512-ee79cd92dcc93b2f",
             "`tokenRef` contains only the reserved DSH credential reference",
             "an environment variable with that name."),
        ],
    ),
    "q-beginner-002__FenyxHuang_dsh-desktop-pet": (
        "README opens on a desktop pet: 'the official whale mark lives in the shell overlay' and 'reacts to your agent's every move'; the Live agent status bullet says the whale rests, thinks, works, or cries exactly as your agent does, and it appears in the bottom-right corner of the web UI.",
        [
            ("md_cap512-c59ac7594e11d9f4",
             "A desktop pet for [DeepSeek Harness]",
             "and reacts to your agent's every move."),
            ("md_cap512-c59ac7594e11d9f4",
             "**Live agent status**",
             "the current tool, and elapsed time."),
            ("md_cap512-c59ac7594e11d9f4",
             "The whale appears in the bottom-right corner of the web UI.",
             "The whale appears in the bottom-right corner of the web UI."),
        ],
    ),
    "q-beginner-009__FishBottle7_opencode2dsh": (
        "README says opencode2dsh registers a native DSH `LlmAdapter` that serves OpenCode Zen's anonymous free lane 'as a regular provider called `opencode2dsh`' in the model picker, with zero credential and no sidecar or child process.",
        [
            ("md_cap512-eec01d6aaa87b1b7",
             "opencode2dsh registers a native DSH `LlmAdapter`",
             "a regular provider called `opencode2dsh`."),
            ("md_cap512-a08e711f6a537dba",
             "**Zero credential, zero setup**",
             "install, restart, chat"),
            ("md_cap512-a08e711f6a537dba",
             "**Native adapter, no sidecar**",
             "no binary, no local port"),
        ],
    ),
}


def main() -> int:
    with open(BATCH, "r", encoding="utf-8") as fh:
        batch = json.load(fh)
    cards = batch["cards"]

    con = cs.connect()
    readmes: dict[str, str] = {}
    problems: list[str] = []
    rows: list[dict] = []

    for card in cards:
        pid = card["pair_id"]
        repo = card["repo"]
        if repo not in readmes:
            readmes[repo] = (cs.get_repo(repo, con) or {}).get("readme") or ""
        readme = readmes[repo]
        if pid not in SPEC:
            problems.append(f"{pid}: no spec")
            continue
        rationale, items = SPEC[pid]
        if not (8 <= len(rationale) <= 400):
            problems.append(f"{pid}: rationale len {len(rationale)}")

        evidence = []
        for chunk_id, start, end in items:
            chunk = cs.get_chunk(chunk_id, con)
            if not chunk or chunk["repo"] != repo:
                problems.append(f"{pid}: chunk {chunk_id} missing or wrong repo")
                continue
            text = chunk["text"]
            i = text.find(start)
            if i < 0:
                problems.append(f"{pid}: start anchor not in {chunk_id}: {start[:60]!r}")
                continue
            j = text.find(end, i)
            if j < 0:
                problems.append(f"{pid}: end anchor not in {chunk_id}: {end[:60]!r}")
                continue
            quote = text[i:j + len(end)]
            nq = norm(quote)
            if not (12 <= len(nq) <= 400):
                problems.append(f"{pid}: quote len {len(nq)} in {chunk_id}")
            if nq not in norm(text):
                problems.append(f"{pid}: quote not in chunk {chunk_id}")
            if nq not in norm(readme):
                problems.append(f"{pid}: quote not in README {repo}")
            evidence.append({
                "chunk_id": chunk_id,
                "heading_path": chunk["heading_path"],
                "quote": quote,
            })

        rows.append({
            "schema": "phase3c-backfill/v1",
            "pair_id": pid,
            "evidence_status": "found" if evidence else "not_found",
            "rationale": rationale,
            "evidence": evidence,
            "judge": "deepseek-flash:backfill",
        })

    con.close()

    if problems:
        print(f"PROBLEMS ({len(problems)}):")
        for p in problems:
            print("  -", p)
        return 1

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    n_found = sum(1 for r in rows if r["evidence_status"] == "found")
    print(f"wrote {OUT}: records={len(rows)} found={n_found} not_found={len(rows)-n_found}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
