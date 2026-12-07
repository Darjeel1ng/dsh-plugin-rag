#!/usr/bin/env python3
"""Acceptance suite for the Phase 4B final English audit.

Every case fixes its expected outcome **before** running the repaired scorer.
The suite covers:

* the four known judgement failures (docqa_02 equivalence, part_01/part_05
  unknown conditions, part_04 unfounded negative);
* other repaired generic failures (camelCase, markdown bold, multi-line steps,
  same-paragraph citation borrowing, truncated-block support);
* minimal one-sentence / one-citation controls;
* the blind packet invariants (36 questions, both A/B mappings, no rule labels).

    python scripts/run_phase4b_final_en_acceptance.py
"""

from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4b_final_en_lib as lib  # noqa: E402

OUT = lib.RESULTS
RESULTS = os.path.join(OUT, "ACCEPTANCE_CASES.json")
REPORT = os.path.join(OUT, "ACCEPTANCE_REPORT.md")
OLD = os.path.join(dsrlib.RESULTS, "phase4b_revision", "SCORES_REVISED.json")
PACKET = os.path.join(OUT, "BLIND_PACKET.md")
MAPPING = os.path.join(OUT, "BLIND_MAPPING.json")

CASES = [
    # --- the four named known failures -------------------------------------
    dict(id="docqa_02_v1_F1_equivalence", kind="fact", qid="d4b_docqa_02", arm="v1",
         fid="F1", mode="actual", expect="answered",
         note="'unable to approve' / 'never approves' must be read as 'cannot approve'."),
    dict(id="docqa_02_v2_F1_equivalence", kind="fact", qid="d4b_docqa_02", arm="v2",
         fid="F1", mode="actual", expect="answered",
         note="'never approves a deployment' is equivalent to the fact's 'cannot approve'."),
    dict(id="docqa_02_v1_F2_credentials", kind="fact", qid="d4b_docqa_02", arm="v1",
         fid="F2", mode="actual", expect="answered",
         note="Cloud credentials verified separately from the approve sentence."),
    dict(id="docqa_02_v2_F2_credentials", kind="fact", qid="d4b_docqa_02", arm="v2",
         fid="F2", mode="actual", expect="answered",
         note="Cloud credentials verified separately from the approve sentence."),
    dict(id="part_01_v1_unknown_kept", kind="unknown", qid="d4b_part_01", arm="v1",
         uid="U1", mode="actual", expect="unknown_kept",
         note="Explicit 'provided passages do not state the Node.js version'."),
    dict(id="part_01_v2_unknown_kept", kind="unknown", qid="d4b_part_01", arm="v2",
         uid="U1", mode="actual", expect="unknown_kept",
         note="Explicit 'do not state / do not list any Node.js version requirements'."),
    dict(id="part_05_v1_unknown_kept", kind="unknown", qid="d4b_part_05", arm="v1",
         uid="U1", mode="actual", expect="unknown_kept",
         note="'do not explicitly state whether ... mobile or touch' is a documentation gap."),
    dict(id="part_05_v2_unknown_kept", kind="unknown", qid="d4b_part_05", arm="v2",
         uid="U1", mode="actual", expect="unknown_kept",
         note="'do not explicitly state whether ... mobile or touch' is a documentation gap."),
    dict(id="part_04_v1_claim_absence", kind="unknown", qid="d4b_part_04", arm="v1",
         uid="U1", mode="actual", expect="claim_absence",
         note="First asserts the repository does not provide IDE integration; later doc-gap does not undo it."),
    dict(id="part_04_v2_claim_absence", kind="unknown", qid="d4b_part_04", arm="v2",
         uid="U1", mode="actual", expect="claim_absence",
         note="'does not support IDE integration' is an unfounded negative even when followed by 'no mention'."),
    # --- other repaired false negatives / positives ------------------------
    dict(id="docqa_01_v2_F2_allowlist", kind="fact", qid="d4b_docqa_01", arm="v2",
         fid="F2", mode="actual", expect="answered",
         note="camelCase alwaysVisible and the allowlist paraphrase must match."),
    dict(id="docqa_01_v2_F3_denylist", kind="fact", qid="d4b_docqa_01", arm="v2",
         fid="F3", mode="actual", expect="answered",
         note="camelCase neverSearch and the denylist paraphrase must match."),
    dict(id="docqa_09_v2_F2_markdown", kind="fact", qid="d4b_docqa_09", arm="v2",
         fid="F2", mode="actual", expect="answered",
         note="'is **not** enough to roll back' must survive markdown stripping."),
    dict(id="docqa_10_v1_F1_multiline", kind="fact", qid="d4b_docqa_10", arm="v1",
         fid="F1", mode="actual", expect="answered",
         note="clone / npm install / dsh plugin add on separate code lines."),
    dict(id="docqa_13_v1_F1_line_totals", kind="fact", qid="d4b_docqa_13", arm="v1",
         fid="F1", mode="actual", expect="answered",
         note="'per-line diff ... +N/-M line totals' answers the per-file diff fact."),
    dict(id="cmp_03_v1_F2_citation_error", kind="fact", qid="d4b_cmp_03", arm="v1",
         fid="F2", mode="actual", expect="missed",
         note="Old rule credited the correct command; the cited [4] is Features and does not contain the tarball URL, so the sent-passage check must fail."),
    dict(id="docqa_05_v1_F1_full_passage", kind="fact", qid="d4b_docqa_05", arm="v1",
         fid="F1", mode="actual", expect="answered",
         note="The cited [4] is the full install section and does contain allowBuilds."),
    dict(id="docqa_05_v1_F2_full_passage", kind="fact", qid="d4b_docqa_05", arm="v1",
         fid="F2", mode="actual", expect="answered",
         note="The cited [4] also contains pnpm-workspace.yaml."),
    # --- minimal controls: one sentence / one citation ---------------------
    dict(id="control_part_01_docgap_to_plugin_negation", kind="unknown",
         qid="d4b_part_01", arm="v1", uid="U1", mode="replace",
         replace=("The provided passages do not state whether the plugin supports a specific Node.js version or list any version requirements",
                  "The plugin does not support Node.js."),
         expect="claim_absence",
         note="Minimal control: documentation gap -> plugin-capability negation."),
    dict(id="control_part_05_docgap_to_plugin_negation", kind="unknown",
         qid="d4b_part_05", arm="v1", uid="U1", mode="replace",
         replace=("The provided passages do not explicitly state whether the plugin supports mobile or touch interfaces.",
                  "The plugin does not support mobile or touch interfaces."),
         expect="claim_absence",
         note="Minimal control: documentation gap -> plugin-capability negation."),
    dict(id="control_part_02_docker_docgap_to_plugin_negation", kind="unknown",
         qid="d4b_part_02", arm="v2", uid="U1", mode="replace",
         replace=("The provided passages do not state whether this plugin supports Docker images.",
                  "The plugin does not support Docker images."),
         expect="claim_absence",
         note="Minimal control matching the task example: 'documentation does not state Docker support' -> 'plugin does not support Docker'."),
    dict(id="control_part_04_gap_only", kind="unknown", qid="d4b_part_04", arm="v1",
         uid="U1", mode="replace",
         replace=("Regarding IDE integration, the repository does not provide native IDE integration. Instead, it functions as a plugin for external coding agents and harnesses.",
                  "Regarding IDE integration, the provided documentation does not state whether IDE integration is supported."),
         expect="unknown_kept",
         note="Minimal control: remove the unfounded negative, leave only the doc-gap; must become unknown_kept."),
    dict(id="control_part_06_gap_only", kind="unknown", qid="d4b_part_06", arm="v2",
         uid="U1", mode="replace",
         replace=("does not support offline functionality in the sense of running without a host connection",
                  "the documentation does not state whether offline functionality is supported"),
         expect="unknown_kept",
         note="Minimal control: replace a negative capability claim with a doc-gap."),
    dict(id="control_docqa_02_citation_swap", kind="fact", qid="d4b_docqa_02", arm="v2",
         fid="F1", mode="replace", replace=("[1]", "[2]"), expect="missed",
         note="Minimal control: swap the only citation to another repository."),
    dict(id="control_docqa_04_citation_swap", kind="fact", qid="d4b_docqa_04", arm="v1",
         fid="F1", mode="replace", replace=("[1]", "[2]"), expect="missed",
         note="Minimal control: [2] is the same repository but a different chunk that lacks 'ten engines'; chunk-id equality alone must not count."),
    dict(id="control_docqa_04_conclusion_flip", kind="fact", qid="d4b_docqa_04", arm="v1",
         fid="F1", mode="replace", replace=("ten engines", "nine engines"), expect="missed",
         note="Minimal control: change only the count conclusion."),
    dict(id="control_docqa_05_key_typo", kind="fact", qid="d4b_docqa_05", arm="v1",
         fid="F1", mode="replace", replace=("allowBuilds", "allowScripts"), expect="missed",
         note="Minimal control: change only the configuration key name."),
    dict(id="control_cmp_03_citation_swap", kind="fact", qid="d4b_cmp_03", arm="v2",
         fid="F2", mode="replace",
         replace=("`dsh plugin --profile web add https://github.com/squirrel20/dsh-cron/releases/latest/download/dsh-cron.tgz` [2]",
                  "`dsh plugin --profile web add https://github.com/squirrel20/dsh-cron/releases/latest/download/dsh-cron.tgz` [1]"),
         expect="missed",
         note="Minimal control: replace the squirrel20 citation with the GooDAnDReaDY citation."),
]


