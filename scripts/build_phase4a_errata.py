#!/usr/bin/env python3
"""Build the Phase 4A audit-errata evidence table from the preserved records.

For each audit finding it records three things side by side, all from files:

* ``frozen_readme``  the passage in the frozen corpus that settles the question
* ``prompt_had``     what the Phase 4A prompt actually contained (from the
                     preserved ``results/phase4a/acceptance/*.json`` records)
* ``answer_said``    the sentence the 4A answer produced

Nothing here re-generates text: the point of the errata is that the original
records are kept. The re-run under the fixed selector is a separate step.
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store  # noqa: E402
import dsrlib  # noqa: E402

ACC = os.path.join(dsrlib.RESULTS, "phase4a", "acceptance")
OUT_DIR = os.path.join(dsrlib.RESULTS, "phase4b")


def load(qid: str) -> dict:
    with open(os.path.join(ACC, f"{qid}.json"), "r", encoding="utf-8") as fh:
        return json.load(fh)


def chunk_of(repo: str, needle: str, con) -> dict:
    """The frozen chunk of ``repo`` that contains ``needle``."""
    rows = con.execute("SELECT chunk_id, heading_path, chunk_index, text FROM chunks "
                       "WHERE repo=? ORDER BY chunk_index", (repo,)).fetchall()
    for row in rows:
        if needle in (row["text"] or ""):
            return {"chunk_id": row["chunk_id"], "heading_path": row["heading_path"],
                    "chunk_index": row["chunk_index"], "text": row["text"]}
    raise SystemExit(f"needle not found in {repo}: {needle!r}")


def prompt_blocks(record: dict) -> dict:
    """cite number -> evidence block actually sent in that 4A run."""
    return {b["cite"]: b for b in record["evidence"]}


def find_cite_with(record: dict, needle: str) -> list[int]:
    hits = []
    for b in record["evidence"]:
        if needle in (b["quote"] or ""):
            hits.append(b["cite"])
    return hits


def sentence_with(answer: str, needle: str) -> str:
    for line in answer.split("\n"):
        if needle in line:
            return line.strip()
    return ""


def main() -> int:
    con = content_store.connect()
    q1 = load("q1_multi_condition")
    q3 = load("q3_cross_repo")
    q1_blocks = prompt_blocks(q1)
    q3_blocks = prompt_blocks(q3)
    q1_answer = q1["generation"]["text"]
    q3_answer = q3["generation"]["text"]

    findings = []

    # R1 — app password vs "OAuth2 app password"
    auth = chunk_of("lucagiftzek/dsh-mail", "or a Gmail app password", con)
    findings.append({
        "id": "R1",
        "title": "Gmail app password 与自建客户端 OAuth2 是两种可选认证方式，答案写成“OAuth2 应用密码”",
        "question": q1["question"],
        "frozen_readme": {
            "repo": "lucagiftzek/dsh-mail", "chunk_id": auth["chunk_id"],
            "heading_path": auth["heading_path"], "chunk_index": auth["chunk_index"],
            "excerpt": _excerpt(auth["text"], "OAuth2 with your own"),
        },
        "prompt_had": {
            "chunk_in_prompt": bool(find_cite_with(q1, "or a Gmail app password")),
            "cites": find_cite_with(q1, "or a Gmail app password"),
            "block_shape": _block_shape(q1_blocks, find_cite_with(q1, "or a Gmail app password")),
        },
        "answer_said": sentence_with(q1_answer, "OAuth2 方式连接")
                       or sentence_with(q1_answer, "OAuth2"),
        "expected": "app password（需两步验证）与 OAuth2（自建 OAuth client）是并列的两种方式，"
                    "不是“OAuth2 应用密码”。",
        "class": "model_misread",
    })

    # R2 — charonpi install command not selected, then asserted missing
    install = chunk_of("charonpi/dsh-mail", "dsh plugin --profile web add github:charonpi/dsh-mail", con)
    findings.append({
        "id": "R2",
        "title": "charonpi/dsh-mail 的 README 明确给出安装命令，q1 未选到安装段却断言文档未提供",
        "question": q1["question"],
        "frozen_readme": {
            "repo": "charonpi/dsh-mail", "chunk_id": install["chunk_id"],
            "heading_path": install["heading_path"], "chunk_index": install["chunk_index"],
            "excerpt": _excerpt(install["text"], "dsh plugin --profile web add github:charonpi"),
        },
        "prompt_had": {
            "chunk_in_prompt": bool(find_cite_with(q1, "dsh plugin --profile web add github:charonpi")),
            "cites": find_cite_with(q1, "dsh plugin --profile web add github:charonpi"),
            "block_shape": _block_shape(q1_blocks, find_cite_with(q1, "mail_*", )),
        },
        "answer_said": sentence_with(q1_answer, "未提供具体的命令行安装指令")
                       or sentence_with(q1_answer, "安装指令"),
        "expected": "应给出 `dsh plugin --profile web add github:charonpi/dsh-mail`；"
                    "若安装段确实不在上下文，只能说“当前证据未包含安装段”，不能说文档没有。",
        "class": "passage_not_in_context",
    })

    # R3 — headless settings fallback
    headless = chunk_of("lucagiftzek/dsh-mail", "Without a settings service", con)
    findings.append({
        "id": "R3",
        "title": "README 写了 headless / 未注入 settings service 时的配置读取回退，4A 未选到该段",
        "question": q1["question"],
        "frozen_readme": {
            "repo": "lucagiftzek/dsh-mail", "chunk_id": headless["chunk_id"],
            "heading_path": headless["heading_path"], "chunk_index": headless["chunk_index"],
            "excerpt": _excerpt(headless["text"], "Without a settings service"),
        },
        "prompt_had": {
            "chunk_in_prompt": bool(find_cite_with(q1, "Without a settings service")),
            "cites": find_cite_with(q1, "Without a settings service"),
            "block_shape": _block_shape(q1_blocks, []),
        },
        "answer_said": sentence_with(q1_answer, "headless"),
        "expected": "可回答“无 settings 服务时会回退到 row config / 旧 section / "
                    "~/.dsh/mail/settings.json”；端到端无界面安装与 OAuth 认证是否可行仍需各自证据。",
        "class": "passage_not_in_context",
    })

    # R4 — provider list merged into "both"
    tzekos = chunk_of("lucagiftzek/dsh-mail", "Tzekos Mail (webmail agent API", con)
    charonpi_pre = chunk_of("charonpi/dsh-mail", "多邮箱收发插件", con)
    findings.append({
        "id": "R4",
        "title": "q3 把只属于 lucagiftzek 的服务商清单写成两个仓库都支持",
        "question": q3["question"],
        "frozen_readme": {
            "repo": "lucagiftzek/dsh-mail", "chunk_id": tzekos["chunk_id"],
            "heading_path": tzekos["heading_path"], "chunk_index": tzekos["chunk_index"],
            "excerpt": _excerpt(tzekos["text"], "Tzekos"),
            "counter_evidence": {
                "repo": "charonpi/dsh-mail", "chunk_id": charonpi_pre["chunk_id"],
                "heading_path": charonpi_pre["heading_path"],
                "excerpt": _excerpt(charonpi_pre["text"], "支持 QQ"),
                "check": "charonpi 的这段没有 Tzekos / Lettermint / SendGrid / AgentMail / POP3",
            },
        },
        "prompt_had": {
            "both_repos_in_prompt": sorted({b["repo"] for b in q3["evidence"]}),
            "tzekos_in_prompt": bool(find_cite_with(q3, "Tzekos")),
            "cites": find_cite_with(q3, "Tzekos"),
            "charonpi_cites": [b["cite"] for b in q3["evidence"] if b["repo"] == "charonpi/dsh-mail"],
        },
        "answer_said": sentence_with(q3_answer, "Both repositories support"),
        "expected": "每个能力必须落到一个仓库；“Both …” 只有两个仓库各自的段落都支持时才可用。",
        "class": "over_assertion",
    })

    payload = {
        "phase": "4A-audit-errata",
        "built_at": dsrlib_time(),
        "source_records": [os.path.join("results", "phase4a", "acceptance", f"{q}.json")
                           for q in ("q1_multi_condition", "q3_cross_repo")],
        "note": ("原版 4A 的生成记录保持不变；本文件只做对照，不改写历史答案。"
                 "修复后的复跑结果在 results/phase4b/regressions.json。"),
        "findings": findings,
    }
    dsrlib.write_json(os.path.join(OUT_DIR, "phase4a_errata.json"), payload)
    print(f"wrote {os.path.join(OUT_DIR, 'phase4a_errata.json')}")
    for f in findings:
        print(f"  {f['id']}: in_prompt={f['prompt_had'].get('chunk_in_prompt')} "
              f"class={f['class']} :: {f['title'][:60]}")
    return 0


def _excerpt(text: str, needle: str, pad: int = 420) -> str:
    i = (text or "").find(needle)
    if i < 0:
        return (text or "")[:pad]
    return text[max(0, i - pad // 3):i + pad].strip()


def _block_shape(blocks: dict, cites: list[int]) -> dict:
    if not cites:
        return {"count": 0, "repos": sorted({b["repo"] for b in blocks.values()})}
    return {"count": len(cites),
            "blocks": [{"cite": c, "repo": blocks[c]["repo"],
                        "heading_path": blocks[c]["heading_path"]} for c in cites
                       if c in blocks]}


def dsrlib_time() -> str:
    import time
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


if __name__ == "__main__":
    sys.exit(main())
