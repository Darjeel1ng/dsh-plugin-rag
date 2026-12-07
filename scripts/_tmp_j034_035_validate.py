#!/usr/bin/env python3
"""Validate one judge_034_035 batch with the orchestrator's own checks (read-only)."""
from __future__ import annotations

import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store  # noqa: E402
import phase3d_ingest as P  # noqa: E402

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    bid = sys.argv[1]
    con = content_store.connect()
    cards = P.load_cards(bid)
    path = os.path.join(D, "data", "phase3d_test", "out", f"{bid}.jsonl")
    lines = [ln for ln in open(path, encoding="utf-8") if ln.strip()]
    recs = [json.loads(ln) for ln in lines]
    print(f"{bid}: {len(recs)} records / {len(cards)} cards")
    bad = 0
    seen = set()
    for r in recs:
        pid = r.get("pair_id")
        card = cards.get(pid)
        if card is None:
            print("  BAD pair_id", pid)
            bad += 1
            continue
        if pid in seen:
            print("  DUPLICATE", pid)
            bad += 1
        seen.add(pid)
        why = P.validate_meta(r, card)
        if why:
            print("  META", pid, why)
            bad += 1
        ev, probs = P.verify_evidence(card["repo"], r.get("evidence") or [], con)
        if probs:
            print("  EVID", pid, probs)
            bad += 1
        if r["label"] in P.POS and not any(e["quote_verified"] for e in ev):
            print("  NO-EVID", pid)
            bad += 1
        if r.get("judge") != "judge_034_035":
            print("  JUDGE", pid, r.get("judge"))
            bad += 1
    missing = set(cards) - seen
    if missing:
        print("  MISSING", sorted(missing))
        bad += 1
    print("  labels:", dict(Counter(r["label"] for r in recs)))
    print("  problems:", bad)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
