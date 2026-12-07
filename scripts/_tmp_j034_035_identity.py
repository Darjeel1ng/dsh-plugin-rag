#!/usr/bin/env python3
"""For each card in the two batches, report whether its README mentions the query's target object names."""
import json
import sqlite3

con = sqlite3.connect("file:data/index/content.sqlite?mode=ro", uri=True)
con.row_factory = sqlite3.Row

TARGETS = {
    "q-plugin_developer-021": ["dsh-stock-assistant", "stock-assistant", "stock assistant"],
    "q-plugin_developer-022": ["dsh-abstract", "abstract plugins index", "dsh-abstract-index"],
    "q-plugin_developer-023": ["dsh-plugin-discourse", "discourse"],
    "q-plugin_developer-024": ["dsh-mcp-tavily", "mcp-tavily"],
}

for bid in ("batch_034", "batch_035"):
    batch = json.load(open(f"data/phase3d_test/batches/{bid}.json", encoding="utf-8"))
    print("==", bid)
    for c in batch["cards"]:
        row = con.execute("select readme from repos where full_name=?", (c["repo"],)).fetchone()
        readme = (row["readme"] if row else "") or ""
        low = readme.lower()
        hits = [t for t in TARGETS[c["query_id"]] if t in low]
        # also show declared package names near "npm" / package.json mentions
        print(f"{c['pair_id']:<75} hits={hits}")
