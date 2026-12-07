#!/usr/bin/env python3
"""Prepare quote-selection inputs for the decision list.

The heuristic sentence picker in build_decision_list.py sometimes grabs a
negated sentence that has nothing to do with the row. For the rows a human will
actually adjudicate (priority 1-3) we instead hand an independent agent a short
list of candidate sentences from the right README and let it pick the one that
supports or refutes the row — the agent may only choose verbatim candidates, or
answer "evidence insufficient".

    python scripts/build_quote_candidates.py --max-priority 3 --per-batch 22
    -> data/audit/quote_input/batch_NN.jsonl
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
from build_decision_list import LIMIT_HINT, NEGATION, WS, sentences_of  # noqa: E402


def candidates_for(readme: str, observation: str, query: str, limit: int = 16):
    sents = sentences_of(readme)
    if not sents:
        return []
    obs_t = {t for t in dsrlib.tokenize(observation or "") if len(t) > 3}
    q_t = {t for t in dsrlib.tokenize(query) if len(t) > 3}
    scored = []
    seen = set()
    for s, heading in sents:
        key = s.lower()
        if key in seen:
            continue
        seen.add(key)
        st = {t for t in dsrlib.tokenize(s) if len(t) > 3}
        if not st:
            continue
        score = 3.0 * len(st & obs_t) + len(st & q_t)
        if LIMIT_HINT.search(heading) and NEGATION.search(s):
            score += 3.0
        if LIMIT_HINT.search(observation or "") and NEGATION.search(s):
            score += 1.0
        scored.append((score, s, heading))
    scored.sort(key=lambda x: -x[0])
    out = []
    for score, s, heading in scored[:limit]:
        out.append({"text": s[:320], "heading": heading, "score": round(score, 2)})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-priority", type=int, default=3)
    ap.add_argument("--per-batch", type=int, default=22)
    ap.add_argument("--out-dir", default=os.path.join(dsrlib.DATA, "audit", "quote_input"))
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()
    data = json.load(open(os.path.join(dsrlib.DATA, "audit", "EVAL_DECISION_LIST.json"),
                          encoding="utf-8"))
    rows = [r for r in data["rows"] if r["priority"] <= args.max_priority]
    offsets = json.load(open(os.path.join(dsrlib.WORK, "corpus_index.json"),
                             encoding="utf-8"))["offsets"]

    cache: dict[str, str] = {}

    def readme_of(name: str) -> str:
        if name not in cache:
            off = offsets.get(name)
            if off is None:
                cache[name] = ""
            else:
                with open(dsrlib.CORPUS, "rb") as fh:
                    fh.seek(off)
                    cache[name] = json.loads(fh.readline())["readme"]
        return cache[name]

    os.makedirs(args.out_dir, exist_ok=True)
    items = []
    for i, r in enumerate(rows, 1):
        items.append({
            "row_id": f"R{i:03d}",
            "query_id": r["query_id"],
            "query": r["query"],
            "requirements": r["requirements"],
            "repo": r["repo"],
            "current_label": r["current_label"],
            "auditor_observation": r["auditor_observation"],
            "evidence_text": r["readme_quote"] if r["quote_kind"] == "evidence" else "",
            "candidates": candidates_for(readme_of(r["repo"]), r["auditor_observation"], r["query"]),
        })

    batches = [items[i:i + args.per_batch] for i in range(0, len(items), args.per_batch)]
    manifest = {"dataset_id": frozen["dataset_id"], "rows": len(items), "batches": []}
    for i, batch in enumerate(batches, 1):
        path = os.path.join(args.out_dir, f"batch_{i:02d}.jsonl")
        n = dsrlib.write_jsonl(path, batch)
        manifest["batches"].append({"batch": i, "n": n,
                                    "path": os.path.relpath(path, dsrlib.ROOT),
                                    "sha256": dsrlib.sha256_file(path)})
        print(f"batch {i:02d}: {n} rows")
    dsrlib.write_json(os.path.join(args.out_dir, "MANIFEST.json"), manifest)
    print(f"total {len(items)} rows -> {len(batches)} batches")
    return 0


if __name__ == "__main__":
    sys.exit(main())
