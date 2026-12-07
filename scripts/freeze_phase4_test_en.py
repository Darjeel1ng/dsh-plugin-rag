#!/usr/bin/env python3
"""Freeze the Phase 4 English test configuration before any test answer exists.

Checks, in order:

1. the reviewed test set is exactly 164 unique English questions, 93
   ``plugin_discovery`` + 71 ``documentation_qa``, and its sha256 matches
   ``EVAL_MANIFEST_V4_TEST.json``;
2. the corpus / chunk file / content store / hybrid config / hybrid selection
   are the artefacts Phase 3D froze (hashes match ``PROTOCOL_FREEZE.json``);
3. the resolved retrieval parameters equal the frozen values
   (rrf_k=10, w_bm25=1.5, w_dense=1.0, depth 100 -> 10, 3 chunks per repo);
4. the generation configuration is the Phase 4B one
   (Qwen3.5-4B @ pinned revision, bf16, greedy, thinking off, 2600/280);
5. no test answer record exists yet (the rubric must be frozen first).

Writes ``results/phase4_test_en/FREEZE.json`` and the answer-blind question
input ``results/phase4_test_en/inputs/questions.jsonl``.

    python scripts/freeze_phase4_test_en.py
    python scripts/freeze_phase4_test_en.py --check   # re-verify, write nothing
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402


def check_frozen_inputs() -> dict:
    freeze = L.read_json(L.PHASE3D_FREEZE)
    declared = {a["key"] if "key" in a else a["path"]: a for a in freeze["inputs"]}
    out = {"declared_queries": freeze["queries"],
           "status": freeze["status"], "mismatches": [], "checked": []}
    for key, rel in (("qrels_input", os.path.relpath(L.EVAL_PATH, dsrlib.ROOT)),
                     ("corpus", os.path.relpath(L.CORPUS_PATH, dsrlib.ROOT)),
                     ("chunk_file", os.path.relpath(L.CHUNK_PATH, dsrlib.ROOT)),
                     ("content_store", os.path.relpath(L.STORE_PATH, dsrlib.ROOT)),
                     ("hybrid_config", os.path.relpath(L.HYBRID_CONFIG, dsrlib.ROOT)),
                     ("hybrid_selection", os.path.relpath(L.HYBRID_SELECTION, dsrlib.ROOT))):
        # the frozen 3D qrels input is the v2 file that v4-test derives from;
        # compare only the artefacts that must be byte-identical
        if key == "qrels_input":
            continue
        ent = declared.get(key)
        if not ent:
            out["mismatches"].append({"key": key, "reason": "not declared in phase3d freeze"})
            continue
        actual = L.sha256_file(os.path.join(dsrlib.ROOT, rel))
        ok = actual == ent.get("sha256")
        out["checked"].append({"key": key, "sha256": actual, "matches": ok})
        if not ok:
            out["mismatches"].append({"key": key, "expected": ent.get("sha256"), "actual": actual})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    rows = L.load_eval_rows()
    inventory = L.verify_inventory(rows)
    frozen_inputs = check_frozen_inputs()
    snap = L.config_snapshot()
    parent = L.read_json(os.path.join(dsrlib.DATA, "eval_reviewed", "v4_test", "EVAL_MANIFEST_V4_TEST.json"))
    snapshot = snap["retrieval"]
    param_checks = {
        "rrf_k_10": snapshot["rrf_k"] == 10,
        "weights_1.5_1.0": snapshot["weights"] == {"bm25": 1.5, "dense": 1.0},
        "candidate_depth_100": snapshot["candidate_depth"] == 100,
        "final_depth_10": snapshot["final_depth"] == 10,
        "evidence_budget_3": snapshot["evidence_budget_per_repo"] == 3,
        "selection_v1": snap["selection"]["strategy"] == "v1",
        "expand_named": snap["selection"]["expand_named"] is True,
        "budget_2600_280": (snap["generation"]["budget"]["prompt_budget"] == 2600
                            and snap["generation"]["budget"]["max_new_tokens"] == 280),
        "model_revision_pinned": snap["generation"]["revision"] == "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a",
        "bf16": snap["generation"]["dtype"] == "bfloat16",
        "greedy": snap["generation"]["do_sample"] is False,
        "thinking_off": snap["generation"]["enable_thinking"] is False,
    }
    records_present = 0
    if os.path.isdir(L.RECORD_DIR):
        records_present = len([f for f in os.listdir(L.RECORD_DIR) if f.endswith(".json")])
    payload = {
        "freeze_version": "phase4-test-en-freeze/v1",
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "scope": {"split": "test", "language": "en", "systems": 1, "strategy": "v1",
                  "out_of_scope": ["v2", "9B", "Chinese questions", "frontend", "deployment"]},
        "inventory": inventory,
        "parent_manifest": {"eval_version": parent["eval_version"], "dataset_id": parent["dataset_id"],
                            "counts": parent["counts"]["by_task_type"]},
        "phase3d_frozen_inputs": frozen_inputs,
        "config": snap,
        "param_checks": param_checks,
        "all_param_checks_pass": all(param_checks.values()),
        "answers_before_rubric_freeze": records_present,
        "rubric": {"path": os.path.relpath(L.RUBRIC_PATH, dsrlib.ROOT),
                   "sha256": L.rubric_hash(), "exists": os.path.isfile(L.RUBRIC_PATH)},
        "questions_input": {"path": os.path.relpath(L.QUESTIONS_PATH, dsrlib.ROOT),
                            "sha256": L.sha256_file(L.QUESTIONS_PATH)
                            if os.path.isfile(L.QUESTIONS_PATH) else None,
                            "fields": ["query_id", "question"]},
    }
    checks = {
        "inventory_164_unique": inventory["counts_match"],
        "all_english": inventory["all_english"],
        "eval_hash_matches_manifest": inventory["eval_sha256_matches_manifest"],
        "frozen_inputs_unchanged": not frozen_inputs["mismatches"],
        "frozen_retrieval_params": all(v for k, v in param_checks.items()),
        "no_answers_before_freeze": records_present == 0,
    }
    payload["checks"] = checks
    payload["all_checks_pass"] = all(checks.values())

    print(json.dumps({"inventory": inventory, "checks": checks,
                      "rubric_sha256": payload["rubric"]["sha256"]}, ensure_ascii=False, indent=1))
    if args.check:
        return 0 if payload["all_checks_pass"] else 1

    L.ensure_dirs()
    dsrlib.write_jsonl(L.QUESTIONS_PATH, L.build_question_inputs(rows))
    payload["questions_input"]["sha256"] = L.sha256_file(L.QUESTIONS_PATH)
    dsrlib.write_json(os.path.join(L.OUT_DIR, "FREEZE.json"), payload)
    print(f"wrote {os.path.join(L.OUT_DIR, 'FREEZE.json')}")
    print(f"wrote {L.QUESTIONS_PATH} ({inventory['questions']} rows)")
    return 0 if payload["all_checks_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
