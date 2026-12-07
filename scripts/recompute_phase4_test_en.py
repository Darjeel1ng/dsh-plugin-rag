#!/usr/bin/env python3
"""Independent recompute + acceptance for the Phase 4 English test run.

Reads only saved artefacts:

* ``results/phase4_test_en/inputs/questions.jsonl`` (the answer-blind input)
* ``results/phase4_test_en/records/*.json`` (one per question)
* ``results/phase4_test_en/RUBRIC_FROZEN.jsonl`` (frozen before generation)
* ``results/phase4_test_en/ADJUDICATION.jsonl`` (fact/unknown decisions)
* ``results/phase4_test_en/FREEZE.json`` / ``RUBRIC_FREEZE.json`` / ``CONFIG_PARITY.json``

It never imports the generation model and never re-reads a report. Every
headline number in ``reports/PHASE4_TEST_EN_REPORT.md`` is produced here:

    python scripts/recompute_phase4_test_en.py

Writes ``SCORES.json``, ``SCORES.md``, ``RECOMPUTE.json``, ``ACCEPTANCE.json``.
Exit code 0 only when every check passes.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402

SCORES_PATH = os.path.join(L.OUT_DIR, "SCORES.json")
SCORES_MD = os.path.join(L.OUT_DIR, "SCORES.md")
RECOMPUTE_PATH = os.path.join(L.OUT_DIR, "RECOMPUTE.json")
ACCEPTANCE_PATH = os.path.join(L.OUT_DIR, "ACCEPTANCE.json")
RUBRIC_FREEZE = os.path.join(L.OUT_DIR, "RUBRIC_FREEZE.json")

ALLOWED_ERRORS = {"repo_not_retrieved", "passage_not_in_context", "generation_error",
                  "citation_not_supporting", "output_truncated", None}


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def pct(values: list[float], q: float) -> float | None:
    if not values:
        return None
    xs = sorted(values)
    if len(xs) == 1:
        return round(xs[0], 3)
    pos = (len(xs) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    frac = pos - lo
    return round(xs[lo] * (1 - frac) + xs[hi] * frac, 3)


def cite_numbers(answer: str) -> list[int]:
    out = []
    for m in re.finditer(r"[\[【]\s*(\d+(?:\s*[-–,，、]\s*\d+)*)\s*[\]】]", answer or ""):
        raw = m.group(1)
        for part in re.split(r"[,，、]\s*", raw):
            rng = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part.strip())
            if rng:
                lo, hi = int(rng.group(1)), int(rng.group(2))
                if lo <= hi and hi - lo <= 20:
                    out.extend(range(lo, hi + 1))
                else:
                    out.append(lo)
            elif part.strip().isdigit():
                out.append(int(part.strip()))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=L.OUT_DIR)
    args = ap.parse_args()
    out = args.out_dir

    checks: list[dict] = []
    details: dict = {}

    def check(name: str, ok: bool, detail=None) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    # ------------------------------------------------------------------ inputs
    eval_rows = L.load_eval_rows()
    eval_ids = [r["query_id"] for r in eval_rows]
    rubric_rows = L.load_rubric()
    rubric = {r["query_id"]: r for r in rubric_rows}
    questions = list(dsrlib.read_jsonl(L.QUESTIONS_PATH))
    qmap = {r["query_id"]: r["question"] for r in questions}
    freeze = L.read_json(os.path.join(L.OUT_DIR, "FREEZE.json"))
    rubric_freeze = L.read_json(RUBRIC_FREEZE) if os.path.isfile(RUBRIC_FREEZE) else {}
    adjudication = list(dsrlib.read_jsonl(os.path.join(L.OUT_DIR, "ADJUDICATION.jsonl")))
    records = {}
    for path in sorted(glob.glob(os.path.join(L.RECORD_DIR, "*.json"))):
        rec = json.load(open(path, "r", encoding="utf-8"))
        records[rec["question_id"]] = rec

    check("inputs_questions_164", len(questions) == 164, len(questions))
    check("inputs_questions_unique", len(set(qmap)) == len(questions))
    check("inputs_questions_match_eval_text",
          all(norm(qmap[i]) == norm(r["query"]) for i, r in zip(eval_ids, eval_rows)))
    check("records_164", len(records) == 164, len(records))
    check("records_ids_exactly_eval_ids", set(records) == set(eval_ids),
          {"missing": sorted(set(eval_ids) - set(records))[:5],
           "extra": sorted(set(records) - set(eval_ids))[:5]})
    counts = {"plugin_discovery": 0, "documentation_qa": 0}
    for rub in rubric.values():
        counts[rub.get("task_type")] = counts.get(rub.get("task_type"), 0) + 1
    check("categories_93_71", counts["plugin_discovery"] == 93 and counts["documentation_qa"] == 71,
          counts)
    gold_leak = [qid for qid, rec in records.items()
                 if any(k in rec for k in ("facts", "relevant_repos", "gold_repos", "rubric",
                                           "seed_repos", "validation_notes"))]
    check("records_have_no_gold_fields", not gold_leak, gold_leak[:10])
    check("questions_input_is_answer_blind",
          all(set(r) == {"query_id", "question"} for r in questions),
          sorted({k for r in questions for k in r}))
    check("every_question_has_one_record", all(len([1 for r in records if r == q]) == 1
                                               for q in eval_ids))

    # rubric
    check("rubric_164", len(rubric_rows) == 164, len(rubric_rows))
    check("rubric_ids_exactly_eval_ids", set(rubric) == set(eval_ids))
    check("rubric_hash_matches_rubric_freeze",
          sha256_file(L.RUBRIC_PATH) == (rubric_freeze.get("rubric_sha256") or ""),
          {"file": sha256_file(L.RUBRIC_PATH),
           "rubric_freeze": rubric_freeze.get("rubric_sha256")})
    check("config_freeze_written_before_rubric",
          freeze.get("rubric", {}).get("sha256") is None,
          "FREEZE.json was written before authoring; RUBRIC_FREEZE.json records the "
          "rubric hash and proves zero answers existed at that moment")
    check("rubric_frozen_before_answers",
          rubric_freeze.get("answers_present_before_freeze") == 0
          and rubric_freeze.get("rubric_sha256") == sha256_file(L.RUBRIC_PATH),
          {"answers_before": rubric_freeze.get("answers_present_before_freeze"),
           "frozen_at": rubric_freeze.get("frozen_at")})
    first_start = min((r.get("run", {}).get("started_at") or "9999") for r in records.values()) \
        if records else "9999"
    check("rubric_freeze_timestamp_before_generation",
          bool(rubric_freeze.get("frozen_at")) and first_start >= rubric_freeze.get("frozen_at", ""),
          {"rubric_frozen_at": rubric_freeze.get("frozen_at"), "first_generation_start": first_start})

    # ------------------------------------------------------------------ records
    ok_records = [r for r in records.values() if r.get("status") == "ok" and (r.get("answer") or "").strip()]
    check("every_record_ok_with_answer", len(ok_records) == 164, len(ok_records))
    failed = [q for q, r in records.items() if r.get("status") != "ok"]
    check("no_failed_questions", not failed, failed[:10])

    cfg_bad = []
    for qid, rec in records.items():
        cfg = rec.get("config") or {}
        b = rec.get("budget") or {}
        if not (cfg.get("strategy") == "v1"
                and cfg.get("prompt_budget") == 2600
                and cfg.get("max_new_tokens") == 280
                and cfg.get("enable_thinking") is False
                and cfg.get("do_sample") is False
                and cfg.get("dtype") == "bfloat16"
                and cfg.get("revision") == "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"
                and cfg.get("model") == "Qwen/Qwen3.5-4B"
                and b.get("prompt_budget") == 2600
                and b.get("max_new_tokens") == 280):
            cfg_bad.append(qid)
    check("per_question_config_v1_2600_280", not cfg_bad, cfg_bad[:10])
    sha_bad = [qid for qid, rec in records.items()
               if (rec.get("config") or {}).get("rubric_sha256") != sha256_file(L.RUBRIC_PATH)]
    check("records_carry_frozen_rubric_hash", not sha_bad, sha_bad[:10])
    eval_bad = [qid for qid, rec in records.items()
                if (rec.get("config") or {}).get("eval_sha256") != L.EVAL_SHA]
    check("records_carry_eval_hash", not eval_bad, eval_bad[:10])
    qsha = sha256_file(L.QUESTIONS_PATH)
    qsha_ok = all((rec.get("config") or {}).get("questions_input_sha256") in (qsha, None)
                  for rec in records.values())
    check("records_questions_hash", qsha_ok)

    token_bad = []
    for qid, rec in records.items():
        pt = (rec.get("prompt") or {}).get("tokens")
        if not isinstance(pt, int) or pt > 2600 or pt <= 0:
            token_bad.append((qid, pt))
    check("prompt_tokens_within_2600", not token_bad, token_bad[:10])
    gen_bad = []
    for qid, rec in records.items():
        g = rec.get("generation") or {}
        if not g.get("text") or g.get("prompt_tokens") != (rec.get("prompt") or {}).get("tokens"):
            gen_bad.append(qid)
        if g.get("finish_reason") not in ("stop", "length"):
            gen_bad.append(qid)
    check("generation_fields_consistent", not gen_bad, gen_bad[:10])

    # citation integrity
    illegal = {}
    cmap_bad = []
    for qid, rec in records.items():
        n_blocks = len(rec.get("evidence") or [])
        nums = cite_numbers(rec.get("answer") or "")
        bad = sorted({n for n in nums if not 1 <= n <= n_blocks})
        if bad:
            illegal[qid] = bad
        cmap = rec.get("citation_map") or []
        if len(cmap) != n_blocks or [c["number"] for c in cmap] != list(range(1, n_blocks + 1)):
            cmap_bad.append(qid)
        if n_blocks == 0:
            cmap_bad.append(qid)
    check("citation_map_covers_every_block", not cmap_bad, cmap_bad[:10])
    details["illegal_citations"] = {"questions": illegal,
                                    "n_questions": len(illegal),
                                    "n_numbers": sum(len(v) for v in illegal.values())}
    check("no_illegal_citation_numbers", not illegal, illegal)

    # -------------------------------------------------------------- adjudication
    fact_rows = [r for r in adjudication if r.get("record_type") == "fact"]
    unk_rows = [r for r in adjudication if r.get("record_type") == "unknown"]
    total_facts = sum(len(r.get("facts") or []) for r in rubric.values())
    total_unknowns = sum(len(r.get("unknowns") or []) for r in rubric.values())
    check("adjudication_one_row_per_fact", len(fact_rows) == total_facts,
          {"rows": len(fact_rows), "facts": total_facts})
    check("adjudication_one_row_per_unknown", len(unk_rows) == total_unknowns,
          {"rows": len(unk_rows), "unknowns": total_unknowns})
    fact_keys = [(r["query_id"], r["fact_id"]) for r in fact_rows]
    check("adjudication_keys_unique", len(fact_keys) == len(set(fact_keys)))
    expected_keys = {(q, f["fact_id"]) for q, r in rubric.items() for f in r.get("facts") or []}
    check("adjudication_covers_rubric", set(fact_keys) == expected_keys,
          {"missing": sorted(expected_keys - set(fact_keys))[:5],
           "extra": sorted(set(fact_keys) - expected_keys)[:5]})

    trace_bad = []
    cite_bad = []
    verdict_bad = []
    error_bad = []
    for r in fact_rows:
        rec = records.get(r["query_id"]) or {}
        an = norm(rec.get("answer"))
        if r.get("expressed"):
            if not r.get("answer_sentence") or norm(r["answer_sentence"]) not in an:
                trace_bad.append((r["query_id"], r["fact_id"], "answer_sentence"))
        if r.get("citation_supports"):
            blocks = rec.get("evidence") or []
            sc = r.get("support_cite")
            blk = next((b for b in blocks if b["cite"] == sc), None)
            if blk is None or not r.get("cited_excerpt") or \
                    norm(r["cited_excerpt"]) not in norm(blk["quote"]):
                cite_bad.append((r["query_id"], r["fact_id"], sc))
        if r.get("verdict") != ("answered" if (r.get("expressed") and r.get("citation_supports"))
                                else "missed"):
            verdict_bad.append((r["query_id"], r["fact_id"]))
        if r.get("error") not in ALLOWED_ERRORS:
            error_bad.append((r["query_id"], r["fact_id"], r.get("error")))
        if r.get("verdict") == "missed" and not r.get("error"):
            error_bad.append((r["query_id"], r["fact_id"], "missing error label"))
    check("adjudication_sentences_traceable", not trace_bad, trace_bad[:10])
    check("adjudication_support_excerpts_traceable", not cite_bad, cite_bad[:10])
    check("adjudication_verdicts_consistent", not verdict_bad, verdict_bad[:10])
    check("adjudication_error_labels_valid", not error_bad, error_bad[:10])
    check("adjudication_no_problems",
          not (L.read_json(os.path.join(L.OUT_DIR, "ADJUDICATION_SUMMARY.json")).get("problems")
               if os.path.isfile(os.path.join(L.OUT_DIR, "ADJUDICATION_SUMMARY.json")) else []))

    # ------------------------------------------------------------------- scores
    by_q: dict[str, dict] = {}
    for r in fact_rows:
        q = by_q.setdefault(r["query_id"], {"required": 0, "answered": 0, "in_prompt": 0,
                                            "expressed": 0, "citation_ok": 0})
        q["required"] += 1
        q["answered"] += 1 if r["verdict"] == "answered" else 0
        q["in_prompt"] += 1 if r["support_in_prompt"] else 0
        q["expressed"] += 1 if r["expressed"] else 0
        q["citation_ok"] += 1 if (r["expressed"] and r["citation_supports"]) else 0
    per_question = []
    for qid in eval_ids:
        rub = rubric[qid]
        q = by_q.get(qid, {"required": 0, "answered": 0, "in_prompt": 0, "expressed": 0,
                           "citation_ok": 0})
        rec = records.get(qid, {})
        per_question.append({
            "query_id": qid, "task_type": rub.get("task_type"), "subtype": rub.get("subtype"),
            "facts_required": q["required"], "facts_answered": q["answered"],
            "facts_in_prompt": q["in_prompt"], "facts_expressed": q["expressed"],
            "facts_citation_ok": q["citation_ok"],
            "f_ans": round(q["answered"] / q["required"], 6) if q["required"] else None,
            "truncated": (rec.get("generation") or {}).get("finish_reason") == "length",
            "completion_tokens": (rec.get("generation") or {}).get("completion_tokens"),
            "prompt_tokens": (rec.get("prompt") or {}).get("tokens"),
        })
    macro = round(sum(p["f_ans"] for p in per_question) / len(per_question), 6)
    micro_num = sum(p["facts_answered"] for p in per_question)
    micro_den = sum(p["facts_required"] for p in per_question)
    micro = round(micro_num / micro_den, 6)

    by_type = {}
    for t in ("plugin_discovery", "documentation_qa"):
        rows = [p for p in per_question if p["task_type"] == t]
        by_type[t] = {
            "questions": len(rows),
            "macro_f_ans": round(sum(p["f_ans"] for p in rows) / len(rows), 6),
            "facts_answered": sum(p["facts_answered"] for p in rows),
            "facts_required": sum(p["facts_required"] for p in rows),
            "micro_f_ans": round(sum(p["facts_answered"] for p in rows)
                                 / sum(p["facts_required"] for p in rows), 6),
            "facts_in_prompt": sum(p["facts_in_prompt"] for p in rows),
            "citation_support_rate": round(sum(p["facts_citation_ok"] for p in rows)
                                           / max(1, sum(p["facts_expressed"] for p in rows)), 6),
            "expressed": sum(p["facts_expressed"] for p in rows),
        }
    by_subtype = {}
    for p in per_question:
        key = f"{p['task_type']}/{p['subtype']}"
        e = by_subtype.setdefault(key, {"questions": 0, "answered": 0, "required": 0})
        e["questions"] += 1
        e["answered"] += p["facts_answered"]
        e["required"] += p["facts_required"]
    for k, v in by_subtype.items():
        v["micro_f_ans"] = round(v["answered"] / v["required"], 6) if v["required"] else None

    expr = sum(1 for r in fact_rows if r["expressed"])
    cited_ok = sum(1 for r in fact_rows if r["expressed"] and r["citation_supports"])
    cited_only_bad = sum(1 for r in fact_rows if r["expressed"] and not r["citation_supports"])
    in_prompt = sum(1 for r in fact_rows if r["support_in_prompt"])
    errors = {}
    for r in fact_rows:
        if r["verdict"] == "missed":
            errors[r["error"]] = errors.get(r["error"], 0) + 1
    unknown_dist = {}
    for r in unk_rows:
        unknown_dist[r["observed"]] = unknown_dist.get(r["observed"], 0) + 1
    unknown_ok = sum(1 for r in unk_rows if r["ok"])

    summary = L.read_json(os.path.join(L.OUT_DIR, "ADJUDICATION_SUMMARY.json")) \
        if os.path.isfile(os.path.join(L.OUT_DIR, "ADJUDICATION_SUMMARY.json")) else {}
    extra_claims = []
    for q in summary.get("questions") or []:
        for e in q.get("extra_claims") or []:
            extra_claims.append({"query_id": q["query_id"], **e})
    extra_by_type = {}
    for e in extra_claims:
        extra_by_type[e["type"]] = extra_by_type.get(e["type"], 0) + 1

    truncated = [p["query_id"] for p in per_question if p["truncated"]]
    attempts_multi = [qid for qid, r in records.items() if len(r.get("attempts") or []) > 1]
    attempts_failed = [qid for qid, r in records.items()
                       if any(not a.get("ok") for a in (r.get("attempts") or []))]
    gen_ms = [r["generation"]["generation_ms"] for r in records.values()
              if (r.get("generation") or {}).get("generation_ms")]
    ret_all = [r["retrieval"]["ms"] for r in records.values() if r.get("retrieval", {}).get("ms")]
    # the first query in eval order pays the dense-encoder lazy load inside the
    # retrieve stage (measured ~15.5 s vs ~90 ms warm); report it as cold start
    first_qid = eval_ids[0] if eval_ids else None
    ret_cold = (records.get(first_qid, {}).get("retrieval") or {}).get("ms") if first_qid else None
    ret_ms = [r["retrieval"]["ms"] for q, r in records.items()
              if q != first_qid and r.get("retrieval", {}).get("ms")]
    ev_ms = [r["timings"]["evidence_ms"] for r in records.values()
             if (r.get("timings") or {}).get("evidence_ms") is not None]
    e2e_ms = [r["timings"]["end_to_end_ms"] for q, r in records.items()
              if q != first_qid and (r.get("timings") or {}).get("end_to_end_ms") is not None]
    cold = {}
    if records:
        any_rec = next(iter(records.values()))
        cold = {"model_load_s": (any_rec.get("run") or {}).get("model_load_s"),
                "warmup_s": (any_rec.get("run") or {}).get("warmup_s"),
                "note": "cold start reported separately; excluded from per-question latency"}
    latency = {
        "generation_ms": {"n": len(gen_ms), "p50": pct(gen_ms, 0.5), "p95": pct(gen_ms, 0.95),
                          "mean": round(statistics.mean(gen_ms), 2) if gen_ms else None},
        "retrieval_ms": {"n": len(ret_ms), "p50": pct(ret_ms, 0.5), "p95": pct(ret_ms, 0.95),
                         "mean": round(statistics.mean(ret_ms), 2) if ret_ms else None,
                         "cold_first_query_ms": ret_cold,
                         "note": "first eval query excluded: it pays the dense-encoder lazy load"},
        "evidence_ms": {"n": len(ev_ms), "p50": pct(ev_ms, 0.5), "p95": pct(ev_ms, 0.95),
                        "mean": round(statistics.mean(ev_ms), 2) if ev_ms else None},
        "end_to_end_sum_ms": {"n": len(e2e_ms), "p50": pct(e2e_ms, 0.5), "p95": pct(e2e_ms, 0.95),
                              "note": "first eval query excluded for the same reason"},
        "cold_start": cold,
        "staged": "retrieval was measured in the retrieve stage and generation in the "
                  "generate stage; end_to_end_sum_ms is the sum of the three stage times, "
                  "not a single wall-clock measurement",
    }

    scores = {
        "phase": "phase4_test_en",
        "system": {"retrieval": "frozen Phase 3 hybrid (rrf_k=10, w_bm25=1.5, w_dense=1.0)",
                   "selection": "v1", "model": "Qwen/Qwen3.5-4B@851bf6e8",
                   "budget": "prompt_budget=2600, max_new_tokens=280"},
        "questions": 164,
        "by_task_type": counts,
        "macro_f_ans": macro,
        "micro_f_ans": micro,
        "micro": {"answered": micro_num, "required": micro_den},
        "facts": {"total": len(fact_rows), "answered": micro_num,
                  "missed": len(fact_rows) - micro_num,
                  "support_in_prompt": in_prompt,
                  "expressed": expr,
                  "citation_supported_among_expressed": cited_ok,
                  "expressed_without_citation_support": cited_only_bad,
                  "citation_support_rate": round(cited_ok / expr, 6) if expr else None,
                  "citation_support_denominator": expr},
        "categories": by_type,
        "subtypes": by_subtype,
        "unknown_conditions": {"total": len(unk_rows), "ok": unknown_ok,
                               "distribution": unknown_dist,
                               "note": "ok means the answer kept the documented gap instead "
                                       "of asserting support or absence"},
        "truncation": {"questions": len(truncated), "ids": truncated},
        "illegal_citations": details["illegal_citations"],
        "unsupported_assertions": {"total": len(extra_claims), "by_type": extra_by_type,
                                   "items": extra_claims},
        "error_attribution": errors,
        "retries": {"questions_with_multiple_attempts": len(attempts_multi),
                    "questions_with_failed_attempt": len(attempts_failed)},
        "latency": latency,
        "per_question": per_question,
    }

    # reconcile with stored per-question file if it exists
    stored_match = None
    if os.path.isfile(SCORES_PATH):
        stored = L.read_json(SCORES_PATH)
        stored_match = (abs(stored.get("macro_f_ans", -1) - macro) < 1e-9
                        and abs(stored.get("micro_f_ans", -1) - micro) < 1e-9
                        and stored.get("facts", {}).get("total") == len(fact_rows))
    check("denominators_reconcile",
          micro_num + (len(fact_rows) - micro_num) == len(fact_rows)
          and len(fact_rows) == total_facts)
    check("stored_scores_match_recompute", stored_match is True or stored_match is None,
          stored_match)

    dsrlib.write_json(SCORES_PATH, scores)
    dsrlib.write_json(ACCEPTANCE_PATH, {
        "phase": "phase4_test_en",
        "checks": checks, "passed": sum(1 for c in checks if c["ok"]),
        "failed": sum(1 for c in checks if not c["ok"]),
        "all_ok": all(c["ok"] for c in checks),
        "illegal_citations": details["illegal_citations"],
    })

    # --------------------------------------------------------------- scores.md
    lines = ["# Phase 4 English test — scores (independent recompute)", "",
             f"- questions: **164** (plugin_discovery 93 / documentation_qa 71)",
             f"- **macro F_ans (primary): {macro:.4f}**",
             f"- micro F_ans: {micro:.4f} ({micro_num}/{micro_den})",
             f"- facts with gold support in prompt: {in_prompt}/{len(fact_rows)}",
             f"- citation-support rate among expressed facts: "
             f"{scores['facts']['citation_support_rate']:.4f} "
             f"({cited_ok}/{expr})", ""]
    lines += ["## By task type", "",
              "| type | questions | macro F_ans | micro | facts answered | facts | in prompt |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for t, v in by_type.items():
        lines.append(f"| {t} | {v['questions']} | {v['macro_f_ans']:.4f} | {v['micro_f_ans']:.4f} "
                     f"| {v['facts_answered']} | {v['facts_required']} | {v['facts_in_prompt']} |")
    lines += ["", "## Per question (numerator / denominator)", "",
              "| question | type | facts | f_ans | trunc |", "|---|---|---:|---:|---|"]
    for p in per_question:
        lines.append(f"| {p['query_id']} | {p['task_type']} | {p['facts_answered']}/"
                     f"{p['facts_required']} | {p['f_ans']:.4f} | "
                     f"{'yes' if p['truncated'] else ''} |")
    lines += ["", "## Error attribution (missed facts)", "",
              "| error | facts |", "|---|---:|"]
    for k, v in sorted(errors.items(), key=lambda kv: -kv[1]):
        lines.append(f"| {k} | {v} |")
    lines += ["", "## Unknown conditions", "",
              f"- kept `doc_gap`: {unknown_ok}/{len(unk_rows)}",
              f"- distribution: {unknown_dist}", "",
              "## Latency (warm, per question)", "",
              "| stage | n | P50 ms | P95 ms |", "|---|---:|---:|---:|"]
    for k in ("retrieval_ms", "evidence_ms", "generation_ms", "end_to_end_sum_ms"):
        v = latency[k]
        lines.append(f"| {k} | {v['n']} | {v['p50']} | {v['p95']} |")
    lines += ["", f"- cold start: {cold}", ""]
    with open(SCORES_MD, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))

    dsrlib.write_json(RECOMPUTE_PATH, {
        "phase": "phase4_test_en",
        "independent": {"questions": len(per_question), "facts": len(fact_rows),
                        "macro_f_ans": macro, "micro_f_ans": micro,
                        "by_task_type": {t: by_type[t]["macro_f_ans"] for t in by_type},
                        "unknown_ok": unknown_ok, "unknown_total": len(unk_rows),
                        "truncated": len(truncated), "illegal_citation_questions":
                        len(illegal)},
        "checks": checks,
        "passed": sum(1 for c in checks if c["ok"]),
        "failed": sum(1 for c in checks if not c["ok"]),
        "all_checks_ok": all(c["ok"] for c in checks),
        "model_modules_imported": [m for m in sys.modules
                                   if m.startswith(("transformers", "torch"))],
        "model_free": not any(m.startswith(("transformers", "torch")) for m in sys.modules),
    })

    print("== independent recompute ==")
    print(json.dumps({"questions": len(per_question), "facts": len(fact_rows),
                      "macro_f_ans": macro, "micro_f_ans": micro,
                      "categories": {t: by_type[t]["macro_f_ans"] for t in by_type},
                      "unknown": f"{unknown_ok}/{len(unk_rows)}",
                      "truncated": len(truncated),
                      "illegal_citation_questions": len(illegal)}, indent=1))
    print("\n== acceptance ==")
    for c in checks:
        print(f"{'OK  ' if c['ok'] else 'FAIL'} {c['check']}"
              + ("" if c["ok"] else f"  -> {c['detail']}"))
    print(f"\n{sum(1 for c in checks if c['ok'])}/{len(checks)} checks passed; "
          f"model-free={not any(m.startswith(('transformers', 'torch')) for m in sys.modules)}")
    return 0 if all(c["ok"] for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
