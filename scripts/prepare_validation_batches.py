#!/usr/bin/env python3
"""Split the candidate pool into independent validation batches.

Stage B validators are separate agents from the generators: they see only
queries, the seed repo, the recorded evidence and the automated QC flags, and
they judge quality. They never see each other's batches.

    python scripts/prepare_validation_batches.py --batch-size 70
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-size", type=int, default=70)
    ap.add_argument("--pool", default=os.path.join(dsrlib.EVAL_WORK, "validated_pool.jsonl"))
    ap.add_argument("--out-dir", default=os.path.join(dsrlib.EVAL_WORK, "validate"))
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()
    pool = list(dsrlib.read_jsonl(args.pool))
    os.makedirs(args.out_dir, exist_ok=True)

    # deterministic order: by cand_id
    pool.sort(key=lambda r: r["cand_id"])
    batches = [pool[i:i + args.batch_size] for i in range(0, len(pool), args.batch_size)]

    manifest = {"dataset_id": frozen["dataset_id"], "pool": os.path.relpath(args.pool, dsrlib.ROOT),
                "batches": []}
    for i, batch in enumerate(batches, 1):
        rows = []
        for r in batch:
            rows.append({
                "cand_id": r["cand_id"],
                "role": r.get("role"),
                "task_type": r["task_type"],
                "subtype": r["subtype"],
                "difficulty": r.get("difficulty"),
                "specificity": r.get("specificity"),
                "query": r["query"],
                "seed_repo": r["seed_repo"],
                "evidence": r.get("evidence"),
                "generation_notes": r.get("generation_notes"),
                "auto_qc": r.get("qc"),
            })
        path = os.path.join(args.out_dir, f"batch_{i:02d}.jsonl")
        n = dsrlib.write_jsonl(path, rows)
        manifest["batches"].append({
            "batch": i, "path": os.path.relpath(path, dsrlib.ROOT).replace("\\", "/"),
            "n": n, "sha256": dsrlib.sha256_file(path)
        })
        print(f"batch {i:02d}: {n} candidates -> {path}")

    dsrlib.write_json(os.path.join(args.out_dir, "BATCHES_MANIFEST.json"), manifest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
