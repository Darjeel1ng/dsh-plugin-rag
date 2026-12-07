#!/usr/bin/env python3
"""Phase 3C judge consistency: 10% blind re-judge, Cohen's kappa, adjudication.

Protocol (``configs/phase3c_judging.json`` §consistency):

1. sample 10% of the new pairs by ``sha256(pair_id + seed)``, sorted;
2. build recheck batches that are blinded exactly like the first pass — the second
   judge never sees the first verdict, the retriever, the rank or the seed status;
3. compute Cohen's kappa over the four labels plus raw agreement and the
   disagreement matrix;
4. disagreements go to a third adjudicator whose label wins and is stored with
   ``source=adjudication``.

    python scripts/phase3c_recheck.py --build
    python scripts/phase3c_recheck.py --status
    python scripts/phase3c_recheck.py --ingest
    python scripts/phase3c_recheck.py --kappa
    python scripts/phase3c_recheck.py --build-adjudication
    python scripts/phase3c_recheck.py --ingest-adjudication
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import phase3c_judging as J  # noqa: E402

BASE = os.path.join(dsrlib.DATA, "phase3c")
RECHECK_BATCH = os.path.join(BASE, "recheck", "batches")
RECHECK_OUT = os.path.join(BASE, "recheck", "out")
ADJ_BATCH = os.path.join(BASE, "recheck", "adjudication")
PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
SEED = "phase3c-recheck-2026-12-05"
RATE = 0.10
LABELS = J.LABELS


def sample_pairs() -> list[str]:
    pool = {r["pair_id"]: r for r in dsrlib.read_jsonl(J.POOL)
            if r["pool_status"] == "new_to_judge"}
    ordered = sorted(pool, key=lambda pid: hashlib.sha256(
        f"{pid}\x1f{SEED}".encode("utf-8")).hexdigest())
    k = max(1, int(round(RATE * len(ordered))))
    return ordered[:k]


def build(batch_size: int = 12, force: bool = False, log=print) -> dict:
    dsrlib.ensure_dir(RECHECK_BATCH)
    dsrlib.ensure_dir(RECHECK_OUT)
    picked = set(sample_pairs())
    pool = {r["pair_id"]: r for r in dsrlib.read_jsonl(J.POOL)}
    con = J.cs.connect()
    cache: dict = {}
    rows = [pool[p] for p in sorted(picked)]
    existing = [f for f in os.listdir(RECHECK_BATCH) if f.endswith(".json")]
    if existing and not force:
        log(f"{len(existing)} recheck batches already exist")
    else:
        for f in existing:
            os.remove(os.path.join(RECHECK_BATCH, f))
        n = 0
        for b in range(0, len(rows), batch_size):
            chunk = rows[b:b + batch_size]
            cards = [J.build_card(r, con, cache) for r in chunk]
            dsrlib.write_json(os.path.join(RECHECK_BATCH, f"recheck_{b//batch_size:03d}.json"),
                              {"batch_id": f"recheck_{b//batch_size:03d}",
                               "schema": J.SCHEMA, "rubric_version": J.RUBRIC_VERSION,
                               "n_cards": len(cards), "cards": cards})
            n += 1
        log(f"wrote {n} recheck batches covering {len(rows)} pairs "
            f"({RATE:.0%} of 1789)")
    con.close()
    return {"pairs": len(rows), "batches": len([f for f in os.listdir(RECHECK_BATCH)
                                                if f.endswith('.json')])}


def _ingest_dir(batch_dir: str, out_dir: str, dest: str, log=print) -> dict:
    dsrlib.ensure_dir(os.path.dirname(dest))
    merged: dict[str, dict] = {}
    if os.path.isfile(dest):
        for r in dsrlib.read_jsonl(dest):
            merged[r["pair_id"]] = r
    added = 0
    bad = 0
    con = J.cs.connect()
    for f in sorted(os.listdir(batch_dir)):
        if not f.endswith(".json"):
            continue
        with open(os.path.join(batch_dir, f), "r", encoding="utf-8") as fh:
            cards = {c["pair_id"]: c for c in json.load(fh)["cards"]}
        out = os.path.join(out_dir, f.replace(".json", ".jsonl"))
        if not os.path.isfile(out):
            continue
        for rec in dsrlib.read_jsonl(out):
            pid = rec.get("pair_id")
            if pid not in cards or pid in merged:
                continue
            ok, why = J._validate(rec, cards[pid])
            if not ok:
                bad += 1
                continue
            card = cards[pid]
            readme = (J.cs.get_repo(card["repo"], con) or {}).get("readme") or ""
            evs = []
            for ev in rec.get("evidence") or []:
                chunk = J.cs.get_chunk(ev["chunk_id"], con) if ev.get("chunk_id") else None
                chk = J.verify_quote(ev.get("quote", ""), readme,
                                     chunk["text"] if chunk else None)
                evs.append({"repo": card["repo"], "chunk_id": ev.get("chunk_id"),
                            "heading_path": ev.get("heading_path"),
                            "quote": ev.get("quote", "")[:1000],
                            "quote_verified": chk["ok"], "quote_check": chk})
            merged[pid] = {"pair_id": pid, "query_id": card["query_id"],
                           "repo": card["repo"], "label": rec["label"],
                           "rationale": rec.get("rationale", "")[:600],
                           "constraints": rec.get("constraints") or [],
                           "evidence": evs,
                           "context_used": rec.get("context_used", "excerpt"),
                           "judge": rec.get("judge", "unknown")}
            added += 1
    con.close()
    dsrlib.write_jsonl(dest, sorted(merged.values(), key=lambda r: r["pair_id"]))
    log(f"ingested {added} new records -> {dest} (total {len(merged)}, invalid {bad})")
    return {"added": added, "total": len(merged), "invalid": bad}


def ingest_recheck(log=print) -> dict:
    return _ingest_dir(RECHECK_BATCH, RECHECK_OUT,
                       os.path.join(PHASE3C, "recheck.jsonl"), log)


def ingest_adjudication(log=print) -> dict:
    return _ingest_dir(ADJ_BATCH, os.path.join(BASE, "recheck", "adj_out"),
                       os.path.join(PHASE3C, "adjudication.jsonl"), log)


def kappa(log=print) -> dict:
    first = {r["pair_id"]: r for r in dsrlib.read_jsonl(
        os.path.join(PHASE3C, "judgments_new.jsonl"))}
    second = {r["pair_id"]: r for r in dsrlib.read_jsonl(
        os.path.join(PHASE3C, "recheck.jsonl"))}
    common = sorted(set(first) & set(second))
    if not common:
        raise SystemExit("no overlapping pairs between first pass and recheck")
    a = [first[p]["label"] for p in common]
    b = [second[p]["label"] for p in common]
    n = len(common)
    agree = sum(1 for x, y in zip(a, b) if x == y)
    po = agree / n
    ca, cb = Counter(a), Counter(b)
    pe = sum((ca[k] / n) * (cb[k] / n) for k in LABELS)
    k = (po - pe) / (1 - pe) if pe < 1 else 1.0
    confusion = Counter((x, y) for x, y in zip(a, b))
    disagreements = [{"pair_id": p, "first": first[p]["label"],
                      "second": second[p]["label"],
                      "query_id": first[p]["query_id"], "repo": first[p]["repo"]}
                     for p in common if first[p]["label"] != second[p]["label"]]
    divergence = Counter((d["first"], d["second"]) for d in disagreements)
    per_class = {}
    for lab in LABELS:
        idx = [i for i, x in enumerate(a) if x == lab]
        if idx:
            per_class[lab] = round(sum(1 for i in idx if b[i] == lab) / len(idx), 4)
    result = {
        "n_pairs": n,
        "rate_of_new_pairs": round(n / len(first), 4),
        "raw_agreement": round(po, 4),
        "cohen_kappa": round(k, 4),
        "expected_agreement": round(pe, 4),
        "agreement_by_class": per_class,
        "label_distribution_first": dict(ca),
        "label_distribution_second": dict(cb),
        "confusion": {f"{x}->{y}": c for (x, y), c in sorted(confusion.items())},
        "disagreements": len(disagreements),
        "divergence_types": {f"{x}->{y}": c for (x, y), c in divergence.most_common()},
        "disagreement_pairs": disagreements,
        "policy": "kappa < 0.60 triggers rubric review; < 0.45 forces a full re-judge",
        "verdict": ("acceptable" if k >= 0.60 else
                    ("rubric_review" if k >= 0.45 else "rejudge_required")),
    }
    dsrlib.write_json(os.path.join(PHASE3C, "judge_agreement.json"), result)
    log(f"n={n}  raw agreement={po:.4f}  Cohen's kappa={k:.4f}  "
        f"disagreements={len(disagreements)}  -> {result['verdict']}")
    if divergence:
        log(f"  main divergence types: {dict(divergence.most_common(5))}")
    return result


def build_adjudication(log=print) -> dict:
    path = os.path.join(PHASE3C, "judge_agreement.json")
    with open(path, "r", encoding="utf-8") as fh:
        agree = json.load(fh)
    dsrlib.ensure_dir(ADJ_BATCH)
    dsrlib.ensure_dir(os.path.join(BASE, "recheck", "adj_out"))
    pool = {r["pair_id"]: r for r in dsrlib.read_jsonl(J.POOL)}
    # rebuild cards from the provenance pool (the judge still does not see provenance:
    # only the question, repo and frozen text are placed on the card)
    con = J.cs.connect()
    cache: dict = {}
    existing = [f for f in os.listdir(ADJ_BATCH) if f.endswith(".json")]
    for f in existing:
        os.remove(os.path.join(ADJ_BATCH, f))
    pairs = agree["disagreement_pairs"]
    n = 0
    for b in range(0, len(pairs), 12):
        chunk = pairs[b:b + 12]
        cards = []
        for d in chunk:
            card = J.build_card(pool[d["pair_id"]], con, cache)
            card["first_verdict"] = {"label": d["first"]}
            card["second_verdict"] = {"label": d["second"]}
            card["adjudication_instruction"] = (
                "Two judges disagreed. Decide the label yourself from the frozen README; "
                "do not simply pick one side. Emit the standard judgment schema.")
            cards.append(card)
        dsrlib.write_json(os.path.join(ADJ_BATCH, f"adj_{b//12:03d}.json"),
                          {"batch_id": f"adj_{b//12:03d}", "schema": J.SCHEMA,
                           "rubric_version": J.RUBRIC_VERSION, "n_cards": len(cards),
                           "cards": cards})
        n += 1
    con.close()
    log(f"wrote {n} adjudication batches for {len(pairs)} disagreements")
    return {"batches": n, "pairs": len(pairs)}


def status(log=print) -> dict:
    def count(batch_dir, out_dir):
        total = done = 0
        if not os.path.isdir(batch_dir):
            return 0, 0
        for f in sorted(os.listdir(batch_dir)):
            if not f.endswith(".json"):
                continue
            total += 1
            if os.path.isfile(os.path.join(out_dir, f.replace(".json", ".jsonl"))):
                done += 1
        return done, total

    r_done, r_total = count(RECHECK_BATCH, RECHECK_OUT)
    a_done, a_total = count(ADJ_BATCH, os.path.join(BASE, "recheck", "adj_out"))
    log(f"recheck batches: {r_done}/{r_total}   adjudication batches: {a_done}/{a_total}")
    return {"recheck_done": r_done, "recheck_total": r_total,
            "adjudication_done": a_done, "adjudication_total": a_total}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--ingest", action="store_true")
    ap.add_argument("--kappa", action="store_true")
    ap.add_argument("--build-adjudication", action="store_true")
    ap.add_argument("--ingest-adjudication", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.build:
        print(json.dumps(build(), indent=2))
    if args.status:
        status()
    if args.ingest:
        print(json.dumps(ingest_recheck(), indent=2))
    if args.kappa:
        print(json.dumps({k: v for k, v in kappa().items()
                          if k != "disagreement_pairs"}, indent=2)[:2500])
    if args.build_adjudication:
        print(json.dumps(build_adjudication(), indent=2))
    if args.ingest_adjudication:
        print(json.dumps(ingest_adjudication(), indent=2))
    if not any(vars(args).values()):
        status()
    return 0


if __name__ == "__main__":
    sys.exit(main())
