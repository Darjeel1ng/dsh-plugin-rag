#!/usr/bin/env python3
"""Batch-046 helper: locate a quote in a repo's chunks.

usage: python scripts/_tmp_b046_find.py <owner/name> "<literal text>" [start end]
Prints the chunk_id/heading_path whose normalized text contains the normalized quote.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402

WS = re.compile(r"\s+")


def norm(s: str) -> str:
    return WS.sub(" ", s or "").strip()


def main() -> int:
    repo = sys.argv[1]
    needle = sys.argv[2]
    con = cs.connect()
    row = cs.get_repo(repo, con) or {}
    readme = row.get("readme") or ""
    q = norm(needle)
    print(f"# {repo}")
    print(f"readme_has_quote={q in norm(readme)}  quote_len={len(q)}")
    for sec in cs.repo_sections(repo, con):
        body = cs.get_chunk(sec["chunk_id"], con)
        text = norm(body["text"]) if body else ""
        if q in text:
            print(f"CHUNK {sec['chunk_id']}")
            print(f"HEADING {sec['heading_path']}")
            print(f"chars={sec['chars']} tokens={sec['token_count']}")
            return 0
    print("NOT FOUND IN ANY CHUNK")
    # fall back: show nearest preview
    for sec in cs.repo_sections(repo, con):
        if q[:40] in norm(sec.get("preview") or ""):
            print(f"PREVIEW MATCH {sec['chunk_id']} :: {sec['heading_path']}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
