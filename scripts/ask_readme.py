#!/usr/bin/env python3
"""Phase 4A: ask a natural-language question, get a cited answer from local READMEs.

This is the command-line RAG entry point. It does exactly four things:

1. calls the **frozen Phase 3 hybrid retriever** (``hybridlib.HybridSearcher``:
   ``rrf_k=10, w_bm25=1.5, w_dense=1.0``, candidate depth 100, final depth 10,
   ≤3 evidence chunks per repository) — no weights, depth or corpus are changed;
2. re-reads the **full** text of every candidate chunk from the frozen content
   store by ``chunk_id`` (the JSON preview is 400 characters and is not evidence),
   deduplicates, and packs the passages into the model's context budget;
3. numbers the passages it actually sends and asks the local model to cite them;
4. maps the numbers back to sources, re-checks the answer against the passages,
   and prints the answer with resolvable links.

    python scripts/ask_readme.py --question "我想在 headless 环境里用 Gmail，有哪些 DSH 插件可选，怎么配？"
    python scripts/ask_readme.py --question "..." --json
    python scripts/ask_readme.py --question "..." --json --out results/phase4a/one.json
    python scripts/ask_readme.py --questions-file results/phase4a/questions.jsonl \
        --out-dir results/phase4a/acceptance

Model: ``Qwen/Qwen3.5-4B`` bf16 on CUDA, greedy decoding, thinking disabled.
See ``configs/generation_models.json`` for the pinned revision and budget.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import localgen  # noqa: E402
import raglib  # noqa: E402


# ------------------------------------------------------------------- config

def resolve_budget(args, cfg: dict) -> dict:
    ctx = cfg.get("context", {})
    max_ctx = args.context_tokens or ctx.get("max_context_tokens", 8192)
    max_new = args.max_new_tokens or ctx.get("max_new_tokens", 900)
    margin = ctx.get("prompt_safety_margin", 64)
    budget = {
        "max_context_tokens": int(max_ctx),
        "max_new_tokens": int(max_new),
        "prompt_safety_margin": int(margin),
        "prompt_budget": int(max_ctx) - int(max_new) - int(margin),
        "max_chunk_tokens": int(args.max_chunk_tokens or ctx.get("max_chunk_tokens", 900)),
        "max_blocks": int(args.max_blocks or ctx.get("max_blocks", 12)),
        "max_blocks_named": int(ctx.get("max_blocks_named", 16)),
    }
    preset = getattr(args, "budget_preset", None)
    if preset == "phase4b":
        # the exact configuration the Phase 4B paired experiment ran with
        budget["max_new_tokens"] = 280
        budget["prompt_budget"] = 2600
        budget["max_context_tokens"] = 2600 + 280 + int(margin)
        budget["preset"] = "phase4b (prompt_budget=2600, max_new_tokens=280)"
    if getattr(args, "prompt_budget", None):
        budget["prompt_budget"] = int(args.prompt_budget)
        budget["max_context_tokens"] = budget["prompt_budget"] + budget["max_new_tokens"] + int(margin)
        budget["preset"] = (f"explicit prompt_budget={budget['prompt_budget']}, "
                            f"max_new_tokens={budget['max_new_tokens']}")
    return budget


# ---------------------------------------------------------------- one query

def answer_one(question: str, searcher, backend, budget: dict, depth: int = 10,
               extra_instructions: str = "", verbose: bool = False,
               expand_named: bool = True, strategy: str = "v1",
               named_instructions: str | None = None) -> dict:
    t_start = time.perf_counter()

    # The 4B generator and the 0.6B query encoder do not fit in 12.8 GB together
    # without collapsing generation to ~1 tok/s, so the encoder is only resident
    # while a query is actually being embedded.
    restore = searcher.set_dense_device("cuda")
    t0 = time.perf_counter()
    top, ret_timings = searcher.search(question, return_timings=True)
    retrieval_ms = (time.perf_counter() - t0) * 1000
    park = searcher.set_dense_device("cpu")

    t0 = time.perf_counter()
    if named_instructions is not None and raglib.focus_repos(question, [r["repo"] for r in top[:depth]]):
        extra_instructions = named_instructions
    assembled = raglib.assemble_evidence(
        top[:depth], backend, budget["prompt_budget"],
        max_chunk_tokens=budget["max_chunk_tokens"], max_blocks=budget["max_blocks"],
        max_blocks_named=budget.get("max_blocks_named", 16),
        question=question, extra_instructions=extra_instructions,
        expand_named=expand_named, strategy=strategy)
    evidence_ms = (time.perf_counter() - t0) * 1000
    blocks = assembled["blocks"]

    prompt = raglib.build_messages(question, blocks, extra_instructions)
    if not blocks:
        generation = {"text": "", "raw_text": "", "thinking": "", "prompt_tokens": 0,
                      "completion_tokens": 0, "ttft_ms": None, "generation_ms": 0.0,
                      "tokens_per_sec": None, "finish_reason": "no_evidence"}
    else:
        generation = backend.generate(prompt, max_new_tokens=budget["max_new_tokens"])
    end_to_end_ms = (time.perf_counter() - t_start) * 1000

    check = raglib.check_answer(generation["text"], blocks, question)
    sources = raglib.render_sources(blocks) if blocks else "\n\nSources\n  (no evidence was retrieved)"
    validation = raglib.render_validation(check)
    final_text = generation["text"] + sources + validation

    record = {
        "phase": "4A",
        "question": question,
        "question_language": raglib.question_language(question),
        "retrieval": {
            "config": {"weights": searcher.weights, "rrf_k": searcher.rrf_k,
                       "candidate_depth": searcher.candidate_depth,
                       "final_depth": searcher.final_depth,
                       "evidence_budget_per_repo": searcher.evidence_budget,
                       "selection": searcher.selection},
            "timings": ret_timings,
            "retrieval_ms": round(retrieval_ms, 2),
            "repos": [{"rank": e["rank"], "repo": e["repo"], "rrf_score": e["rrf_score"],
                       "found_by": e["found_by"],
                       "evidence_chunk_ids": [x["chunk_id"] for x in (e.get("evidence") or [])]}
                      for e in top[:depth]],
        },
        "evidence": raglib.evidence_table(blocks),
        "evidence_stats": assembled["stats"],
        "selection_strategy": strategy,
        "dropped": assembled["dropped"],
        "budget": budget,
        "prompt": {"messages": prompt,
                   "chars": sum(len(m["content"]) for m in prompt)},
        "generation": generation,
        "checks": check,
        "final_answer": final_text,
        "timings": {
            "retrieval_ms": round(retrieval_ms, 2),
            "evidence_ms": round(evidence_ms, 2),
            "encoder_park_ms": park["swap_ms"],
            "encoder_restore_ms": restore["swap_ms"],
            "vram_free_gb_after_park": park["vram_free_gb"],
            "generation_ms": generation.get("generation_ms"),
            "ttft_ms": generation.get("ttft_ms"),
            "end_to_end_ms": round(end_to_end_ms, 2),
        },
        "model": backend.describe(),
    }
    if verbose:
        print(f"[{record['timings']['retrieval_ms']:.0f} ms retrieval, "
              f"{record['timings']['evidence_ms']:.0f} ms evidence, "
              f"{record['timings']['generation_ms'] or 0:.0f} ms generation, "
              f"{len(blocks)} passages]", file=sys.stderr)
    return record


# --------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Phase 4A local RAG over the frozen DSH plugin READMEs")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--question", default=None)
    src.add_argument("--questions-file", default=None,
                     help="JSONL with one object per line; uses the 'question' field")
    ap.add_argument("--depth", type=int, default=10, help="repositories to consider (frozen: 10)")
    ap.add_argument("--backend", default="transformers", choices=["transformers", "dummy"])
    ap.add_argument("--model-key", default="qwen3_5_4b")
    ap.add_argument("--context-tokens", type=int, default=None)
    ap.add_argument("--max-new-tokens", type=int, default=None)
    ap.add_argument("--max-chunk-tokens", type=int, default=None)
    ap.add_argument("--max-blocks", type=int, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", default=None, help="write the JSON record here")
    ap.add_argument("--out-dir", default=None, help="batch mode: one JSON per question")
    ap.add_argument("--no-sources", action="store_true",
                    help="text mode: print only the model answer and the citation check")
    ap.add_argument("--warmup", dest="warmup", action="store_true", default=True,
                    help="run one tiny generation before timing (default on)")
    ap.add_argument("--no-warmup", dest="warmup", action="store_false")
    ap.add_argument("--expand-named-repo", dest="expand_named", action="store_true",
                    default=True,
                    help="when the question names a repository, also read the rest of "
                         "that same frozen README (default on)")
    ap.add_argument("--no-expand-named-repo", dest="expand_named", action="store_false")
    ap.add_argument("--selection-strategy", default=None, choices=["v1", "v2"],
                    help="evidence selection strategy; default comes from "
                         "configs/generation_models.json::selection_strategy")
    ap.add_argument("--budget-preset", default=None, choices=["phase4b"],
                    help="phase4b = the exact experiment configuration "
                         "(prompt budget 2600, max_new_tokens 280)")
    ap.add_argument("--prompt-budget", type=int, default=None,
                    help="explicit prompt token budget; overrides --context-tokens")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    questions = []
    if args.question:
        questions = [{"question": args.question}]
    elif args.questions_file:
        questions = [r for r in dsrlib.read_jsonl(args.questions_file)]
    else:
        ap.error("pass --question or --questions-file")

    dsrlib.load_frozen()
    cfg = localgen.load_config()
    budget = resolve_budget(args, cfg)
    strategy = args.selection_strategy or cfg.get("selection_strategy", "v1")

    t0 = time.perf_counter()
    if args.verbose:
        print("loading frozen hybrid retriever...", file=sys.stderr)
    import hybridlib

    searcher = hybridlib.HybridSearcher()
    retriever_load_ms = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    backend = localgen.build_backend(args.backend, args.model_key,
                                     log=(print if args.verbose else (lambda *a, **k: None)))
    model_load_ms = (time.perf_counter() - t0) * 1000

    warmup = None
    if args.warmup:
        # Park the query encoder before warming the generator, otherwise the
        # warm-up itself runs under VRAM pressure and measures the wrong regime.
        searcher.set_dense_device("cpu")
        t0 = time.perf_counter()
        warm = backend.generate(
            [{"role": "user", "content": "Reply with the single word READY."}],
            max_new_tokens=8)
        warmup = {"ms": round((time.perf_counter() - t0) * 1000, 2),
                  "text": (warm.get("raw_text") or "")[:80],
                  "vram_free_gb_after_load": round(backend.torch.cuda.mem_get_info()[0] / 1e9, 2)
                  if hasattr(backend, "torch") else None,
                  "note": "CUDA kernel warm-up + KV cache allocation; excluded from per-question latency"}

    records = []
    for i, row in enumerate(questions, 1):
        question = row.get("question") or ""
        rec = answer_one(question, searcher, backend, budget, depth=args.depth,
                         verbose=args.verbose, expand_named=args.expand_named,
                         strategy=strategy)
        rec["question_id"] = row.get("question_id") or f"q{i}"
        rec["question_meta"] = {k: v for k, v in row.items() if k != "question"}
        rec["load"] = {"retriever_load_ms": round(retriever_load_ms, 2),
                       "model_load_ms": round(model_load_ms, 2),
                       "warmup": warmup,
                       "cold_start_included_in_timings": False}
        records.append(rec)
        if args.verbose:
            print(f"[{rec['question_id']}] done in {rec['timings']['end_to_end_ms']:.0f} ms",
                  file=sys.stderr)

    if args.out_dir:
        dsrlib.ensure_dir(args.out_dir)
        for rec in records:
            path = os.path.join(args.out_dir, f"{rec['question_id']}.json")
            dsrlib.write_json(path, rec)
            print(f"wrote {path}")
        index = {
            "phase": "4A",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "questions": [{"question_id": r["question_id"], "question": r["question"],
                           "retrieval_ms": r["timings"]["retrieval_ms"],
                           "generation_ms": r["timings"]["generation_ms"],
                           "ttft_ms": r["timings"]["ttft_ms"],
                           "end_to_end_ms": r["timings"]["end_to_end_ms"],
                           "citations": r["checks"]["citations"],
                           "invalid_numbers": r["checks"]["invalid_numbers"]}
                          for r in records],
            "model": backend.describe(),
            "load": records[0]["load"] if records else {},
            "budget": budget,
        }
        dsrlib.write_json(os.path.join(args.out_dir, "RUN_INDEX.json"), index)
        print(f"wrote {os.path.join(args.out_dir, 'RUN_INDEX.json')}")

    if args.json:
        payload = records[0] if len(records) == 1 else records
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        if args.out:
            dsrlib.write_json(args.out, payload)
            print(f"wrote {args.out}")
        else:
            print(text)
        return 0

    for rec in records:
        if len(records) > 1:
            print("=" * 78)
            print(f"[{rec['question_id']}] {rec['question']}")
            print("=" * 78)
        if args.no_sources:
            print(rec["generation"]["text"] or "(no answer)")
            print(raglib.render_validation(rec["checks"]))
        else:
            print(rec["final_answer"])
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
