#!/usr/bin/env python3
"""Phase 3D — write per-judge task cards for the blind judging run.

Each task card names two blinded batch files and their output paths, and repeats
the isolation rule: the judge may read only the batch, the frozen rubric and the
frozen READMEs through the content store. The assignments are recorded so the
run can be reproduced and audited.

    python scripts/phase3d_tasks.py --build --per-task 2
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

BASE = os.path.join(dsrlib.DATA, "phase3d_test")
BATCH_DIR = os.path.join(BASE, "batches")
TASK_DIR = os.path.join(BASE, "tasks")
OUT_DIR = os.path.join(BASE, "out")


def batch_ids() -> list[str]:
    import re
    return [f[:-5] for f in sorted(os.listdir(BATCH_DIR))
            if re.match(r"batch_\d{3}\.json$", f)]


def build(per_task: int = 2) -> dict:
    dsrlib.ensure_dir(TASK_DIR)
    ids = batch_ids()
    assignments = {}
    lines_common = """# Blind judging task — {slot}

You are judge **{slot}**. Follow `configs/phase3d_judge_prompt.md` exactly; the
rubric is also in `configs/phase3d_test.json` (sections `rubric`,
`docqa_object_scope`, `judging`) and the protocol in `reports/PHASE3D_PROTOCOL.md`
§3–§4.

## Batches to judge (in this order)

{table}

## Procedure

Efficiency budget (important): decide at most **3 cards per batch** by opening the
full README; every other card must be decided from `repo_description` +
`headings` + `readme_excerpt` + `surfaced_passage`. Use `constraints: []` for
single-requirement questions, `evidence: []` for negatives, and keep each
rationale to one sentence. Write the batch output as soon as that batch is done.

For each batch, one at a time:

1. Read the batch JSON. It contains only questions and blinded candidate cards.
2. Judge **every card** and write JSON Lines to the output path — one object per
   card, schema `phase3d-judgment/v1`, no wrapper, no markdown fences.
3. Self-check before moving on:
   - one record per card and `pair_id` copied exactly;
   - `relevant` / `partially_relevant` records have at least one verbatim quote
     (12–400 characters) that appears in that repository's frozen README **and**
     in the chunk you name;
   - `object` is present for documentation_qa cards (scope + match).
   You can check a quote with
   `python scripts/content_store.py --repo <owner/name> --sections` and
   `python scripts/content_store.py --chunk <chunk_id> --json`.
4. Do not edit or delete an output file after writing it; if you must correct a
   card, rewrite the whole file for that batch.

## Isolation rule

Read only: the two batch files, `configs/phase3d_judge_prompt.md`,
`configs/phase3d_test.json`, `reports/PHASE3D_PROTOCOL.md`, this task file, and
frozen READMEs via `scripts/content_store.py`. Never open `data/eval_reviewed/`,
`data/phase3d_test/inheritance/`, `data/phase3d_test/pool/`,
`results/phase3d_test/rankings/`, `results/phase3c/` or any judgment file —
they contain labels or retrieval provenance that would break blindness.

## Report

Reply with one line per batch:
`DONE <batch_id> <n_records> judged, labels: relevant=<a> partially_relevant=<b> not_relevant=<c> ambiguous=<d>`
"""
    for slot, start in enumerate(range(0, len(ids), per_task), 1):
        chunk = ids[start:start + per_task]
        name = f"judge_{chunk[0].split('_')[1]}_{chunk[-1].split('_')[1]}"
        rows = "\n".join(
            f"- `data/phase3d_test/batches/{b}.json` → `data/phase3d_test/out/{b}.jsonl`"
            for b in chunk)
        text = lines_common.format(slot=name, table=rows)
        path = os.path.join(TASK_DIR, f"{name}.md")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        assignments[name] = {"batches": chunk, "task_file":
                             os.path.relpath(path, dsrlib.ROOT).replace("\\", "/")}
    dsrlib.ensure_dir(TASK_DIR)
    dsrlib.write_json(os.path.join(TASK_DIR, "JUDGE_ASSIGNMENTS.json"), {
        "version": "phase3d-judge-assignments/v1",
        "per_task": per_task, "tasks": len(assignments),
        "batches": len(ids), "assignments": assignments})
    return {"tasks": len(assignments), "batches": len(ids)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--per-task", type=int, default=2)
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.build:
        print(json.dumps(build(args.per_task), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
