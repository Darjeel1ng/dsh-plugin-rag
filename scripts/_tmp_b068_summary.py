#!/usr/bin/env python3
"""Temporary summary printer for batch_068 judgments (not part of the pipeline)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "phase3c", "out", "batch_068.jsonl")
for i, line in enumerate(open(OUT, encoding="utf-8"), 1):
    r = json.loads(line)
    print(f"{i:2d} {r['label']:19s} {r['pair_id']}")
    print("   ", r["rationale"])
    print("    constraints:", ", ".join(c["status"][:4] for c in r["constraints"]),
          "| evidence:", len(r["evidence"]), "|", r["context_used"])
