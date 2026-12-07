#!/usr/bin/env python3
"""Batch-046: inspect heading_path conventions in existing judge outputs."""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402


def main() -> int:
    con = cs.connect()
    shown = 0
    total = 0
    for f in sorted(glob.glob("data/phase3c/out/batch_*.jsonl"))[:15]:
        for line in open(f, encoding="utf-8"):
            rec = json.loads(line)
            for ev in rec.get("evidence") or []:
                cid = ev.get("chunk_id")
                if not cid:
                    continue
                row = cs.get_chunk(cid, con)
                if row is None:
                    print("MISSING CHUNK", cid, os.path.basename(f))
                    continue
                total += 1
                if ev.get("heading_path") != row["heading_path"]:
                    shown += 1
                    if shown <= 20:
                        print(f"{os.path.basename(f)} CLAIM={ev.get('heading_path')!r} "
                              f"CHUNK={row['heading_path']!r}")
    print(f"checked={total} mismatched_heading={shown}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
