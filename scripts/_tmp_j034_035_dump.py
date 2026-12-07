#!/usr/bin/env python3
"""Dump a frozen README (or a section) to a UTF-8 scratch text file for reading."""
import sqlite3
import sys
import io

con = sqlite3.connect("file:data/index/content.sqlite?mode=ro", uri=True)
con.row_factory = sqlite3.Row
repo = sys.argv[1]
out = sys.argv[2]
row = con.execute("select readme from repos where full_name=?", (repo,)).fetchone()
text = row["readme"] if row else "MISSING " + repo
with io.open(out, "w", encoding="utf-8") as fh:
    fh.write(text)
print("wrote", out, len(text), "chars")
