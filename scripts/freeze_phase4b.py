#!/usr/bin/env python3
"""Freeze the Phase 4B inputs before any candidate runs.

Hashes the dev set, its manifest, the metrics protocol, the generation model
registry and the frozen retrieval configuration into one file with a timestamp.
Re-running the check later proves nothing changed after the numbers were seen.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

OUT = os.path.join(dsrlib.RESULTS, "phase4b", "PROTOCOL_FREEZE.json")
FILES = [
    ("dev_set", os.path.join(dsrlib.RESULTS, "phase4b", "dev_set.jsonl")),
    ("dev_manifest", os.path.join(dsrlib.RESULTS, "phase4b", "DEV_MANIFEST.json")),
    ("metrics_protocol", os.path.join(dsrlib.RESULTS, "phase4b", "METRICS_PROTOCOL.json")),
    ("generation_models", os.path.join(dsrlib.CONFIGS, "generation_models.json")),
    ("hybrid_config", os.path.join(dsrlib.CONFIGS, "hybrid_experiments.json")),
    ("hybrid_selection", os.path.join(dsrlib.RESULTS, "phase3b", "HYBRID_SELECTION.json")),
    ("frozen_dataset", os.path.join(dsrlib.DATASETS, "FROZEN_DATASET_MANIFEST.json")),
]


def sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    records = []
    for key, path in FILES:
        if not os.path.isfile(path):
            raise SystemExit(f"missing input for freeze: {path}")
        records.append({"key": key, "path": os.path.relpath(path, dsrlib.ROOT).replace("\\", "/"),
                        "sha256": sha(path), "bytes": os.path.getsize(path)})
    payload = {
        "phase": "4B",
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "note": ("dev set, metrics protocol, model registry and frozen retrieval config are "
                 "hashed before any candidate arm runs. The test split is not part of Phase 4B."),
        "inputs": records,
    }
    dsrlib.write_json(OUT, payload)
    print(json.dumps({r["key"]: r["sha256"][:16] for r in records}, indent=1))
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
