#!/usr/bin/env python3
"""Phase 3D — 10% blind re-judging, agreement statistics and adjudication.

Sampling is fixed by the protocol: new pairs sorted by
``sha256(pair_id + "phase3d-recheck-2026-12-06")``, first ``ceil(0.10 * N)``.
The second judge sees the same card as the first judge and never sees the first
label. Disagreements go to a third judge that sees the question, the frozen
README and both labels (order salted), not the rationales.

    python scripts/phase3d_recheck.py --build
    python scripts/phase3d_recheck.py --ingest
    python scripts/phase3d_recheck.py --agreement
    python scripts/phase3d_recheck.py --build-adjudication
    python scripts/phase3d_recheck.py --ingest-adjudication
    python scripts/phase3d_recheck.py --status
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import dsrlib  # noqa: E402
import phase3c_judging as J  # noqa: E402
import phase3d_ingest as ING  # noqa: E402

BASE = os.path.join(dsrlib.DATA, "phase3d_test")
BATCH_DIR = os.path.join(BASE, "batches")
PRIMARY = os.path.join(BASE, "judgments", "judgments_new.jsonl")
RECHECK = os.path.join(BASE, "recheck")
RC_BATCH = os.path.join(RECHECK, "batches")
RC_OUT = os.path.join(RECHECK, "out")
RC_MERGED = os.path.join(RECHECK, "recheck.jsonl")
ADJ = os.path.join(BASE, "adjudication")
ADJ_BATCH = os.path.join(ADJ, "batches")
ADJ_OUT = os.path.join(ADJ, "out")
ADJ_MERGED = os.path.join(ADJ, "adjudication.jsonl")
RESULT_DIR = os.path.join(dsrlib.RESULTS, "phase3d_test", "recheck")
AGREEMENT = os.path.join(RESULT_DIR, "AGREEMENT.json")
SAMPLE_SEED = "phase3d-recheck-2026-12-06"
RATE = 0.10
SCHEMA = "phase3d-judgment/v1"
ADJ_SCHEMA = "phase3d-adjudication/v1"
LABELS = ("relevant", "partially_relevant", "not_relevant", "ambiguous")
MAX_CARDS = 24


def load_primary() -> dict:
    if not os.path.isfile(PRIMARY):
        raise SystemExit("no primary judgments yet")
    return {r["pair_id"]: r for r in dsrlib.read_jsonl(PRIMARY)}


def sample_ids(primary: dict) -> list[str]:
    n = math.ceil(RATE * len(primary))
    ranked = sorted(primary, key=lambda pid: hashlib.sha256(
        f"{pid}\x1f{SAMPLE_SEED}".encode("utf-8")).hexdigest())
    return ranked[:n]


def card_index() -> dict:
    import re
    out = {}
    for f in sorted(os.listdir(BATCH_DIR)):
        if not re.match(r"batch_\d{3}\.json$", f):
            continue
        for c in json.load(open(os.path.join(BATCH_DIR, f), encoding="utf-8"))["cards"]:
            out[c["pair_id"]] = c
    return out


def build() -> dict:
    dsrlib.ensure_dir(RC_BATCH)
    dsrlib.ensure_dir(RC_OUT)
    primary = load_primary()
    ids = sample_ids(primary)
    cards = card_index()
    missing = [p for p in ids if p not in cards]
    if missing:
        raise SystemExit(f"{len(missing)} sampled pairs have no card: {missing[:3]}")
    groups = defaultdict(list)
    for pid in ids:
        groups[cards[pid]["query_id"]].append(cards[pid])
    batches, cur, cur_n = [], [], 0

    def flush():
        nonlocal cur, cur_n
        if not cur:
            return
        bid = f"recheck_{len(batches):03d}"
        payload = {"batch_id": bid, "schema": SCHEMA, "rubric_version": "phase3d-rubric/v1",
                   "n_cards": sum(len(c) for _, c in cur),
                   "query_ids": [q for q, _ in cur],
                   "cards": [c for _, cs_ in cur for c in cs_]}
        dsrlib.write_json(os.path.join(RC_BATCH, f"{bid}.json"), payload)
        batches.append(bid)
        cur, cur_n = [], 0

    for qid in sorted(groups):
        cs_ = groups[qid]
        if cur_n + len(cs_) > MAX_CARDS:
            flush()
        cur.append((qid, cs_))
        cur_n += len(cs_)
    flush()
    dsrlib.write_json(os.path.join(RECHECK, "SAMPLE.json"), {
        "version": "phase3d-recheck-sample/v1",
        "seed": SAMPLE_SEED, "rate": RATE, "primary_pairs": len(primary),
        "sampled": len(ids), "batches": batches,
        "pair_ids": ids, "sampled_by_task": dict(Counter(primary[p]["task_type"] for p in ids)),
        "sampled_by_label": dict(Counter(primary[p]["label"] for p in ids)),
    })
    return {"sampled": len(ids), "batches": len(batches), "cards": sum(len(c) for c in groups.values())}


def validate_and_collect(batch_dir: str, out_dir: str, schema: str) -> tuple[list[dict], list[dict]]:
    rows, problems = [], []
    con = cs.connect()
    for f in sorted(os.listdir(batch_dir)) if os.path.isdir(batch_dir) else []:
        if not f.endswith(".json"):
            continue
        bid = f[:-5]
        payload = json.load(open(os.path.join(batch_dir, f), encoding="utf-8"))
        cards = {c["pair_id"]: c for c in payload["cards"]}
        out = os.path.join(out_dir, f"{bid}.jsonl")
        if not os.path.isfile(out):
            problems.append({"batch": bid, "why": "missing"})
            continue
        for rec in dsrlib.read_jsonl(out):
            pid = rec.get("pair_id")
            if pid not in cards:
                problems.append({"batch": bid, "why": "unknown_pair", "pair_id": pid})
                continue
            card = cards[pid]
            why = ING.validate_meta(rec, card) if schema == SCHEMA else None
            if schema == ADJ_SCHEMA:
                if rec.get("schema") != ADJ_SCHEMA:
                    why = "schema"
                elif rec.get("label") not in LABELS:
                    why = "label"
                elif len((rec.get("rationale") or "").strip()) < 8:
                    why = "rationale"
            if why:
                problems.append({"batch": bid, "why": why, "pair_id": pid})
                continue
            ev, ev_problems = ING.verify_evidence(card["repo"], rec.get("evidence") or [], con)
            if rec["label"] in ING.POS and not any(e["quote_verified"] for e in ev):
                problems.append({"batch": bid, "pair_id": pid,
                                 "why": "unverifiable_positive_evidence"})
                continue
            rows.append({
                "schema": schema, "pair_id": pid, "query_id": card["query_id"],
                "repo": card["repo"], "task_type": card["task_type"],
                "label": rec["label"], "rationale": (rec.get("rationale") or "")[:800],
                "constraints": rec.get("constraints") or [],
                "object": rec.get("object"), "evidence": ev,
                "context_used": rec.get("context_used", "excerpt"),
                "judge": rec.get("judge", "unknown"), "batch_id": bid,
                "source": "phase3d_recheck" if schema == SCHEMA else "adjudication",
            })
    con.close()
    return rows, problems


def ingest() -> dict:
    dsrlib.ensure_dir(RECHECK)
    sample = json.load(open(os.path.join(RECHECK, "SAMPLE.json"), encoding="utf-8"))
    rows, problems = validate_and_collect(RC_BATCH, RC_OUT, SCHEMA)
    by = {r["pair_id"]: r for r in rows}
    missing = [p for p in sample["pair_ids"] if p not in by]
    dsrlib.write_jsonl(RC_MERGED, sorted(by.values(), key=lambda r: r["pair_id"]))
    report = {"expected": len(sample["pair_ids"]), "ingested": len(by),
              "missing": len(missing), "problems": problems[:100],
              "problem_count": len(problems)}
    dsrlib.write_json(os.path.join(RECHECK, "RECHECK_INGEST.json"), report)
    return report


def agreement() -> dict:
    primary = load_primary()
    sample = json.load(open(os.path.join(RECHECK, "SAMPLE.json"), encoding="utf-8"))
    second = {r["pair_id"]: r for r in dsrlib.read_jsonl(RC_MERGED)}
    ids = [p for p in sample["pair_ids"] if p in primary and p in second]
    idx = {l: i for i, l in enumerate(LABELS)}
    conf = [[0] * len(LABELS) for _ in LABELS]
    for pid in ids:
        a, b = primary[pid]["label"], second[pid]["label"]
        conf[idx[a]][idx[b]] += 1
    n = len(ids)
    agree = sum(conf[i][i] for i in range(len(LABELS)))
    po = agree / n if n else 0.0
    row_tot = [sum(r) for r in conf]
    col_tot = [sum(conf[i][j] for i in range(len(LABELS))) for j in range(len(LABELS))]
    pe = sum(row_tot[i] * col_tot[i] for i in range(len(LABELS))) / (n * n) if n else 0.0
    kappa = (po - pe) / (1 - pe) if n and pe < 1 else 0.0
    per_class = {}
    for i, l in enumerate(LABELS):
        denom = row_tot[i] + col_tot[i] - conf[i][i]
        per_class[l] = round(conf[i][i] / denom, 4) if denom else None
    disagreements = [{"pair_id": p, "first": primary[p]["label"], "second": second[p]["label"]}
                     for p in ids if primary[p]["label"] != second[p]["label"]]
    if kappa >= 0.60:
        decision = "pass"
    elif kappa >= 0.45:
        decision = "rubric_review"
    else:
        decision = "full_rejudge"
    report = {
        "agreement_version": "phase3d-agreement/v1",
        "n": n, "labels": list(LABELS),
        "confusion_matrix": {"rows": "first judge (primary)", "cols": "second judge",
                             "labels": list(LABELS), "matrix": conf},
        "observed_agreement": round(po, 4),
        "expected_agreement": round(pe, 4),
        "cohen_kappa": round(kappa, 4),
        "per_class_agreement": per_class,
        "disagreements": disagreements,
        "disagreement_count": len(disagreements),
        "thresholds": {"pass": 0.60, "rubric_review": 0.45},
        "decision": decision,
        "note": "four-class Cohen's kappa over the blind 10% sample; no human review",
    }
    dsrlib.ensure_dir(RESULT_DIR)
    dsrlib.write_json(AGREEMENT, report)
    return report


def build_adjudication() -> dict:
    dsrlib.ensure_dir(ADJ_BATCH)
    dsrlib.ensure_dir(ADJ_OUT)
    agr = json.load(open(AGREEMENT, encoding="utf-8"))
    primary = load_primary()
    second = {r["pair_id"]: r for r in dsrlib.read_jsonl(RC_MERGED)}
    cards = card_index()
    groups = defaultdict(list)
    for d in agr["disagreements"]:
        card = dict(cards[d["pair_id"]])
        labels = [d["first"], d["second"]]
        order = hashlib.sha256(
            f"{d['pair_id']}\x1fphase3d-adjudication-order\x1f2026-12-06".encode()).hexdigest()
        if int(order[:2], 16) % 2:
            labels = labels[::-1]
        card["two_labels"] = labels
        card["label_policy"] = ("These are two independent machine labels for the same card, "
                                "shown in random order. Decide the label yourself from the "
                                "question and the frozen README; the labels are not evidence.")
        groups[card["query_id"]].append(card)
    batches, cur, cur_n = [], [], 0

    def flush():
        nonlocal cur, cur_n
        if not cur:
            return
        bid = f"adj_{len(batches):03d}"
        payload = {"batch_id": bid, "schema": ADJ_SCHEMA,
                   "rubric_version": "phase3d-rubric/v1",
                   "n_cards": sum(len(c) for _, c in cur),
                   "query_ids": [q for q, _ in cur],
                   "cards": [c for _, cs_ in cur for c in cs_]}
        dsrlib.write_json(os.path.join(ADJ_BATCH, f"{bid}.json"), payload)
        batches.append(bid)
        cur, cur_n = [], 0

    for qid in sorted(groups):
        cs_ = groups[qid]
        if cur_n + len(cs_) > MAX_CARDS:
            flush()
        cur.append((qid, cs_))
        cur_n += len(cs_)
    flush()
    dsrlib.write_json(os.path.join(ADJ, "ADJUDICATION_MANIFEST.json"), {
        "version": "phase3d-adjudication-manifest/v1",
        "disagreements": len(agr["disagreements"]), "batches": batches})
    return {"disagreements": len(agr["disagreements"]), "batches": len(batches)}


def ingest_adjudication() -> dict:
    dsrlib.ensure_dir(ADJ)
    rows, problems = validate_and_collect(ADJ_BATCH, ADJ_OUT, ADJ_SCHEMA)
    by = {r["pair_id"]: r for r in rows}
    dsrlib.write_jsonl(ADJ_MERGED, sorted(by.values(), key=lambda r: r["pair_id"]))
    report = {"ingested": len(by), "problems": problems[:100],
              "problem_count": len(problems)}
    dsrlib.write_json(os.path.join(ADJ, "ADJUDICATION_INGEST.json"), report)
    return report


def status() -> dict:
    def count(bdir, odir):
        import re
        if not os.path.isdir(bdir):
            return (0, 0)
        bs = [f for f in os.listdir(bdir) if re.match(r"(batch|recheck|adj)_\d{3}\.json$", f)]
        done = 0
        for f in bs:
            out = os.path.join(odir, f.replace(".json", ".jsonl"))
            if os.path.isfile(out):
                want = {c["pair_id"] for c in json.load(open(
                    os.path.join(bdir, f), encoding="utf-8"))["cards"]}
                got = {r["pair_id"] for r in dsrlib.read_jsonl(out)}
                done += 1 if want <= got else 0
        return (done, len(bs))
    rd, rt = count(RC_BATCH, RC_OUT)
    ad, at = count(ADJ_BATCH, ADJ_OUT)
    print(f"recheck batches {rd}/{rt}; adjudication batches {ad}/{at}")
    return {"recheck": [rd, rt], "adjudication": [ad, at]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--ingest", action="store_true")
    ap.add_argument("--agreement", action="store_true")
    ap.add_argument("--build-adjudication", action="store_true")
    ap.add_argument("--ingest-adjudication", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.build:
        print(json.dumps(build(), indent=2))
    if args.ingest:
        print(json.dumps(ingest(), indent=2))
    if args.agreement:
        print(json.dumps(agreement(), indent=2)[:4000])
    if args.build_adjudication:
        print(json.dumps(build_adjudication(), indent=2))
    if args.ingest_adjudication:
        print(json.dumps(ingest_adjudication(), indent=2))
    if args.status:
        status()
    return 0


if __name__ == "__main__":
    sys.exit(main())