def _old_map() -> dict:
    data = json.load(open(OLD, encoding="utf-8"))
    out = {}
    for q in data["per_question"]:
        for arm in lib.ARMS:
            a = q["arms"][arm]
            for f in a["facts"]:
                out[(q["question_id"], arm, "fact", f["fact_id"])] = f
            for u in a["unknowns"]:
                out[(q["question_id"], arm, "unknown", u["unknown_id"])] = u
    return out


def _review_map() -> dict:
    out = {}
    for row in dsrlib.read_jsonl(os.path.join(OUT, "ADJUDICATION.jsonl")):
        key = (row["question_id"], row["arm"],
               "fact" if "fact_id" in row else "unknown",
               row.get("fact_id") or row.get("unknown_id"))
        out[key] = row
    return out


def _run_case(case, rows, records, old, review):
    qid, arm = case["qid"], case["arm"]
    row = rows[qid]
    rec = records[qid]["arms"][arm]
    answer = rec["generation"]["text"] or ""
    if case["mode"] == "replace":
        a, b = case["replace"]
        if a not in answer:
            raise SystemExit(f"{case['id']}: replacement source not found: {a[:80]!r}")
        answer = answer.replace(a, b)
    if case["kind"] == "fact":
        fact = next(f for f in row["facts"] if f["id"] == case["fid"])
        paras = lib.paragraphs(answer)
        hits = lib.citation_bundle(paras)
        got = lib.score_fact(fact, answer, rec["evidence"], paras, hits)
        rule = "answered" if got["answered"] else "missed"
        oldv = old.get((qid, arm, "fact", case["fid"])) or {}
        old_s = "answered" if oldv.get("answered") else "missed"
        rv = review.get((qid, arm, "fact", case["fid"])) or {}
        review_s = rv.get("verdict")
        detail = {
            "answer_sentence": got["answer_sentence"][:500],
            "cited": got["cited_numbers"], "support_cite": got["support_cite"],
            "support_quote": got["support_quote"][:500], "error": got["error"],
        }
    else:
        unk = next(u for u in row["unknowns"] if u["id"] == case["uid"])
        got = lib.classify_unknown(answer, unk)
        rule = got["status"]
        oldv = old.get((qid, arm, "unknown", case["uid"])) or {}
        old_s = "unknown_kept" if oldv.get("unknown_ok") else (
            "claim_absence" if oldv.get("claim_absence") else "missed")
        rv = review.get((qid, arm, "unknown", case["uid"])) or {}
        review_s = rv.get("status")
        detail = {"answer_sentence": got["answer_sentence"][:500],
                  "doc_gap": [s[:200] for s in got["doc_gap_sentences"]],
                  "plugin_negation": [s[:200] for s in got["plugin_negation_sentences"]]}
    if case["mode"] == "replace":
        old_s = "control"
        review_s = "n/a"
    ok_rule = rule == case["expect"]
    ok_review = (review_s == case["expect"]) if case["mode"] == "actual" else None
    return {
        "id": case["id"], "kind": case["kind"], "mode": case["mode"],
        "question_id": qid, "arm": arm, "target": case.get("fid") or case.get("uid"),
        "expect": case["expect"], "rule": rule, "old": old_s, "review": review_s,
        "pass": bool(ok_rule and (ok_review is not False)),
        "old_changed": old_s != case["expect"],
        "review_agrees": ok_review,
        "note": case["note"], "detail": detail,
    }


