#!/usr/bin/env python3
"""Validate judge_006_007 output with the orchestrator's own checks (read-only)."""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store  # noqa: E402
import phase3d_ingest as P  # noqa: E402

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    con = content_store.connect()
    bad = 0
    for bid in ("006", "007"):
        cards = P.load_cards(f"batch_{bid}")
        path = os.path.join(D, "data", "phase3d_test", "out", f"batch_{bid}.jsonl")
        recs = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
        print(f"batch_{bid}: {len(recs)} records")
        seen = set()
        for r in recs:
            pid = r.get("pair_id")
            card = cards.get(pid)
            if card is None:
                print("  BAD pair_id", pid)
                bad += 1
                continue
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
        missing = set(cards) - seen
        if missing:
            print("  MISSING", missing)
            bad += 1
        from collections import Counter
        print("  labels:", dict(Counter(r["label"] for r in recs)))
    print("problems:", bad)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
