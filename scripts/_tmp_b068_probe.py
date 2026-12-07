#!/usr/bin/env python3
"""Temporary probe for batch_068 judgments (not part of the pipeline)."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store

REPOS = sys.argv[1].split(",")
PATTERNS = sys.argv[2].split("|")
CTX = int(sys.argv[3]) if len(sys.argv) > 3 else 2

con = content_store.connect()
for repo in REPOS:
    rec = content_store.get_repo(repo, con)
    if not rec:
        print(f"### MISSING {repo}")
        continue
    readme = rec["readme"] or ""
    lines = readme.splitlines()
    print(f"\n===== {repo} ({len(readme)} chars) =====")
    for pat in PATTERNS:
        rx = re.compile(pat, re.IGNORECASE)
        hits = [i for i, line in enumerate(lines) if rx.search(line)]
        print(f"--- /{pat}/ : {len(hits)} hit(s) in {len(lines)} lines")
        for i in hits[:12]:
            lo = max(0, i - CTX)
            hi = min(len(lines), i + CTX + 1)
            for j in range(lo, hi):
                print(f"{j+1:5d}| {lines[j]}")
            print("      ...")
con.close()
