#!/usr/bin/env python3
"""Phase 4A acceptance run: four real questions through the CLI pipeline.

One process, one model load, four questions. For every question the run keeps
the question, the retrieved repositories, the passages that were actually sent
to the model (with links), the raw generation, the final displayed answer and
the citation mapping — then re-checks the links over HTTP for the citations the
answer used.

    python scripts/run_phase4a_acceptance.py
    python scripts/run_phase4a_acceptance.py --questions results/phase4a/questions_dev.jsonl

Outputs (all under ``results/phase4a/``):

    acceptance/<qid>.json     one full record per question
    acceptance/answers.md     the answers as a reader sees them
    acceptance/ACCEPTANCE.json machine checks + timings + link verification
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ask_readme  # noqa: E402
import citationlib  # noqa: E402
import dsrlib  # noqa: E402
import localgen  # noqa: E402
import raglib  # noqa: E402

OUT_DIR = os.path.join(dsrlib.RESULTS, "phase4a")


def verify_citations(record: dict, limit: int = 40) -> list[dict]:
    """HTTP-check the raw file behind every citation the answer actually used."""
    checks = []
    seen = set()
    for cite in record["checks"]["citations"]:
        key = (cite["repo"], cite["chunk_id"])
        if key in seen or len(checks) >= limit:
            continue
        seen.add(key)
        block = next(b for b in record["evidence"] if b["cite"] == cite["number"])
        cit = citationlib.build_citation(cite["repo"], block["quote"], block["heading_path"],
                                         None, repo_url=None)
        res = citationlib.verify_link(cit)
        checks.append({"cite": cite["number"], "repo": cite["repo"],
                       "chunk_id": cite["chunk_id"], "status": cit["status"],
                       "page_url": cit["url"],
                       "verifiable": res.get("verifiable"),
                       "ok": res.get("ok"),
                       "sha256_match": res.get("sha256_match"),
                       "quote_line_coverage": res.get("quote_line_coverage"),
                       "reason": res.get("reason")})
    return checks


def classify(record: dict) -> dict:
    """The three failure buckets Phase 4B needs to separate."""
    retrieval = record["retrieval"]["repos"]
    selected = record["evidence"]
    check = record["checks"]
    selected_repos = {b["repo"] for b in selected}
    retrieved_repos = {r["repo"] for r in retrieval}
    no_evidence = len(retrieval) == 0
    retrieved_not_selected = sorted(retrieved_repos - selected_repos)
    return {
        "no_evidence_retrieved": no_evidence,
        "retrieved_but_not_selected": retrieved_not_selected,
        "retrieved_and_selected": sorted(selected_repos),
        "answer_has_citations": check["cites_evidence"],
        "answer_without_any_citation": not check["cites_evidence"],
        "invalid_citation_numbers": check["invalid_numbers"],
        "uncited_claim_sentences": len(check["uncited_claims"]),
        "attribution_conflicts": len(check["attribution_conflicts"]),
        "shared_claims_single_source": len(check.get("shared_claims_single_source") or []),
        "unverified_identifiers": len(check["unverified_identifiers"]),
        "gap_statement_detected": check["gap_statement"],
        "note": ("'model saw the evidence but answered wrongly' cannot be detected "
                 "mechanically; it is the manual review column in "
                 "results/phase4a/MANUAL_REVIEW.md"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default=os.path.join(OUT_DIR, "questions_dev.jsonl"))
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "acceptance"))
    ap.add_argument("--backend", default="transformers")
    ap.add_argument("--model-key", default="qwen3_5_4b")
    ap.add_argument("--depth", type=int, default=10)
    ap.add_argument("--skip-link-check", action="store_true")
    ap.add_argument("--only", default=None,
                    help="comma-separated question ids; re-running one case keeps the "
                         "others' records on disk")
    args = ap.parse_args()

    dsrlib.load_frozen()
    cfg = localgen.load_config()
    budget = ask_readme.resolve_budget(argparse.Namespace(
        context_tokens=None, max_new_tokens=None, max_chunk_tokens=None,
        max_blocks=None), cfg)

    t0 = time.perf_counter()
    import hybridlib

    searcher = hybridlib.HybridSearcher()
    retriever_load_ms = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    backend = localgen.build_backend(args.backend, args.model_key)
    model_load_ms = (time.perf_counter() - t0) * 1000

    searcher.set_dense_device("cpu")
    t0 = time.perf_counter()
    warm = backend.generate([{"role": "user", "content": "Reply with the single word READY."}],
                            max_new_tokens=8)
    warmup = {"ms": round((time.perf_counter() - t0) * 1000, 2),
              "text": warm.get("raw_text", "")[:60],
              "note": "first call in the process: CUDA kernel autotune + KV allocation. "
                      "Excluded from every per-question latency below."}

    dsrlib.ensure_dir(args.out)
    rows = list(dsrlib.read_jsonl(args.questions))
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        rows = [r for r in rows if r["question_id"] in wanted]
        print(f"--only: {[r['question_id'] for r in rows]}", flush=True)
    records, summary = [], []
    print(f"model: {backend.describe().get('model')}  |  {len(rows)} questions", flush=True)

    for row in rows:
        qid = row["question_id"]
        print(f"-> {qid}", flush=True)
        rec = ask_readme.answer_one(row["question"], searcher, backend, budget,
                                    depth=args.depth)
        rec["question_id"] = qid
        rec["question_meta"] = {k: v for k, v in row.items() if k != "question"}
        rec["load"] = {"retriever_load_ms": round(retriever_load_ms, 2),
                       "model_load_ms": round(model_load_ms, 2),
                       "warmup": warmup,
                       "cold_start_included_in_timings": False}
        rec["failure_buckets"] = classify(rec)
        rec["link_checks"] = [] if args.skip_link_check else verify_citations(rec)
        dsrlib.write_json(os.path.join(args.out, f"{qid}.json"), rec)
        records.append(rec)
        summary.append({
            "question_id": qid,
            "case": row.get("case"),
            "question": row["question"],
            "retrieved_repos": [r["repo"] for r in rec["retrieval"]["repos"]],
            "selected_evidence": [{k: b[k] for k in ("cite", "repo", "chunk_id",
                                                     "heading_path", "url",
                                                     "citation_status")}
                                  for b in rec["evidence"]],
            "citations": rec["checks"]["citations"],
            "invalid_numbers": rec["checks"]["invalid_numbers"],
            "uncited_claims": len(rec["checks"]["uncited_claims"]),
            "attribution_conflicts": rec["checks"]["attribution_conflicts"],
            "shared_claims_single_source": rec["checks"].get("shared_claims_single_source", []),
            "unverified_identifiers": rec["checks"]["unverified_identifiers"],
            "gap_statement": rec["checks"]["gap_statement"],
            "timings": rec["timings"],
            "generation": {k: rec["generation"].get(k) for k in
                           ("prompt_tokens", "completion_tokens", "ttft_ms",
                            "generation_ms", "tokens_per_sec", "finish_reason")},
            "failure_buckets": rec["failure_buckets"],
            "link_checks": rec["link_checks"],
        })
        print(f"   {rec['timings']['retrieval_ms']:.0f} ms retrieval, "
              f"{rec['timings']['generation_ms']:.0f} ms generation, "
              f"{len(rec['evidence'])} passages, citations "
              f"{[c['number'] for c in rec['checks']['citations']]}", flush=True)

    # answers.md — what a reader actually sees
    md = ["# Phase 4A acceptance answers", "",
          "Answers are the raw model output; the source list and the citation mapping "
          "below each answer are what `scripts/ask_readme.py` prints.", ""]
    for rec in records:
        md.append(f"## {rec['question_id']} — {rec['question_meta'].get('case')}")
        md.append("")
        md.append(f"**Question.** {rec['question']}")
        md.append("")
        md.append(f"**Retrieved ({len(rec['retrieval']['repos'])}).** "
                  + ", ".join(f"{r['rank']}. `{r['repo']}`" for r in rec["retrieval"]["repos"]))
        md.append("")
        md.append("**Answer.**")
        md.append("")
        md.append(rec["generation"]["text"])
        md.append("")
        md.append("**Passages sent to the model.**")
        md.append("")
        for b in rec["evidence"]:
            md.append(f"- `[{b['cite']}]` `{b['repo']}` — {b['heading_path']}  ")
            md.append(f"  {b['url']}")
        md.append("")
    with open(os.path.join(args.out, "answers.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")

    payload = {
        "phase": "4A",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": backend.describe(),
        "budget": budget,
        "load": {"retriever_load_ms": round(retriever_load_ms, 2),
                 "model_load_ms": round(model_load_ms, 2), "warmup": warmup,
                 "cold_start_included_in_timings": False},
        "questions": summary,
        "totals": {
            "questions": len(summary),
            "retrieval_ms": [s["timings"]["retrieval_ms"] for s in summary],
            "end_to_end_ms": [s["timings"]["end_to_end_ms"] for s in summary],
            "ttft_ms": [s["timings"]["ttft_ms"] for s in summary],
            "invalid_citations": sum(1 for s in summary if s["invalid_numbers"]),
            "attribution_conflicts": sum(len(s["attribution_conflicts"]) for s in summary),
            "link_checks_ok": sum(1 for s in summary for l in s["link_checks"]
                                  if l.get("ok") is True),
            "link_checks_unverifiable": sum(1 for s in summary for l in s["link_checks"]
                                            if l.get("verifiable") is False),
        },
    }
    dsrlib.write_json(os.path.join(args.out, "ACCEPTANCE.json"), payload)
    print(f"\nwrote {os.path.join(args.out, 'ACCEPTANCE.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
