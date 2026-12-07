#!/usr/bin/env python3
"""Freeze the Phase 3B hybrid experiment configuration before scoring anything.

The point is provenance: this script records the SHA-256 of
``configs/hybrid_experiments.json`` together with the hashes of every input it
names, so a later reader can prove that the selection rule was not edited after
the grid was scored.

    python scripts/freeze_hybrid_config.py            # write the freeze record
    python scripts/freeze_hybrid_config.py --verify    # re-check a frozen config
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402

CONFIG = os.path.join(dsrlib.CONFIGS, "hybrid_experiments.json")
OUT_DIR = os.path.join(dsrlib.RESULTS, "phase3b")
RECORD = os.path.join(OUT_DIR, "HYBRID_CONFIG_FREEZE.json")


def collect() -> dict:
    with open(CONFIG, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    dense_key = cfg["inputs"]["dense"]["model_key"]
    dense_meta_path = denselib.index_paths(dense_key)[1]
    with open(dense_meta_path, "r", encoding="utf-8") as fh:
        dense_meta = json.load(fh)
    bm25_meta_path = os.path.join(dsrlib.WORK, "index", f"{cfg['inputs']['bm25']['config']}.meta.json")
    with open(bm25_meta_path, "r", encoding="utf-8") as fh:
        bm25_meta = json.load(fh)
    chunk_stats = denselib.chunk_stats(cfg["inputs"]["chunk_config"])

    return {
        "freeze_version": "phase3b-config-freeze/v1",
        "config_path": os.path.relpath(CONFIG, dsrlib.ROOT).replace("\\", "/"),
        "config_sha256": dsrlib.sha256_file(CONFIG),
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "experiment_version": cfg["experiment_version"],
        "selection_rule": cfg["selection_rule"],
        "grid": {"rrf_k": cfg["fusion"]["rrf_k_grid"],
                 "weights": [w["label"] for w in cfg["fusion"]["weight_grid"]],
                 "size": cfg["fusion"]["grid_size"]},
        "input_check": {
            "dataset_id": dsrlib.dataset_id(),
            "dataset_id_expected": cfg["inputs"]["dataset_id"],
            "chunk_stream_sha256": chunk_stats["chunk_stream_sha256"],
            "chunk_stream_expected": cfg["inputs"]["chunk_stream_sha256"],
            "bm25_index_sha256": bm25_meta["index_sha256"],
            "bm25_index_expected": cfg["inputs"]["bm25"]["index_sha256"],
            "dense_index_sha256": dense_meta["npy_sha256"],
            "dense_index_expected": cfg["inputs"]["dense"]["index_sha256"],
            "dense_revision": dense_meta["revision"],
            "dense_revision_expected": cfg["inputs"]["dense"]["revision"],
            "qrels_dev_sha256": dsrlib.sha256_file(
                os.path.join(dsrlib.ROOT, cfg["protocol"]["qrels_dev_path"])),
            "qrels_dev_expected": cfg["protocol"]["qrels_dev_sha256"],
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    record = collect()

    checks = {
        "dataset_id": record["input_check"]["dataset_id"] == record["input_check"]["dataset_id_expected"],
        "chunk_stream": record["input_check"]["chunk_stream_sha256"] == record["input_check"]["chunk_stream_expected"],
        "bm25_index": record["input_check"]["bm25_index_sha256"] == record["input_check"]["bm25_index_expected"],
        "dense_index": record["input_check"]["dense_index_sha256"] == record["input_check"]["dense_index_expected"],
        "dense_revision": record["input_check"]["dense_revision"] == record["input_check"]["dense_revision_expected"],
        "qrels_dev": record["input_check"]["qrels_dev_sha256"] == record["input_check"]["qrels_dev_expected"],
    }
    record["checks"] = checks
    record["ok"] = all(checks.values())

    if args.verify:
        if not os.path.isfile(RECORD):
            print(f"no freeze record at {RECORD}")
            return 2
        with open(RECORD, "r", encoding="utf-8") as fh:
            old = json.load(fh)
        same = old["config_sha256"] == record["config_sha256"]
        print(f"frozen config sha256 : {old['config_sha256']}")
        print(f"current config sha256: {record['config_sha256']}")
        print(f"config unchanged     : {same}")
        print(f"inputs unchanged     : {all(checks.values())}  {checks}")
        return 0 if (same and all(checks.values())) else 1

    dsrlib.ensure_dir(OUT_DIR)
    if os.path.isfile(RECORD):
        with open(RECORD, "r", encoding="utf-8") as fh:
            old = json.load(fh)
        if old["config_sha256"] != record["config_sha256"]:
            print("REFUSING to overwrite a freeze record with a different config hash.")
            print(f"  frozen : {old['config_sha256']}")
            print(f"  current: {record['config_sha256']}")
            print("  If the change is intentional, delete the record and re-run every stage.")
            return 3
        print(f"freeze record already current ({record['config_sha256'][:16]}…)")
        return 0

    dsrlib.write_json(RECORD, record)
    print(f"frozen config  sha256 = {record['config_sha256']}")
    print(f"inputs ok             = {record['ok']}  {checks}")
    print(f"wrote {RECORD}")
    return 0 if record["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
