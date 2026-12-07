#!/usr/bin/env python3
"""Temp helper for judge_006_007: dump blind cards in a readable form.

Reads only the two assigned batch files. Writes derived views under tmp_j006_007/.
"""
from __future__ import annotations

import json
import os
import sys

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(D, "data", "phase3d_test", "batches")
OUT = os.path.join(D, "tmp_j006_007")


def cards(bid: str):
    with open(os.path.join(B, f"batch_{bid}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def head(bid: str, idx: int, c: dict) -> str:
    return "\n".join([
        f"### [{idx}] {c['pair_id']}",
        f"query_id: {c['query_id']}   type: {c.get('task_type')}/{c.get('subtype')}",
        f"repo: {c['repo']}   lang: {c.get('repo_language')}   readme_chars: {c.get('readme_chars')}",
        f"desc: {c.get('repo_description')}",
        f"headings ({c.get('headings_total')}): " + " | ".join(c.get("headings") or []),
        f"query: {c['query']}",
        "",
    ])


def full(bid: str, idx: int, c: dict) -> str:
    sp = c.get("surfaced_passage") or ""
    if isinstance(sp, dict):
        sp = (f"[chunk {sp.get('chunk_id')} :: {sp.get('heading_path')}]\n"
              + (sp.get("text") or ""))
    return "\n".join([
        f"===== [{idx}] {c['pair_id']}",
        f"query_id: {c['query_id']}   type: {c.get('task_type')}/{c.get('subtype')}",
        f"repo: {c['repo']}   lang: {c.get('repo_language')}   readme_chars: {c.get('readme_chars')}   excerpt_mode: {c.get('excerpt_mode')}",
        f"desc: {c.get('repo_description')}",
        f"headings ({c.get('headings_total')}): " + " | ".join(c.get("headings") or []),
        f"QUERY: {c['query']}",
        "--- readme_excerpt ---",
        str(c.get("readme_excerpt") or "").strip(),
        "--- surfaced_passage ---",
        sp.strip(),
        "",
    ])


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    for bid in sys.argv[1:]:
        d = cards(bid)
        with open(os.path.join(OUT, f"head_{bid}.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(f"BATCH {d['batch_id']} n_cards={d['n_cards']}\n\n")
            for i, c in enumerate(d["cards"], 1):
                fh.write(head(bid, i, c) + "\n")
        with open(os.path.join(OUT, f"full_{bid}.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(f"BATCH {d['batch_id']} n_cards={d['n_cards']}\n\n")
            for i, c in enumerate(d["cards"], 1):
                fh.write(full(bid, i, c) + "\n")
        sizes = {n: os.path.getsize(os.path.join(OUT, n))
                 for n in (f"head_{bid}.md", f"full_{bid}.md")}
        print(bid, d["n_cards"], sizes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
