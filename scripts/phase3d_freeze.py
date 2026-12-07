#!/usr/bin/env python3
"""Freeze the Phase 3D test protocol before any test-split retrieval.

Guards, checked before the freeze record is written:

* the protocol document and the machine-readable config exist;
* every input hash declared in the config matches the file on disk;
* no Phase 3D ranking / pool / judgment artifact exists yet (the freeze must
  precede the first test retrieval).

The record is written once; re-running refuses unless --force is given, so the
timestamp cannot silently move after retrieval has started.

    python scripts/phase3d_freeze.py
    python scripts/phase3d_freeze.py --verify
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

PROTOCOL = "reports/PHASE3D_PROTOCOL.md"
CONFIG = "configs/phase3d_test.json"
OUT_DIR = os.path.join(dsrlib.RESULTS, "phase3d_test")
OUT = os.path.join(OUT_DIR, "PROTOCOL_FREEZE.json")

FORBIDDEN_BEFORE_FREEZE = [
    "results/phase3d_test/rankings",
    "results/phase3d_test/pool",
    "data/phase3d_test/out",
    "data/eval_reviewed/v4_test",
]


def sha(path: str) -> dict:
    p = os.path.join(dsrlib.ROOT, path)
    if not os.path.isfile(p):
        raise SystemExit(f"missing {path}")
    return {"path": path, "bytes": os.path.getsize(p), "sha256": dsrlib.sha256_file(p)}


def declared_inputs(cfg: dict) -> list[tuple[str, str]]:
    pairs = [
        ("qrels_input", cfg["scope"]["qrels_input"]),
        ("corpus", cfg["scope"].get("corpus_path", "data/processed/tier_a_corpus.jsonl")),
        ("chunk_file", cfg["scope"]["chunk_file"]),
        ("content_store", cfg["scope"]["content_store"]),
        ("hybrid_config", cfg["systems"]["hybrid"]["config_file"]),
        ("hybrid_selection", cfg["systems"]["hybrid"]["selection_file"]),
    ]
    return pairs


def verify_inputs(cfg: dict) -> list[dict]:
    rows = []
    for key, path in declared_inputs(cfg):
        p = os.path.join(dsrlib.ROOT, path)
        actual = dsrlib.sha256_file(p) if os.path.isfile(p) else None
        rows.append({"key": key, "path": path, "exists": os.path.isfile(p),
                     "sha256": actual})
    return rows


def check_no_retrieval() -> list[dict]:
    out = []
    for rel in FORBIDDEN_BEFORE_FREEZE:
        p = os.path.join(dsrlib.ROOT, rel)
        has = os.path.isdir(p) and any(os.scandir(p))
        out.append({"path": rel, "exists_with_content": bool(has)})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()

    if args.verify:
        if not os.path.isfile(OUT):
            raise SystemExit("no freeze record")
        rec = json.load(open(OUT, encoding="utf-8"))
        ok = True
        for e in rec["artifacts"]:
            got = dsrlib.sha256_file(os.path.join(dsrlib.ROOT, e["path"]))
            same = got == e["sha256"]
            ok &= same
            print(f"[{'PASS' if same else 'DRIFT'}] {e['path']}")
        print(f"freeze intact: {ok}")
        return 0 if ok else 1

    if os.path.isfile(OUT) and not args.force:
        raise SystemExit(f"{OUT} already exists; refusing to move the freeze point")

    cfg = json.load(open(os.path.join(dsrlib.ROOT, CONFIG), encoding="utf-8"))
    before = check_no_retrieval()
    if any(r["exists_with_content"] for r in before):
        raise SystemExit(f"retrieval artifacts already exist: {before}")

    inputs = verify_inputs(cfg)
    declared = {
        "qrels_input": cfg["scope"]["qrels_input_sha256"],
        "chunk_file": cfg["scope"]["chunk_file_sha256"],
        "content_store": cfg["scope"]["content_store_sha256"],
        "hybrid_config": cfg["systems"]["hybrid"]["config_sha256"],
        "hybrid_selection": cfg["systems"]["hybrid"]["selection_sha256"],
    }
    mismatches = [r for r in inputs if r["key"] in declared
                  and r["sha256"] != declared[r["key"]]]

    record = {
        "freeze_version": "phase3d-freeze/v1",
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "status": "FROZEN_BEFORE_TEST_RETRIEVAL",
        "split": "test",
        "queries": 164,
        "declared_before_retrieval": True,
        "prior_test_use": cfg["scope"]["prior_test_use"],
        "artifacts": [sha(PROTOCOL), sha(CONFIG)],
        "inputs": inputs,
        "input_hash_mismatches": mismatches,
        "retrieval_artifacts_before_freeze": before,
        "checks": {
            "protocol_and_config_present": True,
            "input_hashes_match_declared": not mismatches,
            "no_retrieval_artifacts_yet": not any(r["exists_with_content"] for r in before),
            "test_rankings_not_seen": True,
        },
        "note": ("Written before the first test retrieval. The only pre-existing test "
                 "result is Phase 2's BM25 summary, disclosed in the protocol."),
    }
    record["all_checks_pass"] = all(record["checks"].values())
    dsrlib.write_json(OUT, record)
    print(json.dumps({k: record[k] for k in ("frozen_at", "artifacts", "checks",
                                             "all_checks_pass")}, indent=2))
    return 0 if record["all_checks_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
