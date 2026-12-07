#!/usr/bin/env python3
"""rev_003: verify candidate quotes against frozen READMEs and locate their chunk."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402

BASE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BATCH = os.path.join(BASE, "data", "phase3c", "revision", "batches", "rev_003.json")

QUOTES = {
    "q-beginner-035__feverZHONG_dsh-liya-skills": [
        "# dsh-liya-skills",
        "把工作区 `skills/` 里的技能库（一堆 `SKILL.md`）接进 DSH 原生的 skill 系统：",
    ],
    "q-devops_infra-021__CkEFFAF_dsh-plugin-devkit": [
        "dsh plugin --profile web add @effaf/dsh-plugin-devkit",
        "All four ship in one package, `@effaf/dsh-plugin-devkit`.",
    ],
    "q-devops_infra-021__Joker2377_dsh-plugin-devkit": [
        "在 DSH 側邊欄打開 **Plugins**，把網址貼進安裝欄位，按 **Install**。",
        "**`plugin_scaffold`** — 開一個外掛骨架。產出來就能跑、就跑得過測試、就通過下面那支檢查。",
    ],
    "q-devops_infra-025__Ansellwan_DeepSeekHarness-Session-Delete": [
        "# DeepSeekHarness Session Delete / DSH 删除会话",
        "dsh plugin --profile desktop add dsh-session-clean",
    ],
    "q-devops_infra-025__JaMoLpE88_dsh-session-remover": [
        "# dsh-session-remover",
        "dsh plugin --profile desktop add @jamolpe88/dsh-session-remover",
    ],
    "q-devops_infra-025__ant404_dsh-session-delete-ui": [
        "# dsh-session-delete-ui",
        "设置 → 插件 → 安装 bundle，目标填本目录的绝对路径：",
    ],
    "q-devops_infra-025__jack-001-a_deepseek-harness-session-delete": [
        "# @ybbmm/dsh-session-delete",
        "**Delete a conversation from the DeepSeek Harness sidebar — recoverably.**",
    ],
    "q-devops_infra-025__kagurazakayashi_dsh-delete-session": [
        "**A DeepSeek Harness Web plugin for quickly and thoroughly deleting sessions.**",
        "dsh plugin --profile web add @kagurazakayashi/dsh-delete-session",
    ],
    "q-devops_infra-025__ljp888_dsh-session-delete-next": [
        "# dsh-session-delete-next",
        "替代插件市場里因 peer 版本範圍（`^0.1.0-rc.5`）不兼容而裝不上的 `dsh-session-delete`。",
    ],
    "q-devops_infra-025__wilsonchengassistant_dsh-session-clean-delete": [
        "# dsh-session-clean-delete",
        "dsh plugin --profile web add dsh-session-clean-delete",
    ],
    "q-devops_infra-027__JasonFreeLab_dsh-superpowers": [
        "dsh plugin --profile web add @jasonfreelab/dsh-superpowers",
    ],
    "q-devops_infra-027__blugart-dev_dsh-superpowers": [
        "@blugart-dev/dsh-superpowers",
        "The bundle adds three plugin rows to your DSH profile.",
    ],
    "q-devops_infra-027__huoris_dsh-superpowers": [
        "dsh plugin --profile <profile> add Huoris/dsh-superpowers",
    ],
    "q-devops_infra-027__pai535Huang_dsh-superpower": [
        "dsh plugin --profile <name> add github:pai535Huang/dsh-superpower",
        "14 个 `SKILL.md` 技能）接入 DeepSeek Harness。",
    ],
    "q-devops_infra-027__stillU_dsh-superpowers": [
        "dsh plugin --profile web add github:stillU/dsh-superpowers",
        "all 14 skills are vendored verbatim from upstream",
    ],
}


def norm(s: str) -> str:
    return " ".join(s.split())


def main() -> int:
    with open(BATCH, "r", encoding="utf-8") as fh:
        batch = json.load(fh)
    con = cs.connect()
    ok = True
    n_pairs = 0
    for card in batch["cards"]:
        for cand in card["candidates"]:
            n_pairs += 1
            repo = cand["repo"]
            pid = cand["pair_id"]
            readme = cs.get_repo(repo, con)["readme"]
            secs = cs.repo_sections(repo, con)
            chunk_ids = [s["chunk_id"] for s in secs]
            rows = cs.get_chunks(chunk_ids, con)
            if pid not in QUOTES:
                print(f"NO QUOTES for {pid}")
                ok = False
                continue
            for q in QUOTES[pid]:
                exact = q in readme
                nrm = norm(q) in norm(readme)
                hits = [r for r in rows.values() if q in r["text"]]
                nhits = [r for r in rows.values() if norm(q) in norm(r["text"])]
                lens_ok = 12 <= len(q) <= 400
                status = "OK " if (exact and hits and lens_ok) else "FAIL"
                if status == "FAIL":
                    ok = False
                print(f"{status} {pid} len={len(q)} exact={exact} norm={nrm} "
                      f"chunk_hits={len(hits)} norm_chunk_hits={len(nhits)}")
                if hits:
                    print(f"      chunk={hits[0]['chunk_id']} heading={hits[0]['heading_path']!r}")
                elif nhits:
                    print(f"      (norm) chunk={nhits[0]['chunk_id']} heading={nhits[0]['heading_path']!r}")
                if not (exact or nrm):
                    print(f"      QUOTE={q!r}")
    print(f"\n{n_pairs} pairs in batch")
    con.close()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
