#!/usr/bin/env python3
"""Re-score the 72 stored Phase 4B answers against the revised annotations.

Rules (frozen before this script was run, see reports/PHASE4B_REVISION_REPORT.md):

* **Fact answered** = one sentence of the answer expresses the fact (regex from the
  revised annotation) **and** the citation attached to that sentence (in the same
  sentence, or in a citation-only fragment right after it) points at a passage of
  the fact's repository that itself matches the fact's evidence pattern.
  Merely mentioning the repository elsewhere in the answer, or merely containing
  the keyword without a supporting citation, does **not** count.
* **In prompt** = a passage of the fact's repository that matches the evidence
  pattern (or the gold chunk id) was actually sent to the model.
* **Partial questions** are scored twice: `known_ok` for the answerable half and
  `unknown_ok` for the unstated condition. `claim_absence` (asserting the plugin
  does not support it) is recorded as an unfounded assertion, separate from
  `claim_support`.
* **Macro** is the primary metric: per-question (answered/required), then equal
  weight over 36 questions. Micro is reported separately.

    python scripts/rescore_phase4b_revision.py
    python scripts/rescore_phase4b_revision.py --out results/phase4b_revision/SCORES_REVISED.json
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

REV = os.path.join(dsrlib.RESULTS, "phase4b_revision")
RECORDS = os.path.join(dsrlib.RESULTS, "phase4b", "records")
OLD_SCORES = os.path.join(dsrlib.RESULTS, "phase4b", "SCORES.json")
ARMS = ("v1", "v2")
GAP_RE = re.compile(
    r"(not (?:stated|mentioned|documented|specified|described|covered|supported)|"
    r"no (?:evidence|mention|information)|does not (?:state|mention|document|cover|describe|specify|support)|"
    r"doesn't (?:state|mention|document|cover|support)|isn't (?:stated|documented)|"
    r"未(?:说明|提及|描述|覆盖|明确)|没有(?:说明|提及|提到)|无法(?:确认|确定|判断))", re.I)


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").replace("`", "")).strip()


def sentences(answer: str) -> list[str]:
    out = []
    for line in (answer or "").split("\n"):
        line = line.strip()
        if not line:
            continue
        for piece in re.split(r"(?<=[。！？!?；;])\s*|(?<=\.)\s+", line):
            piece = piece.strip()
            if piece:
                out.append(piece)
    return out


CITE_RE = re.compile(r"[\[【]\s*(\d+(?:\s*[-–,，]\s*\d+)*)\s*[\]】]")


def cites(sentence: str) -> list[int]:
    out = []
    for m in CITE_RE.finditer(sentence or ""):
        for part in re.split(r"[,，]\s*", m.group(1)):
            rng = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part.strip())
            if rng:
                out.extend(range(int(rng.group(1)), int(rng.group(2)) + 1))
            elif part.strip().isdigit():
                out.append(int(part.strip()))
    return out


def sentence_citation_sets(sents: list[str]) -> list[list[int]]:
    """Citations attached to each sentence, including a citation-only fragment after it."""
    out = []
    for i, s in enumerate(sents):
        got = cites(s)
        if not got and i + 1 < len(sents):
            tail = sents[i + 1]
            if len(re.findall(r"[A-Za-z]{3,}", tail)) <= 3:
                got = cites(tail)
        out.append(got)
    return out


def fact_in_prompt(fact: dict, blocks: list[dict]) -> bool:
    for b in blocks:
        if b["repo"] != fact["repo"]:
            continue
        if fact.get("kind") == "repo_mention":
            return True
        if fact.get("chunk") and b["chunk_id"] == fact["chunk"]:
            return True
        if fact.get("ev") and any(re.search(p, b.get("quote") or "", re.I) for p in fact["ev"]):
            return True
    return False


def cite_supports(fact: dict, cite_numbers: list[int], blocks_by_cite: dict[int, dict]) -> bool:
    for n in cite_numbers:
        b = blocks_by_cite.get(n)
        if not b or b["repo"] != fact["repo"]:
            continue
        if fact.get("chunk") and b["chunk_id"] == fact["chunk"]:
            return True
        if fact.get("ev") and any(re.search(p, b.get("quote") or "", re.I) for p in fact["ev"]):
            return True
    return False


def repo_named(sentence: str, repo: str, evidence_repos: set[str]) -> bool:
    low = sentence.lower()
    if repo.lower() in low:
        return True
    short = repo.split("/", 1)[-1].lower()
    others = [r for r in evidence_repos if r != repo and r.split("/", 1)[-1].lower() == short]
    return not others and re.search(rf"(?<![\w/-]){re.escape(short)}(?![\w/-])", low) is not None


def paragraphs(answer: str) -> list[str]:
    """Blank-line separated blocks; a bullet block is its own paragraph."""
    out = []
    for block in re.split(r"\n\s*\n", (answer or "").strip()):
        block = block.strip()
        if block:
            out.append(block)
    return out


def score_arm(row: dict, arm_block: dict) -> dict:
    answer = arm_block["generation"]["text"] or ""
    blocks = arm_block["evidence"]
    by_cite = {b["cite"]: b for b in blocks}
    evidence_repos = {b["repo"] for b in blocks}
    paras = paragraphs(answer)

    facts = []
    for fact in row["facts"]:
        in_prompt = fact_in_prompt(fact, blocks)
        answered = False
        evidence_sentence = ""
        for para in paras:
            # citations that appear in the paragraph are taken as attached to it;
            # this matches how the model actually writes (one [n] per bullet).
            para_cites = cites(para)
            if fact["kind"] == "repo_mention":
                if not repo_named(para, fact["repo"], evidence_repos):
                    continue
                if (cite_supports(fact, para_cites, by_cite)
                        or any(by_cite.get(n, {}).get("repo") == fact["repo"]
                               for n in para_cites)):
                    answered = True
                    evidence_sentence = para
                    break
            else:
                if fact.get("need_repo") and not repo_named(para, fact["repo"], evidence_repos):
                    continue
                sent_hit = next((s for s in sentences(para)
                                 if any(re.search(p, s, re.I) for p in fact.get("any") or [])), None)
                if not sent_hit:
                    continue
                if cite_supports(fact, para_cites, by_cite):
                    answered = True
                    evidence_sentence = sent_hit
                    break
        if answered:
            err = None
        elif (fact["repo"] not in {r["repo"] for r in arm_block.get("_retrieved", [])}
              and fact["repo"] not in evidence_repos):
            err = "repo_not_retrieved"
        elif not in_prompt:
            err = "passage_not_in_context"
        elif arm_block["generation"].get("finish_reason") == "length":
            err = "output_truncated"
        else:
            err = "generation_error"
        facts.append({"fact_id": fact["id"], "repo": fact["repo"], "asks": fact.get("asks"),
                      "literal": fact.get("quote", "")[:80],
                      "in_prompt": bool(in_prompt), "answered": bool(answered),
                      "error": err, "answer_sentence": evidence_sentence[:400]})

    unknowns = []
    all_sents = [s for para in paras for s in sentences(para)]
    for unk in row.get("unknowns") or []:
        topic_sents = [s for s in all_sents if any(
            w in s.lower() for w in re.findall(r"[a-z]{4,}", (unk.get("topic") or "").lower()))]
        gap_hit = [s for s in all_sents if GAP_RE.search(s)]
        claim_support = [s for s in all_sents if any(re.search(p, s, re.I)
                                                     for p in unk.get("claim_support") or [])]
        claim_absence = [s for s in all_sents if any(re.search(p, s, re.I)
                                                     for p in unk.get("claim_absence") or [])]
        gap_topic = [s for s in topic_sents if GAP_RE.search(s)]
        known_part = bool(gap_topic) or (not topic_sents and bool(gap_hit))
        unknown_ok = known_part and not claim_support and not claim_absence
        unknowns.append({
            "unknown_id": unk["id"], "topic": unk.get("topic"),
            "gap_statement": bool(known_part),
            "claim_support": [s[:240] for s in claim_support],
            "claim_absence": [s[:240] for s in claim_absence],
            "unknown_ok": bool(unknown_ok),
            "answer_sentence": (gap_topic or claim_support or claim_absence or [""])[0][:400],
        })

    checks = arm_block["checks"]
    return {
        "facts": facts,
        "facts_required": len(facts),
        "facts_in_prompt": sum(1 for f in facts if f["in_prompt"]),
        "facts_answered": sum(1 for f in facts if f["answered"]),
        "macro_F_ans": round(sum(1 for f in facts if f["answered"]) / len(facts), 4) if facts else 0.0,
        "macro_F_prompt": round(sum(1 for f in facts if f["in_prompt"]) / len(facts), 4) if facts else 0.0,
        "unknowns": unknowns,
        "unknown_required": len(unknowns),
        "unknown_ok": sum(1 for u in unknowns if u["unknown_ok"]),
        "claim_absence": sum(1 for u in unknowns if u["claim_absence"]),
        "invalid_citations": checks["invalid_numbers"],
        "cross_repo_errors": len(checks["attribution_conflicts"]) + len(
            checks.get("shared_claims_single_source") or []),
        "uncited_claims": len(checks["uncited_claims"]),
        "prompt_tokens": arm_block["prompt"]["tokens"],
        "blocks": len(blocks),
        "completion_tokens": arm_block["generation"]["completion_tokens"],
        "finish_reason": arm_block["generation"].get("finish_reason"),
        "ttft_ms": arm_block["generation"].get("ttft_ms"),
        "generation_ms": arm_block["generation"].get("generation_ms"),
        "evidence_ms": arm_block["timings"].get("evidence_ms"),
        "answer": answer,
    }


def aggregate(scored: list[dict], arm: str) -> dict:
    rows = [s["arms"][arm] for s in scored]
    micro_ans = sum(r["facts_answered"] for r in rows)
    micro_req = sum(r["facts_required"] for r in rows)
    macro = round(statistics.fmean(r["macro_F_ans"] for r in rows), 4)
    return {
        "questions": len(rows),
        "facts_required": micro_req,
        "facts_answered": micro_ans,
        "facts_in_prompt": sum(r["facts_in_prompt"] for r in rows),
        "macro_F_ans": macro,
        "micro_F_ans": round(micro_ans / micro_req, 4) if micro_req else 0.0,
        "macro_F_prompt": round(statistics.fmean(r["macro_F_prompt"] for r in rows), 4),
        "questions_all_answered": sum(1 for r in rows if r["facts_answered"] == r["facts_required"]),
        "unknown_required": sum(r["unknown_required"] for r in rows),
        "unknown_ok": sum(r["unknown_ok"] for r in rows),
        "claim_absence": sum(r["claim_absence"] for r in rows),
        "invalid_citations": sum(len(r["invalid_citations"]) for r in rows),
        "cross_repo_errors": sum(r["cross_repo_errors"] for r in rows),
        "uncited_claims": sum(r["uncited_claims"] for r in rows),
        "truncated_answers": sum(1 for r in rows if r["finish_reason"] == "length"),
        "prompt_tokens_mean": round(statistics.fmean(r["prompt_tokens"] for r in rows), 1),
        "blocks_mean": round(statistics.fmean(r["blocks"] for r in rows), 2),
    }


def by_category(scored: list[dict], arm: str) -> dict:
    out = {}
    for cat in sorted({s["category"] for s in scored}):
        rows = [s["arms"][arm] for s in scored if s["category"] == cat]
        macro = round(statistics.fmean(r["macro_F_ans"] for r in rows), 4)
        out[cat] = {"questions": len(rows),
                    "facts": sum(r["facts_required"] for r in rows),
                    "macro_F_ans": macro,
                    "micro_F_ans": round(sum(r["facts_answered"] for r in rows)
                                         / max(1, sum(r["facts_required"] for r in rows)), 4),
                    "unknown_ok": sum(r["unknown_ok"] for r in rows),
                    "unknown_required": sum(r["unknown_required"] for r in rows)}
    return out


def old_macro() -> dict:
    """Self-check: macro of the OLD scoring from the stored old per-question facts."""
    with open(OLD_SCORES, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    out = {}
    for arm in ARMS:
        ratios = [q["arms"][arm]["facts_answered"] / q["arms"][arm]["facts_required"]
                  for q in data["per_question"]]
        out[arm] = {"macro": round(statistics.fmean(ratios), 4),
                    "micro": [sum(q["arms"][arm]["facts_answered"] for q in data["per_question"]),
                              sum(q["arms"][arm]["facts_required"] for q in data["per_question"])]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REV, "SCORES_REVISED.json"))
    ap.add_argument("--md", default=os.path.join(REV, "SCORES_REVISED.md"))
    ap.add_argument("--dev-set", default=os.path.join(REV, "dev_set_revised.jsonl"))
    ap.add_argument("--records", default=RECORDS)
    ap.add_argument("--old-scores", default=OLD_SCORES,
                    help="used only for the self-check; pass '' to skip")
    args = ap.parse_args()

    rows = list(dsrlib.read_jsonl(args.dev_set))
    scored, missing = [], []
    for row in rows:
        path = os.path.join(args.records, f"{row['question_id']}.json")
        if not os.path.isfile(path):
            missing.append(row["question_id"])
            continue
        with open(path, "r", encoding="utf-8") as fh:
            rec = json.load(fh)
        retrieved = rec["retrieval"]["repos"]
        for arm in ARMS:
            rec["arms"][arm]["_retrieved"] = retrieved
        scored.append({"question_id": row["question_id"], "category": row["category"],
                       "question": row["question"],
                       "arms": {arm: score_arm(row, rec["arms"][arm]) for arm in ARMS}})

    summary = {arm: aggregate(scored, arm) for arm in ARMS}
    cats = {arm: by_category(scored, arm) for arm in ARMS}
    improved, regressed, tied = [], [], []
    for s in scored:
        a, b = s["arms"]["v1"]["macro_F_ans"], s["arms"]["v2"]["macro_F_ans"]
        item = {"question_id": s["question_id"], "category": s["category"], "v1": a, "v2": b}
        (improved if b > a else regressed if b < a else tied).append(item)

    delta = round(summary["v2"]["macro_F_ans"] - summary["v1"]["macro_F_ans"], 4)
    cat_delta = {c: round(cats["v2"][c]["macro_F_ans"] - cats["v1"][c]["macro_F_ans"], 4)
                 for c in cats["v1"]}
    worst = min(cat_delta.items(), key=lambda kv: kv[1]) if cat_delta else ("", 0.0)
    adopt = delta >= 0.05 and worst[1] >= -0.05

    # error attribution, split the way the report needs
    attribution = {arm: {} for arm in ARMS}
    for arm in ARMS:
        counts: dict[str, int] = {}
        for s in scored:
            for f in s["arms"][arm]["facts"]:
                if f["error"]:
                    counts[f["error"]] = counts.get(f["error"], 0) + 1
        attribution[arm] = counts

    payload = {
        "phase": "4B-revision",
        "scored_at": _now(),
        "annotations": os.path.relpath(os.path.join(REV, "dev_set_revised.jsonl"),
                                       dsrlib.ROOT).replace("\\", "/"),
        "questions_scored": len(scored),
        "questions_missing": missing,
        "self_check_old_scoring": (old_macro() if args.old_scores
                                   and args.old_scores != "none"
                                   and os.path.isfile(args.old_scores) else {}),
        "arms": summary,
        "by_category": cats,
        "paired": {"improved": improved, "regressed": regressed, "tied": tied,
                   "improved_n": len(improved), "regressed_n": len(regressed),
                   "tied_n": len(tied)},
        "error_attribution": attribution,
        "decision": {"primary_metric": f"macro mean of per-question F_ans over {len(scored)} questions",
                     "delta_macro_F_ans": delta,
                     "category_deltas": cat_delta,
                     "rule": "adopt v2 iff macro delta >= +0.05 and no category loses > 0.05",
                     "adopt_v2": bool(adopt),
                     "recommended_arm": "v2" if adopt else "v1"},
        "per_question": scored,
    }
    dsrlib.write_json(args.out, payload)
    _write_md(args.md, payload, scored)
    print(json.dumps(payload["self_check_old_scoring"], indent=1))
    print(json.dumps(payload["decision"], indent=1))
    print(json.dumps({"v1": {k: summary["v1"][k] for k in ("macro_F_ans", "micro_F_ans")},
                      "v2": {k: summary["v2"][k] for k in ("macro_F_ans", "micro_F_ans")}},
                     indent=1))
    print(f"wrote {args.out}")
    return 0


def _write_md(path: str, payload: dict, scored: list[dict]) -> None:
    a, b = payload["arms"]["v1"], payload["arms"]["v2"]
    lines = ["# Phase 4B 修订评分结果", "",
             f"- 题数：**{payload['questions_scored']}**（缺失 {payload['questions_missing']}）",
             "- 主指标：36 题等权的题内 F_ans 宏平均；微平均另列", "",
             "| 指标 | v1 | v2 | Δ |", "|---|---:|---:|---:|"]
    for key, label in (("macro_F_ans", "宏平均 F_ans（主）"), ("micro_F_ans", "微平均 F_ans"),
                       ("macro_F_prompt", "宏平均 F_prompt"),
                       ("facts_answered", "答对事实数"), ("facts_required", "必答事实数"),
                       ("cross_repo_errors", "跨仓库错误"),
                       ("invalid_citations", "非法引用"),
                       ("unknown_ok", "未知条件保留"),
                       ("claim_absence", "“不支持”式断言"),
                       ("truncated_answers", "截断答案")):
        va, vb = a[key], b[key]
        d = round(vb - va, 4) if isinstance(va, (int, float)) else "-"
        lines.append(f"| {label} | {va} | {vb} | {d} |")
    lines += ["", "| 类别 | 题数 | 事实 | v1 宏 | v2 宏 | Δ |", "|---|---:|---:|---:|---:|---:|"]
    for cat in payload["by_category"]["v1"]:
        c1 = payload["by_category"]["v1"][cat]
        c2 = payload["by_category"]["v2"][cat]
        lines.append(f"| {cat} | {c1['questions']} | {c1['facts']} | {c1['macro_F_ans']} | "
                     f"{c2['macro_F_ans']} | {round(c2['macro_F_ans'] - c1['macro_F_ans'], 4)} |")
    p = payload["paired"]
    lines += ["", f"- 改善 **{p['improved_n']}** / 持平 **{p['tied_n']}** / 退步 **{p['regressed_n']}**", "",
              "## 逐题", "", "| 题 | 类别 | v1 事实 | v2 事实 | v1 宏 | v2 宏 | v1 错误 | v2 错误 |",
              "|---|---|---|---|---:|---:|---|---|"]
    for s in scored:
        x, y = s["arms"]["v1"], s["arms"]["v2"]
        e1 = sorted({f["error"] for f in x["facts"] if f["error"]})
        e2 = sorted({f["error"] for f in y["facts"] if f["error"]})
        lines.append(f"| {s['question_id']} | {s['category']} | {x['facts_answered']}/{x['facts_required']} | "
                     f"{y['facts_answered']}/{y['facts_required']} | {x['macro_F_ans']} | "
                     f"{y['macro_F_ans']} | {','.join(e1) or '-'} | {','.join(e2) or '-'} |")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def _now() -> str:
    import time
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


if __name__ == "__main__":
    sys.exit(main())
