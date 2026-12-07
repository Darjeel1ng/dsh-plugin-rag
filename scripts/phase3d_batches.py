#!/usr/bin/env python3
"""Phase 3D — build blinded judging batches for the new test pool pairs.

Only pairs with no inherited judgment enter these batches. Cards are grouped by
query (so a judge sees every candidate for one question together) and packed into
batches of at most 24 cards. A card carries the question and the candidate's
frozen README material only: no seed, label, retriever, rank or score.

    python scripts/phase3d_batches.py --build
    python scripts/phase3d_batches.py --status
    python scripts/phase3d_batches.py --export-blind
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import dsrlib  # noqa: E402
import phase3c_judging as J  # noqa: E402

POOL = os.path.join(dsrlib.RESULTS, "phase3d_test", "pool", "phase3d_pool_test_v1.jsonl")
BASE = os.path.join(dsrlib.DATA, "phase3d_test")
BATCH_DIR = os.path.join(BASE, "batches")
OUT_DIR = os.path.join(BASE, "out")
SCHEMA = "phase3d-batch/v1"
RUBRIC = "phase3d-rubric/v1"
MAX_CARDS = 24
PROVENANCE_KEYS = {"found_by", "ranks", "scores", "best_rank", "n_systems",
                   "inherited_label", "inherited_source", "is_seed", "pool_status",
                   "chunk_preview", "readme_url", "evidence_chunks"}


def new_pairs() -> list[dict]:
    rows = [r for r in dsrlib.read_jsonl(POOL) if r["pool_status"] == "new_to_judge"]
    return rows


def build_card(row: dict, con, cache: dict) -> dict:
    card = J.build_card(row, con, cache)
    return {k: card[k] for k in (
        "pair_id", "query_id", "query", "task_type", "subtype", "repo",
        "repo_description", "repo_language", "readme_chars", "headings",
        "headings_total", "excerpt_mode", "readme_excerpt", "surfaced_passage",
        "full_readme_command")}


def build(force: bool = False, log=print) -> dict:
    dsrlib.ensure_dir(BATCH_DIR)
    dsrlib.ensure_dir(OUT_DIR)
    rows = new_pairs()
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(r["query_id"], []).append(r)
    for qid in groups:
        groups[qid].sort(key=lambda r: r["repo"])

    existing = [f for f in os.listdir(BATCH_DIR) if f.endswith(".json")]
    if existing and not force:
        log(f"{len(existing)} batches exist; use --force to rebuild")
    else:
        for f in existing:
            os.remove(os.path.join(BATCH_DIR, f))
        con = cs.connect()
        cache: dict = {}
        batches: list[dict] = []
        cur: list[tuple[str, list[dict]]] = []
        cur_n = 0

        def flush():
            nonlocal cur, cur_n
            if not cur:
                return
            bid = f"batch_{len(batches):03d}"
            cards = []
            for qid, qrows in cur:
                cards.extend(build_card(r, con, cache) for r in qrows)
            payload = {"batch_id": bid, "schema": SCHEMA, "rubric_version": RUBRIC,
                       "n_cards": len(cards),
                       "query_ids": [q for q, _ in cur],
                       "cards": cards}
            dsrlib.write_json(os.path.join(BATCH_DIR, f"{bid}.json"), payload)
            batches.append({"batch_id": bid, "cards": len(cards),
                            "queries": [q for q, _ in cur],
                            "sha256": dsrlib.sha256_file(os.path.join(BATCH_DIR, f"{bid}.json"))})
            cur, cur_n = [], 0

        for qid in sorted(groups):
            qrows = groups[qid]
            if len(qrows) > MAX_CARDS:
                # rare: split one query over several batches, still query-contiguous
                for i in range(0, len(qrows), MAX_CARDS):
                    cur = [(qid, qrows[i:i + MAX_CARDS])]
                    cur_n = len(cur[0][1])
                    flush()
                continue
            if cur_n + len(qrows) > MAX_CARDS:
                flush()
            cur.append((qid, qrows))
            cur_n += len(qrows)
        flush()
        con.close()
        manifest = {
            "batch_version": "phase3d-batches/v1",
            "pairs": len(rows),
            "queries": len(groups),
            "batches": len(batches),
            "max_cards_per_batch": MAX_CARDS,
            "batch_list": batches,
            "query_to_batches": {qid: [b["batch_id"] for b in batches if qid in b["queries"]]
                                 for qid in sorted(groups)},
            "note": "only new_to_judge pairs; inherited pairs are never re-judged here",
        }
        dsrlib.write_json(os.path.join(BATCH_DIR, "BATCH_MANIFEST.json"), manifest)
        log(f"wrote {len(batches)} batches covering {len(groups)} queries / {len(rows)} pairs")
        return manifest

    files = sorted(f for f in os.listdir(BATCH_DIR) if f.endswith(".json") and f != "BATCH_MANIFEST.json")
    cards = 0
    for f in files:
        with open(os.path.join(BATCH_DIR, f), "r", encoding="utf-8") as fh:
            cards += json.load(fh)["n_cards"]
    return {"batches": len(files), "pairs": len(rows), "cards": cards}


def status(log=print) -> dict:
    import re
    files = sorted(f for f in os.listdir(BATCH_DIR)
                   if re.match(r"batch_\d{3}\.json$", f)) if os.path.isdir(BATCH_DIR) else []
    done, pending, partial = [], [], []
    for f in files:
        with open(os.path.join(BATCH_DIR, f), "r", encoding="utf-8") as fh:
            want = {c["pair_id"] for c in json.load(fh)["cards"]}
        out = os.path.join(OUT_DIR, f.replace(".json", ".jsonl"))
        if not os.path.isfile(out):
            pending.append(f[:-5])
            continue
        got = {r.get("pair_id") for r in dsrlib.read_jsonl(out)}
        if want <= got:
            done.append(f[:-5])
        else:
            partial.append({"batch": f[:-5], "missing": len(want - got)})
    log(f"batches: {len(done)} done, {len(pending)} pending, {len(partial)} partial")
    if pending:
        log(f"  next pending: {pending[:8]}")
    return {"done": done, "pending": pending, "partial": partial}


def export_blind(log=print) -> dict:
    rows, leaks = [], Counter()
    for f in sorted(os.listdir(BATCH_DIR)):
        if not (f.endswith(".json") and f != "BATCH_MANIFEST.json"):
            continue
        for card in json.load(open(os.path.join(BATCH_DIR, f), encoding="utf-8"))["cards"]:
            for k in card:
                if k in PROVENANCE_KEYS:
                    leaks[k] += 1
            rows.append(card)
    dest = os.path.join(BASE, "blind_cards_test_v1.jsonl")
    dsrlib.write_jsonl(dest, rows)
    report = {"cards": len(rows), "provenance_leaks": dict(leaks),
              "path": os.path.relpath(dest, dsrlib.ROOT).replace("\\", "/"),
              "sha256": dsrlib.sha256_file(dest)}
    log(f"exported {len(rows)} blind cards; provenance leaks: {dict(leaks) or 'none'}")
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--export-blind", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.build:
        print(json.dumps(build(args.force), indent=2)[:3000])
    if args.status:
        status()
    if args.export_blind:
        print(json.dumps(export_blind(), indent=2))
    if not any((args.build, args.status, args.export_blind)):
        status()
    return 0


if __name__ == "__main__":
    sys.exit(main())
