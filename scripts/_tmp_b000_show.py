#!/usr/bin/env python3
"""Dump frozen-README sections to a UTF-8 file for exact reading.

Usage:
  python scripts/_tmp_b000_show.py --repo owner/name --out tmp/x.txt [--grep REGEX]
"""
from __future__ import annotations

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--grep", default=None)
    ap.add_argument("--mode", default="chunks", choices=["chunks", "readme"])
    args = ap.parse_args()

    con = cs.connect()
    repo_row = cs.get_repo(args.repo, con) or {}
    readme = repo_row.get("readme") or ""
    secs = cs.repo_sections(args.repo, con)

    lines = [f"REPO: {args.repo}",
             f"readme_chars: {len(readme)}",
             f"sections: {len(secs)}"]
    if args.mode == "readme":
        lines.append("=" * 100)
        lines.append(readme)
    else:
        pat = re.compile(args.grep, re.I | re.S) if args.grep else None
        hits = 0
        for s in secs:
            body = cs.get_chunk(s["chunk_id"], con)
            text = (body or {}).get("text") or ""
            if pat is not None and not pat.search(text):
                continue
            hits += 1
            lines.append("")
            lines.append("=" * 100)
            lines.append(f"CHUNK {s['chunk_id']} idx={s['chunk_index']} chars={len(text)}")
            lines.append(f"HEADING: {s['heading_path']}")
            lines.append("-" * 100)
            lines.append(text)
        lines.append("")
        lines.append(f"[matched chunks: {hits} / {len(secs)}]")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"wrote {args.out} ({len(lines)} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
