#!/usr/bin/env python3
"""Dev-only sweep over chunking configs, aggregation and BM25 parameters.

Runs ``evaluate_retrieval.py`` for every combination on the dev split, then
writes one table plus a machine-readable summary. Nothing here touches test.

    python scripts/run_sweep.py --stage chunking      # configs x aggregation
    python scripts/run_sweep.py --stage bm25 --config <best>
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

CONFIGS = ["fixed_w256_o64", "fixed_w512_o64", "md_cap512", "md_cap1024"]


def run(config: str, agg: str, k1: float, b: float, queries: str, out: str) -> dict:
    cmd = [sys.executable, os.path.join(os.path.dirname(__file__), "evaluate_retrieval.py"),
           "--config", config, "--queries", queries, "--split", "dev",
           "--agg", agg, "--k1", str(k1), "--b", str(b), "--out", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"evaluate failed for {config} {agg} k1={k1} b={b}\n{r.stderr[-2000:]}")
    with open(out, "r", encoding="utf-8") as fh:
        return json.load(fh)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["chunking", "bm25"], default="chunking")
    ap.add_argument("--config", default=None, help="for the bm25 stage")
    ap.add_argument("--queries", default=os.path.join(dsrlib.EVAL, "eval_dev.jsonl"))
    ap.add_argument("--out-dir", default=os.path.join(dsrlib.RESULTS, "dev"))
    ap.add_argument("--summary", default=os.path.join(dsrlib.RESULTS, "sweep_dev.json"))
    args = ap.parse_args()

    dsrlib.load_frozen()
    os.makedirs(args.out_dir, exist_ok=True)

    if args.stage == "chunking":
        combos = [(c, a, 1.2, 0.75) for c, a in itertools.product(CONFIGS, ["max", "top3mean"])]
    else:
        if not args.config:
            ap.error("--config is required for the bm25 stage")
        combos = [(args.config, "max", k1, b)
                  for k1, b in [(0.9, 0.5), (1.2, 0.75), (1.5, 0.5), (1.5, 0.75), (2.0, 0.75)]]

    rows = []
    for config, agg, k1, b in combos:
        tag = f"{config}__{agg}__k{k1}_b{b}"
        out = os.path.join(args.out_dir, tag + ".json")
        res = run(config, agg, k1, b, args.queries, out)
        overall = res["metrics"]["overall"]
        row = {"config": config, "agg": agg, "k1": k1, "b": b,
               "n": res["queries"], "overall": overall,
               "by_task_type": {k: v["metrics"] for k, v in res["metrics"]["by_task_type"].items()},
               "evidence": res["evidence"], "result_file": os.path.relpath(out, dsrlib.ROOT)}
        rows.append(row)
        print(f"{config:<16} {agg:<9} k1={k1} b={b}  "
              f"R@1={overall['recall@1']:.3f} R@10={overall['recall@10']:.3f} "
              f"MRR={overall['mrr']:.3f} nDCG@10={overall['ndcg@10']:.3f} "
              f"ev@10={res['evidence']['evidence_hit@10']:.3f}", flush=True)

    rows.sort(key=lambda r: (-r["overall"]["ndcg@10"], -r["overall"]["mrr"]))
    best = rows[0]
    summary = {"stage": args.stage, "queries": args.queries,
               "queries_sha256": dsrlib.sha256_file(args.queries),
               "runs": rows,
               "best": {"config": best["config"], "agg": best["agg"],
                        "k1": best["k1"], "b": best["b"],
                        "overall": best["overall"]}}
    dsrlib.write_json(args.summary, summary)
    print(f"\nbest: {best['config']} / {best['agg']} / k1={best['k1']} b={best['b']}")
    print(f"wrote {args.summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
