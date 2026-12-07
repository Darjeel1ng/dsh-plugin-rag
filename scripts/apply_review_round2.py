#!/usr/bin/env python3
"""Merge round-2 reviewer verdicts into the decision CSV.

Validations before anything is written:
  * exactly the 89 open rows are covered, no unknown / duplicate row ids
  * action is one of the seven allowed values
  * keep / partial / remove / add rows carry at least one quote
  * every quote is actually present in the frozen README (normalised); quotes
    that cannot be located are marked quote_verified=no and listed as exceptions

The 3 confirmed decisions and the 7 deferred rows are left untouched.
No qrels v2 is generated and the original v1 eval files are not modified.

    python scripts/apply_review_round2.py
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

WS = re.compile(r"\s+")

ACTIONS = {
    "keep_relevant", "partially_relevant", "remove_relevant",
    "incomplete_evidence", "add_relevant", "add_evidence", "keep_with_note",
}

# semantic action -> the value a reviewer can literally copy into `decision`
DECISION_OF = {
    "keep_relevant": "accept",
    "partially_relevant": "partially_relevant",
    "remove_relevant": "incorrect_relevance",
    "incomplete_evidence": "incomplete_evidence",
    "add_relevant": "missing_relevant_repo",
    "add_evidence": "suggested_correction",
    "keep_with_note": "accept",
}

# final decision -> the semantic action shown next to it
ACTION_OF_DECISION = {
    "accept": "keep_relevant",
    "incorrect_relevance": "remove_relevant",
    "partially_relevant": "partially_relevant",
    "missing_relevant_repo": "add_relevant",
    "incomplete_evidence": "incomplete_evidence",
    "suggested_correction": "keep_with_note",
    "query_formulation_problem": "keep_with_note",
}

# the 7 rows the reviewer parked: keep them pending and say exactly what is missing
DEFERRED_NOTES = {
    ("q-advanced_dsh_user-009", "ApeInCodeMountain/llm-wiki-sidebar"):
        "冻结 README 证据不足：全文无 iframe、无 keepMounted、无 tab 切换后持续运行的表述；"
        "缺少「面板承载 iframe 且切换后仍存活」的直接证据。",
    ("q-advanced_dsh_user-009", "SyaJask/dsh-2sidebar"):
        "冻结 README 证据不足：`keepMounted: true` 只说明 body 跨 tab 保持挂载、tree 状态存活；"
        "缺少「面板承载的是 iframe」这一条。",
    ("q-advanced_dsh_user-009", "Wilyte/dsh-codegraph-search"):
        "冻结 README 证据不足：只有状态恢复（结果/滚动位置/展开状态）；"
        "缺少 iframe 或 body 跨 tab 保持挂载的说明。",
    ("q-advanced_dsh_user-009", "ice-ai-lab/dsh-plugin-pi-ui"):
        "冻结 README 证据不足：全文无 iframe / keepMounted；持久化仅涉及内存中的设置与几何值。",
    ("q-advanced_dsh_user-009", "jimorsm/dsh-browser-view"):
        "冻结 README 证据不足：`keepMounted` 的语境是切换 chips（像素/DOM/捕获通道），不是 tab 切换；"
        "缺少 tab 切换后 iframe 持续运行的说明。",
    ("q-advanced_dsh_user-009", "wyzh0117/dsh-notebook"):
        "冻结 README 证据不足：全文无 iframe / keepMounted；另有「每个 session 只有一个 surface」的限制，"
        "未说明跨 tab 保持。",
    ("q-beginner-014", "0xRabit/dsh-crypto-portfolio"):
        "冻结 README 证据不足：自托管与链上/CEX 统一展示有原文支持；"
        "缺少「无需注册账户」「不做云同步」两条明文。地址外发有明确证据（DeBank/BlockCypher/Koios/RPC/CEX API）。",
}


def norm(s: str) -> str:
    return WS.sub(" ", s or "").strip().lower()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=os.path.join(dsrlib.DATA, "audit", "EVAL_DECISION_LIST.csv"))
    ap.add_argument("--dir", default=os.path.join(dsrlib.DATA, "audit", "review2", "out"))
    args = ap.parse_args()

    dsrlib.load_frozen()
    offsets = json.load(open(os.path.join(dsrlib.WORK, "corpus_index.json"),
                             encoding="utf-8"))["offsets"]
    readme_cache: dict[str, str] = {}

    def readme(name: str) -> str:
        if name not in readme_cache:
            off = offsets.get(name)
            if off is None:
                readme_cache[name] = ""
            else:
                with open(dsrlib.CORPUS, "rb") as fh:
                    fh.seek(off)
                    readme_cache[name] = norm(json.loads(fh.readline())["readme"])
        return readme_cache[name]

    with open(args.csv, "r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    by_id = {r["row_id"]: r for r in rows}
    should_review = [r for r in rows if not r.get("review_state")]

    verdicts: dict[str, dict] = {}
    dupes, unknown = [], []
    files = sorted(f for f in os.listdir(args.dir) if f.startswith("batch_") and f.endswith(".jsonl"))
    for name in files:
        for line in open(os.path.join(args.dir, name), encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            v = json.loads(line)
            rid = v.get("row_id")
            if rid in verdicts:
                dupes.append(rid)
            if rid not in by_id:
                unknown.append(rid)
                continue
            verdicts[rid] = v

    errors: list[str] = []
    missing = [r["row_id"] for r in should_review if r["row_id"] not in verdicts]
    if missing:
        errors.append(f"missing verdicts: {len(missing)} ({missing[:8]})")
    if dupes:
        errors.append(f"duplicate verdicts: {dupes[:8]}")
    if unknown:
        errors.append(f"unknown row ids: {unknown[:8]}")

    unverified: list[dict] = []
    for rid, v in verdicts.items():
        action = v.get("action")
        if action not in ACTIONS:
            errors.append(f"{rid}: bad action {action!r}")
            continue
        if action in ("keep_relevant", "partially_relevant", "remove_relevant",
                      "add_relevant") and not (v.get("evidence") or []):
            errors.append(f"{rid}: {action} without evidence")
        quote_ok = True
        for ev in v.get("evidence") or []:
            q = norm(ev.get("quote") or "")
            if not q:
                continue
            parts = [p.strip() for p in re.split(r"…|\.\.\.", q) if len(p.strip()) >= 12]
            hit = q in readme(by_id[rid]["repo_id"]) or (
                parts and all(p in readme(by_id[rid]["repo_id"]) for p in parts))
            if not hit:
                quote_ok = False
        v["_quote_verified"] = quote_ok
        if not quote_ok:
            unverified.append({"row_id": rid, "query_id": by_id[rid]["query_id"],
                               "repo": by_id[rid]["repo_id"],
                               "quotes": [e.get("quote") for e in (v.get("evidence") or [])]})

    if errors:
        print("VALIDATION FAILED")
        for e in errors[:10]:
            print("  " + e)
        return 2

    # ---------------------------------------------------------------- write CSV
    extra_cols = ["review_round", "phase2_action_hint", "recommended_action",
                  "recommended_decision", "core_requirement", "other_conditions",
                  "evidence_quotes", "quote_verified", "confidence"]
    fields = list(rows[0].keys())
    for c in extra_cols:
        if c not in fields:
            fields.append(c)

    for r in rows:
        v = verdicts.get(r["row_id"])
        if v is None:
            if r.get("review_state") == "confirmed":
                # the confirmed row keeps its final decision; the action column must
                # show the decision's meaning, not the stale round-1 suggestion
                r["phase2_action_hint"] = r.get("recommended_action") or ""
                r["recommended_action"] = ACTION_OF_DECISION.get(
                    r.get("decision") or "", r.get("recommended_action") or "")
                r["recommended_decision"] = r.get("decision") or ""
            elif r.get("review_state") == "deferred":
                r["recommended_action"] = "incomplete_evidence"
                r["recommended_decision"] = "incomplete_evidence"
                note = DEFERRED_NOTES.get((r["query_id"], r["repo_id"]))
                if note:
                    r["recommendation_reason"] = note
            continue
        r["review_round"] = "2"
        r["review_state"] = "reviewed"
        r["phase2_action_hint"] = r.get("recommended_action") or ""
        r["recommended_action"] = v["action"]
        r["recommended_decision"] = DECISION_OF[v["action"]]
        r["core_requirement"] = (v.get("core_requirement") or "")[:200]
        r["other_conditions"] = " | ".join((v.get("other_conditions") or [])[:6])
        quotes = []
        for e in v.get("evidence") or []:
            quotes.append(f"{(e.get('quote') or '').strip()}"
                          f" [{e.get('section') or ''}] ({e.get('verdict') or ''})")
        r["evidence_quotes"] = " || ".join(quotes)
        r["quote_verified"] = "yes" if v.get("_quote_verified") else "no"
        r["confidence"] = v.get("confidence") or ""
        if v.get("reason"):
            r["recommendation_reason"] = v["reason"][:300]

    tmp = args.csv + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    os.replace(tmp, args.csv)

    # ---------------------------------------------------------------- summary
    reviewed = [r for r in rows if r.get("review_state") == "reviewed"]
    by_action = Counter(r["recommended_action"] for r in reviewed)
    by_decision = Counter(r.get("recommended_decision") for r in reviewed)
    ids_by_action: dict[str, list[str]] = {}
    for r in reviewed:
        ids_by_action.setdefault(r["recommended_action"], []).append(r["row_id"])

    # rows where round 2 disagrees with the round-1 heuristic: these are the
    # candidates for "evidence conflict" in the summary
    conflicts = []
    for r in reviewed:
        hint = r.get("phase2_action_hint") or ""
        act = r.get("recommended_action") or ""
        if hint and act and hint != act:
            conflicts.append({"row_id": r["row_id"], "query_id": r["query_id"],
                              "repo": r.get("repo_id"), "phase2_hint": hint, "round2": act,
                              "reason": (r.get("recommendation_reason") or "")[:200]})

    record = {
        "dataset_id": dsrlib.dataset_id(),
        "csv": args.csv,
        "csv_sha256": dsrlib.sha256_file(args.csv),
        "rows_total": len(rows),
        "states": dict(Counter(r.get("review_state") or "open" for r in rows)),
        "reviewed": len(reviewed),
        "by_action": dict(by_action),
        "by_decision": dict(by_decision),
        "ids_by_action": {k: sorted(v) for k, v in ids_by_action.items()},
        "quote_unverified": unverified,
        "action_conflicts": conflicts,
        "qrels_v2_generated": False,
    }
    dsrlib.write_json(os.path.join(dsrlib.DATA, "audit", "REVIEW_ROUND2_RECORD.json"), record)

    print(f"rows total   : {len(rows)}")
    print(f"states       : {record['states']}")
    print(f"reviewed     : {len(reviewed)}")
    for k, v in sorted(by_action.items()):
        print(f"  {k:<22} {v}")
    print(f"unverified quotes: {len(unverified)}")
    print(f"csv sha256   : {dsrlib.sha256_file(args.csv)[:16]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
