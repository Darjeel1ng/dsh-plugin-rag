#!/usr/bin/env python3
"""Build the open-ended control JSONL with exact, chunk-verified quotes."""
import json
import os
import re
import sys

BASE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(BASE, "scripts"))
import content_store as cs  # noqa: E402

BATCH = os.path.join(BASE, "data", "phase3c", "revision", "control", "open_ended.json")
OUT_DIR = os.path.join(BASE, "data", "phase3c", "revision", "control", "out")
OUT = os.path.join(OUT_DIR, "open_ended.jsonl")
WS = re.compile(r"\s+")

# pair_id -> (object_match, answers, label, rationale, [quotes])
DECISIONS = {
    # ---------------------------------------------------------------- q1
    "q-advanced_dsh_user-001__wuenna_dsh-workspace-focus": (
        "same", "full", "relevant",
        "Open-ended capability: the eye toggle lists only the current session's workspace and hides every other workspace; the README also states the framework's workspace and session stores are read-only, so no session history is touched.",
        [
            "While the toggle is active, the sidebar shows **only the workspace that holds the current session** — every other workspace is hidden.",
            "The framework's workspace and session stores are **read only** — the plugin subscribes to them to follow the selection and never writes to them.",
        ],
    ),
    "q-advanced_dsh_user-001__fu-silent_dsh-sidebar-home": (
        "same", "full", "relevant",
        "Focus mode shows only the focused workspace's sessions while every other workspace folds into a collapsible list at the bottom; the README says nothing in focus mode writes native workspace/session state, so history is preserved.",
        [
            "pick a workspace, and the sidebar switches to that workspace's sessions while every other workspace folds into a collapsible list at the bottom.",
            "Nothing in focus mode reorders or writes native workspace/session state.",
        ],
    ),
    "q-advanced_dsh_user-001__The-Focus-AI_dsh-plugin-sidebar-workspace-names": (
        "different", "none", "not_relevant",
        "README only adds the owning workspace name as a second line under each session row in the flat list; it does not filter, hide or unload workspaces, so it documents a different capability.",
        [
            "The flat session list mixes sessions from every workspace, so a title alone does not say where the session lives. This plugin puts the owning workspace on a second line under the title, and keeps the full, untruncated name in the row's hover card.",
        ],
    ),
    "q-advanced_dsh_user-001__adamcjm_dsh-workspace-visibility": (
        "same", "full", "relevant",
        "README documents hiding chosen workspaces from the sidebar with a Show hidden workspaces switch, and states that no workspace, session or archive data is touched — the asked declutter-without-data-loss capability.",
        [
            "A [DeepSeek Harness](https://github.com/omdsh-dev/dsh) plugin that lets you **hide chosen workspaces from the sidebar** — and bring them back whenever you want — without touching any workspace, session or archive data.",
            "no changes to workspace records, session logs or the archive set;",
        ],
    ),
    "q-advanced_dsh_user-001__aobakaolengmian_dsh-projects": (
        "different", "none", "not_relevant",
        "README documents a project-first sidebar that groups conversations and keeps every workspace visible under Other conversations; it does not hide or unload idle workspaces, so the asked filtering capability is absent.",
        [
            "The shipped DSH sidebar groups conversations by Workspace (directory). This plugin replaces that sidebar region with a project-first browser:",
        ],
    ),
    "q-advanced_dsh_user-001__HuanLinOTO_dsh-plugin-ya-workspace-sidebar": (
        "different", "none", "not_relevant",
        "README documents a replacement workspace sidebar with a virtualised recent-sessions header and a Workspace → Session menu; it never hides or unloads workspaces, so the asked capability is not documented.",
        [
            "DSH Web 工作区侧栏替代插件。顶部以虚拟滚动展示全局最近会话（完整列表，不限于 5 条），与下方 Workspace → Session 二级菜单之间有一条可拖拽分隔条",
        ],
    ),
    "q-advanced_dsh_user-001__bobobo2026_dsh-workspace-promote": (
        "different", "none", "not_relevant",
        "README reorders the sidebar by promoting the workspace used for the latest submission to the top; it does not filter or unload workspaces, so it is a different capability.",
        [
            "A DeepSeek Harness (DSH) host plugin that promotes the workspace you just submitted a task in to the top of the sidebar — **once per submission, and never while the task is running**.",
        ],
    ),
    "q-advanced_dsh_user-001__flyeasy_dsh-session-overview": (
        "different", "none", "not_relevant",
        "README documents a single recent-sessions list across all workspaces with colour badges; it shows every workspace rather than listing only active ones, so it is not the asked capability.",
        [
            "A [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) community plugin: one **recent sessions** list across **all workspaces**, with a color-coded badge showing which workspace each session belongs to.",
        ],
    ),
    "q-advanced_dsh_user-001__ice5kysl_dsh-workspace-kit": (
        "same", "full", "relevant",
        "README documents soft-archiving old workspaces: they leave the Workspaces list for a collapsible Archived section, remain restorable, and no data is deleted — the asked unload-without-history-loss capability.",
        [
            "**Want to archive old workspaces** → **soft archive** (hidden + restorable, no data deleted):",
            "archived workspaces leave the \"Workspaces\" list and move into a collapsible \"Archived (N)\" section where you can restore / open / start a new session",
        ],
    ),
    "q-advanced_dsh_user-001__KonnectSuite_dsh-aryacode-polish": (
        "same", "partial", "partially_relevant",
        "Better workspace documents a replacement sidebar tree with focus mode for the current workspace and whole-workspace archiving with Undo, but it never spells out that the other workspaces are hidden or that archived session history survives.",
        [
            "**Navigation.** `Ctrl+K` palette, `Alt+Left/Right` history that survives a reload, focus mode for the workspace you are in, and a marker on it so you can see where you are.",
            "**Bulk.** Pick with `Space`/`Shift`, then pin, flag, mark read, archive or copy the selection, with **Undo** for the two that change durable state. A workspace can also be archived whole.",
        ],
    ),
    "q-advanced_dsh_user-001__abangbang_dsh-delete-chat": (
        "different", "none", "not_relevant",
        "README documents trash-first deletion of conversations; it does not document hiding or unloading workspaces, so it addresses a different capability.",
        [
            "**Delete a DSH conversation without losing it.**",
        ],
    ),
    "q-advanced_dsh_user-001__Motues_dsh-session-curator": (
        "different", "none", "not_relevant",
        "README documents session-level deletion and archive management grouped by workspace folder; it does not hide or unload workspaces from the sidebar.",
        [
            "A DSH (DeepSeek Harness) plugin that adds **session deletion** and **archive management**.",
        ],
    ),
    "q-advanced_dsh_user-001__nightosong_gord-dsh-worktree": (
        "different", "none", "not_relevant",
        "README documents git worktree management and hiding worktree rows; it does not hide or unload project workspaces, so it is a different capability.",
        [
            "Git worktree management for [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) — isolate parallel work in its own directory and branch.",
        ],
    ),
    # ---------------------------------------------------------------- q2
    "q-beginner-002__drliuhuan_dsh-plugin-vrmpet3d": (
        "same", "full", "relevant",
        "README documents a 3D desktop pet that follows task states and shows a matching state and motion while a task runs, waits for confirmation, completes or fails — the asked state-reactive creature.",
        [
            "Add a 3D desktop pet to **DeepSeek Harness (DSH)**. The pet follows task states and can appear inside the app or in a separate transparent floating window on DSH Desktop. It shows the current state and plays its assigned motion while a task is running, waiting for confirmation, completed, or has failed.",
            "为 **DeepSeek Harness（DSH）** 添加一只随任务状态活动的 3D 桌宠。",
        ],
    ),
    "q-beginner-002__Kinfxhk_dsh-model-senses": (
        "different", "none", "not_relevant",
        "README documents vision and web-search tools for agents; there is no desktop pet or thinking creature, so it is a different capability.",
        [
            "Gives every DSH agent vision and web search through the live deployment-default API.",
        ],
    ),
    "q-beginner-002__dakeshui123_dsh-pet-frieren": (
        "same", "full", "relevant",
        "README documents a chibi desktop pet beside the workspace that follows the agent's state, including thinking while the model reasons, with its own animation and speech bubble — directly the asked capability.",
        [
            "The pet follows the Agent's state — idle, thinking, executing tool calls, streaming output, waiting for approval, and collapsed on errors — each with its own animation and speech bubble.",
            "Idles beside your workspace · follows the Agent's state · waves on its own · click to wave, double-click to jump · draggable · remembers where you left it.",
        ],
    ),
    "q-beginner-002__Fish-under-sea_dsh-fish": (
        "different", "none", "not_relevant",
        "README is an aggregation bundle of eleven plugins (approval guide, git sync, settings order, visual companion, skill centre, task board, SSH, usage, session archive and others); none is a desktop pet.",
        [
            "# @fish-under-sea/dsh-fish\n\n**2.0.2 · 十一个插件，一个聚合入口**",
        ],
    ),
    "q-beginner-002__Kinfxhk_dsh-model-shelf": (
        "different", "none", "not_relevant",
        "README documents a sidebar model shelf to browse, bookmark and apply models; it has no creature that reacts while the model thinks.",
        [
            "Sidebar model shelf for DeepSeek Harness: browse connected models by API, bookmark the useful ones, and apply a model without typing its id.",
        ],
    ),
    "q-beginner-002__beyondgjc_dsh-agentic-pet": (
        "same", "full", "relevant",
        "README documents a desktop pet that follows agent sessions through idle, thinking, working and error states — the asked little creature reacting while the model thinks.",
        [
            "`dsh-agentic-pet` is a desktop-pet plugin for the [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) ecosystem: the pet lives on your desktop as a transparent always-on-top window, follows your agent sessions (idle / thinking / working / error)",
        ],
    ),
    "q-beginner-002__qjf44_dsh-plugin-thinking-api": (
        "different", "none", "not_relevant",
        "README documents configuring OpenAI-compatible APIs and thinking mode; it provides no desktop pet or thinking creature, and shares only the word thinking.",
        [
            "DeepSeek Harness plugin: configure any OpenAI-compatible API in one block and get thinking mode for free — while dodging the <code>developer</code>-role rejection that breaks such APIs.",
        ],
    ),
    "q-beginner-002__omdsh-plugins_omdsh-sidechat": (
        "different", "none", "not_relevant",
        "README documents a side-conversation panel opened with a keyboard shortcut; it has no pet or creature reacting to model state.",
        [
            "Press ⌘L **anywhere** in the [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) web GUI to open a **conversation of its own**, right where you are.",
        ],
    ),
    "q-beginner-002__shorekeeper-blackshore_dsh-think-command": (
        "different", "none", "not_relevant",
        "README documents a chat command that views and switches the session's reasoning level; it is not a desktop creature, so it is a different capability.",
        [
            "在聊天里用 `/think` 查看、切换当前会话**思考（reasoning / thinking）等级**的 DeepSeek Harness 插件。",
        ],
    ),
    "q-beginner-002__ONEOne-1v1_dsh-github-upload": (
        "different", "none", "not_relevant",
        "README documents a bottom-right button that pushes a local project to GitHub; the corner control is not a creature and does not react to thinking.",
        [
            "A **Cordis bundle** for DeepSeek Harness: one button in the bottom-right corner that pushes a local project to GitHub — bind an account, pick or create a repository, choose which files to upload, flip a repository between public and private.",
        ],
    ),
    "q-beginner-002__shaun1911_dsh-live2d-pet": (
        "same", "partial", "partially_relevant",
        "README documents a floating Live2D desktop pet with model switching, mouse-follow, expressions and idle animation, but never says it follows the agent's or thinking state, so the reaction requirement is unstated.",
        [
            "把 Live2D 模型作为**浮动桌宠**挂进 DSH Web 界面：透明 overlay、拖拽移动、单击/双击互动、右键菜单换模型/换表情/播动作、自动眨眼、头部与身体跟随鼠标。",
        ],
    ),
    "q-beginner-002__anonamerjaxon-dev_dsh-preset-inspector": (
        "different", "none", "not_relevant",
        "README documents a read-only preset inventory panel and matching CLIs; it has no creature or pet reacting to model state.",
        [
            "A read-only panel in the DeepSeek Harness Web GUI that answers **\"what is actually inside preset X?\"**",
        ],
    ),
    "q-beginner-002__txlznbzsdj-collab_dsh-deepseek-pet": (
        "same", "full", "relevant",
        "README documents a whale desktop pet that switches to a curious thinking pose when a conversation starts and celebrates at the end — directly the asked reaction while the model thinks.",
        [
            "**模型联动**：Agent 可调用 `pet_say` 工具让桌宠说话；桌宠会同步**对话开始（思考）与结束（庆祝）**",
            "右下角浮动，呼吸 + 摇摆动画，可**拖拽**（位置记忆，松手回弹，甩远吐槽）",
        ],
    ),
    # ---------------------------------------------------------------- q3
    "q-advanced_dsh_user-010__Lyoko-Jeremie_dsh-compaction-threshold": (
        "same", "full", "relevant",
        "README explains that the compaction backend lives inside the agent preset, so a profile patch cannot recurse into it, and it overrides the resolved thresholdRatio at runtime with a settings page — exactly the asked fix.",
        [
            "DeepSeek Harness 的 web profile 把 compaction backend 放进 agent preset 的 `config.plugins` 内。profile patch（`cordis.patch.yml`）对一行是整体替换 `config`，而 preset 声明的插件行不在 patch 可递归的 group 结构里——想改 `thresholdRatio`，只能把上百行的 preset 声明完整复制一遍",
            "本插件在运行时替换 preset 内 compaction 引擎实例的已解析配置：profile 里只多一个插件行，不复制 preset。",
        ],
    ),
    "q-advanced_dsh_user-010__aoripus_dsh-optimize": (
        "same", "full", "relevant",
        "README explains the engine sits in the preset's isolate realm and that thresholdRatio can only be changed by editing the preset row and re-mounting; its compactAtTokens option also moves when compaction may run.",
        [
            "The engine is mounted inside the agent preset's isolate realm, so the only sanctioned handle is `ctx.agentPresets.serviceFor(agent, 'compaction')`.",
            "Its thresholds are frozen at construction: nothing can retune the engine at runtime, and changing `thresholdRatio`/`retainRatio` means editing the preset row and re-mounting.",
            "Optionally (off by default) runs the session's **own** compaction engine once the measured weight passes `compactAtTokens`, through the sanctioned `ctx.agentPresets.serviceFor(agent, 'compaction')` handle.",
        ],
    ),
    "q-advanced_dsh_user-010__windwhiterain_dsh-compaction-threshold": (
        "same", "full", "relevant",
        "README explains the shipped backend fixes the trigger percentage in the agent preset and adds a per-session chip, menu and /compaction-threshold command to move it without a host restart.",
        [
            "The shipped backend (`@deepseek-ai/dsh-compaction-basic`) fixes the trigger percentage in the agent preset: one number for every session that preset serves, changeable only by editing YAML and reloading the host.",
            "This plugin keeps the same compaction transaction and makes the percentage **per session**: a chip beside the permission and model chips shows the value, a menu changes it in one click, `/compaction-threshold` does the same from the keyboard, and the value is stored durably beside the session log so it survives a restart.",
        ],
    ),
    "q-advanced_dsh_user-010__ElioFanyu_dsh-compaction-control": (
        "same", "full", "relevant",
        "README explains a profile patch cannot reach the preset-isolated engine's thresholdRatio and provides trigger and retained-tail sliders that override it live — the asked way to move the trigger.",
        [
            "The engine is mounted inside an agent preset's `isolate` group, not as a profile row, so a profile patch cannot reach its `thresholdRatio` without restating the whole preset",
            "Percentage of the routed model's context window at which automatic compression starts. Default 80%.",
        ],
    ),
    "q-advanced_dsh_user-010__malko_dsh-malko-prefs": (
        "same", "full", "relevant",
        "README explains a patch replaces the whole preset row because the compaction backend is nested inside it, and wraps the official engine with a live settings page for threshold and retention.",
        [
            "A patch replaces a preset row's `config` wholesale, and the compaction backend lives nested inside the preset, so the whole preset must be supplied.",
            "this plugin wraps it with a settings page so the threshold, the retention, the summarization model/reasoning and an optional end-of-turn compaction become user-configurable.",
            "Used when the absolute threshold is empty (0.8 = 80% of the window).",
        ],
    ),
    "q-advanced_dsh_user-010__falling-ts_dsh-force-compact": (
        "same", "partial", "partially_relevant",
        "README documents autoThresholdTokens as the projected-token trigger and a per-session override, so the trigger can be moved, but its threshold is absolute tokens and it never explains why a host-row profile patch is ignored.",
        [
            "At `autoThresholdTokens` it rejects the outgoing request and compacts the head instead, retaining the latest `retainLatestTokens` verbatim.",
            "`autoThresholdTokens` is only the **default**. A single conversation can override it without touching the shared settings document:",
        ],
    ),
    "q-advanced_dsh_user-010__lileikeji_dsh-auto-compact": (
        "same", "partial", "partially_relevant",
        "README documents a settings card with thresholdRatio (default 0.92) after disabling the harness engine, so the trigger can be moved, but it never explains why a host-row profile patch is ignored.",
        [
            "`thresholdRatio` — trigger threshold as a fraction of the context window (default `0.92`).",
            "It wraps the harness's own token-meter-driven engine (`@deepseek-ai/dsh-compaction-basic`); this plugin adds a **LATE-by-default trigger**, a settings card, and install docs.",
        ],
    ),
}


