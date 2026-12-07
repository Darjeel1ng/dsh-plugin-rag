#!/usr/bin/env python3
"""Rehearse approving a batch of decisions on a temporary copy — never a v2.

Applies:
  * the 3 already-confirmed decisions (D001, D002 not relevant; D009 relevant)
  * the 3 "uncertain -> not relevant" rows (D072, D073, D092)
  * the 18 "add evidence" rows (every quote the reviewer selected)

Output goes to ``data/audit/rehearsal/`` (a temp area). Nothing is written to
``data/eval/`` or ``data/eval_reviewed/``, so the official table keeps exactly the
3 confirmed decisions and no qrels v2 is produced.

    python scripts/rehearse_batch.py
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

WS = re.compile(r"\s+")
CONFIRMED = ["D001", "D002", "D009"]
AMBIG_TO_NOT_REL = ["D072", "D073", "D092"]
EVIDENCE_ROWS = ["D052", "D053", "D055", "D057", "D058", "D059", "D060", "D061", "D062",
                 "D064", "D065", "D066", "D067", "D084", "D096", "D097", "D098", "D099"]


def norm(s: str) -> str:
    return WS.sub(" ", s or "").strip().lower()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join(dsrlib.DATA, "audit", "rehearsal"))
    ap.add_argument("--decisions", default=os.path.join(dsrlib.DATA, "audit",
                                                        "EVAL_DECISION_LIST.csv"))
    ap.add_argument("--verdicts", default=os.path.join(dsrlib.DATA, "audit", "review2", "out"))
    args = ap.parse_args()

    dsrlib.load_frozen()
    os.makedirs(args.dir, exist_ok=True)
    out_dir = os.path.join(args.dir, "out")

    v1 = {q["query_id"]: q for q in
          list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl"))) +
          list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))}
    v1_hashes = {name: dsrlib.sha256_file(os.path.join(dsrlib.EVAL, name))
                 for name in ("eval_dev.jsonl", "eval_test.jsonl")}

    with open(args.decisions, "r", encoding="utf-8") as fh:
        rows = {r["row_id"]: r for r in csv.DictReader(fh)}

    verdicts = {}
    for name in sorted(os.listdir(args.verdicts)):
        if name.startswith("batch_") and name.endswith(".jsonl"):
            for v in dsrlib.read_jsonl(os.path.join(args.verdicts, name)):
                verdicts[v["row_id"]] = v

    # ---------------------------------------------------------------- decisions csv
    out_rows = []

    def add(review_id, row, decision, rationale):
        out_rows.append({
            "review_id": review_id,
            "query_id": row["query_id"],
            "repo_id": row["repo_id"],
            "current_label": row.get("current_label") or "",
            "decision": decision,
            "rationale": rationale or "",
            "suggested_repo": "",
            "evidence_quote": "",
            "evidence_section": "",
            "evidence_repo": "",
            "source_url": row.get("source_url") or "",
            "reviewer": "rehearsal",
            "reviewed_at": "",
            "needs_second_review": "no",
            "status": "open",
        })

    for rid in CONFIRMED:
        r = rows[rid]
        add(rid, r, r["decision"], r.get("rationale") or r.get("recommendation_reason"))
    for rid in AMBIG_TO_NOT_REL:
        r = rows[rid]
        add(rid, r, "incorrect_relevance", r.get("recommendation_reason") or "")

    expected_quotes = {}
    for rid in EVIDENCE_ROWS:
        r = rows[rid]
        v = verdicts.get(rid, {})
        quotes = []
        for k, ev in enumerate(v.get("evidence") or []):
            q = (ev.get("quote") or "").strip()
            if not q:
                continue
            quotes.append({"quote": q, "section": ev.get("section") or "",
                           "verdict": ev.get("verdict") or ""})
            out_rows.append({
                "review_id": f"{rid}-{k+1}",
                "query_id": r["query_id"],
                "repo_id": r["repo_id"],
                "current_label": r.get("current_label") or "",
                "decision": "add_evidence",
                "rationale": (v.get("reason") or "")[:300],
                "suggested_repo": "",
                "evidence_quote": q,
                "evidence_section": ev.get("section") or "",
                "evidence_repo": r["repo_id"],
                "source_url": r.get("source_url") or "",
                "reviewer": "rehearsal",
                "reviewed_at": "",
                "needs_second_review": "no",
                "status": "open",
            })
        expected_quotes[rid] = quotes

    decisions_csv = os.path.join(args.dir, "rehearsal_decisions.csv")
    with open(decisions_csv, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)

    # ---------------------------------------------------------------- apply to temp dir
    cmd = [sys.executable, os.path.join(os.path.dirname(__file__), "apply_review_decisions.py"),
           "--csv", decisions_csv, "--apply", "--version", "_rehearsal",
           "--version-dir", out_dir, "--out-dir", args.dir]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    print(proc.stdout.strip()[-1200:])
    if proc.returncode != 0:
        print(proc.stderr[-2000:], file=sys.stderr)
        return 2

    applied = {q["query_id"]: q for q in
               list(dsrlib.read_jsonl(os.path.join(out_dir, "eval_dev.jsonl"))) +
               list(dsrlib.read_jsonl(os.path.join(out_dir, "eval_test.jsonl")))}

    # ---------------------------------------------------------------- verify
    checks: list[tuple[str, bool, str]] = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    # 1. confirmed decisions
    q4 = applied["q-advanced_dsh_user-004"]
    check("D001 removed from relevant",
          "Alphainfix/wechat-clawbot" not in q4["relevant_repos"])
    check("D002 removed from relevant",
          "luzhengyangtx/dsh-telegram-duty" not in q4["relevant_repos"])
    check("D009 still relevant", "czNail/Stellane" in applied["q-beginner-004"]["relevant_repos"])
    check("D009 evidence intact", len(applied["q-beginner-004"]["evidence"]) >=
          len(v1["q-beginner-004"]["evidence"]))

    # 2. ambiguous -> not relevant
    amb_rows = []
    for rid in AMBIG_TO_NOT_REL:
        r = rows[rid]
        q = applied[r["query_id"]]
        before = v1[r["query_id"]]
        repo = r["repo_id"]
        amb_rows.append({
            "row_id": rid, "query_id": r["query_id"], "repo": repo,
            "before_ambiguous": repo in (before.get("ambiguous_repos") or []),
            "before_relevant": repo in before["relevant_repos"],
            "after_ambiguous": repo in (q.get("ambiguous_repos") or []),
            "after_relevant": repo in q["relevant_repos"],
            "after_partial": repo in (q.get("partially_relevant_repos") or []),
            "removed_recorded": repo in (q.get("review", {}).get("removed_from_ambiguous") or []),
            "rationale_kept": bool(q.get("review", {}).get("changes")),
        })
        check(f"{rid} left ambiguous", not amb_rows[-1]["after_ambiguous"])
        check(f"{rid} not relevant", not amb_rows[-1]["after_relevant"])
        check(f"{rid} removal recorded", amb_rows[-1]["removed_recorded"])

    # 3. evidence writes
    ev_rows = []
    for rid in EVIDENCE_ROWS:
        r = rows[rid]
        q = applied[r["query_id"]]
        before = v1[r["query_id"]]
        ev = q.get("evidence") or []
        added = [e for e in ev if (e.get("provenance") or {}).get("review_row_id")]
        got = 0
        for want in expected_quotes[rid]:
            hit = any(e.get("repo") == r["repo_id"] and norm(e.get("evidence_text")) == norm(want["quote"])
                      for e in ev)
            got += 1 if hit else 0
        originals_kept = all(
            any(norm(e.get("evidence_text")) == norm(o.get("evidence_text")) and e.get("repo") == o.get("repo")
                for e in ev)
            for o in (before.get("evidence") or []))
        ev_rows.append({
            "row_id": rid, "query_id": r["query_id"], "repo": r["repo_id"],
            "quotes_expected": len(expected_quotes[rid]), "quotes_written": got,
            "all_written": got == len(expected_quotes[rid]) and len(expected_quotes[rid]) > 0,
            "originals_kept": originals_kept,
            "evidence_before": len(before.get("evidence") or []),
            "evidence_after": len(ev),
        })
        check(f"{rid} quotes written", ev_rows[-1]["all_written"],
              f"{got}/{len(expected_quotes[rid])}")
        check(f"{rid} originals kept", originals_kept)

    # 4. scope: only the intended queries changed
    touched = {rows[r]["query_id"] for r in CONFIRMED + AMBIG_TO_NOT_REL + EVIDENCE_ROWS}
    unexpected = []
    for qid, q in applied.items():
        if qid in touched:
            continue
        if q != v1[qid]:
            unexpected.append(qid)
    check("no unintended query changes", not unexpected, ",".join(unexpected[:5]))

    # 5. v1 untouched
    v1_after = {name: dsrlib.sha256_file(os.path.join(dsrlib.EVAL, name))
                for name in ("eval_dev.jsonl", "eval_test.jsonl")}
    check("v1 dev/test unchanged", v1_after == v1_hashes)
    check("no v2 directory", not os.path.isdir(os.path.join(dsrlib.DATA, "eval_reviewed", "v2")))

    passed = sum(1 for _, ok, _ in checks if ok)
    evidence_ok = sum(1 for r in ev_rows if r["all_written"])
    evidence_fail = [r["row_id"] for r in ev_rows if not r["all_written"]]

    report = {
        "rehearsal_dir": args.dir,
        "decisions_csv": decisions_csv,
        "confirmed": [{"row_id": rows[r]["row_id"], "query_id": rows[r]["query_id"],
                       "repo": rows[r]["repo_id"], "decision": rows[r]["decision"],
                       "old_action": rows[r].get("phase2_action_hint"),
                       "action": rows[r].get("recommended_action")} for r in CONFIRMED],
        "ambiguous_flow": amb_rows,
        "evidence": ev_rows,
        "evidence_rows_ok": evidence_ok,
        "evidence_rows_failed": evidence_fail,
        "evidence_quotes_total": sum(r["quotes_expected"] for r in ev_rows),
        "evidence_quotes_written": sum(r["quotes_written"] for r in ev_rows),
        "checks": [{"name": n, "ok": ok, "detail": d} for n, ok, d in checks],
        "checks_passed": passed,
        "checks_total": len(checks),
        "v2_generated": False,
        "note": ("rehearsal only; official decision table still has exactly the 3 confirmed rows; "
                 "data/eval and data/eval_reviewed untouched"),
    }
    dsrlib.write_json(os.path.join(args.dir, "REHEARSAL_REPORT.json"), report)

    # markdown summary
    md = ["# 批量批准预演（不写 v2）", "",
          f"- 临时输出：`{os.path.relpath(out_dir, dsrlib.ROOT).replace(chr(92), '/')}`",
          f"- 校验：{passed}/{len(checks)} 通过", "",
          "## 已确认 3 项（旧建议 → 最终裁决）", "",
          "| row | query | repo | 旧建议 | 最终裁决 |", "|---|---|---|---|---|"]
    for c in report["confirmed"]:
        md.append(f"| {c['row_id']} | {c['query_id']} | {c['repo']} | `{c['old_action']}` | `{c['decision']}` |")
    md += ["", "## 不确定 → 不相关（3 项）", "",
           "| row | query | repo | 前 | 后 | 依据保留 |", "|---|---|---|---|---|---|"]
    for a in amb_rows:
        before = "ambiguous" if a["before_ambiguous"] else ("relevant" if a["before_relevant"] else "—")
        after = "ambiguous" if a["after_ambiguous"] else ("relevant" if a["after_relevant"] else "removed")
        md.append(f"| {a['row_id']} | {a['query_id']} | {a['repo']} | {before} | {after} | "
                  f"{'是' if a['rationale_kept'] else '否'} |")
    md += ["", "## 补引文（18 项）", "",
           "| row | query | repo | quotes | 结果 | 原证据保留 |", "|---|---|---|---|---|---|"]
    for e in ev_rows:
        md.append(f"| {e['row_id']} | {e['query_id']} | {e['repo']} | "
                  f"{e['quotes_written']}/{e['quotes_expected']} | "
                  f"{'OK' if e['all_written'] else 'FAIL'} | {'是' if e['originals_kept'] else '否'} |")
    with open(os.path.join(args.dir, "REHEARSAL_REPORT.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")

    for n, ok, d in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {n}" + (f"  ({d})" if d else ""))
    print(f"\n{passed}/{len(checks)} checks passed")
    print(f"evidence rows ok: {evidence_ok}/18  failed: {evidence_fail}")
    print(f"quotes written: {report['evidence_quotes_written']}/{report['evidence_quotes_total']}")
    return 0 if passed == len(checks) else 2


if __name__ == "__main__":
    sys.exit(main())
