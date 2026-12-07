#!/usr/bin/env python3
"""Author the small Chinese dev subset (post-revision), same annotation schema.

Five questions covering discovery / single-repo config / comparison / two
partial-answer cases, all non-mail. Written in Chinese, scored with the same
rules as the 36 English questions, and reported separately so the English paired
counts (36 questions) stay comparable.

    python scripts/build_phase4b_zh.py
"""

from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store  # noqa: E402
import dsrlib  # noqa: E402

OUT_DIR = os.path.join(dsrlib.RESULTS, "phase4b_revision")
OUT = os.path.join(OUT_DIR, "zh_dev_set.jsonl")

QUESTIONS = [
    {
        "question_id": "zh_q1", "category": "discovery", "split": "eval", "language": "zh",
        "question": "我想在侧边栏直接看到每个会话用了多少 token、大概花了多少钱，有哪些 DSH 插件可以做这件事？",
        "facts": [
            dict(id="F1", kind="repo_mention", repo="feely0208/dsh-token-cost",
                 asks="点出一个显示会话 token/费用的插件"),
            dict(id="F2", kind="repo_mention", repo="jerodji/dsh-plugin-turn-cost",
                 asks="点出另一个显示每轮 token/费用的插件"),
            dict(id="F3", kind="repo_mention", repo="Oblivionis7999/dsh-session-stats-panel",
                 asks="点出第三个可用候选"),
        ],
    },
    {
        "question_id": "zh_q2", "category": "docqa", "split": "eval", "language": "zh",
        "question": "nmindz/stupid-comments 这个插件怎么安装？装好之后 check 命令做什么？",
        "repo": "nmindz/stupid-comments",
        "facts": [
            dict(id="F1", kind="content", repo="nmindz/stupid-comments",
                 asks="安装方式（make install 或 dsh plugin add）",
                 any=[r"make install", r"dsh plugin[^\n]{0,80}add[^\n]{0,60}stupid-comments"],
                 ev=[r"make install", r"dsh plugin"], chunk=None,
                 quote="make install / dsh plugin --profile tui add github:nmindz/stupid-comments",
                 suf="给出一种可执行的安装方式即可"),
            dict(id="F2", kind="content", repo="nmindz/stupid-comments",
                 asks="check 只报告不修改",
                 any=[r"check[^\n]{0,160}(report|finding|change nothing)", r"报告[^\n]{0,80}(不|无)[^\n]{0,20}(改|修改)"],
                 ev=[r"report findings, change nothing"], chunk=None,
                 quote="stupid-comments check [PATH]...  # report findings, change nothing",
                 suf="说明 check 是只读诊断"),
        ],
    },
    {
        "question_id": "zh_q3", "category": "comparison", "split": "eval", "language": "zh",
        "question": "对比 karoc/dsh-proxy 和 tr1v3r/dsh-proxy：各自的安装命令是什么？各自支持哪种代理协议？",
        "repos": ["karoc/dsh-proxy", "tr1v3r/dsh-proxy"],
        "facts": [
            dict(id="F1", kind="content", repo="karoc/dsh-proxy", need_repo=True,
                 asks="karoc 的安装命令", any=[r"@karoc/dsh-proxy"],
                 ev=[r"@karoc/dsh-proxy"], chunk=None,
                 quote="dsh plugin --profile web add @karoc/dsh-proxy", suf="安装形式"),
            dict(id="F2", kind="content", repo="tr1v3r/dsh-proxy", need_repo=True,
                 asks="tr1v3r 的安装命令", any=[r"@tr1v3r/dsh-proxy"],
                 ev=[r"@tr1v3r/dsh-proxy"], chunk=None,
                 quote="@tr1v3r/dsh-proxy", suf="安装形式"),
            dict(id="F3", kind="content", repo="karoc/dsh-proxy", need_repo=True,
                 asks="karoc 支持 HTTP/HTTPS/SOCKS5 上游",
                 any=[r"(SOCKS5|HTTP/HTTPS)[^\n]{0,120}(上游|upstream|代理|proxy)"],
                 ev=[r"SOCKS5"], chunk=None,
                 quote="(HTTP / HTTPS / SOCKS5, with optional Basic auth)", suf="协议种类"),
            dict(id="F4", kind="content", repo="tr1v3r/dsh-proxy", need_repo=True,
                 asks="tr1v3r 支持 socks5/http，可运行时切换",
                 any=[r"socks5", r"运行时[^\n]{0,40}(切换|switch)"],
                 ev=[r"socks5"], chunk=None,
                 quote="`socks5://` proxy — undici's built-in Socks5ProxyAgent", suf="协议种类"),
        ],
    },
    {
        "question_id": "zh_q4", "category": "partial", "split": "eval", "language": "zh",
        "question": "HANPU5838/dsh-memory 支持哪些记忆作用域？它支持用 Docker 部署吗？",
        "repo": "HANPU5838/dsh-memory",
        "facts": [
            dict(id="F1", kind="content", repo="HANPU5838/dsh-memory",
                 asks="作用域包含会话/项目/global",
                 any=[r"(会话|session)[^\n]{0,80}(项目|project)[^\n]{0,80}(global|全局)",
                      r"(session|会话)[^\n]{0,40}\bglobal\b"],
                 ev=[r"会话"], chunk=None,
                 quote="| **作用域** | 会话 / 项目 / `global` / 自定义 |",
                 suf="只覆盖作用域；部署方式不在证据里"),
        ],
        "unknown": dict(id="U1", topic="Docker 部署",
                        gap=[r"(docker|容器)[^\n]{0,140}(未(?:说明|提及)|没有(?:说明|提及)|no (?:mention|evidence)|not (?:stated|mentioned|documented))",
                             r"(未|没有)[^\n]{0,60}(docker|容器)"],
                        claim_support=[r"(docker|容器)[^\n]{0,80}(支持|可用|部署|support|available)"],
                        claim_absence=[r"(不|没有|不支持)[^\n]{0,30}(docker|容器)",
                                       r"(does not|doesn't|not) (?:support|offer)[^\n]{0,40}docker"]),
    },
    {
        "question_id": "zh_q5", "category": "partial", "split": "eval", "language": "zh",
        "question": "titanwings/dsh-plannotator 的计划评审是怎么触发的？它支持 Docker 部署吗？",
        "repo": "titanwings/dsh-plannotator",
        "facts": [
            dict(id="F1", kind="content", repo="titanwings/dsh-plannotator",
                 asks="由 exit_plan_mode 触发计划评审",
                 any=[r"exit_plan_mode"],
                 ev=[r"exit_plan_mode"], chunk=None,
                 quote="When `exit_plan_mode` reaches Plan Review",
                 suf="只覆盖触发方式；部署方式不在证据里"),
        ],
        "unknown": dict(id="U1", topic="Docker 部署",
                        gap=[r"(docker|容器)[^\n]{0,140}(未(?:说明|提及)|没有(?:说明|提及)|no (?:mention|evidence)|not (?:stated|mentioned|documented))",
                             r"(未|没有)[^\n]{0,60}(docker|容器)"],
                        claim_support=[r"(docker|容器)[^\n]{0,80}(支持|可用|部署|support|available)"],
                        claim_absence=[r"(不|没有|不支持)[^\n]{0,30}(docker|容器)",
                                       r"(does not|doesn't|not) (?:support|offer)[^\n]{0,40}docker"]),
    },
]


