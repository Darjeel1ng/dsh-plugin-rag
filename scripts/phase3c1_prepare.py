#!/usr/bin/env python3
"""Phase 3C targeted revision — prepare the docQA object-identity re-review.

Scope: the 197 docQA pairs that Phase 3C newly judged ``relevant`` (85) or
``partially_relevant`` (112), across 48 queries.

Why a second pass
-----------------
Phase 3C's judge cards carried the question, the candidate repository and its
README — but **not which plugin the question was about**. 39 of the 48 docQA
questions name the plugin verbatim; the other 9 do not ("the install block for
the hacker terminal theme"). Without the target, a judge can only compare
categories, so a Terraria theme or a sibling ``dsh-browser-mode`` plugin could be
credited with answering a question about a different plugin. That is the defect
this pass fixes.

What changes in the card
------------------------
* cards are grouped **by query**, so the judge sees all candidates for one
  question and can compare which one is the named plugin;
* the card carries ``target_plugin`` (the benchmark's seed repository for the
  question) as the plugin the user had in mind — necessary context, not
  retrieval provenance;
* still hidden: the old label, which retriever found the candidate, at what rank,
  and whether it is a seed.

    python scripts/phase3c1_prepare.py --build
    python scripts/phase3c1_prepare.py --status
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import phase3c_judging as J  # noqa: E402

BASE = os.path.join(dsrlib.DATA, "phase3c")
REV_DIR = os.path.join(BASE, "revision")
REV_BATCH = os.path.join(REV_DIR, "batches")
REV_OUT = os.path.join(REV_DIR, "out")
PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
V31_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3_1")
POOL = os.path.join(hybridlib.RESULTS_DIR, "phase3c_pool_dev_v1.jsonl")

RUBRIC_VERSION = "phase3c1-docqa-object/v1"
SCHEMA = "phase3c1-review/v1"
QUERIES_PER_BATCH = 4


def load_v3() -> dict:
    return {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V3_DIR, "eval_dev.jsonl"))}


def targets() -> dict[str, list[dict]]:
    """The 197 docQA positives Phase 3C added, grouped by query."""
    v3 = load_v3()
    judged = list(dsrlib.read_jsonl(os.path.join(V3_DIR, "judged_pairs_v3.jsonl")))
    by_q: dict[str, list[dict]] = defaultdict(list)
    for r in judged:
        if r["source"] not in ("phase3c_blind_judgment", "adjudication"):
            continue
        if r["label"] not in ("relevant", "partially_relevant"):
            continue
        if v3[r["query_id"]]["task_type"] != "documentation_qa":
            continue
        by_q[r["query_id"]].append(r)
    return by_q


def build(force: bool = False, log=print) -> dict:
    dsrlib.ensure_dir(REV_BATCH)
    dsrlib.ensure_dir(REV_OUT)
    v3 = load_v3()
    by_q = targets()
    pool = {r["pair_id"]: r for r in dsrlib.read_jsonl(POOL)}

    existing = [f for f in os.listdir(REV_BATCH) if f.endswith(".json")]
    if existing and not force:
        log(f"{len(existing)} revision batches already exist")
    else:
        for f in existing:
            os.remove(os.path.join(REV_BATCH, f))
        con = cs.connect()
        cache: dict = {}
        qids = sorted(by_q)
        n = 0
        for b in range(0, len(qids), QUERIES_PER_BATCH):
            chunk = qids[b:b + QUERIES_PER_BATCH]
            cards = []
            for qid in chunk:
                q = v3[qid]
                seed = (q.get("seed_repos") or [None])[0]
                candidates = []
                for r in sorted(by_q[qid], key=lambda x: x["repo"]):
                    row = pool.get(f"{qid}__{r['repo'].replace('/', '_')}")
                    if row is None:
                        continue
                    card = J.build_card(row, con, cache)
                    candidates.append({
                        "pair_id": card["pair_id"],
                        "repo": card["repo"],
                        "repo_description": card["repo_description"],
                        "repo_language": card["repo_language"],
                        "readme_chars": card["readme_chars"],
                        "headings": card["headings"],
                        "excerpt_mode": card["excerpt_mode"],
                        "readme_excerpt": card["readme_excerpt"],
                        "surfaced_passage": card["surfaced_passage"],
                        "full_readme_command": card["full_readme_command"],
                    })
                cards.append({
                    "query_id": qid,
                    "query": q["query"],
                    "subtype": q.get("subtype"),
                    "difficulty": q.get("difficulty"),
                    "target_plugin": seed,
                    "target_plugin_note": (
                        "The question is about this plugin. It is given because several "
                        "questions refer to 'the plugin' or 'the theme' without naming it."),
                    "candidates": candidates,
                })
            bid = f"rev_{b // QUERIES_PER_BATCH:03d}"
            dsrlib.write_json(os.path.join(REV_BATCH, f"{bid}.json"),
                              {"batch_id": bid, "schema": SCHEMA,
                               "rubric_version": RUBRIC_VERSION,
                               "n_queries": len(cards),
                               "n_pairs": sum(len(c["candidates"]) for c in cards),
                               "cards": cards})
            n += 1
        con.close()
        log(f"wrote {n} revision batches covering {len(by_q)} queries")

    files = sorted(f for f in os.listdir(REV_BATCH) if f.endswith(".json"))
    pairs = 0
    for f in files:
        with open(os.path.join(REV_BATCH, f), "r", encoding="utf-8") as fh:
            pairs += json.load(fh)["n_pairs"]
    return {"batches": len(files), "queries": len(by_q), "pairs": pairs}


def status(log=print) -> dict:
    files = sorted(f for f in os.listdir(REV_BATCH) if f.endswith(".json")) \
        if os.path.isdir(REV_BATCH) else []
    done, pending = [], []
    for f in files:
        out = os.path.join(REV_OUT, f.replace(".json", ".jsonl"))
        if os.path.isfile(out) and os.path.getsize(out) > 0:
            with open(os.path.join(REV_BATCH, f), "r", encoding="utf-8") as fh:
                want = {c["pair_id"] for q in json.load(fh)["cards"]
                        for c in q["candidates"]}
            got = {r.get("pair_id") for r in dsrlib.read_jsonl(out)}
            (done if want <= got else pending).append(f)
        else:
            pending.append(f)
    log(f"revision batches: {len(done)} done, {len(pending)} pending")
    return {"done": done, "pending": pending}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.build:
        print(json.dumps(build(args.force), indent=2))
    if args.status or not args.build:
        status()
    return 0


if __name__ == "__main__":
    sys.exit(main())
