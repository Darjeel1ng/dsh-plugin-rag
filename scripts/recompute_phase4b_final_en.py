#!/usr/bin/env python3
"""Independent recomputation of the Phase 4B final English result.

This script reads only the saved raw records, the saved blind mapping and the
final per-fact ``ADJUDICATION.jsonl`` table.  It does **not** read the summary
numbers in the report; it recomputes every per-question numerator/denominator,
the macro / micro / category / paired counts, the six unknown conditions and the
frozen selection rule.  It then runs the acceptance suite.

    python scripts/recompute_phase4b_final_en.py
    python scripts/recompute_phase4b_final_en.py --no-acceptance
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4b_final_en_lib as lib  # noqa: E402
import run_phase4b_final_en_acceptance as acceptance  # noqa: E402

OUT = lib.RESULTS
TABLE = os.path.join(OUT, "ADJUDICATION.jsonl")
SCORES = os.path.join(OUT, "SCORES_FINAL.json")
PACKET = os.path.join(OUT, "BLIND_PACKET.md")
MAPPING = os.path.join(OUT, "BLIND_MAPPING.json")
RECOMPUTE = os.path.join(OUT, "RECOMPUTE.json")


def _canon(text: str) -> str:
    return " ".join((text or "").split())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-acceptance", action="store_true")
    args = ap.parse_args()

    rows = lib.load_english_rows()
    records = lib.load_records(rows)
    mapping = json.load(open(MAPPING, encoding="utf-8"))
    table = list(dsrlib.read_jsonl(TABLE))
    stored = json.load(open(SCORES, encoding="utf-8"))

    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    # ------------------------------------------------------------------
    # 1. raw-record inventory: 36 unique English qids, 72 answers
    # ------------------------------------------------------------------
    qids = [r["question_id"] for r in rows]
    check("english_questions_36", len(qids) == 36 and len(set(qids)) == 36,
          f"{len(qids)} rows / {len(set(qids))} unique")
    check("two_arms_per_question", all(
        set(records[q]["arms"]) >= set(lib.ARMS) for q in qids),
        "v1 and v2 present for every question")
    check("answers_72", sum(1 for q in qids for _ in lib.ARMS) == 72,
          "36 x 2 original answers")
    check("no_chinese_in_scope", not any(
        any("\u4e00" <= c <= "\u9fff" for c in r["question"]) for r in rows),
        "English scope only; Chinese rows are outside this audit")

    # ------------------------------------------------------------------
    # 2. blind packet / mapping
    # ------------------------------------------------------------------
    packet = open(PACKET, encoding="utf-8").read()
    sections = len(__import__("re").findall(r"^### System [AB]$", packet, __import__("re").M))
    check("blind_72_sections", sections == 72, f"{sections} A/B sections")
    check("blind_docqa_04_present", "## d4b_docqa_04 —" in packet,
          "the previously missing question is covered")
    both = mapping["counts"].get("A=v1", 0) > 0 and mapping["counts"].get("A=v2", 0) > 0
    check("blind_both_mappings", both, json.dumps(mapping["counts"]))
    bad_unblind = []
    for q in qids:
        rec = records[q]
        m = mapping["questions"][q]
        text_a = rec["arms"][m["A"]]["generation"]["text"].rstrip()
        text_b = rec["arms"][m["B"]]["generation"]["text"].rstrip()
        start = packet.find(f"## {q} —")
        sec_a = packet.find("### System A", start)
        sec_b = packet.find("### System B", start)
        if not (sec_a < sec_b and text_a and text_a in packet[sec_a:sec_b]):
            bad_unblind.append((q, "A"))
        if not (text_b and text_b in packet[sec_b:]):
            bad_unblind.append((q, "B"))
    check("blind_unblind_recovers_answers", not bad_unblind,
          f"bad={bad_unblind[:5]}")

    # ------------------------------------------------------------------
    # 3. adjudication table: 144 facts + 12 unknowns, traceable
    # ------------------------------------------------------------------
    facts = [r for r in table if "fact_id" in r]
    unknowns = [r for r in table if "unknown_id" in r]
    check("adjudication_facts_144", len(facts) == 144, f"{len(facts)} fact rows")
    check("adjudication_unknowns_12", len(unknowns) == 12, f"{len(unknowns)} unknown rows")
    keys = [(r["question_id"], r["arm"], r.get("fact_id") or r.get("unknown_id")) for r in table]
    check("adjudication_unique_keys", len(keys) == len(set(keys)), "no duplicate rows")
    expected_facts = {(r["question_id"], arm, f["id"])
                      for r in rows for arm in lib.ARMS for f in r["facts"]}
    expected_unknowns = {(r["question_id"], arm, u["id"])
                         for r in rows for arm in lib.ARMS for u in (r.get("unknowns") or [])}
    check("adjudication_covers_annotations",
          expected_facts | expected_unknowns == set(keys),
          f"{len(expected_facts)} facts + {len(expected_unknowns)} unknowns")
    trace_bad = []
    cite_bad = []
    for r in table:
        q, arm = r["question_id"], r["arm"]
        answer = records[q]["arms"][arm]["generation"]["text"] or ""
        sent = _canon(r.get("answer_sentence"))
        if sent and sent[:180] not in _canon(answer):
            trace_bad.append((q, arm, r.get("fact_id") or r.get("unknown_id")))
        if "fact_id" in r and r.get("citation_supports"):
            blocks = {b["cite"]: b for b in records[q]["arms"][arm]["evidence"]}
            b = blocks.get(r.get("support_cite"))
            if not b or _canon(r.get("support_quote"))[:100] not in _canon(b.get("quote")):
                cite_bad.append((q, arm, r["fact_id"]))
    check("adjudication_sentences_traceable", not trace_bad, f"bad={trace_bad[:5]}")
    check("adjudication_citations_traceable", not cite_bad, f"bad={cite_bad[:5]}")

    # ------------------------------------------------------------------
    # 4. independent score recomputation
    # ------------------------------------------------------------------
    by_q = {q: {"question_id": q, "category": next(r["category"] for r in rows
                                                   if r["question_id"] == q), "arms": {}}
            for q in qids}
    for arm in lib.ARMS:
        for q in qids:
            fs = [r for r in facts if r["question_id"] == q and r["arm"] == arm]
            us = [r for r in unknowns if r["question_id"] == q and r["arm"] == arm]
            by_q[q]["arms"][arm] = {
                "facts_required": len(fs),
                "facts_answered": sum(1 for r in fs if r["verdict"] == "answered"),
                "facts_in_prompt": sum(1 for r in fs if r["evidence_in_prompt"]),
                "unknown_required": len(us),
                "unknown_ok": sum(1 for r in us if r["unknown_ok"]),
                "claim_absence": sum(1 for r in us if r["status"] == "claim_absence"),
                "truncated": 1 if any(r["answer_truncated"] for r in fs + us) else 0,
                "errors": {},
            }
            for r in fs:
                if r["verdict"] == "missed":
                    e = r.get("error") or "unknown"
                    by_q[q]["arms"][arm]["errors"][e] = \
                        by_q[q]["arms"][arm]["errors"].get(e, 0) + 1
    for q in qids:
        for arm in lib.ARMS:
            a = by_q[q]["arms"][arm]
            a["macro_F_ans"] = round(a["facts_answered"] / a["facts_required"], 6)
            a["macro_F_prompt"] = round(a["facts_in_prompt"] / a["facts_required"], 6)

    crosswalk = {}
    for q in qids:
        crosswalk[q] = {}
        for label in ("A", "B"):
            arm = mapping["questions"][q][label]
            a = by_q[q]["arms"][arm]
            crosswalk[q][label] = {
                "arm": arm, "facts_required": a["facts_required"],
                "facts_answered": a["facts_answered"], "unknown_ok": a["unknown_ok"],
            }
    dsrlib.write_json(os.path.join(OUT, "BLIND_CROSSWALK.json"), {
        "note": "A/B crosswalk for audit only; the review packet does not contain this file.",
        "questions": crosswalk,
    })
    xwalk_bad = [q for q in qids
                 if crosswalk[q]["A"]["facts_required"] + crosswalk[q]["B"]["facts_required"]
                 != 2 * len(next(r for r in rows if r["question_id"] == q)["facts"])
                 or crosswalk[q]["A"]["facts_answered"] + crosswalk[q]["B"]["facts_answered"]
                 != sum(1 for r in facts if r["question_id"] == q and r["verdict"] == "answered")]
    check("blind_crosswalk_consistent", not xwalk_bad, f"bad={xwalk_bad[:5]}")

    summary = {}
    for arm in lib.ARMS:
        xs = [by_q[q]["arms"][arm] for q in qids]
        req = sum(x["facts_required"] for x in xs)
        ans = sum(x["facts_answered"] for x in xs)
        summary[arm] = {
            "macro_F_ans": round(statistics.fmean(x["macro_F_ans"] for x in xs), 4),
            "micro_F_ans": round(ans / req, 4),
            "facts_answered": ans, "facts_required": req,
            "facts_in_prompt": sum(x["facts_in_prompt"] for x in xs),
            "macro_F_prompt": round(statistics.fmean(x["macro_F_prompt"] for x in xs), 4),
            "unknown_required": sum(x["unknown_required"] for x in xs),
            "unknown_ok": sum(x["unknown_ok"] for x in xs),
            "claim_absence": sum(x["claim_absence"] for x in xs),
            "truncated_answers": sum(x["truncated"] for x in xs),
            "questions_all_answered": sum(
                1 for x in xs if x["facts_answered"] == x["facts_required"]),
            "errors": {e: sum(x["errors"].get(e, 0) for x in xs)
                       for e in sorted({k for x in xs for k in x["errors"]})},
        }
    cats = {}
    for cat in sorted({by_q[q]["category"] for q in qids}):
        cats[cat] = {}
        for arm in lib.ARMS:
            xs = [by_q[q]["arms"][arm] for q in qids if by_q[q]["category"] == cat]
            cats[cat][arm] = {
                "questions": len(xs),
                "facts": sum(x["facts_required"] for x in xs),
                "macro_F_ans": round(statistics.fmean(x["macro_F_ans"] for x in xs), 4),
                "micro_F_ans": round(sum(x["facts_answered"] for x in xs)
                                     / sum(x["facts_required"] for x in xs), 4),
            }
    paired = {"improved": [], "tied": [], "regressed": []}
    for q in qids:
        a = by_q[q]["arms"]["v1"]["macro_F_ans"]
        b = by_q[q]["arms"]["v2"]["macro_F_ans"]
        (paired["improved"] if b > a else paired["regressed"] if b < a else paired["tied"]).append(q)
    delta = round(summary["v2"]["macro_F_ans"] - summary["v1"]["macro_F_ans"], 4)
    cat_delta = {c: round(cats[c]["v2"]["macro_F_ans"] - cats[c]["v1"]["macro_F_ans"], 4)
                 for c in cats}
    worst = min(cat_delta.values()) if cat_delta else 0.0
    adopt = delta >= 0.05 and worst >= -0.05

    # cross-check every per-question numerator/denominator against the stored table
    mismatch = []
    stored_q = {q["question_id"]: q for q in stored["per_question"]}
    for q in qids:
        for arm in lib.ARMS:
            got = by_q[q]["arms"][arm]
            want = stored_q[q][arm]
            for k in ("facts_required", "facts_answered", "facts_in_prompt",
                      "unknown_ok"):
                if got[k] != want[k]:
                    mismatch.append((q, arm, k, got[k], want[k]))
    check("per_question_matches_stored_table", not mismatch, f"mismatch={mismatch[:5]}")
    check("summary_matches_stored_table",
          all(abs(summary[a]["macro_F_ans"] - stored["summary"][a]["macro_F_ans"]) < 1e-9
              for a in lib.ARMS) and
          all(abs(summary[a]["micro_F_ans"] - stored["summary"][a]["micro_F_ans"]) < 1e-9
              for a in lib.ARMS),
          f"macro v1/v2 = {summary['v1']['macro_F_ans']}/{summary['v2']['macro_F_ans']}")

    payload = {
        "phase": "4b-final-en/recompute",
        "inputs": {"table": os.path.relpath(TABLE, dsrlib.ROOT).replace("\\", "/"),
                   "records": "results/phase4b/records/",
                   "mapping": os.path.relpath(MAPPING, dsrlib.ROOT).replace("\\", "/")},
        "inventory": {"questions": len(qids), "answers": 72,
                      "facts": len(facts), "unknowns": len(unknowns)},
        "summary": summary,
        "by_category": cats,
        "paired": {k: v for k, v in paired.items()},
        "paired_n": {k: len(v) for k, v in paired.items()},
        "decision": {"delta_macro_F_ans": delta, "category_deltas": cat_delta,
                     "worst_category_delta": worst,
                     "rule": "adopt v2 iff macro delta >= +0.05 and no category loses > 0.05",
                     "adopt_v2": bool(adopt),
                     "recommended_arm": "v2" if adopt else "v1",
                     "scope": "English dev, prompt_budget=2600, max_new_tokens=280"},
        "checks": checks,
        "all_checks_ok": all(c["ok"] for c in checks),
    }
    dsrlib.write_json(RECOMPUTE, payload)

    print("== inventory ==")
    print(json.dumps(payload["inventory"], indent=1))
    print("== independent scores ==")
    print(json.dumps({a: {k: summary[a][k] for k in
                          ("macro_F_ans", "micro_F_ans", "facts_answered",
                           "facts_required", "unknown_ok", "claim_absence")}
                      for a in lib.ARMS}, indent=1))
    print("== categories ==")
    print(json.dumps({c: {a: cats[c][a]["macro_F_ans"] for a in lib.ARMS} for c in cats},
                     indent=1))
    print("== paired ==", {k: len(v) for k, v in paired.items()})
    print("== decision ==")
    print(json.dumps(payload["decision"], indent=1))
    print("== checks ==")
    for c in checks:
        print(f"  {'OK ' if c['ok'] else 'BAD'} {c['check']}: {c['detail']}")
    print(f"wrote {RECOMPUTE}")

    status = 0 if payload["all_checks_ok"] else 1
    if not args.no_acceptance:
        print("\n== acceptance ==")
        status = acceptance.main() or status
    return status


if __name__ == "__main__":
    sys.exit(main())
