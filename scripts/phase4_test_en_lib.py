#!/usr/bin/env python3
"""Phase 4 test (English, full 164) — frozen configuration and shared helpers.

Everything in this module is *read-only* with respect to the frozen artefacts.
It is imported by the freeze script, the generation runner, the adjudication
builder and the independent recompute; none of them may change a weight, a
budget, the corpus or the rubric.

Frozen system (declared in reports/PHASE4B_FINAL_EN.md, §10-11 and
configs/generation_models.json):

* retrieval : frozen Phase 3 hybrid (``hybridlib.HybridSearcher``) — weighted
  RRF over repository rankings, ``rrf_k=10``, ``w_bm25=1.5``, ``w_dense=1.0``,
  candidate depth 100, final depth 10, <=3 evidence chunks per repository.
* selection : evidence strategy ``v1`` (Phase 4A round-robin / README order),
  named-repository expansion on.
* generation: ``Qwen/Qwen3.5-4B`` at the pinned revision, bf16, greedy,
  thinking disabled, ``prompt_budget=2600``, ``max_new_tokens=280``.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

PHASE = "phase4_test_en"
OUT_DIR = os.path.join(dsrlib.RESULTS, PHASE)
INPUT_DIR = os.path.join(OUT_DIR, "inputs")
RECORD_DIR = os.path.join(OUT_DIR, "records")
RETRIEVAL_DIR = os.path.join(OUT_DIR, "retrieval")
RUBRIC_PATH = os.path.join(OUT_DIR, "RUBRIC_FROZEN.jsonl")
QUESTIONS_PATH = os.path.join(INPUT_DIR, "questions.jsonl")

EVAL_PATH = os.path.join(dsrlib.DATA, "eval_reviewed", "v4_test", "eval_test.jsonl")
EVAL_MANIFEST = os.path.join(dsrlib.DATA, "eval_reviewed", "v4_test", "EVAL_MANIFEST_V4_TEST.json")
EVAL_DATASET_ID = "sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c"
EVAL_SHA = "0a75d35feef69e1b21dde507836e33c78fd8bfaeba512ffd51cc9054bbbf77fb"

CORPUS_PATH = os.path.join(dsrlib.DATA, "processed", "tier_a_corpus.jsonl")
CHUNK_PATH = os.path.join(dsrlib.DATA, "chunks", "md_cap512.jsonl.gz")
STORE_PATH = os.path.join(dsrlib.DATA, "index", "content.sqlite")
HYBRID_CONFIG = os.path.join(dsrlib.CONFIGS, "hybrid_experiments.json")
HYBRID_SELECTION = os.path.join(dsrlib.RESULTS, "phase3b", "HYBRID_SELECTION.json")
GEN_CONFIG = os.path.join(dsrlib.CONFIGS, "generation_models.json")
PHASE3D_FREEZE = os.path.join(dsrlib.RESULTS, "phase3d_test", "PROTOCOL_FREEZE.json")

# code that produces the prompt, the evidence numbering and the citations
CODE_FILES = [
    "scripts/hybridlib.py",
    "scripts/raglib.py",
    "scripts/localgen.py",
    "scripts/ask_readme.py",
    "scripts/content_store.py",
    "scripts/phase4_test_en_lib.py",
    "scripts/run_phase4_test_en.py",
]

# ---------------------------------------------------------------- frozen knobs
BUDGET = {
    "prompt_budget": 2600,
    "max_new_tokens": 280,
    "max_context_tokens": 2600 + 280 + 64,
    "prompt_safety_margin": 64,
    "max_chunk_tokens": 900,
    "max_blocks": 12,
    "max_blocks_named": 16,
    "depth": 10,
    "preset": "phase4b (prompt_budget=2600, max_new_tokens=280)",
}
STRATEGY = "v1"
EXPAND_NAMED = True
RETRIEVAL = {
    "rrf_k": 10,
    "weights": {"bm25": 1.5, "dense": 1.0},
    "candidate_depth": 100,
    "final_depth": 10,
    "evidence_budget_per_repo": 3,
    "aggregation": "max",
}
MODEL_KEY = "qwen3_5_4b"
EXPECTED_COUNTS = {"plugin_discovery": 93, "documentation_qa": 71, "total": 164}


def sha256_file(path: str) -> str:
    return dsrlib.sha256_file(path)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_json(path: str):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_eval_rows() -> list[dict]:
    return list(dsrlib.read_jsonl(EVAL_PATH))


def build_question_inputs(rows: list[dict] | None = None) -> list[dict]:
    """The only thing the generation side is allowed to read: id + question.

    Deliberately drops ``relevant_repos``, ``evidence``, ``seed_repos``,
    ``validation_notes`` and every other annotation field, so the generator
    cannot see the gold answer.
    """
    rows = rows if rows is not None else load_eval_rows()
    return [{"query_id": r["query_id"], "question": r["query"]} for r in rows]


def verify_inventory(rows: list[dict]) -> dict:
    ids = [r["query_id"] for r in rows]
    by_type = {}
    for r in rows:
        by_type[r["task_type"]] = by_type.get(r["task_type"], 0) + 1
    import re

    cjk = re.compile(r"[\u3400-\u9fff]")
    non_english = [r["query_id"] for r in rows
                   if cjk.search(r["query"]) and
                   len(cjk.findall(r["query"])) * 3 >= len(re.findall(r"[A-Za-z]", r["query"]))]
    manifest = read_json(EVAL_MANIFEST)
    return {
        "questions": len(rows),
        "unique_query_ids": len(set(ids)),
        "by_task_type": by_type,
        "expected": EXPECTED_COUNTS,
        "counts_match": (len(rows) == EXPECTED_COUNTS["total"]
                         and len(set(ids)) == EXPECTED_COUNTS["total"]
                         and by_type.get("plugin_discovery") == EXPECTED_COUNTS["plugin_discovery"]
                         and by_type.get("documentation_qa") == EXPECTED_COUNTS["documentation_qa"]),
        "eval_sha256": sha256_file(EVAL_PATH),
        "eval_sha256_matches_manifest": sha256_file(EVAL_PATH) == EVAL_MANIFEST_SHA(),
        "manifest_records": manifest["files"]["eval_test.jsonl"]["records"],
        "manifest_queries": manifest["counts"]["queries"],
        "dataset_id": manifest["dataset_id"],
        "dataset_id_matches": manifest["dataset_id"] == EVAL_DATASET_ID,
        "non_english_question_ids": non_english,
        "all_english": not non_english,
    }


def EVAL_MANIFEST_SHA() -> str:  # noqa: N802 - constant-like helper
    return read_json(EVAL_MANIFEST)["files"]["eval_test.jsonl"]["sha256"]


def config_snapshot() -> dict:
    """Everything that must be identical for the run to count as frozen."""
    cfg = read_json(GEN_CONFIG)
    spec = cfg["models"][MODEL_KEY]
    sel = read_json(HYBRID_SELECTION)
    hcfg = read_json(HYBRID_CONFIG)
    return {
        "phase": PHASE,
        "eval": {"path": os.path.relpath(EVAL_PATH, dsrlib.ROOT), "sha256": sha256_file(EVAL_PATH),
                 "dataset_id": EVAL_DATASET_ID,
                 "manifest_path": os.path.relpath(EVAL_MANIFEST, dsrlib.ROOT),
                 "manifest_sha256": sha256_file(EVAL_MANIFEST)},
        "corpus": {"path": os.path.relpath(CORPUS_PATH, dsrlib.ROOT), "sha256": sha256_file(CORPUS_PATH),
                   "chunks": os.path.relpath(CHUNK_PATH, dsrlib.ROOT), "chunks_sha256": sha256_file(CHUNK_PATH),
                   "content_store": os.path.relpath(STORE_PATH, dsrlib.ROOT),
                   "content_store_sha256": sha256_file(STORE_PATH)},
        "retrieval": {"module": "scripts/hybridlib.py", "hybrid_config": os.path.relpath(HYBRID_CONFIG, dsrlib.ROOT),
                      "hybrid_config_sha256": sha256_file(HYBRID_CONFIG),
                      "selection_record": os.path.relpath(HYBRID_SELECTION, dsrlib.ROOT),
                      "selection_sha256": sha256_file(HYBRID_SELECTION),
                      "selection_label": sel.get("label"),
                      "rrf_k": sel["rrf_k"], "weights": sel["weights"],
                      "candidate_depth": hcfg["retrieval"]["candidate_depth"],
                      "final_depth": hcfg["retrieval"]["final_depth"],
                      "aggregation": hcfg["retrieval"]["aggregation"],
                      "evidence_budget_per_repo": hcfg["evidence"]["budget_chunks_per_repo"],
                      "frozen_values": RETRIEVAL},
        "selection": {"strategy": STRATEGY, "expand_named": EXPAND_NAMED,
                      "module": "scripts/raglib.py::assemble_evidence"},
        "generation": {"model_key": MODEL_KEY, "hf_id": spec["hf_id"], "revision": spec["revision"],
                       "dtype": spec["dtype"], "enable_thinking": spec["enable_thinking"],
                       "do_sample": cfg["decode"]["do_sample"],
                       "decode": cfg["decode"], "budget": BUDGET},
        "prompt": {"module": "scripts/raglib.py::build_messages",
                   "system_prompt_sha256": prompt_sha()},
        "code": {rel: sha256_file(os.path.join(dsrlib.ROOT, rel)) for rel in CODE_FILES},
        "protocol": {"metric": "macro mean over questions of per-question answer-fact rate",
                     "fact_requires": "expressed AND citation-supported",
                     "judging": "model review (deepseek-flash) with rule-assisted candidate matching"},
    }


def prompt_sha() -> str:
    import raglib

    return sha256_text(raglib.SYSTEM_PROMPT)


def question_set_sha(rows: list[dict]) -> str:
    payload = "\n".join(f"{r['query_id']}\t{r['question']}" for r in rows)
    return sha256_text(payload)


def rubric_hash() -> str | None:
    if not os.path.isfile(RUBRIC_PATH):
        return None
    return sha256_file(RUBRIC_PATH)


def ensure_dirs() -> None:
    for d in (OUT_DIR, INPUT_DIR, RECORD_DIR, RETRIEVAL_DIR):
        dsrlib.ensure_dir(d)


def load_rubric() -> list[dict]:
    return list(dsrlib.read_jsonl(RUBRIC_PATH))
