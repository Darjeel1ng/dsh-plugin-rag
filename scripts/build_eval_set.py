#!/usr/bin/env python3
"""Assemble, split and lock the evaluation set.

Inputs
  validated_pool.jsonl        all generated candidates (+ automated QC)
  validate/verdicts_*.jsonl   Stage B quality verdicts (independent agents)
  expand/judge_*.jsonl        Stage C relevance verdicts (independent agents)
  expand/verdicts_*.jsonl     Stage C aggregated labels

Outputs
  data/eval/candidates.jsonl              every candidate with its final status
  data/eval/eval_dev.jsonl                 dev split  (tuning only)
  data/eval/eval_test.jsonl                test split (locked)
  data/eval/EVAL_DATASET_MANIFEST.json     hashes + taxonomy + protocol notes

Split protocol: stratified by (task_type, subtype), fixed seed, alternating
assignment so dev and test stay close in size and taxonomy.

    python scripts/build_eval_set.py --seed 20261119
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

EVAL_VERSION = "dsh-readme-eval/v1"


def load_jsonl_dir(directory: str, prefix: str) -> list[dict]:
    out = []
    if not os.path.isdir(directory):
        return out
    for name in sorted(os.listdir(directory)):
        if name.startswith(prefix) and name.endswith(".jsonl"):
            out.extend(dsrlib.read_jsonl(os.path.join(directory, name)))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", default=os.path.join(dsrlib.EVAL_WORK, "validated_pool.jsonl"))
    ap.add_argument("--validate-dir", default=os.path.join(dsrlib.EVAL_WORK, "validate"))
    ap.add_argument("--expand-dir", default=os.path.join(dsrlib.EVAL_WORK, "expand"))
    ap.add_argument("--out-dir", default=dsrlib.EVAL)
    ap.add_argument("--seed", type=int, default=20261119)
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()
    pool = list(dsrlib.read_jsonl(args.pool))
    pool_by_id = {r["cand_id"]: r for r in pool}

    verdicts = {v["cand_id"]: v for v in load_jsonl_dir(args.validate_dir, "verdicts_")}
    labels = load_jsonl_dir(args.expand_dir, "verdicts_")

    expanded: dict[str, dict] = defaultdict(lambda: {"relevant": set(), "ambiguous": set()})
    for lab in labels:
        qid = lab["query_id"]
        if lab["label"] == "relevant":
            expanded[qid]["relevant"].add(lab["repo"])
        elif lab["label"] == "ambiguous":
            expanded[qid]["ambiguous"].add(lab["repo"])

    accepted, rejected = [], []
    for cand in pool:
        v = verdicts.get(cand["cand_id"])
        reason = []
        if v is None:
            status, note = "unvalidated", "no Stage B verdict"
        elif v["verdict"] != "accept":
            status, note = "rejected", v.get("reason", "")
            reason = v.get("flags") or []
        elif cand["task_type"] == "plugin_discovery" and (cand.get("qc", {}).get("leakage")):
            status, note = "rejected", "automated leakage check: " + "; ".join(cand["qc"]["leakage"])
        else:
            status, note = "accepted", v.get("reason", "")
        cand["validation_status"] = status
        cand["validation_notes"] = note
        cand["validation_flags"] = reason
        if status == "accepted":
            accepted.append(cand)
        else:
            rejected.append(cand)

    # intermediate artifact: queries that passed Stage B, before ground-truth
    # expansion. Used by prepare_expansion.py.
    accepted_path = os.path.join(dsrlib.EVAL_WORK, "accepted.jsonl")
    dsrlib.write_jsonl(accepted_path, [
        dict(c, query_id="q-" + c["cand_id"], seed_repos=[c["seed_repo"]],
             relevant_repos=[c["seed_repo"]])
        for c in sorted(accepted, key=lambda r: r["cand_id"])
    ])

    # ---------------------------------------------------------------- ground truth
    for cand in accepted:
        seed = cand["seed_repo"]
        qid = "q-" + cand["cand_id"]
        extra = expanded.get(qid)
        relevant = {seed}
        ambiguous = set()
        if extra:
            relevant |= extra["relevant"]
            ambiguous |= extra["ambiguous"]
        ambiguous -= relevant
        cand["seed_repos"] = [seed]
        cand["relevant_repos"] = sorted(relevant)
        cand["ambiguous_repos"] = sorted(ambiguous)
        cand["expansion_applied"] = bool(extra)

    # ---------------------------------------------------------------- stratified split
    strata: dict[tuple, list[dict]] = defaultdict(list)
    for cand in accepted:
        strata[(cand["task_type"], cand["subtype"])].append(cand)

    rng = random.Random(args.seed)
    for key in sorted(strata):
        group = sorted(strata[key], key=lambda r: r["cand_id"])
        rng.shuffle(group)
        for i, cand in enumerate(group):
            cand["split"] = "dev" if i % 2 == 0 else "test"

    dev = [c for c in accepted if c["split"] == "dev"]
    test = [c for c in accepted if c["split"] == "test"]

    def to_record(cand: dict) -> dict:
        return {
            "query_id": "q-" + cand["cand_id"],
            "query": cand["query"],
            "task_type": cand["task_type"],
            "subtype": cand["subtype"],
            "difficulty": cand.get("difficulty"),
            "specificity": cand.get("specificity"),
            "generation_role": cand.get("role"),
            "seed_repos": cand["seed_repos"],
            "relevant_repos": cand["relevant_repos"],
            "ambiguous_repos": cand["ambiguous_repos"],
            "evidence": cand.get("evidence"),
            "validation_status": "accepted",
            "validation_notes": cand.get("validation_notes", ""),
            "leakage_check": "passed" if not cand.get("qc", {}).get("leakage") else "flagged",
            "split": cand["split"],
            "expansion_applied": cand.get("expansion_applied", False),
            "provenance": {
                "cand_id": cand["cand_id"],
                "source_file": cand.get("source_file"),
                "generation_notes": cand.get("generation_notes"),
                "auto_qc": cand.get("qc"),
            },
            "schema_version": EVAL_VERSION,
            "dataset_id": frozen["dataset_id"],
        }

    out_dir = dsrlib.ensure_dir(args.out_dir)
    dev_path = os.path.join(out_dir, "eval_dev.jsonl")
    test_path = os.path.join(out_dir, "eval_test.jsonl")
    cand_path = os.path.join(out_dir, "candidates.jsonl")

    dev_n = dsrlib.write_jsonl(dev_path, [to_record(c) for c in sorted(dev, key=lambda r: r["cand_id"])])
    test_n = dsrlib.write_jsonl(test_path, [to_record(c) for c in sorted(test, key=lambda r: r["cand_id"])])
    cand_n = dsrlib.write_jsonl(cand_path, sorted(pool, key=lambda r: r["cand_id"]))

    def dist(rows: list[dict]) -> dict:
        return {
            "n": len(rows),
            "task_type": dict(Counter(r["task_type"] for r in rows)),
            "subtype": dict(Counter(r["subtype"] for r in rows)),
            "difficulty": dict(Counter(r.get("difficulty") for r in rows)),
        }

    multi = sum(1 for c in accepted if len(c["relevant_repos"]) > 1)
    avg_rel = sum(len(c["relevant_repos"]) for c in accepted) / max(1, len(accepted))
    words = sorted(len(c["query"].split()) for c in accepted)

    manifest = {
        "eval_version": EVAL_VERSION,
        "dataset_id": frozen["dataset_id"],
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "seed": args.seed,
        "files": {
            "candidates": {"path": "data/eval/candidates.jsonl", "records": cand_n,
                           "sha256": dsrlib.sha256_file(cand_path)},
            "dev": {"path": "data/eval/eval_dev.jsonl", "records": dev_n,
                    "sha256": dsrlib.sha256_file(dev_path)},
            "test": {"path": "data/eval/eval_test.jsonl", "records": test_n,
                     "sha256": dsrlib.sha256_file(test_path)},
        },
        "counts": {
            "candidates_generated": len(pool),
            "rejected_by_validation": len(rejected),
            "accepted": len(accepted),
            "dev": len(dev),
            "test": len(test),
            "multi_relevant": multi,
            "avg_relevant_repos": round(avg_rel, 2),
        },
        "dev_distribution": dist(dev),
        "test_distribution": dist(test),
        "query_words": {"min": words[0] if words else 0,
                        "median": words[len(words) // 2] if words else 0,
                        "max": words[-1] if words else 0},
        "rejection_reasons": dict(Counter(r["validation_notes"] for r in rejected).most_common(20)),
        "protocol": {
            "dev_usage": "all chunking / BM25 / aggregation tuning",
            "test_usage": "one final scoring run with the chosen configuration",
            "test_locked": True,
            "test_sha256": dsrlib.sha256_file(test_path),
        },
    }
    dsrlib.write_json(os.path.join(out_dir, "EVAL_DATASET_MANIFEST.json"), manifest)

    print(f"candidates   : {len(pool)}")
    print(f"accepted     : {len(accepted)}  (rejected {len(rejected)})")
    print(f"dev / test   : {dev_n} / {test_n}")
    print(f"multi-relevant: {multi} ({multi / max(1, len(accepted)) * 100:.1f}%), "
          f"avg relevant repos {avg_rel:.2f}")
    print(f"test sha256  : {manifest['protocol']['test_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