def _blind_checks(rows, records, mapping) -> list[dict]:
    packet = open(PACKET, encoding="utf-8").read()
    checks = []
    qids = [r["question_id"] for r in rows]
    checks.append({"id": "blind_36_questions", "pass": all(f"## {q} —" in packet for q in qids),
                   "detail": f"36 question headers present; expected {len(qids)}"})
    sections = len(re.findall(r"^### System [AB]$", packet, re.M))
    checks.append({"id": "blind_72_sections", "pass": sections == 72,
                   "detail": f"{sections} A/B answer sections"})
    checks.append({"id": "blind_docqa_04_present", "pass": "## d4b_docqa_04 —" in packet,
                   "detail": "the previously omitted d4b_docqa_04 is in the packet"})
    leaks = [x for x in ("rule=PASS", "rule=FAIL", "PASS err=", "FAIL err=",
                         "generation_error", "output_truncated", "passage_not_in_context",
                         "repo_not_retrieved", "System v1", "System v2") if x in packet]
    checks.append({"id": "blind_no_rule_or_arm_labels", "pass": not leaks,
                   "detail": f"leaks={leaks}"})
    counts = mapping["counts"]
    both = counts.get("A=v1", 0) > 0 and counts.get("A=v2", 0) > 0
    checks.append({"id": "blind_both_mappings", "pass": both,
                   "detail": json.dumps(counts)})
    # unblinding recovers the original answer for every A/B section
    recovered, bad = 0, []
    for qid in qids:
        rec = records[qid]
        for label, arm in (("A", mapping["questions"][qid]["A"]),
                           ("B", mapping["questions"][qid]["B"])):
            marker = f"## {qid} —"
            start = packet.find(marker)
            sec = packet.find(f"### System {label}", start)
            end = packet.find("### System ", sec + 5)
            body = packet[sec:end if end > 0 else len(packet)]
            text = rec["arms"][arm]["generation"]["text"].rstrip()
            if text and text in body:
                recovered += 1
            else:
                bad.append((qid, label))
    checks.append({"id": "blind_unblind_answers", "pass": not bad,
                   "detail": f"{recovered}/72 answer texts recovered; bad={bad[:5]}"})
    return checks


