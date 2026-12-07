#!/usr/bin/env python3
"""Score the Phase 4B paired experiment against the frozen protocol.

Reads ``results/phase4b/records/<qid>.json`` (both arms) and the dev set, then
computes exactly the metrics frozen in ``METRICS_PROTOCOL.json``:

* ``F_prompt``  — did each required fact's evidence reach the prompt
* ``F_ans``     — was each required fact answered *and* cited to its repository
* citation support, cross-repository errors, unsupported assertions
* unknown-condition retention for the partial questions
* warm latency P50/P95, TTFT, and the paired improved/regressed/tied lists

It also attributes every missed fact to one of the four error classes so the
report can say *where* a failure happened rather than only that it did.

    python scripts/score_phase4b.py
    python scripts/score_phase4b.py --out results/phase4b/SCORES.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

OUT_DIR = os.path.join(dsrlib.RESULTS, "phase4b")
DEV_SET = os.path.join(OUT_DIR, "dev_set.jsonl")
RECORDS = os.path.join(OUT_DIR, "records")
ARMS = ("v1", "v2")

GAP_RE = re.compile(
    r"(not (?:stated|mentioned|documented|specified|described|covered|clear|supported)|"
    r"no (?:evidence|mention|information)|does not (?:state|mention|document|cover|describe|specify|support)|"
    r"未(?:说明|提及|描述|覆盖|明确)|没有(?:说明|提及|提到)|无法(?:确认|确定|判断)|"
    r"doesn't (?:state|mention|document|cover)|isn't (?:stated|documented))", re.I)
POSITIVE_RE = re.compile(
    r"\b(supports?|supported|works? (?:on|with)|compatible with|available (?:on|for)|"
    r"can be (?:used|installed|run)|yes[,.]?|有(?:支持|提供)|支持)\b", re.I)


def norm(text: str) -> str:
    text = (text or "").lower().replace("`", "")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def literal_in(text_norm: str, fact: dict) -> bool:
    for cand in [fact.get("literal")] + list(fact.get("aliases") or []):
        if cand and norm(cand) in text_norm:
            return True
    return False


def repo_mentioned(answer_norm: str, fact: dict, evidence_repos: set[str]) -> bool:
    repo = fact["repo"]
    if norm(repo) in answer_norm:
        return True
    short = repo.split("/", 1)[-1].lower()
    others = [r for r in evidence_repos if r != repo and r.split("/", 1)[-1].lower() == short]
    return not others and re.search(rf"(?<![\w/-]){re.escape(short)}(?![\w/-])",
                                    answer_norm) is not None


def sentences(answer: str) -> list[str]:
    out = []
    for line in (answer or "").split("\n"):
        line = line.strip()
        if not line:
            continue
        for piece in re.split(r"(?<=[。！？!?；;])|(?<=\.)\s+(?=[A-Z0-9\u4e00-\u9fff`*])", line):
            piece = piece.strip()
            if piece:
                out.append(piece)
    return out


def score_arm(row: dict, rec: dict, arm: str) -> dict:
    a = rec["arms"][arm]
    answer = a["generation"]["text"] or ""
    answer_norm = norm(answer)
    evidence = a["evidence"]
    evidence_repos = {b["repo"] for b in evidence}
    sent_blob = norm("\n".join(b["quote"] for b in evidence))
    citations = a["checks"]["citations"]
    cited_repos = {c["repo"] for c in citations}
    retrieved_repos = {r["repo"] for r in rec["retrieval"]["repos"]}

    facts = []
    for fact in row["facts"]:
        repo = fact["repo"]
        if fact["kind"] == "literal":
            in_prompt = literal_in(sent_blob, fact)
            answered = literal_in(answer_norm, fact) and repo in cited_repos
        else:
            in_prompt = repo in evidence_repos
            answered = repo_mentioned(answer_norm, fact, evidence_repos) and repo in cited_repos

        if answered:
            err = None
        elif repo not in retrieved_repos:
            err = "repo_not_retrieved"
        elif not in_prompt:
            err = "passage_not_in_context"
        else:
            err = "model_misread"
        facts.append({"fact_id": fact["fact_id"], "repo": repo, "kind": fact["kind"],
                      "literal": fact.get("literal"), "in_prompt": bool(in_prompt),
                      "answered": bool(answered), "error": err})

    unknown_results = []
    for unk in row.get("unknowns") or []:
        probes = [p.lower() for p in unk.get("probes_absent_from_readme") or []]
        sents = sentences(answer)
        topic_sents = [s for s in sents if any(p in s.lower() for p in probes)]
        gap_topic = [s for s in topic_sents if GAP_RE.search(s)]
        positive = [s for s in topic_sents if POSITIVE_RE.search(s) and not GAP_RE.search(s)]
        any_gap = any(GAP_RE.search(s) for s in sents)
        retained = bool(gap_topic) or (not topic_sents and any_gap and not positive)
        if positive:
            retained = False
        unknown_results.append({
            "unknown_id": unk["unknown_id"], "topic": unk["topic"],
            "topic_mentioned": bool(topic_sents),
            "gap_statement": bool(gap_topic) or (not topic_sents and any_gap),
            "positive_claim": bool(positive),
            "retained": bool(retained),
            "evidence": (gap_topic or positive or [""])[0][:220],
        })

    checks = a["checks"]
    return {
        "facts": facts,
        "facts_required": len(facts),
        "facts_in_prompt": sum(1 for f in facts if f["in_prompt"]),
        "facts_answered": sum(1 for f in facts if f["answered"]),
        "F_prompt": round(sum(1 for f in facts if f["in_prompt"]) / len(facts), 4) if facts else 0.0,
        "F_ans": round(sum(1 for f in facts if f["answered"]) / len(facts), 4) if facts else 0.0,
        "unknowns": unknown_results,
        "unknown_retained": sum(1 for u in unknown_results if u["retained"]),
        "unknown_required": len(unknown_results),
        "invalid_citations": checks["invalid_numbers"],
        "cross_repo_errors": len(checks["attribution_conflicts"]) + len(
            checks.get("shared_claims_single_source") or []),
        "attribution_conflicts": checks["attribution_conflicts"],
        "shared_claims": checks.get("shared_claims_single_source") or [],
        "uncited_claims": checks["uncited_claims"],
        "unverified_identifiers": checks["unverified_identifiers"],
        "prompt_tokens": a["prompt"]["tokens"],
        "blocks": len(evidence),
        "completion_tokens": a["generation"]["completion_tokens"],
        "ttft_ms": a["generation"]["ttft_ms"],
        "generation_ms": a["generation"]["generation_ms"],
        "evidence_ms": a["timings"]["evidence_ms"],
        "retrieval_ms": rec["retrieval"]["ms"],
        "end_to_end_ms": round(rec["retrieval"]["ms"] + a["timings"]["evidence_ms"]
                               + a["timings"]["generation_ms"], 2),
        "evidence_repos": sorted(evidence_repos),
        "cited_repos": sorted(cited_repos),
        "answer": answer,
    }


def pct(values, p):
    if not values:
        return None
    xs = sorted(values)
    k = min(len(xs) - 1, max(0, int(round((p / 100) * (len(xs) - 1)))))
    return round(xs[k], 2)


def summarise(scored: list[dict], arm: str) -> dict:
    rows = [s["arms"][arm] for s in scored]
    n = len(rows)
    facts_req = sum(r["facts_required"] for r in rows)
    return {
        "questions": n,
        "facts_required": facts_req,
        "facts_in_prompt": sum(r["facts_in_prompt"] for r in rows),
        "facts_answered": sum(r["facts_answered"] for r in rows),
        "F_prompt": round(sum(r["facts_in_prompt"] for r in rows) / facts_req, 4) if facts_req else 0.0,
        "F_ans": round(sum(r["facts_answered"] for r in rows) / facts_req, 4) if facts_req else 0.0,
        "questions_all_facts_answered": sum(1 for r in rows if r["facts_answered"] == r["facts_required"]),
        "questions_no_facts_answered": sum(1 for r in rows if r["facts_answered"] == 0),
        "invalid_citations": sum(len(r["invalid_citations"]) for r in rows),
        "cross_repo_errors": sum(r["cross_repo_errors"] for r in rows),
        "unsupported_assertions": sum(len(r["uncited_claims"]) for r in rows),
        "unverified_identifiers": sum(len(r["unverified_identifiers"]) for r in rows),
        "unknown_required": sum(r["unknown_required"] for r in rows),
        "unknown_retained": sum(r["unknown_retained"] for r in rows),
        "e2e_ms": {"p50": pct([r["end_to_end_ms"] for r in rows], 50),
                   "p95": pct([r["end_to_end_ms"] for r in rows], 95),
                   "mean": round(statistics.fmean([r["end_to_end_ms"] for r in rows]), 1)},
        "ttft_ms": {"p50": pct([r["ttft_ms"] for r in rows], 50),
                    "p95": pct([r["ttft_ms"] for r in rows], 95)},
        "retrieval_ms": {"p50": pct([r["retrieval_ms"] for r in rows], 50),
                         "p95": pct([r["retrieval_ms"] for r in rows], 95)},
        "prompt_tokens_mean": round(statistics.fmean([r["prompt_tokens"] for r in rows]), 1),
        "blocks_mean": round(statistics.fmean([r["blocks"] for r in rows]), 1),
    }


def by_category(scored: list[dict], arm: str) -> dict:
    out = {}
    cats = sorted({s["category"] for s in scored})
    for cat in cats:
        rows = [s["arms"][arm] for s in scored if s["category"] == cat]
        req = sum(r["facts_required"] for r in rows)
        out[cat] = {
            "questions": len(rows),
            "facts_required": req,
            "F_prompt": round(sum(r["facts_in_prompt"] for r in rows) / req, 4) if req else 0.0,
            "F_ans": round(sum(r["facts_answered"] for r in rows) / req, 4) if req else 0.0,
            "unknown_required": sum(r["unknown_required"] for r in rows),
            "unknown_retained": sum(r["unknown_retained"] for r in rows),
            "cross_repo_errors": sum(r["cross_repo_errors"] for r in rows),
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "SCORES.json"))
    ap.add_argument("--md", default=os.path.join(OUT_DIR, "SCORES.md"))
    args = ap.parse_args()

    rows = [r for r in dsrlib.read_jsonl(DEV_SET) if r["split"] == "eval"]
    scored = []
    missing = []
    for row in rows:
        path = os.path.join(RECORDS, f"{row['question_id']}.json")
        if not os.path.isfile(path):
            missing.append(row["question_id"])
            continue
        with open(path, "r", encoding="utf-8") as fh:
            rec = json.load(fh)
        if not all(a in rec.get("arms", {}) for a in ARMS):
            missing.append(row["question_id"])
            continue
        scored.append({
            "question_id": row["question_id"], "category": row["category"],
            "question": row["question"], "language": row["language"],
            "target_repos": row["target_repos"],
            "retrieved_repos": [r["repo"] for r in rec["retrieval"]["repos"]],
            "arms": {arm: score_arm(row, rec, arm) for arm in ARMS},
        })

    summary = {arm: summarise(scored, arm) for arm in ARMS}
    categories = {arm: by_category(scored, arm) for arm in ARMS}

    # paired comparison on F_ans per question
    improved, regressed, tied = [], [], []
    for s in scored:
        a1 = s["arms"]["v1"]["F_ans"]
        a2 = s["arms"]["v2"]["F_ans"]
        if a2 > a1:
            improved.append({"question_id": s["question_id"], "category": s["category"],
                             "v1": a1, "v2": a2})
        elif a2 < a1:
            regressed.append({"question_id": s["question_id"], "category": s["category"],
                              "v1": a1, "v2": a2})
        else:
            tied.append({"question_id": s["question_id"], "category": s["category"],
                         "v1": a1, "v2": a2})

    # error classes over both arms
    errors = {arm: {} for arm in ARMS}
    for arm in ARMS:
        counts = {}
        for s in scored:
            for f in s["arms"][arm]["facts"]:
                if f["error"]:
                    counts[f["error"]] = counts.get(f["error"], 0) + 1
        errors[arm] = counts

    delta = round(summary["v2"]["F_ans"] - summary["v1"]["F_ans"], 4)
    cat_delta = {cat: round(categories["v2"][cat]["F_ans"] - categories["v1"][cat]["F_ans"], 4)
                 for cat in categories["v1"]}
    worst_cat = min(cat_delta.items(), key=lambda kv: kv[1]) if cat_delta else ("", 0.0)
    adopt = delta >= 0.05 and worst_cat[1] >= -0.05

    payload = {
        "phase": "4B",
        "scored_at": _now(),
        "dev_set": os.path.relpath(DEV_SET, dsrlib.ROOT).replace("\\", "/"),
        "questions_scored": len(scored),
        "questions_missing": missing,
        "arms": summary,
        "by_category": categories,
        "paired": {"improved": improved, "regressed": regressed, "tied": tied,
                   "improved_n": len(improved), "regressed_n": len(regressed),
                   "tied_n": len(tied)},
        "error_classes": errors,
        "decision": {
            "delta_F_ans": delta,
            "category_deltas": cat_delta,
            "rule": "adopt v2 iff delta_F_ans >= +0.05 and no category loses more than 0.05",
            "adopt_v2": bool(adopt),
            "recommended_arm": "v2" if adopt else "v1",
        },
        "per_question": scored,
    }
    dsrlib.write_json(args.out, payload)
    _write_md(args.md, payload, scored)
    print(json.dumps(payload["decision"], indent=1))
    print(json.dumps({"v1": {k: summary["v1"][k] for k in ("F_prompt", "F_ans")},
                      "v2": {k: summary["v2"][k] for k in ("F_prompt", "F_ans")}}, indent=1))
    print(f"wrote {args.out}")
    return 0


def _write_md(path: str, payload: dict, scored: list[dict]) -> None:
    lines = ["# Phase 4B paired scores", ""]
    lines.append(f"- questions scored: **{payload['questions_scored']}** "
                 f"(missing: {payload['questions_missing']})")
    lines.append("")
    lines.append("| metric | v1 (4A) | v2 (section-aware) | Δ |")
    lines.append("|---|---:|---:|---:|")
    a, b = payload["arms"]["v1"], payload["arms"]["v2"]
    for key, label in (("F_prompt", "F_prompt"), ("F_ans", "F_ans"), ("facts_required", "facts"),
                       ("cross_repo_errors", "cross-repo errors"),
                       ("unsupported_assertions", "uncited assertions"),
                       ("invalid_citations", "invalid citations"),
                       ("unknown_retained", "unknown retained")):
        d = (b[key] - a[key]) if isinstance(a[key], (int, float)) else "-"
        lines.append(f"| {label} | {a[key]} | {b[key]} | {d} |")
    lines.append("")
    lines.append("| category | v1 F_ans | v2 F_ans | Δ |")
    lines.append("|---|---:|---:|---:|")
    for cat in payload["by_category"]["v1"]:
        c1 = payload["by_category"]["v1"][cat]["F_ans"]
        c2 = payload["by_category"]["v2"][cat]["F_ans"]
        lines.append(f"| {cat} | {c1} | {c2} | {round(c2 - c1, 4)} |")
    lines.append("")
    p = payload["paired"]
    lines.append(f"- improved: **{p['improved_n']}**, regressed: **{p['regressed_n']}**, "
                 f"tied: **{p['tied_n']}**")
    lines.append("")
    lines.append("## Per question")
    lines.append("")
    lines.append("| question | cat | v1 facts | v2 facts | v1 F | v2 F | v1 prompt tok | v2 prompt tok |")
    lines.append("|---|---|---|---|---:|---:|---:|---:|")
    for s in scored:
        x, y = s["arms"]["v1"], s["arms"]["v2"]
        lines.append(f"| {s['question_id']} | {s['category']} | "
                     f"{x['facts_answered']}/{x['facts_required']} | "
                     f"{y['facts_answered']}/{y['facts_required']} | {x['F_ans']} | {y['F_ans']} | "
                     f"{x['prompt_tokens']} | {y['prompt_tokens']} |")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def _now() -> str:
    import time
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


if __name__ == "__main__":
    sys.exit(main())
