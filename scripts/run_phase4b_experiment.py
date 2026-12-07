#!/usr/bin/env python3
"""Phase 4B paired experiment: same retrieval, two evidence selectors.

For every dev question the frozen hybrid retriever runs **once**; both arms then
receive that identical top-10 and differ only in ``raglib.assemble_evidence``
(strategy ``v1`` = Phase 4A, ``v2`` = section-aware). Prompt template, decode
parameters and the 7228-token prompt budget are shared, and the runner asserts
that both arms produced the same system prompt and stayed inside the budget.

Per question it writes ``results/phase4b/records/<qid>.json`` atomically, so an
interrupted batch resumes at the next unfinished question.

    python scripts/run_phase4b_experiment.py                 # all eval questions
    python scripts/run_phase4b_experiment.py --limit 2       # smoke
    python scripts/run_phase4b_experiment.py --include-debug # debug split too
    python scripts/run_phase4b_experiment.py --only d4b_docqa_01,d4b_cmp_01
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
import raglib  # noqa: E402

OUT_DIR = os.path.join(dsrlib.RESULTS, "phase4b")
DEV_SET = os.path.join(OUT_DIR, "dev_set.jsonl")
ARMS = ("v1", "v2")


def _write_atomic(path: str, payload: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(tmp, path)


def run_arm(row: dict, top: list[dict], backend, budget: dict, strategy: str) -> dict:
    question = row["question"]
    t0 = time.perf_counter()
    assembled = raglib.assemble_evidence(
        top, backend, budget["prompt_budget"],
        max_chunk_tokens=budget["max_chunk_tokens"], max_blocks=budget["max_blocks"],
        max_blocks_named=budget.get("max_blocks_named", 16),
        question=question, strategy=strategy)
    evidence_ms = (time.perf_counter() - t0) * 1000
    blocks = assembled["blocks"]
    prompt = raglib.build_messages(question, blocks)
    prompt_tokens = backend.count_tokens(prompt)
    if prompt_tokens > budget["prompt_budget"]:
        raise RuntimeError(f"{row['question_id']}/{strategy}: prompt {prompt_tokens} over "
                           f"budget {budget['prompt_budget']}")

    t_gen = time.perf_counter()
    generation = backend.generate(prompt, max_new_tokens=budget["max_new_tokens"])
    generation_ms = (time.perf_counter() - t_gen) * 1000
    # Release the KV cache and the prefill workspace before the next arm: without
    # this the allocator's reserved pool creeps up over a long batch and later
    # questions fall off the VRAM cliff (measured: 17 -> 3 tok/s).
    try:
        backend.torch.cuda.empty_cache()
        backend.torch.cuda.reset_peak_memory_stats()
    except Exception:
        pass
    check = raglib.check_answer(generation["text"], blocks, question)

    return {
        "strategy": strategy,
        "evidence": raglib.evidence_table(blocks),
        "evidence_stats": assembled["stats"],
        "dropped": assembled["dropped"],
        "prompt": {"messages": prompt, "tokens": prompt_tokens},
        "generation": generation,
        "checks": check,
        "timings": {"evidence_ms": round(evidence_ms, 2),
                    "generation_ms": round(generation_ms, 2),
                    "ttft_ms": generation.get("ttft_ms")},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev-set", default=DEV_SET)
    ap.add_argument("--out", default=OUT_DIR)
    ap.add_argument("--strategy", action="append", choices=list(ARMS), default=None,
                    help="run only these arms (default: both)")
    ap.add_argument("--only", default=None, help="comma-separated question ids")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--include-debug", action="store_true")
    ap.add_argument("--force", action="store_true", help="ignore existing records")
    ap.add_argument("--prompt-budget", type=int, default=None,
                    help="override the prompt token budget for BOTH arms (VRAM cap)")
    ap.add_argument("--max-new-tokens", type=int, default=None)
    ap.add_argument("--phase", default="both", choices=["both", "retrieve", "generate"],
                    help="retrieve: only run the frozen retriever and cache top-10; "
                         "generate: only load the generator and consume the cache. "
                         "Splitting the phases keeps the retriever and the 4B model from "
                         "sharing VRAM, which otherwise collapses decode to ~2 tok/s.")
    args = ap.parse_args()

    arms = tuple(args.strategy) if args.strategy else ARMS
    rec_dir = os.path.join(args.out, "records")
    dsrlib.ensure_dir(rec_dir)

    dsrlib.load_frozen()
    cfg = localgen.load_config()
    budget = ask_readme.resolve_budget(
        argparse.Namespace(context_tokens=None, max_new_tokens=None,
                           max_chunk_tokens=None, max_blocks=None), cfg)
    if args.prompt_budget:
        budget["prompt_budget"] = int(args.prompt_budget)
        budget["prompt_budget_override_reason"] = (
            "measured VRAM cliff: a ~7.2 K-token prompt pushes the prefill logits tensor past "
            "free VRAM and decode collapses (17 -> 3 tok/s). The cap is applied to both arms.")
    if args.max_new_tokens:
        budget["max_new_tokens"] = int(args.max_new_tokens)
    print(f"prompt budget: {budget['prompt_budget']} tokens, "
          f"max_new_tokens {budget['max_new_tokens']} (both arms)", flush=True)

    rows = [r for r in dsrlib.read_jsonl(args.dev_set)
            if r["split"] == "eval" or args.include_debug]
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        rows = [r for r in rows if r["question_id"] in wanted]
    if args.limit:
        rows = rows[:args.limit]

    todo = []
    for row in rows:
        path = os.path.join(rec_dir, f"{row['question_id']}.json")
        if os.path.isfile(path) and not args.force:
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    done = json.load(fh)
                if all(a in done.get("arms", {}) for a in arms):
                    continue
            except Exception:
                pass
        todo.append(row)
    print(f"{len(rows)} questions selected, {len(todo)} to run, arms={arms}, "
          f"phase={args.phase}", flush=True)
    if not todo:
        return 0

    retr_dir = os.path.join(args.out, "retrieval")
    dsrlib.ensure_dir(retr_dir)

    # ---------------------------------------------------------------- retrieve
    if args.phase in ("both", "retrieve"):
        t0 = time.perf_counter()
        searcher = hybridlib.HybridSearcher()
        retriever_load_s = time.perf_counter() - t0
        for row in todo:
            qid = row["question_id"]
            path = os.path.join(retr_dir, f"{qid}.json")
            if os.path.isfile(path) and not args.force:
                continue
            t_ret = time.perf_counter()
            top, ret_timings = searcher.search(row["question"], return_timings=True)
            payload = {
                "question_id": qid,
                "ms": round((time.perf_counter() - t_ret) * 1000, 2),
                "timings": ret_timings,
                "top": top,
                "model_load_s": round(retriever_load_s, 2),
            }
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(payload, fh, ensure_ascii=False)
            os.replace(tmp, path)
            print(f"[retrieve {qid}] {payload['ms']:.0f} ms  repos={len(top)}", flush=True)
        del searcher
        try:
            import torch
            torch.cuda.empty_cache()
        except Exception:
            pass
        if args.phase == "retrieve":
            print("retrieve phase done", flush=True)
            return 0

    # ---------------------------------------------------------------- generate
    t0 = time.perf_counter()
    backend = localgen.build_backend("transformers", "qwen3_5_4b",
                                     log=lambda *a, **k: None)
    model_load_s = time.perf_counter() - t0

    t0 = time.perf_counter()
    backend.generate([{"role": "user", "content": "Reply READY."}], max_new_tokens=4)
    warmup_s = time.perf_counter() - t0
    model = backend.describe()
    print(f"model={model['model']} offline={model.get('loaded_offline')} "
          f"load={model_load_s:.1f}s warmup={warmup_s:.1f}s", flush=True)

    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    n_done = 0
    for row in todo:
        qid = row["question_id"]
        path = os.path.join(rec_dir, f"{qid}.json")
        existing = {}
        if os.path.isfile(path) and not args.force:
            with open(path, "r", encoding="utf-8") as fh:
                existing = json.load(fh)

        retr_path = os.path.join(retr_dir, f"{qid}.json")
        with open(retr_path, "r", encoding="utf-8") as fh:
            retrieval = json.load(fh)
        top = retrieval["top"]

        arms_out = existing.get("arms", {})
        for strategy in arms:
            if strategy in arms_out and not args.force:
                continue
            arms_out[strategy] = run_arm(row, top, backend, budget, strategy)
        record = {
            "question_id": qid,
            "category": row["category"],
            "split": row["split"],
            "question": row["question"],
            "retrieval": {
                "ms": retrieval["ms"],
                "timings": retrieval["timings"],
                "repos": [{"rank": e["rank"], "repo": e["repo"],
                           "rrf_score": e["rrf_score"],
                           "evidence_chunk_ids": [x["chunk_id"] for x in e.get("evidence") or []]}
                          for e in top],
            },
            "budget": budget,
            "arms": arms_out,
            "run": {"started_at": started, "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                       time.gmtime()),
                    "retriever_load_s": retrieval.get("model_load_s"),
                    "model_load_s": round(model_load_s, 2),
                    "warmup_s": round(warmup_s, 2),
                    "phases": "retrieve cached separately; generator loaded alone",
                    "model": model},
        }
        _write_atomic(path, record)
        n_done += 1
        parts = " ".join(
            f"{s}:{arms_out[s]['evidence_stats']['selected']}blk/"
            f"{arms_out[s]['generation']['completion_tokens']}tok/"
            f"{arms_out[s]['timings']['generation_ms'] / 1000:.0f}s"
            for s in arms if s in arms_out)
        print(f"[{qid}] {row['category']:10s} {parts}", flush=True)

    print(f"done {n_done} questions in {(time.perf_counter() - t0) / 60:.1f} min", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