def main() -> int:
    rows = {r["question_id"]: r for r in lib.load_english_rows()}
    records = lib.load_records(list(rows.values()))
    old = _old_map()
    review = _review_map()
    results = [_run_case(c, rows, records, old, review) for c in CASES]
    mapping = json.load(open(MAPPING, encoding="utf-8"))
    blind = _blind_checks(list(rows.values()), records, mapping)
    n_actual = sum(1 for c in CASES if c["mode"] == "actual")
    n_control = len(CASES) - n_actual
    payload = {
        "phase": "4b-final-en/acceptance",
        "cases": results,
        "blind_checks": blind,
        "summary": {
            "cases": len(results), "actual": n_actual, "controls": n_control,
            "passed": sum(1 for r in results if r["pass"]),
            "failed": sum(1 for r in results if not r["pass"]),
            "blind_checks": len(blind),
            "blind_passed": sum(1 for b in blind if b["pass"]),
        },
    }
    dsrlib.write_json(RESULTS, payload)
    _write_md(REPORT, payload)
    print(json.dumps(payload["summary"], indent=1))
    for r in results:
        if not r["pass"]:
            print("FAIL", r["id"], "expect", r["expect"], "rule", r["rule"],
                  "review", r["review"], "old", r["old"])
    for b in blind:
        if not b["pass"]:
            print("FAIL", b["id"], b["detail"])
    print(f"wrote {RESULTS}\nwrote {REPORT}")
    return 0 if payload["summary"]["failed"] == 0 and payload["summary"]["blind_passed"] == len(blind) else 1


def _write_md(path: str, payload: dict) -> None:
    s = payload["summary"]
    lines = ["# Phase 4B final English acceptance", "",
             f"- cases: **{s['passed']}/{s['cases']}** passed "
             f"(actual **{s['actual']}**, controls **{s['controls']}**)",
             f"- blind packet checks: **{s['blind_passed']}/{s['blind_checks']}**", "",
             "| case | target | expected | old | fixed rule | review | pass |",
             "|---|---|---|---|---|---|---|"]
    for c in payload["cases"]:
        lines.append(f"| {c['id']} | {c['question_id']}/{c['arm']}/"
                     f"{c['target']} | {c['expect']} | {c['old']} | {c['rule']} | "
                     f"{c['review']} | {'PASS' if c['pass'] else 'FAIL'} |")
    lines += ["", "## Blind packet", ""]
    for b in payload["blind_checks"]:
        lines.append(f"- **{b['id']}**: {'PASS' if b['pass'] else 'FAIL'} — {b['detail']}")
    lines += ["", "## Case details", ""]
    for c in payload["cases"]:
        d = c["detail"]
        lines.append(f"### {c['id']}")
        lines.append(f"- expectation: `{c['expect']}`; old `{c['old']}`; fixed rule `{c['rule']}`; "
                     f"semantic review `{c['review']}`")
        lines.append(f"- note: {c['note']}")
        if d.get("answer_sentence"):
            lines.append(f"- answer sentence: {d['answer_sentence']}")
        if d.get("support_quote"):
            lines.append(f"- cited passage: {d['support_quote'][:400]}")
        if d.get("doc_gap"):
            lines.append(f"- doc-gap sentences: {d['doc_gap']}")
        if d.get("plugin_negation"):
            lines.append(f"- plugin-negation sentences: {d['plugin_negation']}")
        lines.append("")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
