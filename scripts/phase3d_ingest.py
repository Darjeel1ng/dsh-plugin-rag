#!/usr/bin/env python3
"""Phase 3D — validate and ingest blind judgments.

Every record is checked against its batch card and the frozen README:

* schema / pair id / label / rationale / constraint statuses;
* a positive record must carry at least one verbatim quote that is found both in
  the candidate repository's README and in the chunk it names (repo identity and
  chunk locatability are checked separately);
* quotes attributed to the wrong section are repaired to the real chunk and
  flagged, not silently accepted;
* records with status NEEDS_RETRY are not ingested (the batch is retried);
  INSUFFICIENT_EVIDENCE is a real `ambiguous` judgment and is ingested.

Ingest is idempotent: a pair already present is never overwritten.

    python scripts/phase3d_ingest.py --ingest
    python scripts/phase3d_ingest.py --status
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import phase3c_judging as J  # noqa: E402

BASE = os.path.join(dsrlib.DATA, "phase3d_test")
BATCH_DIR = os.path.join(BASE, "batches")
OUT_DIR = os.path.join(BASE, "out")
INGEST_DIR = os.path.join(BASE, "judgments")
MERGED = os.path.join(INGEST_DIR, "judgments_new.jsonl")
REPORT = os.path.join(INGEST_DIR, "INGEST_REPORT.json")
QUOTES = os.path.join(INGEST_DIR, "QUOTE_VERIFICATION.json")
SCHEMA = "phase3d-judgment/v1"
LABELS = ("relevant", "partially_relevant", "not_relevant", "ambiguous")
POS = ("relevant", "partially_relevant")
OBJECT_SCOPE = ("identified", "ambiguous", None)
OBJECT_MATCH = ("same_package", "verifiable_alias", "official_migration",
                "target_behaviour", "different", "unverifiable", None)
STATUSES = ("ok", "NEEDS_RETRY", "INSUFFICIENT_EVIDENCE")


def normalize_label(value) -> str:
    s = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
    if s in ("partial", "partially"):
        return "partially_relevant"
    if s == "notrel":
        return "not_relevant"
    return s


def normalize_status(value) -> str | None:
    s = (str(value if value is not None else "ok").strip().lower()
         .replace("-", "_").replace(" ", "_"))
    if s in ("", "ok", "judged", "complete", "completed", "done", "finished", "success"):
        return "ok"
    if s in ("needs_retry", "retry", "failed"):
        return "NEEDS_RETRY"
    if s in ("insufficient_evidence", "insufficient"):
        return "INSUFFICIENT_EVIDENCE"
    return None


def batches() -> list[str]:
    if not os.path.isdir(BATCH_DIR):
        return []
    return [f[:-5] for f in sorted(os.listdir(BATCH_DIR))
            if re.match(r"batch_\d{3}\.json$", f)]


def load_cards(bid: str) -> dict:
    with open(os.path.join(BATCH_DIR, f"{bid}.json"), "r", encoding="utf-8") as fh:
        return {c["pair_id"]: c for c in json.load(fh)["cards"]}


def validate_meta(rec: dict, card: dict) -> str | None:
    if rec.get("schema") != SCHEMA:
        return "schema"
    if rec.get("pair_id") != card["pair_id"]:
        return "pair_id"
    if normalize_label(rec.get("label")) not in LABELS:
        return f"label={rec.get('label')!r}"
    if not isinstance(rec.get("rationale"), str) or len(rec["rationale"].strip()) < 8:
        return "rationale"
    status = normalize_status(rec.get("status"))
    if status is None:
        return f"status={rec.get('status')!r}"
    obj = rec.get("object")
    if card["task_type"] == "documentation_qa":
        if not isinstance(obj, dict):
            return "docqa_missing_object"
        if obj.get("scope") not in OBJECT_SCOPE:
            return "object_scope"
        if obj.get("match") not in OBJECT_MATCH:
            return "object_match"
    for c in rec.get("constraints") or []:
        if c.get("status") not in ("satisfied", "missing", "unconfirmed"):
            return "constraint_status"
    if rec["label"] in POS and status == "ok" and not (rec.get("evidence") or []):
        return "positive_without_evidence"
    return None


def verify_evidence(repo: str, items: list[dict], con) -> tuple[list[dict], list[str]]:
    readme = (cs.get_repo(repo, con) or {}).get("readme") or ""
    out, problems = [], []
    for ev in items or []:
        quote = (ev.get("quote") or "").strip()
        if not quote:
            problems.append("empty_quote")
            continue
        chunk_id = ev.get("chunk_id")
        chunk = cs.get_chunk(chunk_id, con) if chunk_id else None
        check = J.verify_quote(quote, readme, chunk["text"] if chunk else None)
        repaired = False
        if not check.get("ok") and check.get("why") == "not_in_claimed_chunk":
            # quote exists in this repository's README: resolve the real section
            if J.verify_quote(quote, readme, None).get("ok"):
                for sct in cs.repo_sections(repo, con):
                    body = cs.get_chunk(sct["chunk_id"], con)
                    if body and J.norm(quote) in J.norm(body["text"]):
                        chunk_id = sct["chunk_id"]
                        chunk = body
                        repaired = True
                        check = {"ok": True, "why": "wrong_chunk_corrected"}
                        break
        if not check.get("ok"):
            problems.append(check.get("why") or "not_in_readme")
            out.append({"repo": repo, "chunk_id": chunk_id,
                        "heading_path": ev.get("heading_path") or "",
                        "quote": quote[:1000], "quote_verified": False,
                        "quote_check": check})
            continue
        offsets = J._readme_span(readme, J.norm(quote))
        out.append({
            "repo": repo, "chunk_id": chunk_id,
            "heading_path": (chunk["heading_path"] if chunk else ev.get("heading_path") or ""),
            "quote": quote[:1000], "quote_verified": True,
            "quote_repaired": repaired,
            "char_start": offsets[0], "char_end": offsets[1],
            "quote_check": check,
        })
    return out, problems


def ingest(log=print) -> dict:
    dsrlib.ensure_dir(INGEST_DIR)
    existing = {}
    if os.path.isfile(MERGED):
        for r in dsrlib.read_jsonl(MERGED):
            r["status"] = normalize_status(r.get("status")) or "ok"
            r["label"] = normalize_label(r.get("label"))
            if r.get("judge") != "deepseek-flash":
                r.setdefault("worker", r.get("judge"))
                r["judge"] = "deepseek-flash"
            existing[r["pair_id"]] = r
    con = cs.connect()
    stats = Counter()
    problems = []
    new_rows = []
    quote_totals = Counter()
    per_batch = {}

    for bid in batches():
        out = os.path.join(OUT_DIR, f"{bid}.jsonl")
        if not os.path.isfile(out):
            per_batch[bid] = {"status": "missing", "records": 0}
            continue
        cards = load_cards(bid)
        seen = set()
        bstat = Counter()
        for rec in dsrlib.read_jsonl(out):
            pid = rec.get("pair_id")
            if pid not in cards:
                stats["unknown_pair"] += 1
                problems.append({"batch": bid, "pair_id": pid, "why": "unknown_pair"})
                continue
            if pid in seen:
                stats["duplicate_in_batch"] += 1
                continue
            seen.add(pid)
            if pid in existing:
                stats["already_ingested"] += 1
                continue
            why = validate_meta(rec, cards[pid])
            if why:
                stats[f"invalid:{why}"] += 1
                problems.append({"batch": bid, "pair_id": pid, "why": why,
                                 "label": rec.get("label")})
                continue
            status = normalize_status(rec.get("status"))
            label = normalize_label(rec.get("label"))
            if status == "NEEDS_RETRY":
                stats["needs_retry"] += 1
                problems.append({"batch": bid, "pair_id": pid, "why": "NEEDS_RETRY"})
                continue
            card = cards[pid]
            ev, ev_problems = verify_evidence(card["repo"], rec.get("evidence") or [], con)
            quote_totals["checked"] += len(ev)
            quote_totals["verified"] += sum(1 for e in ev if e["quote_verified"])
            quote_totals["repaired"] += sum(1 for e in ev if e.get("quote_repaired"))
            if label in POS and not any(e["quote_verified"] for e in ev):
                stats["invalid:unverifiable_positive_evidence"] += 1
                problems.append({"batch": bid, "pair_id": pid,
                                 "why": "unverifiable_positive_evidence",
                                 "evidence_problems": ev_problems[:3]})
                continue
            for e in ev:
                if not e["quote_verified"] and label in POS:
                    problems.append({"batch": bid, "pair_id": pid,
                                     "why": "partial_evidence", "detail": e["quote_check"]})
            row = {
                "schema": SCHEMA, "pair_id": pid,
                "query_id": card["query_id"], "repo": card["repo"],
                "task_type": card["task_type"], "subtype": card.get("subtype"),
                "label": label,
                "rationale": rec["rationale"][:800],
                "constraints": rec.get("constraints") or [],
                "object": rec.get("object"),
                "evidence": ev,
                "context_used": rec.get("context_used", "excerpt"),
                "judge": "deepseek-flash",
                "worker": rec.get("judge", "unknown"),
                "batch_id": bid, "status": status,
                "rubric_version": rec.get("rubric_version", "phase3d-rubric/v1"),
                "source": "phase3d_blind_judgment",
            }
            new_rows.append(row)
            bstat[label] += 1
            bstat["records"] += 1
            stats[label] += 1
            stats["new"] += 1
        missing = set(cards) - seen
        stats["missing_in_batch"] += len(missing)
        bstat["missing"] = len(missing)
        bstat.setdefault("records", 0)
        per_batch[bid] = {"status": "ok" if not missing else "partial", **dict(bstat)}
        if missing:
            problems.append({"batch": bid, "why": "missing_cards", "n": len(missing)})

    con.close()
    if new_rows or existing:
        all_rows = list(existing.values()) + new_rows
        all_rows.sort(key=lambda r: r["pair_id"])
        dsrlib.write_jsonl(MERGED, all_rows)
    total = len(existing) + len(new_rows)
    report = {
        "ingest_version": "phase3d-ingest/v1",
        "batches_total": len(batches()),
        "batches_complete": sum(1 for b in per_batch.values() if b["status"] == "ok"),
        "new_records": len(new_rows), "total_records": total,
        "label_counts_new": {l: stats[l] for l in LABELS},
        "status_counts": {"needs_retry": stats["needs_retry"]},
        "quote_verification": dict(quote_totals),
        "problems": problems[:200], "problem_count": len(problems),
        "per_batch": per_batch,
    }
    dsrlib.write_json(REPORT, report)
    dsrlib.write_json(QUOTES, {
        "quotes_checked": quote_totals["checked"],
        "quotes_verified": quote_totals["verified"],
        "quotes_repaired": quote_totals["repaired"],
        "verification_rate": (round(quote_totals["verified"] / quote_totals["checked"], 4)
                              if quote_totals["checked"] else None),
        "problems": [p for p in problems if p.get("why") in
                     ("invalid:unverifiable_positive_evidence", "partial_evidence")][:100],
    })
    log(f"ingested {len(new_rows)} new; total {total}")
    log(f"  labels: {dict(stats)}")
    log(f"  quotes: {quote_totals['verified']}/{quote_totals['checked']} verified, "
        f"{quote_totals['repaired']} repaired")
    return report


def status(log=print) -> dict:
    done, pending, partial = [], [], []
    have = {}
    if os.path.isfile(MERGED):
        have = {r["pair_id"]: r for r in dsrlib.read_jsonl(MERGED)}
    for bid in batches():
        cards = load_cards(bid)
        out = os.path.join(OUT_DIR, f"{bid}.jsonl")
        if not os.path.isfile(out):
            pending.append(bid)
            continue
        got = {r.get("pair_id") for r in dsrlib.read_jsonl(out)}
        if set(cards) <= got:
            done.append(bid)
        else:
            partial.append({"batch": bid, "missing": len(set(cards) - got)})
    log(f"batches: {len(done)} done, {len(pending)} pending, {len(partial)} partial")
    log(f"ingested records: {len(have)}")
    if pending:
        log(f"  next pending: {pending[:10]}")
    return {"done": done, "pending": pending, "partial": partial, "ingested": len(have)}


def summary(log=print) -> dict:
    """Cumulative summary of the merged validation set (all ingested records)."""
    rows = list(dsrlib.read_jsonl(MERGED)) if os.path.isfile(MERGED) else []
    batches = load_batch_meta()
    by_label = Counter(r["label"] for r in rows)
    by_task = Counter(r["task_type"] for r in rows)
    by_status = Counter(r["status"] for r in rows)
    by_object = Counter((r.get("object") or {}).get("match") for r in rows)
    quotes = [e for r in rows for e in (r.get("evidence") or [])]
    pos = [r for r in rows if r["label"] in POS]
    payload = {
        "summary_version": "phase3d-judgment-summary/v1",
        "batches_total": len(batches), "records": len(rows),
        "distinct_pairs": len({r["pair_id"] for r in rows}),
        "by_label": dict(by_label), "by_task_type": dict(by_task),
        "by_status": dict(by_status), "by_object_match": dict(by_object),
        "execution_failures": by_status.get("NEEDS_RETRY", 0),
        "insufficient_evidence": by_status.get("INSUFFICIENT_EVIDENCE", 0),
        "true_negatives": by_label.get("not_relevant", 0),
        "positives": len(pos),
        "positives_with_verified_evidence": sum(
            1 for r in pos if any(e["quote_verified"] for e in r["evidence"])),
        "quotes_total": len(quotes),
        "quotes_verified": sum(1 for e in quotes if e["quote_verified"]),
        "quotes_repaired": sum(1 for e in quotes if e.get("quote_repaired")),
        "context_used": dict(Counter(r["context_used"] for r in rows)),
        "workers": len({r.get("worker") for r in rows}),
        "batches": batches,
    }
    dsrlib.write_json(os.path.join(INGEST_DIR, "JUDGMENT_SUMMARY.json"), payload)
    log(f"summary: {len(rows)} records, {len(quotes)} quotes "
        f"({payload['quotes_verified']} verified)")
    return payload


def load_batch_meta() -> list[dict]:
    out = []
    for bid in batches():
        payload = json.load(open(os.path.join(BATCH_DIR, f"{bid}.json"), encoding="utf-8"))
        out.append({"batch_id": bid, "cards": payload["n_cards"],
                    "queries": payload.get("query_ids")})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ingest", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.ingest:
        rep = ingest()
        print(json.dumps({k: rep[k] for k in
                          ("batches_complete", "new_records", "total_records",
                           "label_counts_new", "problem_count",
                           "quote_verification")}, indent=2))
    if args.summary:
        print(json.dumps(summary(), indent=2)[:3000])
    if args.status:
        status()
    if not (args.ingest or args.status or args.summary):
        status()
    return 0


if __name__ == "__main__":
    sys.exit(main())