def norm_map(s: str):
    """Return (normalized string, index map to original)."""
    out = []
    imap = []
    prev_space = False
    for i, ch in enumerate(s):
        if ch.isspace():
            if prev_space:
                continue
            out.append(" ")
            imap.append(i)
            prev_space = True
        else:
            out.append(ch)
            imap.append(i)
            prev_space = False
    return "".join(out), imap


def locate_quote(readme: str, quote: str):
    nq = WS.sub(" ", quote).strip()
    nread, imap = norm_map(readme)
    idx = nread.find(nq)
    if idx < 0:
        raise SystemExit(f"QUOTE NOT FOUND: {quote[:80]!r}")
    if nread.find(nq, idx + 1) >= 0:
        raise SystemExit(f"QUOTE AMBIGUOUS: {quote[:80]!r}")
    start = imap[idx]
    end = imap[idx + len(nq) - 1] + 1
    return readme[start:end]


def main() -> int:
    with open(BATCH, encoding="utf-8") as fh:
        batch = json.load(fh)
    con = cs.connect()
    cards = {}
    for card in batch["cards"]:
        for cand in card["candidates"]:
            cards[cand["pair_id"]] = (card["query_id"], cand["repo"])

    assert set(cards) == set(DECISIONS), (
        f"missing decisions: {sorted(set(cards) - set(DECISIONS))}; "
        f"extra: {sorted(set(DECISIONS) - set(cards))}")
    assert len(cards) == 33, len(cards)

    os.makedirs(OUT_DIR, exist_ok=True)
    records = []
    problems = []
    for card in batch["cards"]:
        for cand in card["candidates"]:
            pid = cand["pair_id"]
            repo = cand["repo"]
            om, ans, label, rationale, quote_specs = DECISIONS[pid]
            readme = (cs.get_repo(repo, con) or {}).get("readme") or ""
            evidence = []
            for spec in quote_specs:
                try:
                    quote = locate_quote(readme, spec)
                except SystemExit as exc:
                    problems.append(f"{pid}: {exc}")
                    continue
                if not (12 <= len(quote) <= 400):
                    problems.append(f"{pid}: quote length {len(quote)}: {quote[:60]!r}")
                hits = []
                for sec in cs.repo_sections(repo, con):
                    body = cs.get_chunk(sec["chunk_id"], con)
                    if body and WS.sub(" ", quote) in WS.sub(" ", body["text"]):
                        hits.append((sec["chunk_id"], body["heading_path"]))
                if not hits:
                    problems.append(f"{pid}: no chunk contains quote {quote[:60]!r}")
                    continue
                if len(hits) > 1:
                    # keep the first chunk in document order
                    pass
                cid, heading = hits[0]
                evidence.append({"chunk_id": cid, "heading_path": heading, "quote": quote})
            if not evidence:
                problems.append(f"{pid}: no evidence built")
                continue
            if not (8 <= len(rationale) <= 400):
                problems.append(f"{pid}: rationale length {len(rationale)}")
            rec = {
                "schema": "phase3c1-review/v1",
                "pair_id": pid,
                "query_id": card["query_id"],
                "question_scope": "open_ended",
                "object_match": om,
                "object_evidence": evidence[0]["quote"],
                "answers": ans,
                "label": label,
                "rationale": rationale,
                "evidence": evidence,
                "judge": "deepseek-flash:control",
            }
            records.append(rec)

    if problems:
        print("PROBLEMS:")
        for p in problems:
            print(" ", p)
        return 1

    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    con.close()
    from collections import Counter
    print(f"wrote {len(records)} records -> {OUT}")
    print("labels:", dict(Counter(r["label"] for r in records)))
    print("object:", dict(Counter(r["object_match"] for r in records)))
    for qid in dict.fromkeys(r["query_id"] for r in records):
        pos = sum(1 for r in records if r["query_id"] == qid and r["label"] in ("relevant", "partially_relevant"))
        tot = sum(1 for r in records if r["query_id"] == qid)
        print(f"{qid} positive={pos}/{tot}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
