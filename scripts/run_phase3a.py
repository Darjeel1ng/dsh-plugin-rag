#!/usr/bin/env python3
"""One entry point for the whole Phase 3A evaluation + analysis stage.

    python scripts/run_phase3a.py --stage eval        # 1 BM25 + 6 dense dev runs
    python scripts/run_phase3a.py --stage analyze     # comparison, siblings, cases, tables
    python scripts/run_phase3a.py --stage all

Runs are executed sequentially in separate processes so each delay measurement is
taken while the GPU is otherwise idle. Index building is a separate stage
(``scripts/build_dense_index.py``) because it is the long, resumable part.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402

PY = sys.executable
HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd: list[str]) -> int:
    print(f"\n$ {' '.join(cmd)}", flush=True)
    t0 = time.time()
    rc = subprocess.call(cmd, cwd=dsrlib.ROOT)
    print(f"  -> exit {rc} in {time.time() - t0:.1f}s", flush=True)
    return rc


def eval_stage() -> int:
    fails = 0
    fails += run([PY, "-X", "utf8", os.path.join(HERE, "evaluate_dense.py"),
                  "--retriever", "bm25", "--config", "md_cap512",
                  "--k1", "2.0", "--b", "0.75", "--split", "dev",
                  "--run-id", "bm25_md_cap512_dev_v2"]) != 0
    for key in denselib.model_keys(include_variants=True):
        run_id = f"dense_{key}_dev_v2"
        if not os.path.isfile(os.path.join(denselib.index_paths(key)[0])):
            print(f"  SKIP {key}: index not built")
            continue
        fails += run([PY, "-X", "utf8", os.path.join(HERE, "evaluate_dense.py"),
                      "--retriever", "dense", "--model", key, "--split", "dev",
                      "--run-id", run_id]) != 0
    return fails


def analyze_stage(dense_run: str | None) -> int:
    fails = 0
    fails += run([PY, "-X", "utf8", os.path.join(HERE, "compare_systems.py"),
                  "--baseline", "bm25_md_cap512_dev_v2", "--all-dense"]) != 0
    fails += run([PY, "-X", "utf8", os.path.join(HERE, "analyze_siblings.py"), "--all"]) != 0
    if dense_run:
        fails += run([PY, "-X", "utf8", os.path.join(HERE, "extract_error_cases.py"),
                      "--dense", dense_run]) != 0
        fails += run([PY, "-X", "utf8", os.path.join(HERE, "diagnose_dense.py"),
                      "--model", dense_run[len("dense_"):-len("_dev_v2")]]) != 0
    fails += run([PY, "-X", "utf8", os.path.join(HERE, "make_phase3a_tables.py")]) != 0
    fails += run([PY, "-X", "utf8", os.path.join(HERE, "make_phase3a_manifest.py")]) != 0
    return fails


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["eval", "analyze", "all"], default="all")
    ap.add_argument("--dense-run", default=None,
                    help="run id used for the focal error analysis "
                         "(default: the best dev nDCG@10 among existing runs)")
    args = ap.parse_args()

    dsrlib.load_frozen()
    fails = 0
    if args.stage in ("eval", "all"):
        fails += eval_stage()
    if args.stage in ("analyze", "all"):
        dense_run = args.dense_run
        if dense_run is None:
            best, best_score = None, -1.0
            for key in denselib.model_keys(include_variants=True):
                rid = f"dense_{key}_dev_v2"
                p = os.path.join(denselib.RESULTS_DIR, rid + ".json")
                if not os.path.isfile(p):
                    continue
                import json
                with open(p, "r", encoding="utf-8") as fh:
                    score = json.load(fh)["metrics"]["overall"]["ndcg@10"]
                if score > best_score:
                    best, best_score = rid, score
            dense_run = best
            print(f"focal dense run (best dev nDCG@10): {dense_run}")
        fails += analyze_stage(dense_run)

    print(f"\n{'ALL STAGES OK' if fails == 0 else f'{fails} STAGE(S) FAILED'}")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
