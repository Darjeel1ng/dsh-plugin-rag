#!/usr/bin/env python3
"""Build review bundles for the 89 remaining decision rows.

Rows are grouped by query so a reviewer sees the whole question once and then
each repository that needs a judgement. Every repository carries an excerpt of
the frozen README that is guaranteed to include the limitation-style sections
and the paragraphs closest to the query.

    python scripts/build_review2_bundles.py --per-batch 6
    -> data/audit/review2/batch_NN.jsonl
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import mdparse  # noqa: E402
from build_decision_list import LIMIT_HINT, WS, NEGATION  # noqa: E402

BUDGET = 16000


def excerpt(readme: str, query: str, budget: int = BUDGET) -> tuple[str, bool]:
    """README text, trimmed only when necessary but never dropping limitations."""
    if len(readme) <= budget:
        return readme, False
    q_t = {t for t in dsrlib.tokenize(query) if len(t) > 3}
    head = readme[:2500]
    parts = [head]
    total = len(head)
    for sec in mdparse.split_sections(readme):
        if total >= budget:
            break
        text = WS.sub(" ", sec.text).strip()
        if not text or text in head:
            continue
        st = {t for t in dsrlib.tokenize(text) if len(t) > 3}
        score = len(st & q_t)
        is_limit = bool(LIMIT_HINT.search(sec.title or ""))
        if is_limit or score >= 3:
            chunk = f"\n\n## [{sec.as_dict()['heading_path']}]\n{text[:3000]}"
            parts.append(chunk)
            total += len(chunk)
    return "".join(parts), True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=os.path.join(dsrlib.DATA, "audit", "EVAL_DECISION_LIST.csv"))
    ap.add_argument("--out-dir", default=os.path.join(dsrlib.DATA, "audit", "review2"))
    ap.add_argument("--per-batch", type=int, default=6)
    args = ap.parse_args()

    dsrlib.load_frozen()
    offsets = json.load(open(os.path.join(dsrlib.WORK, "corpus_index.json"),
                             encoding="utf-8"))["offsets"]

    with open(args.csv, "r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    todo = [r for r in rows if not r.get("review_state")]

    by_query: dict[str, list[dict]] = defaultdict(list)
    for r in todo:
        by_query[r["query_id"]].append(r)

    repo_cache: dict[str, dict] = {}

    def repo(name: str) -> dict:
        if name not in repo_cache:
            off = offsets.get(name)
            if off is None:
                repo_cache[name] = {}
            else:
                with open(dsrlib.CORPUS, "rb") as fh:
                    fh.seek(off)
                    repo_cache[name] = json.loads(fh.readline())
        return repo_cache[name]

    groups = []
    for qid, qrows in sorted(by_query.items()):
        q = qrows[0]
        repos = []
        seen = set()
        for r in qrows:
            name = r["repo_id"]
            if not name or name in seen or name not in offsets:
                continue
            seen.add(name)
            rec = repo(name)
            text, truncated = excerpt(rec.get("readme") or "", q["query"])
            repos.append({
                "repo": name,
                "url": rec.get("readme_canonical_url") or rec.get("readme_url"),
                "readme_chars": len(rec.get("readme") or ""),
                "truncated": truncated,
                "readme": text,
            })
        groups.append({
            "query_id": qid,
            "query": q["query"],
            "task_type": q["task_type"],
            "subtype": q["subtype"],
            "split": q["split"],
            "requirements_seed": [x for x in (q.get("requirements") or "").split(" | ") if x],
            "rows": [{
                "row_id": r["row_id"],
                "item_type": r["item_type"],
                "repo": r["repo_id"],
                "current_label": r["current_label"],
                "current_origin": r["current_origin"],
                "auditor_observation": r["auditor_observation"],
                "existing_quote": r["readme_quote"],
                "existing_quote_section": r["quote_section"],
                "phase2_action_hint": r["recommended_action"],
            } for r in qrows],
            "repos": repos,
        })

    os.makedirs(args.out_dir, exist_ok=True)
    batches = []
    cur, cur_chars = [], 0
    for g in groups:
        size = len(json.dumps(g, ensure_ascii=False))
        if cur and (len(cur) >= args.per_batch or cur_chars + size > 220_000):
            batches.append(cur)
            cur, cur_chars = [], 0
        cur.append(g)
        cur_chars += size
    if cur:
        batches.append(cur)

    manifest = {"dataset_id": dsrlib.dataset_id(), "rows": len(todo),
                "queries": len(groups), "batches": []}
    for i, batch in enumerate(batches, 1):
        path = os.path.join(args.out_dir, f"batch_{i:02d}.jsonl")
        n = dsrlib.write_jsonl(path, batch)
        manifest["batches"].append({"batch": i, "queries": n,
                                    "path": os.path.relpath(path, dsrlib.ROOT),
                                    "sha256": dsrlib.sha256_file(path),
                                    "bytes": os.path.getsize(path)})
        print(f"batch {i:02d}: {n} queries, {os.path.getsize(path):,} bytes")
    dsrlib.write_json(os.path.join(args.out_dir, "MANIFEST.json"), manifest)
    print(f"{len(todo)} rows / {len(groups)} queries -> {len(batches)} batches")
    return 0


if __name__ == "__main__":
    sys.exit(main())
