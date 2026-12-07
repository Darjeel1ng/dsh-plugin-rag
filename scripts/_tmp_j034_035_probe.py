#!/usr/bin/env python3
"""Read-only probes for judge_034_035: resolve question object names in the frozen corpus."""
import sqlite3
import sys

con = sqlite3.connect("file:data/index/content.sqlite?mode=ro", uri=True)
con.row_factory = sqlite3.Row

q = sys.argv[1] if len(sys.argv) > 1 else "names"


def names(pat):
    rows = con.execute(
        "select full_name, length(readme) n from repos where lower(full_name) like ?",
        (pat,),
    ).fetchall()
    return [(r["full_name"], r["n"]) for r in rows]


def text(pat, limit=30):
    rows = con.execute(
        "select full_name from repos where lower(readme) like ?", (pat,)
    ).fetchall()
    return [r["full_name"] for r in rows][:limit]


if q == "names":
    for pat in ("%stock-assistant%", "%stock_assistant%", "%stockassistant%",
                "%abstract%plugins%", "%plugins-index%", "%plugins_index%"):
        print(pat, names(pat))
elif q == "akshare":
    print("akshare:", text("%akshare%"))
elif q == "abstract":
    print("abstract:", text("%abstract plugins index%"))
    print("abstract2:", text("%abstract%index%", 40))
elif q == "repo":
    name = sys.argv[2]
    row = con.execute("select full_name, readme, description from repos where full_name=?", (name,)).fetchone()
    print(row["full_name"] if row else "MISSING")
    if row:
        print("---README---")
        print(row["readme"])