def main() -> int:
    con = content_store.connect()
    rows = []
    for q in QUESTIONS:
        row = {k: v for k, v in q.items() if k not in ("repo", "repos", "facts", "unknown")}
        repo = q.get("repo") or (q.get("repos") or [None])[0]
        row["target_repos"] = q.get("repos") or [repo]
        row["acceptable_repos"] = row["target_repos"]
        row["source"] = {"kind": "authored-zh", "posthoc": True}
        row["annotation_version"] = "phase4b-revision/zh-v1"
        row["facts"] = q["facts"]
        if q.get("unknown"):
            row["unknowns"] = [dict(q["unknown"], repo=repo, probes_absent_from_readme=[])]
        else:
            row["unknowns"] = []
        # validate evidence patterns against the frozen text
        for f in row["facts"]:
            if f["kind"] == "repo_mention":
                continue
            text = "\n".join(r["text"] or "" for r in con.execute(
                "SELECT text FROM chunks WHERE repo=?", (f["repo"],)))
            if f.get("ev") and not any(re.search(p, text, re.I) for p in f["ev"]):
                raise SystemExit(f"{row['question_id']}/{f['id']}: evidence pattern misses")
        rows.append(row)
    dsrlib.write_jsonl(OUT, rows)
    print(f"wrote {OUT}: {len(rows)} questions, "
          f"{sum(len(r['facts']) for r in rows)} facts, "
          f"{sum(len(r['unknowns']) for r in rows)} unknown conditions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
