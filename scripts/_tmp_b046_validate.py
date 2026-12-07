#!/usr/bin/env python3
"""Batch-046: run the project's own _validate/verify_quote against batch_046 only."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import phase3c_judging as pj  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BATCH = os.path.join(HERE, "data", "phase3c", "batches", "batch_046.json")
OUT = os.path.join(HERE, "data", "phase3c", "out", "batch_046.jsonl")


def main() -> int:
    cards = {c["pair_id"]: c for c in json.load(open(BATCH, encoding="utf-8"))["cards"]}
    recs = [json.loads(line) for line in open(OUT, encoding="utf-8") if line.strip()]
    con = cs.connect()
    bad = []
    qstats = {"ok": 0, "bad": 0}
    labels = {}
    seen = set()
    for r in recs:
        pid = r["pair_id"]
        if pid in seen:
            bad.append((pid, "duplicate"))
        seen.add(pid)
        card = cards.get(pid)
        if not card:
            bad.append((pid, "unknown_pair"))
            continue
        ok, why = pj._validate(r, card)
        if not ok:
            bad.append((pid, why))
        readme = (cs.get_repo(card["repo"], con) or {}).get("readme") or ""
        for ev in r.get("evidence") or []:
            chunk_text = None
            if ev.get("chunk_id"):
                crow = cs.get_chunk(ev["chunk_id"], con)
                chunk_text = crow["text"] if crow else None
            res = pj.verify_quote(ev.get("quote", ""), readme, chunk_text)
            if not res["ok"]:
                bad.append((pid, "quote", res["why"]))
                qstats["bad"] += 1
            else:
                qstats["ok"] += 1
        labels[r["label"]] = labels.get(r["label"], 0) + 1
    missing = set(cards) - seen
    con.close()
    print(f"records={len(recs)} cards={len(cards)} missing={sorted(missing)}")
    print(f"labels={labels}")
    print(f"quotes={qstats}")
    print(f"problems={bad}")
    return 0 if not bad and not missing and len(recs) == len(cards) else 1


if __name__ == "__main__":
    sys.exit(main())
