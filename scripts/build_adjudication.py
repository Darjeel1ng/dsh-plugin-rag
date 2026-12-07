#!/usr/bin/env python3
"""Merge semantic review decisions with the mechanical table -> ADJUDICATION.jsonl.

Reviewers decide only the semantic questions:
``expressed`` (with the verbatim answer unit), ``citation_supports`` (with a
verbatim excerpt from the passage actually cited), the unknown-condition state,
and any extra wrong claim. Everything else is derived here so it can be
recomputed:

* ``support_in_prompt`` / ``prompt_cite`` / ``repo_rank`` come from
  ``MECHANICAL.jsonl`` (objective);
* ``verdict`` = ``expressed AND citation_supports``;
* the error label is derived from the verdict plus where the failure happened;
* every quotation is re-checked against the answer and the cited passage, and a
  claim of citation support that cannot be located in the cited passage is
  downgraded (recorded in ``downgrades``).

    python scripts/build_adjudication.py
    python scripts/build_adjudication.py --check
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402

DRAFT_DIR = os.path.join(L.OUT_DIR, "adjudication_drafts")
LEAD_AUDIT = os.path.join(L.OUT_DIR, "LEAD_AUDIT.json")
OUT_PATH = os.path.join(L.OUT_DIR, "ADJUDICATION.jsonl")
SUMMARY_PATH = os.path.join(L.OUT_DIR, "ADJUDICATION_SUMMARY.json")
MECH_PATH = os.path.join(L.OUT_DIR, "MECHANICAL.jsonl")
ALLOWED_UNKNOWN = {"doc_gap", "claim_support", "claim_absence", "not_answered"}
ALLOWED_EXTRA = {"wrong_command", "wrong_capability", "cross_repo_attribution",
                 "unsupported_assertion"}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def load_drafts() -> dict[str, dict]:
    out = {}
    for path in sorted(glob.glob(os.path.join(DRAFT_DIR, "batch_*.json"))):
        payload = json.load(open(path, "r", encoding="utf-8"))
        if isinstance(payload, dict):
            payload = [payload]
        for row in payload:
            qid = row.get("query_id")
            if not qid:
                continue
            if qid in out:
                raise SystemExit(f"duplicate draft for {qid} in {path}")
            row["_source"] = os.path.basename(path)
            out[qid] = row
    return out


def apply_lead_audit(drafts: dict[str, dict]) -> list[dict]:
    """Apply LEAD_AUDIT.json errata/overrides on top of the reviewer drafts.

    The corrections are stored in one reproducible place, so regenerating a
    reviewer draft cannot silently drop them.
    """
    if not os.path.isfile(LEAD_AUDIT):
        return []
    audit = json.load(open(LEAD_AUDIT, "r", encoding="utf-8"))
    applied: list[dict] = []
    for entry in list(audit.get("errata") or []) + list(audit.get("overrides") or []):
        qid = entry.get("query_id")
        fid = entry.get("fact_id")
        state = entry.get("after_state")
        if not (qid and fid and state and qid in drafts):
            continue
        for d in drafts[qid].get("facts") or []:
            if d.get("fact_id") != fid:
                continue
            for key, value in state.items():
                d[key] = value
            if entry.get("reason"):
                d["reason"] = entry["reason"]
            applied.append({"query_id": qid, "fact_id": fid, "state": state,
                            "id": entry.get("id") or "lead_override"})
            break
    for extra in audit.get("extra_claims_added") or []:
        qid = extra.get("query_id")
        row = drafts.get(qid)
        if not row:
            continue
        claims = row.setdefault("extra_claims", [])
        if any(c.get("sentence") == extra.get("sentence") for c in claims):
            continue
        claims.append({"type": extra["type"], "sentence": extra["sentence"],
                       "reason": extra.get("reason")})
        applied.append({"query_id": qid, "fact_id": None, "state": "extra_claim_added",
                        "id": "lead_audit"})
    return applied


def find_excerpt(blocks: list[dict], numbers: list[int], excerpt: str) -> int | None:
    ex = norm(excerpt)
    if not ex:
        return None
    for n in numbers:
        for b in blocks:
            if b["cite"] == n and ex in norm(b["quote"]):
                return n
    return None


def validate_draft(path: str) -> dict:
    """Validate one reviewer draft against the records and the frozen rubric."""
    rubric = {r["query_id"]: r for r in L.load_rubric()}
    payload = json.load(open(path, "r", encoding="utf-8"))
    if isinstance(payload, dict):
        payload = [payload]
    errors, warnings = [], []
    seen = set()
    for row in payload:
        qid = row.get("query_id")
        if qid not in rubric:
            errors.append(f"{qid}: unknown question id")
            continue
        seen.add(qid)
        rec_path = os.path.join(L.RECORD_DIR, f"{qid}.json")
        if not os.path.isfile(rec_path):
            errors.append(f"{qid}: no record")
            continue
        rec = json.load(open(rec_path, "r", encoding="utf-8"))
        ans = norm(rec.get("answer"))
        blocks = rec.get("evidence") or []
        rub = rubric[qid]
        acceptable = set(rub.get("acceptable_repos") or [])
        disc = {c.get("repo") for c in ((rub.get("discovery") or {}).get(
            "acceptable_candidates") or [])}
        decisions = {d.get("fact_id"): d for d in (row.get("facts") or [])}
        for f in rub.get("facts") or []:
            d = decisions.get(f["fact_id"])
            if d is None:
                errors.append(f"{qid}/{f['fact_id']}: missing decision")
                continue
            if d.get("expressed"):
                s = norm(d.get("answer_sentence"))
                if not s:
                    errors.append(f"{qid}/{f['fact_id']}: expressed but no answer_sentence")
                elif s not in ans:
                    errors.append(f"{qid}/{f['fact_id']}: answer_sentence not verbatim in answer")
                if d.get("citation_supports"):
                    ex = norm(d.get("cited_excerpt"))
                    if not ex:
                        errors.append(f"{qid}/{f['fact_id']}: citation_supports but no "
                                      f"cited_excerpt")
                    elif not any(ex in norm(b["quote"]) for b in blocks):
                        errors.append(f"{qid}/{f['fact_id']}: cited_excerpt not found in any "
                                      f"sent passage")
                    if not d.get("cited_numbers"):
                        warnings.append(f"{qid}/{f['fact_id']}: citation_supports without "
                                        f"cited_numbers")
                    if f.get("kind") == "recommendation":
                        cand = d.get("candidate_repo")
                        if not cand:
                            errors.append(f"{qid}/{f['fact_id']}: recommendation needs "
                                          f"candidate_repo")
                        elif cand not in acceptable and cand not in disc:
                            errors.append(f"{qid}/{f['fact_id']}: candidate_repo {cand} not "
                                          f"acceptable")
            if not d.get("reason"):
                warnings.append(f"{qid}/{f['fact_id']}: missing reason")
        udec = {d.get("unknown_id") for d in (row.get("unknowns") or [])}
        for u in rub.get("unknowns") or []:
            if u["unknown_id"] not in udec:
                errors.append(f"{qid}/{u['unknown_id']}: missing unknown decision")
        for d in row.get("unknowns") or []:
            if d.get("observed") not in ALLOWED_UNKNOWN:
                errors.append(f"{qid}: bad unknown observed {d.get('observed')!r}")
        for e in row.get("extra_claims") or []:
            if e.get("type") not in ALLOWED_EXTRA:
                errors.append(f"{qid}: bad extra claim type {e.get('type')!r}")
            if not norm(e.get("sentence") or "") in ans:
                errors.append(f"{qid}: extra claim sentence not in answer")
    return {"file": os.path.basename(path), "questions": len(seen),
            "facts": sum(len([d for d in (r.get("facts") or [])]) for r in payload),
            "errors": errors, "warnings": warnings, "ok": not errors}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--draft-validate", default=None)
    args = ap.parse_args()
    if args.draft_validate:
        report = validate_draft(args.draft_validate)
        print(json.dumps(report, ensure_ascii=False, indent=1))
        return 0 if report["ok"] else 1

    rubric = {r["query_id"]: r for r in L.load_rubric()}
    mech = {(m["query_id"], m["fact_id"]): m for m in dsrlib.read_jsonl(MECH_PATH)}
    drafts = load_drafts()
    audit_applied = apply_lead_audit(drafts)

    problems: list[str] = []
    downgrades: list[dict] = []
    adjustments: list[dict] = []
    rows: list[dict] = []
    summary_questions = {}

    for qid, rub in rubric.items():
        rec_path = os.path.join(L.RECORD_DIR, f"{qid}.json")
        if not os.path.isfile(rec_path):
            problems.append(f"{qid}: missing record")
            continue
        rec = json.load(open(rec_path, "r", encoding="utf-8"))
        answer = rec.get("answer") or ""
        ans_norm = norm(answer)
        blocks = rec.get("evidence") or []
        draft = drafts.get(qid) or {}
        decisions = {d.get("fact_id"): d for d in (draft.get("facts") or [])}
        unknown_decisions = {d.get("unknown_id"): d for d in (draft.get("unknowns") or [])}
        acceptable = set(rub.get("acceptable_repos") or [])
        disc_cands = {c.get("repo") for c in ((rub.get("discovery") or {}).get(
            "acceptable_candidates") or [])}
        facts_answered = 0
        facts_in_prompt = 0
        q_rows = []
        for fact in rub.get("facts") or []:
            fid = fact["fact_id"]
            m = mech.get((qid, fid))
            if m is None:
                problems.append(f"{qid}/{fid}: missing mechanical row")
                continue
            d = decisions.get(fid)
            if d is None:
                problems.append(f"{qid}/{fid}: no reviewer decision")
                continue
            expressed = bool(d.get("expressed"))
            sentence = (d.get("answer_sentence") or "").strip()
            sentence_norm = norm(sentence)
            traceable = bool(sentence_norm) and sentence_norm in ans_norm
            if expressed and not sentence_norm:
                problems.append(f"{qid}/{fid}: expressed without an answer sentence")
            if expressed and sentence_norm and not traceable:
                problems.append(f"{qid}/{fid}: answer_sentence not found verbatim in the answer")
            cited = sorted({n for mm in re.finditer(r"\[([0-9][0-9,\s\-–]*)",
                                                    sentence)
                            for n in _expand(mm.group(1))}) if sentence else []
            valid_cited = [n for n in cited if 1 <= n <= len(blocks)]
            reviewer_cited = d.get("cited_numbers")
            if not valid_cited and reviewer_cited:
                # A citation often sits on its own line after a code block or
                # table; the reviewer may attach it to that unit. The excerpt
                # check below still has to find the quote in the cited passage.
                candidate = sorted({int(n) for n in reviewer_cited
                                    if isinstance(n, int) and 1 <= n <= len(blocks)})
                if candidate:
                    valid_cited = candidate
                    adjustments.append({"query_id": qid, "fact_id": fid,
                                        "kind": "citation_from_adjacent_unit",
                                        "numbers": candidate})
            elif reviewer_cited is not None and sorted(set(reviewer_cited)) != valid_cited:
                entry = {"query_id": qid, "fact_id": fid,
                         "kind": "cited_numbers_recomputed",
                         "reviewer": sorted(set(reviewer_cited)),
                         "derived": valid_cited}
                (downgrades if d.get("citation_supports") else adjustments).append(entry)
            citation_supports = bool(d.get("citation_supports")) and expressed
            excerpt = (d.get("cited_excerpt") or "").strip()
            support_cite = None
            if citation_supports:
                support_cite = find_excerpt(blocks, valid_cited, excerpt)
                if support_cite is None:
                    downgrades.append({"query_id": qid, "fact_id": fid,
                                       "kind": "excerpt_not_in_cited_passage",
                                       "cited": valid_cited,
                                       "excerpt": excerpt[:200]})
                    citation_supports = False
            if expressed and citation_supports and valid_cited:
                support_block = next((b for b in blocks if b["cite"] == support_cite), None)
                cited_repos = {b["repo"] for b in blocks if b["cite"] in valid_cited}
                if support_block is None:
                    downgrades.append({"query_id": qid, "fact_id": fid,
                                       "kind": "support_cite_not_found"})
                    citation_supports = False
                elif fact.get("repo") == "any_acceptable":
                    cand = d.get("candidate_repo")
                    if cand and cand not in acceptable and cand not in disc_cands:
                        downgrades.append({"query_id": qid, "fact_id": fid,
                                           "kind": "candidate_not_acceptable", "candidate": cand})
                        citation_supports = False
                    elif cand and support_block["repo"] != cand:
                        downgrades.append({"query_id": qid, "fact_id": fid,
                                           "kind": "candidate_not_the_cited_repo",
                                           "candidate": cand,
                                           "support_cite_repo": support_block["repo"]})
                        citation_supports = False
                    elif not cand and support_block["repo"] not in acceptable \
                            and support_block["repo"] not in disc_cands:
                        downgrades.append({"query_id": qid, "fact_id": fid,
                                           "kind": "support_repo_not_acceptable",
                                           "support_cite_repo": support_block["repo"]})
                        citation_supports = False
                elif support_block["repo"] != fact["repo"] and support_block["repo"] not in acceptable:
                    downgrades.append({"query_id": qid, "fact_id": fid,
                                       "kind": "support_repo_not_gold",
                                       "support_cite_repo": support_block["repo"],
                                       "fact_repo": fact["repo"]})
                    citation_supports = False
            verdict = "answered" if (expressed and citation_supports) else "missed"
            truncated_flag = bool(m["answer_truncated"])
            if verdict == "answered":
                error = None
            elif expressed and not citation_supports:
                error = "citation_not_supporting"
            elif not m["support_in_prompt"]:
                error = "repo_not_retrieved" if m["repo_rank"] is None else "passage_not_in_context"
            elif truncated_flag and d.get("truncation_suspect"):
                error = "output_truncated"
            else:
                error = "generation_error"
            row = {
                "record_type": "fact",
                "query_id": qid,
                "task_type": rub.get("task_type"),
                "fact_id": fid,
                "kind": fact.get("kind"),
                "asks": fact.get("asks"),
                "repo": fact.get("repo"),
                "repo_rank": m["repo_rank"],
                "support_in_prompt": m["support_in_prompt"],
                "prompt_cite": m["prompt_cites"],
                "expressed": expressed,
                "answer_sentence": sentence,
                "answer_sentence_traceable": traceable,
                "cited_numbers": valid_cited,
                "citation_supports": citation_supports,
                "support_cite": support_cite,
                "cited_excerpt": excerpt,
                "candidate_repo": d.get("candidate_repo"),
                "verdict": verdict,
                "error": error,
                "answer_truncated": truncated_flag,
                "truncation_suspect": bool(d.get("truncation_suspect")),
                "review_reason": d.get("reason"),
                "review_source": draft.get("_source"),
            }
            if verdict == "answered":
                facts_answered += 1
            facts_in_prompt += 1 if m["support_in_prompt"] else 0
            q_rows.append(row)
            rows.append(row)

        for unknown in rub.get("unknowns") or []:
            uid = unknown["unknown_id"]
            d = unknown_decisions.get(uid)
            if d is None:
                problems.append(f"{qid}/{uid}: no reviewer decision")
                continue
            observed = d.get("observed")
            if observed not in ALLOWED_UNKNOWN:
                problems.append(f"{qid}/{uid}: bad observed state {observed!r}")
                continue
            sentence = (d.get("answer_sentence") or "").strip()
            rows.append({
                "record_type": "unknown",
                "query_id": qid,
                "task_type": rub.get("task_type"),
                "unknown_id": uid,
                "asks": unknown.get("asks"),
                "expected": unknown.get("expected", "doc_gap"),
                "observed": observed,
                "ok": observed == unknown.get("expected", "doc_gap"),
                "answer_sentence": sentence,
                "answer_sentence_traceable": bool(norm(sentence)) and norm(sentence) in ans_norm,
                "review_reason": d.get("reason"),
                "review_source": draft.get("_source"),
            })

        extra = []
        for e in (draft.get("extra_claims") or []):
            if e.get("type") not in ALLOWED_EXTRA:
                problems.append(f"{qid}: bad extra claim type {e.get('type')!r}")
                continue
            if not (norm(e.get("sentence") or "") in ans_norm):
                problems.append(f"{qid}: extra claim sentence not traceable")
                continue
            extra.append({"type": e["type"], "sentence": e.get("sentence"),
                          "reason": e.get("reason")})
        summary_questions[qid] = {
            "query_id": qid,
            "task_type": rub.get("task_type"),
            "subtype": rub.get("subtype"),
            "facts_required": len(q_rows),
            "facts_answered": facts_answered,
            "facts_in_prompt": facts_in_prompt,
            "f_ans": round(facts_answered / len(q_rows), 6) if q_rows else None,
            "unknowns": len(rub.get("unknowns") or []),
            "unknown_ok": sum(1 for r in rows if r["record_type"] == "unknown"
                              and r["query_id"] == qid and r["ok"]),
            "truncated": bool((rec.get("generation") or {}).get("finish_reason") == "length"),
            "extra_claims": extra,
        }

    payload = {
        "dependency": "needs records + rubric + reviewer decisions",
        "review_method": "model review (deepseek-flash subagents), rule-assisted candidate "
                         "sentences and objective support-in-prompt checks; every quotation "
                         "re-validated mechanically",
        "rows": len(rows),
        "facts": sum(1 for r in rows if r["record_type"] == "fact"),
        "unknowns": sum(1 for r in rows if r["record_type"] == "unknown"),
        "problems": problems,
        "downgrades": downgrades,
        "adjustments": adjustments,
        "lead_audit_applied": audit_applied,
        "ok": not problems,
    }
    if args.check:
        print(json.dumps(payload, ensure_ascii=False, indent=1)[:4000])
        return 0 if not problems else 1
    dsrlib.write_jsonl(OUT_PATH, rows)
    dsrlib.write_json(SUMMARY_PATH, {"questions": list(summary_questions.values()),
                                     "review_method": payload["review_method"],
                                     "problems": problems,
                                     "downgrades": downgrades,
                                     "adjustments": adjustments,
                                     "lead_audit_applied": audit_applied,
                                     "ok": not problems})
    print(json.dumps({k: payload[k] for k in ("rows", "facts", "unknowns", "ok")}, indent=1))
    print(f"problems={len(problems)} downgrades={len(downgrades)} "
          f"lead_audit_applied={len(audit_applied)}")
    for p in problems[:20]:
        print("  PROBLEM", p)
    for d in downgrades[:10]:
        print("  DOWNGRADE", d)
    return 0 if not problems else 1


def _expand(raw: str) -> list[int]:
    out = []
    for part in re.split(r"[,，、]\s*", raw or ""):
        part = part.strip()
        m = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            if lo <= hi and hi - lo <= 20:
                out.extend(range(lo, hi + 1))
        elif part.isdigit():
            out.append(int(part))
    return sorted(set(out))


if __name__ == "__main__":
    sys.exit(main())
