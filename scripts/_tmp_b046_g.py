#!/usr/bin/env python3
"""Batch-046 helper: compact grep over frozen READMEs.

usage: python scripts/_tmp_b046_g.py <owner/name> <regex> [maxhits] [ctxlines]
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402


def main() -> int:
    repo, pattern = sys.argv[1], sys.argv[2]
    maxhits = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    ctx = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    con = cs.connect()
    row = cs.get_repo(repo, con) or {}
    readme = row.get("readme") or ""
    lines = readme.splitlines()
    rx = re.compile(pattern, re.I)
    print(f"# {repo} chars={len(readme)}")
    n = 0
    last = -1
    for i, line in enumerate(lines):
        if not rx.search(line):
            continue
        if i <= last:
            continue
        lo, hi = max(0, i - ctx), min(len(lines), i + ctx + 1)
        block = lines[lo:hi]
        text = " / ".join(b.strip() for b in block)
        print(f"L{i+1}: {text[:600]}")
        last = i + ctx
        n += 1
        if n >= maxhits:
            print(f"... ({len(lines)} lines total)")
            break
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
