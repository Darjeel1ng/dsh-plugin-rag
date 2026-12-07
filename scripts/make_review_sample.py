#!/usr/bin/env python3
"""Pick 30 representative evaluation queries for human review.

Stratified, not random: round-robin over (task_type, subtype, difficulty) so the
sample covers the taxonomy instead of whatever happens to be frequent.

    python scripts/make_review_sample.py --n 30
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=20261119)
    ap.add_argument("--out", default=os.path.join(dsrlib.REPORTS, "eval_sample_for_human_review.md"))
    args = ap.parse_args()

    dev = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl")))
    test = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))
    rows = dev + test

    strata: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        strata[(r["task_type"], r["subtype"], r.get("difficulty") or "unknown")].append(r)

    rng = random.Random(args.seed)
    for key in strata:
        strata[key].sort(key=lambda r: r["query_id"])
        rng.shuffle(strata[key])

    picked: list[dict] = []
    # rotate across task types, then across subtypes inside each task type, then
    # across difficulties - keeps the sample balanced instead of letting whichever
    # stratum sorts first dominate
    task_subtype: dict[str, dict[str, list[tuple]]] = {}
    for key in strata:
        task_subtype.setdefault(key[0], {}).setdefault(key[1], []).append(key)
    for t in task_subtype:
        for s in task_subtype[t]:
            task_subtype[t][s].sort()
    order = sorted(task_subtype)
    rotate = {t: 0 for t in order}
    rotate_difficulty: dict[tuple, int] = {}
    step = 0
    while len(picked) < args.n and step < 10000:
        t = order[step % len(order)]
        subs = [s for s in sorted(task_subtype[t])
                if any(strata[k] for k in task_subtype[t][s])]
        if subs:
            s = subs[rotate[t] % len(subs)]
            rotate[t] += 1
            keys = [k for k in task_subtype[t][s] if strata[k]]
            slot = rotate_difficulty.get((t, s), 0)
            rotate_difficulty[(t, s)] = slot + 1
            picked.append(strata[keys[slot % len(keys)]].pop())
        elif all(not any(strata[k] for s in task_subtype[x] for k in task_subtype[x][s])
                 for x in order):
            break
        step += 1

    lines = ["# Evaluation sample for human review", "",
             f"- dataset_id: `{dsrlib.dataset_id()}`",
             f"- queries in sample: {len(picked)} (of {len(rows)} total)",
             "- selection: stratified round-robin over task_type x subtype x difficulty",
             "- each item shows the query, split, ground truth and the evidence record", ""]

    lines.append("| # | query | task | subtype | diff | split | #rel |")
    lines.append("|---|---|---|---|---|---|---|")
    for i, r in enumerate(picked, 1):
        q = r["query"].replace("|", "\\|")
        lines.append(f"| {i} | {q} | {r['task_type']} | {r['subtype']} | "
                     f"{r.get('difficulty')} | {r['split']} | {len(r['relevant_repos'])} |")

    lines.append("")
    lines.append("## Details")
    for i, r in enumerate(picked, 1):
        lines.append("")
        lines.append(f"### {i}. `{r['query_id']}` ({r['split']}, {r['task_type']}/{r['subtype']})")
        lines.append("")
        lines.append(f"**Query:** {r['query']}")
        lines.append("")
        lines.append(f"- difficulty / specificity: {r.get('difficulty')} / {r.get('specificity')}")
        lines.append(f"- generation role: {r.get('generation_role')}")
        lines.append(f"- seed repos: {', '.join(r['seed_repos'])}")
        lines.append(f"- relevant repos ({len(r['relevant_repos'])}): {', '.join(r['relevant_repos'])}")
        if r.get("ambiguous_repos"):
            lines.append(f"- ambiguous repos: {', '.join(r['ambiguous_repos'])}")
        for ev in (r.get("evidence") or [])[:2]:
            text = (ev.get("evidence_text") or "").replace("\n", " ")[:300]
            lines.append(f"- evidence [{ev.get('readme_section')}]: \"{text}\"")
            lines.append(f"  - source: {ev.get('source_url')}")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"wrote {args.out} ({len(picked)} queries)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
