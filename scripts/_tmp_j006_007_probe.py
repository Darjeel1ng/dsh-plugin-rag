#!/usr/bin/env python3
"""Temp helper for judge_006_007: read-only probes of the frozen READMEs.

Goes through scripts/content_store.py, the same accessor the CLI uses.
  python scripts/_tmp_j006_007_probe.py <owner/name> --grep "regex" [-C 200]
  python scripts/_tmp_j006_007_probe.py <owner/name> --sections
  python scripts/_tmp_j006_007_probe.py <owner/name> --show START:LEN
"""
from __future__ import annotations

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--grep", default=None)
    ap.add_argument("--sections", action="store_true")
    ap.add_argument("--show", default=None, help="char_start:char_len")
    ap.add_argument("-C", "--chars", type=int, default=160, help="chars of context")
    ap.add_argument("--max", type=int, default=40, help="max matches")
    a = ap.parse_args()

    if a.sections:
        for s in content_store.repo_sections(a.repo):
            print(f"{s['chunk_id']}  [{s['heading_path']}]  tok={s['token_count']}")
            print("    " + (s["preview"] or "").replace("\n", " ")[:150])
        return 0

    r = content_store.get_repo(a.repo)
    if not r:
        print(f"(missing {a.repo})")
        return 1
    text = r["readme"]
    print(f"# {a.repo}  readme_chars={len(text)}")

    if a.show:
        s, n = a.show.split(":")
        s, n = int(s), int(n)
        print(text[s:s + n])
        return 0

    if a.grep:
        pat = re.compile(a.grep, re.I)
        hits = 0
        for m in pat.finditer(text):
            hits += 1
            lo = max(0, m.start() - a.chars // 2)
            hi = min(len(text), m.end() + a.chars // 2)
            print(f"\n--- match {hits} @{m.start()} ---")
            print(text[lo:hi].replace("\n", " "))
            if hits >= a.max:
                print(f"\n(stopped at {a.max})")
                break
        print(f"\n[{hits} matches]")
        return 0
    print("(no action)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
