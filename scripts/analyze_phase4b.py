#!/usr/bin/env python3
"""Turn the paired scores into the two-step gain table the report needs.

Step 1: which required facts entered the prompt only because of the new selector
Step 2: of those, which were then answered correctly and cited

Also lists the regressed questions with the passages that were squeezed out, so
a regression can be traced to evidence loss rather than to model behaviour.

    python scripts/analyze_phase4b.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

OUT_DIR = os.path.join(dsrlib.RESULTS, "phase4b")
SCORES = os.path.join(OUT_DIR, "SCORES.json")
RECORDS = os.path.join(OUT_DIR, "records")
OUT_MD = os.path.join(OUT_DIR, "ANALYSIS.md")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", default=SCORES)
    ap.add_argument("--out", default=OUT_MD)
    args = ap.parse_args()

    with open(args.scores, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    gained_prompt, lost_prompt = [], []
    gained_answered, gained_not_answered = [], []
    lost_answered = []
    for q in data["per_question"]:
        v1, v2 = q["arms"]["v1"], q["arms"]["v2"]
        f1 = {f["fact_id"]: f for f in v1["facts"]}
        f2 = {f["fact_id"]: f for f in v2["facts"]}
        for fid, f in f2.items():
            old = f1.get(fid, {})
            if f["in_prompt"] and not old.get("in_prompt"):
                gained_prompt.append((q, fid, f))
                if f["answered"]:
                    gained_answered.append((q, fid, f))
                else:
                    gained_not_answered.append((q, fid, f))
            if old.get("in_prompt") and not f["in_prompt"]:
                lost_prompt.append((q, fid, old))
                if old.get("answered"):
                    lost_answered.append((q, fid, old))

    lines = ["# Phase 4B paired analysis", ""]
    lines.append("## Step 1 — facts that entered the prompt only under v2")
    lines.append("")
    lines.append(f"- gained: **{len(gained_prompt)}** facts across "
                 f"{len({q['question_id'] for q, _, _ in gained_prompt})} questions")
    lines.append(f"- of those, answered correctly with citation: **{len(gained_answered)}**")
    lines.append("")
    lines.append("| question | fact | repo | literal | answered |")
    lines.append("|---|---|---|---|---|")
    for q, fid, f in gained_prompt:
        lines.append(f"| {q['question_id']} | {fid} | {f['repo']} | "
                     f"`{str(f.get('literal'))[:70]}` | {'yes' if f['answered'] else 'no'} |")
    lines.append("")
    lines.append("## Facts that left the prompt under v2")
    lines.append("")
    lines.append(f"- lost: **{len(lost_prompt)}** facts; of those {len(lost_answered)} had been "
                 "answered under v1")
    lines.append("")
    lines.append("| question | fact | repo | literal | answered under v1 |")
    lines.append("|---|---|---|---|---|")
    for q, fid, f in lost_prompt:
        lines.append(f"| {q['question_id']} | {fid} | {f['repo']} | "
                     f"`{str(f.get('literal'))[:70]}` | {'yes' if f['answered'] else 'no'} |")
    lines.append("")
    lines.append("## Regressed questions — what the new selector dropped")
    lines.append("")
    for item in data["paired"]["regressed"]:
        qid = item["question_id"]
        q = next(x for x in data["per_question"] if x["question_id"] == qid)
        lines.append(f"### {qid} (v1 {item['v1']} → v2 {item['v2']})")
        lines.append("")
        lines.append(f"- question: {q['question'][:200]}")
        for arm in ("v1", "v2"):
            rec_path = os.path.join(RECORDS, f"{qid}.json")
            with open(rec_path, "r", encoding="utf-8") as fh:
                rec = json.load(fh)
            blocks = rec["arms"][arm]["evidence"]
            lines.append(f"- {arm} passages: " + ", ".join(
                f"[{b['cite']}] {b['repo']} ({b['heading_path'] or '-'})"[:90] for b in blocks))
        facts = q["arms"]["v2"]["facts"]
        for f in facts:
            if f["error"]:
                lines.append(f"  - missed fact {f['fact_id']} ({f['repo']}): {f['error']}")
        lines.append("")

    lines.append("## Error classes")
    lines.append("")
    lines.append("| class | v1 | v2 |")
    lines.append("|---|---:|---:|")
    for cls in ("repo_not_retrieved", "passage_not_in_context", "model_misread"):
        lines.append(f"| {cls} | {data['error_classes']['v1'].get(cls, 0)} | "
                     f"{data['error_classes']['v2'].get(cls, 0)} |")
    lines.append("")
    lines.append("| question | cat | v1 F | v2 F | v1 error classes | v2 error classes |")
    lines.append("|---|---|---:|---:|---|---|")
    for q in data["per_question"]:
        e1 = sorted({f["error"] for f in q["arms"]["v1"]["facts"] if f["error"]})
        e2 = sorted({f["error"] for f in q["arms"]["v2"]["facts"] if f["error"]})
        lines.append(f"| {q['question_id']} | {q['category']} | {q['arms']['v1']['F_ans']} | "
                     f"{q['arms']['v2']['F_ans']} | {', '.join(e1) or '-'} | {', '.join(e2) or '-'} |")

    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"gained_prompt={len(gained_prompt)} gained_answered={len(gained_answered)} "
          f"lost_prompt={len(lost_prompt)} lost_answered={len(lost_answered)}")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
