#!/usr/bin/env python3
"""rev_003: build the object-identity review JSONL.

Every quote is copied from the frozen README in data/index/content.sqlite and is
verified byte-exact against it before the record is written.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402

BASE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BATCH = os.path.join(BASE, "data", "phase3c", "revision", "batches", "rev_003.json")
OUT = os.path.join(BASE, "data", "phase3c", "revision", "out", "rev_003.jsonl")
JUDGE = "deepseek-flash"
SCHEMA = "phase3c1-review/v1"

# pair_id -> (rationale, object_evidence_quote, [(quote, preferred_heading), ...])
REVIEWS = {
    "q-beginner-035__feverZHONG_dsh-liya-skills": (
        "The question is about sa998aaron/better-LVGL-for-dsh, an LVGL 8.4 skill pack. "
        "This README is its own document '# dsh-liya-skills': it wires a workspace `skills/` "
        "library into DSH's skill system, ships no LVGL skills and never names "
        "better-LVGL-for-dsh, so the object is a different plugin.",
        "把工作区 `skills/` 里的技能库（一堆 `SKILL.md`）接进 DSH 原生的 skill 系统：",
        [
            ("# dsh-liya-skills", None),
            ("把工作区 `skills/` 里的技能库（一堆 `SKILL.md`）接进 DSH 原生的 skill 系统：", None),
        ],
    ),
    "q-devops_infra-021__CkEFFAF_dsh-plugin-devkit": (
        "The question is about d-ouyang's plugin, whose npm package is the bare name "
        "`dsh-plugin-devkit`. This README installs the scoped package "
        "`@effaf/dsh-plugin-devkit` and ships four unrelated modules (runtime inspector, "
        "debug-boot, contract tests, slot preview), so it documents a different plugin with a "
        "different npm identity and never mentions the target.",
        "dsh plugin --profile web add @effaf/dsh-plugin-devkit",
        [
            ("dsh plugin --profile web add @effaf/dsh-plugin-devkit", "Getting started"),
            ("All four ship in one package, `@effaf/dsh-plugin-devkit`.", None),
        ],
    ),
    "q-devops_infra-021__Joker2377_dsh-plugin-devkit": (
        "The question is about d-ouyang's plugin (npm name `dsh-plugin-devkit`). This README "
        "installs by pasting the repository URL into the Plugins sidebar and ships "
        "`plugin_scaffold` / `plugin_doctor` / `plugin_audit` / `plugin_inspect`; it names no "
        "npm package and never mentions the target, so it is a different plugin.",
        "在 DSH 側邊欄打開 **Plugins**，把網址貼進安裝欄位，按 **Install**。",
        [
            ("在 DSH 側邊欄打開 **Plugins**，把網址貼進安裝欄位，按 **Install**。", None),
            ("**`plugin_scaffold`** — 開一個外掛骨架。產出來就能跑、就跑得過測試、就通過下面那支檢查。", None),
        ],
    ),
    "q-devops_infra-025__Ansellwan_DeepSeekHarness-Session-Delete": (
        "The question is about Jaylor-Wang/dsh-tool-session-delete. This README belongs to "
        "'DeepSeekHarness Session Delete' and installs npm package `dsh-session-clean`; the "
        "sidebar-delete category is the same, but the package is a different plugin that never "
        "mentions dsh-tool-session-delete.",
        "dsh plugin --profile desktop add dsh-session-clean",
        [
            ("# DeepSeekHarness Session Delete / DSH 删除会话", None),
            ("dsh plugin --profile desktop add dsh-session-clean", "Install"),
        ],
    ),
    "q-devops_infra-025__JaMoLpE88_dsh-session-remover": (
        "The question is about Jaylor-Wang/dsh-tool-session-delete. This README is "
        "`dsh-session-remover`, installed as `@jamolpe88/dsh-session-remover`; it documents its "
        "own menu row and confirmation flow, never mentions dsh-tool-session-delete, so the "
        "object is a different plugin.",
        "dsh plugin --profile desktop add @jamolpe88/dsh-session-remover",
        [
            ("# dsh-session-remover", None),
            ("dsh plugin --profile desktop add @jamolpe88/dsh-session-remover", None),
        ],
    ),
    "q-devops_infra-025__ant404_dsh-session-delete-ui": (
        "The question is about Jaylor-Wang/dsh-tool-session-delete. This README is "
        "`dsh-session-delete-ui`, a bundle installed from a local directory/junction under that "
        "name; it never mentions dsh-tool-session-delete, so it documents a different plugin.",
        "# dsh-session-delete-ui",
        [
            ("# dsh-session-delete-ui", None),
            ("设置 → 插件 → 安装 bundle，目标填本目录的绝对路径：", None),
        ],
    ),
    "q-devops_infra-025__jack-001-a_deepseek-harness-session-delete": (
        "The question is about Jaylor-Wang/dsh-tool-session-delete. This README is "
        "`@ybbmm/dsh-session-delete`, a recoverable trash-based plugin with restore and audit "
        "trail; a different package that never mentions dsh-tool-session-delete.",
        "# @ybbmm/dsh-session-delete",
        [
            ("# @ybbmm/dsh-session-delete", None),
            ("**Delete a conversation from the DeepSeek Harness sidebar — recoverably.**", None),
        ],
    ),
    "q-devops_infra-025__kagurazakayashi_dsh-delete-session": (
        "The question is about Jaylor-Wang/dsh-tool-session-delete and its confirmation modal. "
        "This README documents `@kagurazakayashi/dsh-delete-session`, whose default is a "
        "click-again warning with no dialog; different package, never mentions the target, so "
        "the object is a different plugin.",
        "dsh plugin --profile web add @kagurazakayashi/dsh-delete-session",
        [
            ("**A DeepSeek Harness Web plugin for quickly and thoroughly deleting sessions.**", None),
            ("dsh plugin --profile web add @kagurazakayashi/dsh-delete-session", "One-command install"),
        ],
    ),
    "q-devops_infra-025__ljp888_dsh-session-delete-next": (
        "The question is about Jaylor-Wang/dsh-tool-session-delete. This README is "
        "`dsh-session-delete-next`, a rewrite that replaces the market's `dsh-session-delete` — "
        "a different plugin (and a different predecessor) that never mentions "
        "dsh-tool-session-delete.",
        "# dsh-session-delete-next",
        [
            ("# dsh-session-delete-next", None),
            ("替代插件市场里因 peer 版本范围（`^0.1.0-rc.5`）不兼容而装不上的 `dsh-session-delete`。", None),
        ],
    ),
    "q-devops_infra-025__wilsonchengassistant_dsh-session-clean-delete": (
        "The question is about Jaylor-Wang/dsh-tool-session-delete. This README is "
        "`dsh-session-clean-delete` (README: 'That is the npm name'), a separately named package "
        "that also adds a Lock session action; its prose mirrors the target but it never names "
        "dsh-tool-session-delete, so the object is a different plugin.",
        "dsh plugin --profile web add dsh-session-clean-delete",
        [
            ("# dsh-session-clean-delete", None),
            ("dsh plugin --profile web add dsh-session-clean-delete", None),
        ],
    ),
    "q-devops_infra-027__JasonFreeLab_dsh-superpowers": (
        "The question is about Wenaixi/dsh-superpower (`@wenaixi/dsh-superpower`). This README is "
        "`@jasonfreelab/dsh-superpowers`; its 15-skill content and verify command mirror the "
        "target, but the package and repository identity differ and the README never mentions "
        "Wenaixi's plugin, so the object is different.",
        "dsh plugin --profile web add @jasonfreelab/dsh-superpowers",
        [
            ("dsh plugin --profile web add @jasonfreelab/dsh-superpowers", None),
        ],
    ),
    "q-devops_infra-027__blugart-dev_dsh-superpowers": (
        "The question is about Wenaixi/dsh-superpower (`@wenaixi/dsh-superpower`, unscoped "
        "`dsh-superpower`). This README is `@blugart-dev/dsh-superpowers`, a three-row bundle "
        "with its own identity; it never mentions the target plugin, so the object is different.",
        "@blugart-dev/dsh-superpowers",
        [
            ("@blugart-dev/dsh-superpowers", "Install"),
            ("The bundle adds three plugin rows to your DSH profile.", None),
        ],
    ),
    "q-devops_infra-027__huoris_dsh-superpowers": (
        "The question is about Wenaixi/dsh-superpower. This README installs "
        "`Huoris/dsh-superpowers`, a separate port of obra/superpowers with its own attribution "
        "section; it never mentions the target plugin, so the object is different.",
        "dsh plugin --profile <profile> add Huoris/dsh-superpowers",
        [
            ("dsh plugin --profile <profile> add Huoris/dsh-superpowers", None),
        ],
    ),
    "q-devops_infra-027__pai535Huang_dsh-superpower": (
        "The question is about Wenaixi/dsh-superpower and its fifteen skills. This README "
        "installs `github:pai535Huang/dsh-superpower` and bundles 14 skills; a different "
        "repository that never mentions the target, so the object is different.",
        "dsh plugin --profile <name> add github:pai535Huang/dsh-superpower",
        [
            ("dsh plugin --profile <name> add github:pai535Huang/dsh-superpower", None),
            ("14 个 `SKILL.md` 技能）接入 DeepSeek Harness。", None),
        ],
    ),
    "q-devops_infra-027__stillU_dsh-superpowers": (
        "The question is about Wenaixi/dsh-superpower and its fifteen skills. This README "
        "installs `github:stillU/dsh-superpowers` and ships 14 skills; a different repository "
        "that never mentions the target plugin, so the object is different.",
        "dsh plugin --profile web add github:stillU/dsh-superpowers",
        [
            ("dsh plugin --profile web add github:stillU/dsh-superpowers", None),
            ("all 14 skills are vendored verbatim from upstream", None),
        ],
    ),
}


def pick_chunk(rows, quote, prefer):
    hits = [r for r in rows if quote in r["text"]]
    if prefer:
        pref = [r for r in hits if prefer.lower() in (r["heading_path"] or "").lower()]
        if pref:
            return pref[0]
    return hits[0] if hits else None


def main() -> int:
    with open(BATCH, "r", encoding="utf-8") as fh:
        batch = json.load(fh)
    con = cs.connect()
    out_rows = []
    errors = []
    for card in batch["cards"]:
        qid = card["query_id"]
        for cand in card["candidates"]:
            pid = cand["pair_id"]
            repo = cand["repo"]
            readme = cs.get_repo(repo, con)["readme"]
            secs = cs.repo_sections(repo, con)
            rows = list(cs.get_chunks([s["chunk_id"] for s in secs], con).values())
            if pid not in REVIEWS:
                errors.append(f"missing review for {pid}")
                continue
            rationale, object_evidence, quotes = REVIEWS[pid]
            evidence = []
            for quote, prefer in quotes:
                if quote not in readme:
                    errors.append(f"quote not in README for {pid}: {quote!r}")
                    continue
                ch = pick_chunk(rows, quote, prefer)
                if ch is None:
                    errors.append(f"quote not in any chunk for {pid}: {quote!r}")
                    continue
                if not (12 <= len(quote) <= 400):
                    errors.append(f"quote length {len(quote)} for {pid}: {quote!r}")
                evidence.append({
                    "chunk_id": ch["chunk_id"],
                    "heading_path": ch["heading_path"],
                    "quote": quote,
                })
            if not evidence:
                continue
            if object_evidence not in readme:
                errors.append(f"object_evidence not in README for {pid}: {object_evidence!r}")
                continue
            if not any(e["quote"] == object_evidence for e in evidence):
                errors.append(f"object_evidence not among evidence for {pid}")
            rec = {
                "schema": SCHEMA,
                "pair_id": pid,
                "query_id": qid,
                "question_scope": "plugin_specific",
                "object_match": "different",
                "object_evidence": object_evidence,
                "answers": "none",
                "label": "not_relevant",
                "rationale": rationale,
                "evidence": evidence,
                "judge": JUDGE,
            }
            if not (8 <= len(rationale) <= 400):
                errors.append(f"rationale length {len(rationale)} for {pid}")
            out_rows.append(rec)
    con.close()

    if errors:
        print("ERRORS:")
        for e in errors:
            print("  ", e)
        return 1

    want = [c["pair_id"] for card in batch["cards"] for c in card["candidates"]]
    got = [r["pair_id"] for r in out_rows]
    assert len(got) == len(set(got)) == len(want), (len(got), len(want))
    assert set(got) == set(want), set(want) ^ set(got)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        for r in out_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(out_rows)} records to {OUT}")
    from collections import Counter
    print("labels:", dict(Counter(r["label"] for r in out_rows)))
    print("object_match:", dict(Counter(r["object_match"] for r in out_rows)))
    print("object_mismatch:", sum(1 for r in out_rows if r["object_match"] == "different"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
