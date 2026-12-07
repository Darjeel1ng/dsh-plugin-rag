#!/usr/bin/env python3
"""Phase 4 English test: generate one answer per test question under the
frozen configuration, with per-question atomic records and resume.

The runner is deliberately blind: it reads only
``results/phase4_test_en/inputs/questions.jsonl`` (``query_id`` + ``question``,
built by ``freeze_phase4_test_en.py``), calls the frozen hybrid retriever, the
frozen v1 evidence selector and the frozen local generator. It never opens the
rubric, the qrels or the test annotations.

    python scripts/run_phase4_test_en.py --phase retrieve
    python scripts/run_phase4_test_en.py --phase generate
    python scripts/run_phase4_test_en.py --phase both
    python scripts/run_phase4_test_en.py --phase generate --only q-advanced_dsh_user-002

Every finished question is written atomically to ``records/<qid>.json``; a
rerun skips records whose ``status == "ok"`` and keeps the first success. A
failed generation is retried up to ``--max-attempts`` times with the identical
configuration, and the reason is stored in ``attempts``.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ask_readme  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import localgen  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402
import raglib  # noqa: E402


def write_atomic(path: str, payload: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(tmp, path)


def load_questions(path: str) -> list[dict]:
    rows = list(dsrlib.read_jsonl(path))
    bad = [r for r in rows if not r.get("question_id") and not r.get("query_id")]
    if bad:
        raise SystemExit(f"{len(bad)} rows without an id in {path}")
    return rows


def qid(row: dict) -> str:
    return row.get("query_id") or row["question_id"]


def frozen_block(budget: dict) -> dict:
    snap = L.config_snapshot()
    return {
        "eval_sha256": snap["eval"]["sha256"],
        "dataset_id": snap["eval"]["dataset_id"],
        "corpus_sha256": snap["corpus"]["sha256"],
        "chunks_sha256": snap["corpus"]["chunks_sha256"],
        "content_store_sha256": snap["corpus"]["content_store_sha256"],
        "hybrid_config_sha256": snap["retrieval"]["hybrid_config_sha256"],
        "hybrid_selection_sha256": snap["retrieval"]["selection_sha256"],
        "selection_label": snap["retrieval"]["selection_label"],
        "rrf_k": snap["retrieval"]["rrf_k"],
        "weights": snap["retrieval"]["weights"],
        "candidate_depth": snap["retrieval"]["candidate_depth"],
        "final_depth": snap["retrieval"]["final_depth"],
        "strategy": L.STRATEGY,
        "expand_named": L.EXPAND_NAMED,
        "model": snap["generation"]["hf_id"],
        "revision": snap["generation"]["revision"],
        "dtype": snap["generation"]["dtype"],
        "enable_thinking": snap["generation"]["enable_thinking"],
        "do_sample": snap["generation"]["do_sample"],
        "prompt_budget": budget["prompt_budget"],
        "max_new_tokens": budget["max_new_tokens"],
        "max_chunk_tokens": budget["max_chunk_tokens"],
        "max_blocks": budget["max_blocks"],
        "max_blocks_named": budget["max_blocks_named"],
        "system_prompt_sha256": snap["prompt"]["system_prompt_sha256"],
        "rubric_sha256": L.rubric_hash(),
        "questions_input_sha256": snap.get("questions_input_sha256"),
        "code": snap["code"],
    }


def do_retrieve(rows: list[dict], force: bool = False) -> None:
    dsrlib.ensure_dir(L.RETRIEVAL_DIR)
    todo = []
    for row in rows:
        path = os.path.join(L.RETRIEVAL_DIR, f"{qid(row)}.json")
        if os.path.isfile(path) and not force:
            continue
        todo.append(row)
    print(f"retrieve: {len(rows)} questions, {len(todo)} to run", flush=True)
    if not todo:
        return
    t0 = time.perf_counter()
    searcher = hybridlib.HybridSearcher()
    load_s = time.perf_counter() - t0
    for row in todo:
        q = row["question"]
        t1 = time.perf_counter()
        top, timings = searcher.search(q, return_timings=True)
        ms = (time.perf_counter() - t1) * 1000
        payload = {
            "question_id": qid(row),
            "query": q,
            "ms": round(ms, 3),
            "timings": timings,
            "retriever_load_s": round(load_s, 2),
            "config": {"rrf_k": searcher.rrf_k, "weights": searcher.weights,
                       "candidate_depth": searcher.candidate_depth,
                       "final_depth": searcher.final_depth,
                       "evidence_budget_per_repo": searcher.evidence_budget,
                       "selection": searcher.selection},
            "top": top,
        }
        write_atomic(os.path.join(L.RETRIEVAL_DIR, f"{qid(row)}.json"), payload)
        print(f"[retrieve {qid(row)}] {ms:.0f} ms  repos={len(top)}", flush=True)
    del searcher
    try:
        import torch

        torch.cuda.empty_cache()
    except Exception:
        pass


def do_generate(rows: list[dict], force: bool = False, max_attempts: int = 3,
                questions_input_sha: str | None = None) -> dict:
    dsrlib.ensure_dir(L.RECORD_DIR)
    cfg = localgen.load_config()
    args = argparse.Namespace(context_tokens=None, max_new_tokens=None,
                              max_chunk_tokens=None, max_blocks=None)
    budget = ask_readme.resolve_budget(args, cfg)
    budget.update({"max_context_tokens": L.BUDGET["max_context_tokens"],
                   "prompt_safety_margin": L.BUDGET["prompt_safety_margin"],
                   "prompt_budget": L.BUDGET["prompt_budget"],
                   "max_new_tokens": L.BUDGET["max_new_tokens"],
                   "max_chunk_tokens": L.BUDGET["max_chunk_tokens"],
                   "max_blocks": L.BUDGET["max_blocks"],
                   "max_blocks_named": L.BUDGET["max_blocks_named"],
                   "depth": L.BUDGET["depth"],
                   "preset": L.BUDGET["preset"]})

    todo = []
    for row in rows:
        path = os.path.join(L.RECORD_DIR, f"{qid(row)}.json")
        if os.path.isfile(path) and not force:
            try:
                done = json.load(open(path, "r", encoding="utf-8"))
                if done.get("status") == "ok" and done.get("generation", {}).get("text"):
                    continue
            except Exception:
                pass
        if not os.path.isfile(os.path.join(L.RETRIEVAL_DIR, f"{qid(row)}.json")):
            raise SystemExit(f"missing retrieval for {qid(row)}; run --phase retrieve first")
        todo.append(row)
    print(f"generate: {len(rows)} questions, {len(todo)} to run, "
          f"budget={budget['prompt_budget']}/{budget['max_new_tokens']}", flush=True)
    if not todo:
        return {"ran": 0}

    t0 = time.perf_counter()
    backend = localgen.build_backend("transformers", L.MODEL_KEY, log=lambda *a, **k: None)
    model_load_s = time.perf_counter() - t0

    t0 = time.perf_counter()
    warm = backend.generate([{"role": "user", "content": "Reply with the single word READY."}],
                            max_new_tokens=8)
    warmup_s = time.perf_counter() - t0
    model = backend.describe()
    print(f"model={model['model']}@{str(model['revision'])[:8]} offline={model.get('loaded_offline')} "
          f"load={model_load_s:.1f}s warmup={warmup_s:.1f}s", flush=True)

    frozen = frozen_block(budget)
    frozen["questions_input_sha256"] = questions_input_sha
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    n_ok = n_fail = n_trunc = 0
    for row in todo:
        one_id = qid(row)
        rec_path = os.path.join(L.RECORD_DIR, f"{one_id}.json")
        retr_path = os.path.join(L.RETRIEVAL_DIR, f"{one_id}.json")
        retrieval = json.load(open(retr_path, "r", encoding="utf-8"))
        top = retrieval["top"]

        t_ev = time.perf_counter()
        assembled = raglib.assemble_evidence(
            top[:L.BUDGET["depth"]], backend, budget["prompt_budget"],
            max_chunk_tokens=budget["max_chunk_tokens"],
            max_blocks=budget["max_blocks"],
            max_blocks_named=budget["max_blocks_named"],
            question=row["question"], expand_named=L.EXPAND_NAMED, strategy=L.STRATEGY)
        evidence_ms = (time.perf_counter() - t_ev) * 1000
        blocks = assembled["blocks"]
        prompt = raglib.build_messages(row["question"], blocks)
        prompt_tokens = backend.count_tokens(prompt)
        if prompt_tokens > budget["prompt_budget"]:
            raise RuntimeError(f"{one_id}: prompt {prompt_tokens} over budget "
                               f"{budget['prompt_budget']}")

        attempts = []
        generation = None
        for attempt in range(1, max_attempts + 1):
            t_gen = time.perf_counter()
            try:
                gen = backend.generate(prompt, max_new_tokens=budget["max_new_tokens"])
                elapsed = (time.perf_counter() - t_gen) * 1000
                attempts.append({"attempt": attempt, "ok": True, "error": None,
                                 "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                 "generation_ms": round(elapsed, 2),
                                 "finish_reason": gen.get("finish_reason"),
                                 "completion_tokens": gen.get("completion_tokens")})
                generation = gen
                break
            except Exception as exc:  # noqa: BLE001 - recorded, then retried
                elapsed = (time.perf_counter() - t_gen) * 1000
                attempts.append({"attempt": attempt, "ok": False,
                                 "error": f"{type(exc).__name__}: {exc}",
                                 "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                 "generation_ms": round(elapsed, 2)})
                print(f"[{one_id}] attempt {attempt} failed: {type(exc).__name__}: {exc}",
                      flush=True)
                try:
                    backend.torch.cuda.empty_cache()
                except Exception:
                    pass

        try:
            backend.torch.cuda.empty_cache()
            backend.torch.cuda.reset_peak_memory_stats()
        except Exception:
            pass

        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if generation is None:
            record = {
                "question_id": one_id,
                "task_type": row.get("task_type"),
                "subtype": row.get("subtype"),
                "question": row["question"],
                "status": "failed",
                "retrieval": {"ms": retrieval["ms"], "timings": retrieval["timings"],
                              "repos": [{"rank": e["rank"], "repo": e["repo"],
                                         "rrf_score": e["rrf_score"],
                                         "found_by": e.get("found_by"),
                                         "evidence_chunk_ids": [x["chunk_id"]
                                                                for x in (e.get("evidence") or [])]}
                                        for e in top]},
                "evidence": raglib.evidence_table(blocks),
                "evidence_stats": assembled["stats"],
                "dropped": assembled["dropped"],
                "prompt": {"messages": prompt, "tokens": prompt_tokens},
                "generation": {},
                "budget": budget,
                "config": frozen,
                "timings": {"evidence_ms": round(evidence_ms, 2)},
                "attempts": attempts,
                "run": {"started_at": started, "updated_at": now,
                        "model_load_s": round(model_load_s, 2), "warmup_s": round(warmup_s, 2),
                        "model": model, "phases": "retrieve stage separate"},
            }
            write_atomic(rec_path, record)
            n_fail += 1
            print(f"[{one_id}] FAILED after {max_attempts} attempts", flush=True)
            continue

        check = raglib.check_answer(generation["text"], blocks, row["question"])
        citation_map = [{"number": b["cite"], "repo": b["repo"], "chunk_id": b["chunk_id"],
                         "heading_path": b["heading_path"],
                         "url": (b.get("citation") or {}).get("url"),
                         "citation_status": (b.get("citation") or {}).get("status")}
                        for b in blocks]
        record = {
            "question_id": one_id,
            "task_type": row.get("task_type"),
            "subtype": row.get("subtype"),
            "question": row["question"],
            "status": "ok",
            "retrieval": {"ms": retrieval["ms"], "timings": retrieval["timings"],
                          "repos": [{"rank": e["rank"], "repo": e["repo"],
                                     "rrf_score": e["rrf_score"],
                                     "found_by": e.get("found_by"),
                                     "evidence_chunk_ids": [x["chunk_id"]
                                                            for x in (e.get("evidence") or [])]}
                                    for e in top]},
            "evidence": raglib.evidence_table(blocks),
            "evidence_stats": assembled["stats"],
            "dropped": assembled["dropped"],
            "prompt": {"messages": prompt, "tokens": prompt_tokens},
            "generation": generation,
            "answer": generation["text"],
            "citation_map": citation_map,
            "checks": check,
            "budget": budget,
            "config": frozen,
            "timings": {"retrieval_ms": retrieval["ms"],
                        "evidence_ms": round(evidence_ms, 2),
                        "generation_ms": generation.get("generation_ms"),
                        "ttft_ms": generation.get("ttft_ms"),
                        "end_to_end_ms": round(retrieval["ms"] + evidence_ms
                                               + (generation.get("generation_ms") or 0), 2),
                        "note": "retrieval_ms measured in the separate retrieve stage; "
                                "end_to_end_ms is the sum of stages, not wall clock"},
            "attempts": attempts,
            "run": {"started_at": started, "updated_at": now,
                    "model_load_s": round(model_load_s, 2), "warmup_s": round(warmup_s, 2),
                    "model": model, "phases": "retrieve stage separate",
                    "first_success_at": now},
        }
        write_atomic(rec_path, record)
        n_ok += 1
        if generation.get("finish_reason") == "length":
            n_trunc += 1
        print(f"[{one_id}] {(record.get('task_type') or '?'):18s} "
              f"{len(blocks)}blk/{prompt_tokens}ptok/{generation.get('completion_tokens')}tok/"
              f"{generation.get('generation_ms', 0)/1000:.1f}s "
              f"{'TRUNC' if generation.get('finish_reason') == 'length' else 'stop'}", flush=True)

    print(f"generated ok={n_ok} failed={n_fail} truncated={n_trunc}", flush=True)
    return {"ran": len(todo), "ok": n_ok, "failed": n_fail, "truncated": n_trunc}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="both", choices=["both", "retrieve", "generate"])
    ap.add_argument("--questions-file", default=L.QUESTIONS_PATH)
    ap.add_argument("--only", default=None, help="comma-separated query ids")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--max-attempts", type=int, default=3)
    ap.add_argument("--out-root", default=None,
                    help="override the results root (used by the CLI/batch parity check)")
    args = ap.parse_args()

    if args.out_root:
        L.OUT_DIR = args.out_root
        L.RECORD_DIR = os.path.join(args.out_root, "records")
        L.RETRIEVAL_DIR = os.path.join(args.out_root, "retrieval")
        dsrlib.ensure_dir(L.RECORD_DIR)
        dsrlib.ensure_dir(L.RETRIEVAL_DIR)

    dsrlib.load_frozen()
    rows = load_questions(args.questions_file)
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        rows = [r for r in rows if qid(r) in wanted]
    if args.limit:
        rows = rows[:args.limit]
    if not rows:
        raise SystemExit("no questions selected")
    questions_sha = L.sha256_file(args.questions_file)

    if args.phase in ("both", "retrieve"):
        do_retrieve(rows, force=args.force)
        if args.phase == "retrieve":
            return 0
    do_generate(rows, force=args.force, max_attempts=args.max_attempts,
                questions_input_sha=questions_sha)
    return 0


if __name__ == "__main__":
    sys.exit(main())
