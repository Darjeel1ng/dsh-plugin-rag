#!/usr/bin/env python3
"""Temp: validate data/phase3c/out/batch_074.jsonl with the project's own checks."""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import phase3c_judging as pj  # noqa: E402

BATCH = os.path.join("data", "phase3c", "batches", "batch_074.json")
OUT = os.path.join("data", "phase3c", "out", "batch_074.jsonl")

with open(BATCH, "r", encoding="utf-8") as fh:
    cards = {c["pair_id"]: c for c in json.load(fh)["cards"]}

rows = []
with open(OUT, "r", encoding="utf-8") as fh:
    for i, line in enumerate(fh, 1):
        if not line.strip():
            print("blank line", i)
            continue
        rows.append(json.loads(line))

print("lines:", len(rows), "unique:", len({r["pair_id"] for r in rows}))
print("cards:", len(cards), "missing:", set(cards) - {r["pair_id"] for r in rows},
      "extra:", {r["pair_id"] for r in rows} - set(cards))

con = cs.connect()
labels = Counter()
bad = 0
for r in rows:
    card = cards[r["pair_id"]]
    ok, why = pj._validate(r, card)
    if not ok:
        bad += 1
        print("INVALID", r["pair_id"], why)
    readme = (cs.get_repo(card["repo"], con) or {}).get("readme") or ""
    for ev in r.get("evidence") or []:
        crow = cs.get_chunk(ev["chunk_id"], con) if ev.get("chunk_id") else None
        check = pj.verify_quote(ev.get("quote", ""), readme, crow["text"] if crow else None)
        if not check["ok"]:
            bad += 1
            print("QUOTE BAD", r["pair_id"], check)
    labels[r["label"]] += 1
con.close()

print("labels:", dict(labels))
print("problems:", bad)
sys.exit(1 if bad else 0)
