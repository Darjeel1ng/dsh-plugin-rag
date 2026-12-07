#!/usr/bin/env python3
"""Temp: print exact identity-chunk texts for rev_007 candidates (UTF-8)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs

OUT = os.path.join("data", "phase3c", "revision", "out", "_tmp_rev007_chunks.txt")

CHUNKS = [
    ("DoiiarX/dsh-weather-plugin", "md_cap512-45c2339f4be51ad9"),
    ("shenmy-git/dsh-weather-plugin", "md_cap512-da537f3f1b8413c0"),
    ("DZQJOKER/dsh-plugin-local-model", "md_cap512-a609f61b82b8722c"),
    ("Leonlee114514/dsh-local-trim", "md_cap512-60ad5ca39c229b47"),
    ("1234ab484/dsh-question", "md_cap512-093529bb47d6657a"),
    ("GUOZIJAN/dsh-tech-stack-survey", "md_cap512-0a97df1fa59b6f30"),
    ("jinhuang712/dsh-survey", "md_cap512-d4fd7fc1e1241b70"),
    ("vb2250158/dsh-proactive-questioning", "md_cap512-107a20c97bfa3120"),
    ("trespassmk/dsh-monokai-pro", "md_cap512-fd189590befefd83"),
    ("wnanbei/dsh-terminal-theme", "md_cap512-5ae37d12903ff8cc"),
]

con = cs.connect()
lines = []
for repo, cid in CHUNKS:
    got = cs.get_chunk(cid, con)
    lines.append("=" * 90)
    lines.append(f"{repo}  {cid}  heading={got['heading_path']!r} chars={len(got['text'])}")
    lines.append(repr(got["text"]))
    lines.append("")
con.close()
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))
print("wrote", OUT)
