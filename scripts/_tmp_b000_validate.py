#!/usr/bin/env python3
"""Independent re-check of backfill_000.jsonl with the ingester's own verifier."""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import phase3c_judging as pj  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BATCH = os.path.join(BASE, "data", "phase3c", "backfill", "batches", "backfill_000.json")
OUT = os.path.join(BASE, "data", "phase3c", "backfill", "out", "backfill_000.jsonl")


def main() -> int:
    with open(BATCH, "r", encoding="utf-8") as fh:
        cards = {c["pair_id"]: c for c in json.load(fh)["cards"]}
    with open(OUT, "r", encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]

    con = cs.connect()
    bad = []
    seen = set()
    for r in rows:
        pid = r.get("pair_id")
        seen.add(pid)
        card = cards.get(pid)
        if card is None:
            bad.append(f"{pid}: not in batch")
            continue
        if r.get("schema") != "phase3c-backfill/v1":
            bad.append(f"{pid}: bad schema")
        if r.get("judge") != "deepseek-flash:backfill":
            bad.append(f"{pid}: bad judge")
        if set(r) != {"schema", "pair_id", "evidence_status", "rationale", "evidence", "judge"}:
            bad.append(f"{pid}: key set {sorted(r)}")
        if r.get("evidence_status") != "found" or not r.get("evidence"):
            bad.append(f"{pid}: status {r.get('evidence_status')} with {len(r.get('evidence') or [])} evidence")
        if not (8 <= len(pj.norm(r.get("rationale", ""))) <= 400):
            bad.append(f"{pid}: rationale len {len(pj.norm(r.get('rationale','')))}")
        readme = (cs.get_repo(card["repo"], con) or {}).get("readme") or ""
        for ev in r.get("evidence") or []:
            chunk = cs.get_chunk(ev["chunk_id"], con) if ev.get("chunk_id") else None
            if chunk is None:
                bad.append(f"{pid}: missing chunk {ev.get('chunk_id')}")
                continue
            if chunk["repo"] != card["repo"]:
                bad.append(f"{pid}: chunk repo {chunk['repo']} != {card['repo']}")
            if chunk["heading_path"] != ev["heading_path"]:
                bad.append(f"{pid}: heading mismatch {ev['heading_path']!r}")
            chk = pj.verify_quote(ev["quote"], readme, chunk["text"])
            if not chk.get("ok"):
                bad.append(f"{pid}: {ev['chunk_id']} -> {chk}")
            nq = pj.norm(ev["quote"])
            if not (12 <= len(nq) <= 400):
                bad.append(f"{pid}: quote len {len(nq)}")
            if pj.norm(readme).find(nq) < 0:
                bad.append(f"{pid}: not in readme")
    missing = set(cards) - seen
    if missing:
        bad.append(f"missing records: {sorted(missing)}")
    if len(rows) != len(cards):
        bad.append(f"row count {len(rows)} != cards {len(cards)}")
    con.close()

    print(f"rows={len(rows)} cards={len(cards)} found={sum(1 for r in rows if r['evidence_status']=='found')}"
          f" not_found={sum(1 for r in rows if r['evidence_status']!='found')}")
    if bad:
        print(f"BAD ({len(bad)}):")
        for b in bad:
            print("  -", b)
        return 1
    print("ALL CHECKS PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
