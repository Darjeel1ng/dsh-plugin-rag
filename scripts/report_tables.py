#!/usr/bin/env python3
"""Render the Phase 2 result tables as Markdown from the saved JSON results.

    python scripts/report_tables.py --dev results/sweep_dev.json \
        --test results/bm25_test_results.json --out reports/RESULTS_TABLES.md
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

COLS = ["recall@1", "recall@5", "recall@10", "mrr", "ndcg@5", "ndcg@10"]
HEAD = ["R@1", "R@5", "R@10", "MRR", "nDCG@5", "nDCG@10"]


def row(name: str, m: dict) -> str:
    vals = " | ".join(f"{m.get(c, 0):.3f}" for c in COLS)
    return f"| {name} | {vals} |"


def table(title: str, rows: list[tuple[str, dict]]) -> list[str]:
    out = [f"### {title}", "", "| Method | " + " | ".join(HEAD) + " |",
           "|---|" + "---:|" * len(HEAD)]
    out += [row(n, m) for n, m in rows]
    out.append("")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", default=os.path.join(dsrlib.RESULTS, "sweep_dev.json"))
    ap.add_argument("--test", default=os.path.join(dsrlib.RESULTS, "bm25_test_results.json"))
    ap.add_argument("--out", default=os.path.join(dsrlib.REPORTS, "RESULTS_TABLES.md"))
    args = ap.parse_args()

    lines = ["# Phase 2 result tables", ""]
    with open(args.dev, "r", encoding="utf-8") as fh:
        dev = json.load(fh)
    lines.append(f"Dev tuning run — {dev['runs'][0]['n']} queries, "
                 f"queries sha256 `{dev['queries_sha256'][:16]}`.\n")

    rows = []
    for r in sorted(dev["runs"], key=lambda r: (r["config"], r["agg"])):
        rows.append((f"{r['config']} / {r['agg']} / k1={r['k1']} b={r['b']}", r["overall"]))
    lines += table("Dev: chunking x aggregation (k1=1.2, b=0.75)", rows)

    with open(args.test, "r", encoding="utf-8") as fh:
        test = json.load(fh)
    cfg = test["config"]
    name = f"BM25 / {cfg['chunking']} / {cfg['aggregation']} / k1={cfg['k1']} b={cfg['b']}"
    rows = [("overall", test["metrics"]["overall"])]
    for t, v in test["metrics"]["by_task_type"].items():
        rows.append((t, v["metrics"]))
    lines += table(f"Test: {name} ({test['queries']} queries)", rows)

    rows = [(k.replace(":", " / "), v["metrics"]) for k, v in test["metrics"]["by_subtype"].items()]
    lines += table("Test: subtype breakdown", rows)

    lines += ["### Evidence-level diagnostic", "",
              f"| K | Evidence Hit@K |", "|---|---:|",
              f"| 10 | {test['evidence']['evidence_hit@10']:.3f} |",
              f"| 20 | {test['evidence']['evidence_hit@20']:.3f} |", ""]

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
