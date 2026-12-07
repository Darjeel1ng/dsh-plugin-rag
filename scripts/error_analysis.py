#!/usr/bin/env python3
"""Error analysis for the final BM25 run.

Classifies per-query failures into a small, defensible set of modes and writes
both a JSON summary and a markdown section:

  vocabulary_mismatch    query content words rarely occur in the gold README
  chinese_gold           the gold README is Chinese-dominant (English query)
  query_too_broad        very few content tokens, or many generic ones
  identifier_heavy       query is full of code identifiers / flags
  multi_relevant_miss    some gold repos found, others missed
  rank_too_low           gold repo retrieved but below the reported depth
  not_in_corpus          gold repo text unreachable (should not happen)
  unknown                no obvious lexical explanation

    python scripts/error_analysis.py --config fixed_w512_o64 \
        --per-query results/per_query_test.json --eval data/eval/eval_test.jsonl
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

CJK_RE = re.compile(r"[\u3400-\u9fff]")
IDENT_RE = re.compile(r"`[^`]+`|--[a-z0-9-]+|@[a-z0-9_-]+/|\b[a-z0-9_]+/[a-z0-9_.-]+\b")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--per-query", required=True)
    ap.add_argument("--eval", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--md-out", default=None)
    ap.add_argument("--depth", type=int, default=10)
    args = ap.parse_args()

    dsrlib.load_frozen()
    offsets = json.load(open(os.path.join(dsrlib.WORK, "corpus_index.json"),
                             encoding="utf-8"))["offsets"]
    queries = {q["query_id"]: q for q in dsrlib.read_jsonl(args.eval)}
    results = list(dsrlib.read_jsonl(args.per_query))

    readme_cache: dict[str, str] = {}

    def readme(name: str) -> str:
        if name not in readme_cache:
            off = offsets.get(name)
            if off is None:
                readme_cache[name] = ""
            else:
                with open(dsrlib.CORPUS, "rb") as fh:
                    fh.seek(off)
                    readme_cache[name] = json.loads(fh.readline())["readme"]
        return readme_cache[name]

    modes = Counter()
    examples: dict[str, list[dict]] = defaultdict(list)
    rank1_miss_hit10 = []
    per_task_fail = Counter()
    per_task_total = Counter()

    for r in results:
        q = queries.get(r["query_id"])
        if not q:
            continue
        relevant = set(q["relevant_repos"])
        ranked = r["ranked_repos"]
        topk = set(ranked[: args.depth])
        per_task_total[q["task_type"]] += 1
        hit = len(topk & relevant)
        if hit == len(relevant):
            continue
        per_task_fail[q["task_type"]] += 1

        gold = sorted(relevant - topk)
        gold_text = " ".join(readme(g) for g in gold)
        qtoks = {t for t in dsrlib.tokenize(q["query"]) if len(t) > 3}
        gtoks = set(dsrlib.tokenize(gold_text))
        overlap = len(qtoks & gtoks) / max(1, len(qtoks))

        tags = []
        if gold and any(len(CJK_RE.findall(readme(g))) / max(1, len(readme(g))) > 0.10 for g in gold):
            tags.append("chinese_gold")
        if len(qtoks) <= 3:
            tags.append("query_too_broad")
        if len(IDENT_RE.findall(q["query"])) >= 2:
            tags.append("identifier_heavy")
        if overlap < 0.15:
            tags.append("vocabulary_mismatch")
        if hit > 0 and len(relevant) > 1:
            tags.append("multi_relevant_miss")
        if not tags:
            below = [g for g in relevant if g in ranked[args.depth:100]]
            tags.append("rank_too_low" if below else "unknown")
        for t in tags:
            modes[t] += 1
        if len(examples[tags[0]]) < 4:
            examples[tags[0]].append({
                "query_id": r["query_id"],
                "query": q["query"],
                "task_type": q["task_type"],
                "subtype": q["subtype"],
                "gold": gold[:5],
                "retrieved": ranked[:5],
                "lexical_overlap": round(overlap, 3),
                "tags": tags,
            })

        if relevant and not (set(ranked[:1]) & relevant) and (set(ranked[:10]) & relevant):
            rank1_miss_hit10.append({
                "query_id": r["query_id"], "query": q["query"],
                "first_gold_rank": next(i for i, x in enumerate(ranked, 1) if x in relevant),
            })

    failed = sum(per_task_fail.values())
    summary = {
        "config": args.config,
        "queries": len(results),
        "depth": args.depth,
        "failed_queries": failed,
        "failure_rate": round(failed / max(1, len(results)), 4),
        "failure_by_task_type": {k: {"failed": per_task_fail[k], "total": per_task_total[k]}
                                 for k in sorted(per_task_total)},
        "modes": dict(modes.most_common()),
        "rank1_miss_hit10": {"n": len(rank1_miss_hit10), "examples": rank1_miss_hit10[:10]},
        "examples": {k: v for k, v in examples.items()},
    }
    dsrlib.write_json(args.out, summary)

    if args.md_out:
        lines = ["## Error analysis", "",
                 f"- config: `{args.config}`, depth K={args.depth}",
                 f"- failed queries (not all gold repos in top-{args.depth}): "
                 f"{failed}/{len(results)} ({failed / max(1, len(results)) * 100:.1f}%)", "",
                 "| task type | failed | total |", "|---|---:|---:|"]
        for k, v in summary["failure_by_task_type"].items():
            lines.append(f"| {k} | {v['failed']} | {v['total']} |")
        lines += ["", "| failure mode | count |", "|---|---:|"]
        for k, v in summary["modes"].items():
            lines.append(f"| {k} | {v} |")
        lines += ["", f"Queries where rank-1 missed but a gold repo was in top-10: "
                      f"**{len(rank1_miss_hit10)}**.", "", "### Representative failures", ""]
        for mode, items in list(examples.items())[:5]:
            lines.append(f"**{mode}**")
            for it in items[:2]:
                lines.append(f"- `{it['query_id']}` — {it['query']}  ")
                lines.append(f"  gold: {', '.join(it['gold'][:3])} · retrieved: "
                             f"{', '.join(it['retrieved'][:3])} · overlap={it['lexical_overlap']}")
            lines.append("")
        os.makedirs(os.path.dirname(args.md_out), exist_ok=True)
        with open(args.md_out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")

    print(f"failed {failed}/{len(results)}  modes={dict(modes.most_common())}")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
