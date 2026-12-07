#!/usr/bin/env python3
"""Build compact per-question digests for authoring the Phase 4 test rubric.

The rubric is authored *before* any test answer is generated. This script only
reads frozen annotation material (the reviewed test set, the Phase 3D object
scope, and the frozen content store) and prints it in a form that is cheap to
read: question, gold repositories, validation note, and the distinct annotated
evidence quotes with their chunk ids.

    python scripts/phase4_test_en_digest.py --start 1 --count 20
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store  # noqa: E402
import dsrlib  # noqa: E402

EVAL = os.path.join(dsrlib.DATA, "eval_reviewed", "v4_test", "eval_test.jsonl")
SCOPE = os.path.join(dsrlib.DATA, "phase3d_test", "object_scope", "docqa_object_scope.jsonl")


def load_scope() -> dict[str, dict]:
    return {r["query_id"]: r for r in dsrlib.read_jsonl(SCOPE)}


def distinct_evidence(row: dict) -> list[dict]:
    seen = set()
    out = []
    for e in row.get("evidence") or []:
        key = (e["repo"], (e["evidence_text"] or "").strip())
        if key in seen:
            continue
        seen.add(key)
        out.append(e)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=1, help="1-based first question")
    ap.add_argument("--count", type=int, default=20)
    ap.add_argument("--task", default=None, choices=["plugin_discovery", "documentation_qa"])
    args = ap.parse_args()

    rows = list(dsrlib.read_jsonl(EVAL))
    scope = load_scope()
    if args.task:
        rows = [r for r in rows if r["task_type"] == args.task]
    chunk_cache: dict[str, dict] = {}
    for i, row in enumerate(rows, 1):
        if i < args.start or i >= args.start + args.count:
            continue
        print("=" * 100)
        print(f"[{i}/{len(rows)}] {row['query_id']}  {row['task_type']}/{row.get('subtype')}  "
              f"difficulty={row.get('difficulty')} specificity={row.get('specificity')}")
        print(f"Q: {row['query']}")
        print(f"seed={row['seed_repos']}")
        print(f"relevant={row['relevant_repos']}")
        if row.get("partially_relevant_repos"):
            print(f"partial={row['partially_relevant_repos']}")
        if row.get("ambiguous_repos"):
            print(f"ambiguous={row['ambiguous_repos']}")
        sc = scope.get(row["query_id"])
        if sc:
            print(f"object_scope={sc['object_scope']} matched={sc['matched_repos']}")
        print(f"note: {row.get('validation_notes')}")
        for j, e in enumerate(distinct_evidence(row), 1):
            cid = e["chunk_id"]
            if cid not in chunk_cache:
                chunk_cache[cid] = content_store.get_chunk(cid) or {}
            ch = chunk_cache[cid]
            quote = (e["evidence_text"] or "").strip().replace("\n", " ")
            if len(quote) > 420:
                quote = quote[:420] + " …"
            print(f"  E{j} repo={e['repo']} chunk={cid} heading={ch.get('heading_path')!r}")
            print(f"     quote: {quote}")
            # if the quote is only a slice, show the chunk length so the author
            # knows more text exists in the same section
            if ch.get("text") and quote.strip(" …") not in ch["text"]:
                print(f"     [chunk has {len(ch['text'])} chars; quote not a literal substring]")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
