#!/usr/bin/env python3
"""Score the frozen Phase 3B RRF grid on dev and freeze one hybrid configuration.

Order of operations (deliberate):

1. the grid, the metric and the tie-break rule were written to
   ``configs/hybrid_experiments.json`` and hashed by ``freeze_hybrid_config.py``
   **before** this script ever ran;
2. this script scores all 24 points plus the three reference systems;
3. it applies the pre-registered rule mechanically, with no manual override;
4. it writes ``results/phase3b/HYBRID_SELECTION.json`` and refuses to overwrite a
   different selection without ``--force``.

Repository-level metrics are computed for every grid point. Evidence metrics are
only needed for the tie-break, so they are computed for the handful of points that
land within the tie threshold of the best nDCG@10.

    python scripts/sweep_hybrid.py
    python scripts/sweep_hybrid.py --force        # re-select (records the change)
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybrid_eval as he  # noqa: E402
import hybridlib  # noqa: E402

OUT = os.path.join(hybridlib.RESULTS_DIR, "hybrid_sweep.json")
SELECTION = hybridlib.SELECTION_PATH


def repo_only_rows(preds, ctx) -> list[dict]:
    """Repo-level metrics without touching chunk text (fast path for the grid)."""
    import dense_metrics as dm

    rows = []
    for qid, pred in preds.items():
        labels = ctx["per_query"][qid]["labels"]
        m = dm.repo_metrics(pred["ranked"], labels)
        m["unjudged@10"] = dm.unjudged_rate(pred["ranked"], labels["judged"], 10)
        rows.append({"query_id": qid,
                     "task_type": ctx["per_query"][qid]["query"].get("task_type"),
                     "subtype": ctx["per_query"][qid]["query"].get("subtype"),
                     "n_relevant": len(labels["strict"]),
                     "metrics": m})
    return rows


def repo_summary(rows: list[dict]) -> dict:
    keys = ["recall@1", "recall@5", "recall@10", "mrr", "ndcg@5", "ndcg@10",
            "lenient_recall@10", "lenient_mrr", "lenient_ndcg@10", "graded_ndcg@10",
            "unjudged@10"]
    out = {}
    for k in keys:
        out[k] = round(sum(r["metrics"][k] for r in rows) / len(rows), 4)
    for t in ("plugin_discovery", "documentation_qa"):
        sel = [r for r in rows if r["task_type"] == t]
        out[f"{t}_ndcg@10"] = round(sum(r["metrics"]["ndcg@10"] for r in sel) / len(sel), 4)
        out[f"{t}_recall@10"] = round(sum(r["metrics"]["recall@10"] for r in sel) / len(sel), 4)
    sem = [r for r in rows if r["task_type"] == "plugin_discovery" and r["subtype"] == "semantic"]
    out["semantic_ndcg@10"] = round(sum(r["metrics"]["ndcg@10"] for r in sem) / len(sem), 4)
    out["semantic_recall@10"] = round(sum(r["metrics"]["recall@10"] for r in sem) / len(sem), 4)
    out["n"] = len(rows)
    return out


def select(candidates: list[dict], rule: dict) -> dict:
    """Apply the frozen rule. Returns the winner and a full decision trace."""
    tol = rule["tie_threshold_abs"]

    for c in candidates:
        c["_equal_distance"] = abs(math.log(c["weights"]["bm25"] / c["weights"]["dense"]))
    ranked = sorted(candidates, key=lambda c: -c["metrics"]["ndcg@10"])
    best = ranked[0]["metrics"]["ndcg@10"]
    tied = [c for c in ranked if best - c["metrics"]["ndcg@10"] < tol]
    tied_ids = {id(c) for c in tied}

    tied.sort(key=lambda c: (
        -c["metrics"]["recall@10"],
        -c["metrics"]["mrr"],
        -(c.get("span_recall@10") or 0.0),
        c["rrf_k"],
        c["_equal_distance"],
        c["label"],
    ))
    winner = tied[0]
    trace = [{
        "label": c["label"], "rrf_k": c["rrf_k"], "weights": c["weights"],
        "ndcg@10": c["metrics"]["ndcg@10"], "recall@10": c["metrics"]["recall@10"],
        "mrr": c["metrics"]["mrr"], "span_recall@10": c.get("span_recall@10"),
        "in_tie_band": id(c) in tied_ids, "equal_distance": round(c["_equal_distance"], 4),
    } for c in ranked]
    return {
        "winner": winner,
        "band_size": len(tied),
        "best_ndcg": round(best, 4),
        "threshold": tol,
        "decision_trace": trace,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    dsrlib.load_frozen()
    cfg = hybridlib.load_config()
    rule = cfg["selection_rule"]
    print(f"config sha256 = {hybridlib.config_sha256()}")

    cache = hybridlib.load_rankings_cache()
    ctx = he.load_dev_context(cfg)
    print(f"dev queries = {len(ctx['queries'])}, judged pairs = {ctx['judged_pairs']}")

    references = {}
    for name in ("bm25", "dense"):
        preds = he.predictions_for_system(cache, ctx, {"kind": "single", "name": name})
        references[name] = {"metrics": repo_summary(repo_only_rows(preds, ctx))}
        print(f"  {name:<6} nDCG@10={references[name]['metrics']['ndcg@10']:.4f} "
              f"R@10={references[name]['metrics']['recall@10']:.4f}")

    grid = []
    t0 = time.time()
    for rrf_k, w in itertools.product(cfg["fusion"]["rrf_k_grid"], cfg["fusion"]["weight_grid"]):
        spec = {"kind": "hybrid", "weights": {"bm25": w["bm25"], "dense": w["dense"]},
                "rrf_k": rrf_k}
        preds = he.predictions_for_system(cache, ctx, spec)
        rows = repo_only_rows(preds, ctx)
        grid.append({
            "label": w["label"], "rrf_k": rrf_k, "weights": spec["weights"],
            "config_id": f"rrf_k{rrf_k}__{w['label']}",
            "metrics": repo_summary(rows),
        })
    print(f"scored {len(grid)} grid points in {time.time() - t0:.1f}s")

    # ---- evidence metrics only for the tie band (needed by tie-break criterion 4)
    best_ndcg = max(g["metrics"]["ndcg@10"] for g in grid)
    tol = rule["tie_threshold_abs"]
    band = [g for g in grid if best_ndcg - g["metrics"]["ndcg@10"] < tol]
    print(f"tie band (within {tol} of {best_ndcg:.4f}): {len(band)} point(s)")
    for g in band:
        spec = {"kind": "hybrid", "weights": g["weights"], "rrf_k": g["rrf_k"]}
        preds = he.predictions_for_system(cache, ctx, spec)
        meta = he.load_chunk_meta_union({g["config_id"]: preds}, cfg)
        rows = he.score_predictions(preds, ctx, meta)
        g["metrics"]["span_recall@10"] = he.summarize(rows)["span_recall@10"]

    decision = select(band if len(band) > 1 else grid, rule)
    winner = decision["winner"]
    print("\nselected:", winner["config_id"], winner["weights"], "rrf_k=", winner["rrf_k"])
    print(f"  nDCG@10={winner['metrics']['ndcg@10']:.4f} R@10={winner['metrics']['recall@10']:.4f} "
          f"MRR={winner['metrics']['mrr']:.4f}")

    payload = {
        "sweep_version": "phase3b-hybrid-sweep/v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "config_sha256": hybridlib.config_sha256(),
        "qrels": "dsh-readme-eval/v2 dev (171 queries)",
        "judged_pairs": ctx["judged_pairs"],
        "selection_rule": rule,
        "references": references,
        "grid": sorted(grid, key=lambda g: -g["metrics"]["ndcg@10"]),
        "decision": decision,
        "note": "Repository metrics use the 10 emitted repos. Evidence metrics were "
                "computed only for grid points inside the tie band.",
    }
    dsrlib.write_json(args.out, payload)

    selection = {
        "selection_version": "phase3b-hybrid-selection/v1",
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "label": winner["label"],
        "weights": winner["weights"],
        "rrf_k": winner["rrf_k"],
        "config_id": winner["config_id"],
        "dev_metrics": {k: winner["metrics"][k] for k in
                        ("recall@10", "mrr", "ndcg@10", "unjudged@10")},
        "selected_by": "pre-registered rule in configs/hybrid_experiments.json",
        "config_sha256": hybridlib.config_sha256(),
        "sweep_file": os.path.relpath(args.out, dsrlib.ROOT).replace("\\", "/"),
        "baseline_equal_rrf": next(
            ({"rrf_k": g["rrf_k"], "ndcg@10": g["metrics"]["ndcg@10"]}
             for g in grid if g["label"] == "equal" and g["rrf_k"] == 60), None),
        "tie_band_size": decision["band_size"],
    }
    if os.path.isfile(SELECTION) and not args.force:
        with open(SELECTION, "r", encoding="utf-8") as fh:
            old = json.load(fh)
        if (old["weights"], old["rrf_k"]) != (selection["weights"], selection["rrf_k"]):
            print("REFUSING to overwrite a different frozen selection (use --force).")
            return 3
        print("selection already frozen and unchanged")
    else:
        dsrlib.write_json(SELECTION, selection)
        print(f"wrote {SELECTION}")

    print("\n== top 10 grid points by dev nDCG@10 ==")
    for g in payload["grid"][:10]:
        print(f"  {g['config_id']:<28} nDCG@10={g['metrics']['ndcg@10']:.4f} "
              f"R@10={g['metrics']['recall@10']:.4f} MRR={g['metrics']['mrr']:.4f} "
              f"unjudged@10={g['metrics']['unjudged@10']:.4f}")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
