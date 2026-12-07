#!/usr/bin/env python3
"""Phase 3D — evidence backfill for inherited positives without a locatable span.

The inherited positive label is not re-opened: the judge is told the label and
asked only for the passage(s) in the candidate README that support it. Quotes are
verified against the frozen README and the named chunk, exactly like the main
judging path. The completion rate is reported; a positive that genuinely has no
supporting passage is recorded as ``not_found`` and stays without a span.

    python scripts/phase3d_backfill.py --build
    python scripts/phase3d_backfill.py --ingest
    python scripts/phase3d_backfill.py --status
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import dsrlib  # noqa: E402
import phase3c_judging as J  # noqa: E402

BASE = os.path.join(dsrlib.DATA, "phase3d_test")
V2 = os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_test.jsonl")
INHERIT = os.path.join(BASE, "inheritance", "inherited_pairs.jsonl")
POOL = os.path.join(dsrlib.RESULTS, "phase3d_test", "pool", "phase3d_pool_test_v1.jsonl")
BATCH_DIR = os.path.join(BASE, "backfill", "batches")
OUT_DIR = os.path.join(BASE, "backfill", "out")
MERGED = os.path.join(BASE, "backfill", "evidence_backfill.jsonl")
REPORT = os.path.join(BASE, "backfill", "BACKFILL_REPORT.json")
SCHEMA = "phase3d-evidence/v1"
MAX_CARDS = 20


def targets() -> list[dict]:
    v2 = {q["query_id"]: q for q in dsrlib.read_jsonl(V2)}
    inh = [r for r in dsrlib.read_jsonl(INHERIT)
           if r["final_label"] in ("relevant", "partially_relevant")]
    pool = {r["pair_id"]: r for r in dsrlib.read_jsonl(POOL)}
    con = cs.connect()
    out = []
    for r in inh:
        q = v2[r["query_id"]]
        spans = [e for e in (q.get("evidence") or []) if e.get("repo") == r["repo"]]
        readme = (cs.get_repo(r["repo"], con) or {}).get("readme") or ""
        ok = False
        for e in spans:
            text = (e.get("evidence_text") or "").strip()
            if text and text[:120] in readme:
                ok = True
                break
        if ok:
            continue
        row = dict(pool.get(r["pair_id"]) or {})
        row.update({
            "pair_id": r["pair_id"], "query_id": r["query_id"], "repo": r["repo"],
            "query": q["query"], "task_type": r["task_type"], "subtype": r.get("subtype"),
            "known_label": r["final_label"],
            "label_source": r["final_source"],
        })
        out.append(row)
    con.close()
    return out


def build(force: bool = False, log=print) -> dict:
    dsrlib.ensure_dir(BATCH_DIR)
    dsrlib.ensure_dir(OUT_DIR)
    rows = targets()
    existing = [f for f in os.listdir(BATCH_DIR) if f.endswith(".json")]
    if existing and not force:
        log(f"{len(existing)} backfill batches exist; use --force to rebuild")
    else:
        for f in existing:
            os.remove(os.path.join(BATCH_DIR, f))
        con = cs.connect()
        cache: dict = {}
        n = 0
        for i in range(0, len(rows), MAX_CARDS):
            chunk = rows[i:i + MAX_CARDS]
            cards = []
            for row in chunk:
                card = J.build_card(row, con, cache)
                cards.append({
                    "pair_id": card["pair_id"], "query_id": card["query_id"],
                    "query": card["query"], "task_type": card["task_type"],
                    "repo": card["repo"], "repo_description": card["repo_description"],
                    "headings": card["headings"], "excerpt_mode": card["excerpt_mode"],
                    "readme_excerpt": card["readme_excerpt"],
                    "surfaced_passage": card["surfaced_passage"],
                    "full_readme_command": card["full_readme_command"],
                    "known_label": row["known_label"],
                })
            bid = f"backfill_{n:03d}"
            dsrlib.write_json(os.path.join(BATCH_DIR, f"{bid}.json"), {
                "batch_id": bid, "schema": SCHEMA, "task": "evidence_backfill",
                "n_cards": len(cards),
                "instruction": ("The relevance label is already fixed. Find 1-3 verbatim quotes "
                                "in this repository's README that support it, with chunk_id and "
                                "heading_path. Do not change the label."),
                "cards": cards})
            n += 1
        con.close()
        log(f"wrote {n} backfill batches covering {len(rows)} inherited positives")
    return {"targets": len(rows),
            "batches": len([f for f in os.listdir(BATCH_DIR) if f.endswith(".json")])}


def ingest(log=print) -> dict:
    dsrlib.ensure_dir(os.path.dirname(MERGED))
    merged = {}
    if os.path.isfile(MERGED):
        for r in dsrlib.read_jsonl(MERGED):
            merged[r["pair_id"]] = r
    con = cs.connect()
    stats = {"found": 0, "not_found": 0, "bad_quote": 0, "new": 0}
    for f in sorted(os.listdir(BATCH_DIR)) if os.path.isdir(BATCH_DIR) else []:
        if not f.endswith(".json"):
            continue
        payload = json.load(open(os.path.join(BATCH_DIR, f), encoding="utf-8"))
        cards = {c["pair_id"]: c for c in payload["cards"]}
        out = os.path.join(OUT_DIR, f.replace(".json", ".jsonl"))
        if not os.path.isfile(out):
            continue
        for rec in dsrlib.read_jsonl(out):
            pid = rec.get("pair_id")
            if pid not in cards or pid in merged:
                continue
            card = cards[pid]
            readme = (cs.get_repo(card["repo"], con) or {}).get("readme") or ""
            evs = []
            for ev in rec.get("evidence") or []:
                chunk_id = ev.get("chunk_id")
                chunk = cs.get_chunk(chunk_id, con) if chunk_id else None
                chk = J.verify_quote(ev.get("quote", ""), readme,
                                     chunk["text"] if chunk else None)
                if not chk.get("ok") and chk.get("why") == "not_in_claimed_chunk":
                    if J.verify_quote(ev.get("quote", ""), readme, None).get("ok"):
                        for sct in cs.repo_sections(card["repo"], con):
                            body = cs.get_chunk(sct["chunk_id"], con)
                            if body and J.norm(ev["quote"]) in J.norm(body["text"]):
                                chunk_id, chunk = sct["chunk_id"], body
                                chk = {"ok": True, "why": "wrong_chunk_corrected"}
                                break
                evs.append({"repo": card["repo"], "chunk_id": chunk_id,
                            "heading_path": chunk["heading_path"] if chunk else ev.get("heading_path"),
                            "quote": (ev.get("quote") or "")[:1000],
                            "quote_verified": bool(chk.get("ok")), "quote_check": chk})
            status = rec.get("evidence_status") or ("found" if any(e["quote_verified"] for e in evs)
                                                    else "not_found")
            if not any(e["quote_verified"] for e in evs):
                stats["not_found"] += 1
                stats["bad_quote"] += 1 if evs else 0
            else:
                stats["found"] += 1
            merged[pid] = {"pair_id": pid, "query_id": card["query_id"], "repo": card["repo"],
                           "known_label": card["known_label"], "evidence": evs,
                           "evidence_status": status,
                           "rationale": (rec.get("rationale") or "")[:400],
                           "judge": rec.get("judge", "unknown"), "batch_id": f[:-5]}
            stats["new"] += 1
    con.close()
    dsrlib.write_jsonl(MERGED, sorted(merged.values(), key=lambda r: r["pair_id"]))
    total = len(merged)
    report = {
        "targets": len(targets()), "backfilled": total,
        "found": sum(1 for r in merged.values() if r["evidence_status"] == "found"
                     and any(e["quote_verified"] for e in r["evidence"])),
        "not_found": sum(1 for r in merged.values() if not any(e["quote_verified"]
                                                              for e in r["evidence"])),
        "new": stats["new"],
        "completion_rate": None,
    }
    if report["targets"]:
        report["completion_rate"] = round(report["found"] / report["targets"], 4)
    dsrlib.write_json(REPORT, report)
    log(json.dumps(report, indent=2))
    return report


def status(log=print) -> dict:
    total = 0
    done = 0
    for f in sorted(os.listdir(BATCH_DIR)) if os.path.isdir(BATCH_DIR) else []:
        if not f.endswith(".json"):
            continue
        total += 1
        out = os.path.join(OUT_DIR, f.replace(".json", ".jsonl"))
        if os.path.isfile(out):
            want = {c["pair_id"] for c in json.load(open(
                os.path.join(BATCH_DIR, f), encoding="utf-8"))["cards"]}
            got = {r["pair_id"] for r in dsrlib.read_jsonl(out)}
            done += 1 if want <= got else 0
    log(f"backfill batches {done}/{total}")
    return {"done": done, "total": total}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--ingest", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.build:
        print(json.dumps(build(args.force), indent=2))
    if args.ingest:
        ingest()
    if args.status:
        status()
    return 0


if __name__ == "__main__":
    sys.exit(main())
