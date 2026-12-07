#!/usr/bin/env python3
"""Prepare the per-question adjudication packets and the mechanical fact table.

This stage runs *after* generation and *before* semantic review. It never
changes a record. For every rubric fact it computes the objective half of the
judgement:

* ``support_in_prompt`` / ``prompt_cite`` — is the gold support quote actually
  inside one of the numbered passages that were sent to the model?
* ``repo_rank`` — where the fact's repository ranked in the frozen retrieval
  (``None`` means never retrieved);
* ``candidate_units`` — the answer units (a line, bullet or sentence, with the
  citation numbers attached to it) most likely to express the fact, ranked by
  the rubric's needles.

It writes one readable packet per question under ``review_packets/`` and the
mechanical table to ``MECHANICAL.jsonl``. Reviewers only decide ``expressed``
(with the verbatim answer unit), ``citation_supports`` (with a verbatim excerpt
from the passage that was actually cited) and the unknown-condition state.

    python scripts/phase4_test_en_adjudicate_prepare.py
    python scripts/phase4_test_en_adjudicate_prepare.py --print q-beginner-004
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402
import raglib  # noqa: E402

PACKET_DIR = os.path.join(L.OUT_DIR, "review_packets")
MECH_PATH = os.path.join(L.OUT_DIR, "MECHANICAL.jsonl")
PLAN_PATH = os.path.join(L.OUT_DIR, "rubric_batches.json")


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def units(answer: str) -> list[dict]:
    """Answer units that keep a bullet/numbered line together with its citations."""
    out = []
    for line in (answer or "").split("\n"):
        line = line.strip()
        if not line:
            continue
        bullet = re.match(r"^([-*+]|\d+[.)])\s+", line)
        body = line[bullet.end():] if bullet else line
        pieces = [body] if len(body) < 120 else re.split(r"(?<=[.!?])\s+(?=[A-Z0-9`\"(])", body)
        for piece in pieces:
            piece = piece.strip()
            if piece:
                nums = sorted({n for m in raglib.parse_citations(piece)
                               for n in m["numbers"]})
                out.append({"text": piece, "citations": nums})
    return out


def needle_hit(text_low: str, needle: str) -> bool:
    n = needle.lower().strip()
    if not n:
        return False
    if n in text_low:
        return True
    toks = [t for t in re.split(r"[\s/]+", n) if t]
    if len(toks) > 1 and all(t in text_low for t in toks):
        return True
    if n.endswith("s") and n[:-1] in text_low:
        return True
    if not n.endswith("s") and (n + "s") in text_low:
        return True
    return False


def score_unit(unit: dict, needles: list[str], fact: dict) -> float:
    low = unit["text"].lower()
    hits = sum(1 for n in needles if needle_hit(low, n))
    score = hits / max(1, len(needles))
    if unit["citations"]:
        score += 0.15
    repo = fact.get("repo")
    if repo and repo != "any_acceptable" and repo.split("/")[-1].lower() in low:
        score += 0.2
    return round(score, 3)


def block_text(rec: dict, cite: int) -> dict | None:
    for b in rec.get("evidence") or []:
        if b["cite"] == cite:
            return b
    return None


def fact_mechanical(fact: dict, rec: dict, acceptable: set[str] | None = None) -> dict:
    blocks = rec.get("evidence") or []
    support_cites = []
    for s in fact.get("support") or []:
        q = norm(s.get("quote"))
        if not q:
            continue
        for b in blocks:
            if norm(q) in norm(b.get("quote")):
                if b["cite"] not in support_cites:
                    support_cites.append(b["cite"])
    ranks = {e["repo"]: e["rank"] for e in rec.get("retrieval", {}).get("repos") or []}
    if fact.get("repo") == "any_acceptable":
        cand = sorted((ranks[r], r) for r in (acceptable or set()) if r in ranks)
        repo_rank = cand[0][0] if cand else None
        repo_rank_detail = {r: ranks.get(r) for r in sorted(acceptable or set())}
    else:
        repo_rank = ranks.get(fact.get("repo"))
        repo_rank_detail = {fact.get("repo"): repo_rank}
    us = units(rec.get("answer") or "")
    scored = sorted(((score_unit(u, fact.get("needles") or [], fact), i)
                     for i, u in enumerate(us)), reverse=True)
    top = []
    for score, i in scored[:3]:
        u = us[i]
        top.append({"unit": u["text"], "citations": u["citations"], "score": score})
    return {
        "query_id": rec["question_id"],
        "fact_id": fact["fact_id"],
        "kind": fact.get("kind"),
        "asks": fact.get("asks"),
        "repo": fact.get("repo"),
        "repo_rank": repo_rank,
        "repo_rank_detail": repo_rank_detail,
        "support_in_prompt": bool(support_cites),
        "prompt_cites": support_cites,
        "answer_truncated": (rec.get("generation") or {}).get("finish_reason") == "length",
        "answer_units": len(us),
        "candidates": top,
    }


def fact_block(fact: dict, mech: dict, rec: dict, acceptable: set[str]) -> str:
    lines = []
    kind = fact.get("kind")
    lines.append(f"### {fact['fact_id']} ({kind}) — {fact['asks']}")
    if fact.get("repo") == "any_acceptable":
        detail = mech.get("repo_rank_detail") or {}
        best = min((r for r in detail.values() if r), default=None)
        lines.append(f"- gold repo: any acceptable candidate (best retrieval rank: "
                     f"{'not retrieved' if best is None else best})")
        lines.append(f"  candidate ranks: {detail}")
    else:
        lines.append(f"- gold repo: `{fact.get('repo')}`  (retrieval rank: "
                     f"{'not retrieved' if mech['repo_rank'] is None else mech['repo_rank']})")
    for s in fact.get("support") or []:
        lines.append(f"- gold support [{s.get('repo')} / {s.get('chunk_id')}]: "
                     f"\"{s.get('quote')}\"")
    lines.append(f"- gold support actually in the prompt: **{mech['support_in_prompt']}**"
                 + (f" (block(s) {mech['prompt_cites']})" if mech["prompt_cites"] else ""))
    lines.append(f"- accept: {fact.get('accept_note')}")
    if fact.get("depends_on"):
        lines.append(f"- depends_on: {fact['depends_on']}")
    lines.append("- likely answer units:")
    if not mech["candidates"] or mech["candidates"][0]["score"] <= 0:
        lines.append("  (none matched the needles)")
    for c in mech["candidates"]:
        if c["score"] <= 0:
            continue
        lines.append(f"  - score {c['score']} cites {c['citations']}: \"{c['unit'][:400]}\"")
    return "\n".join(lines)


def question_packet(row: dict, rubric: dict, mech_by_fact: dict) -> str:
    rec = row
    qid = rec["question_id"]
    acceptable = set(rubric.get("acceptable_repos") or [])
    lines = [f"# {qid}  ({rubric.get('task_type')}/{rubric.get('subtype')})", "",
             f"**Question**: {rubric['question']}", "",
             f"- answer truncated at 280 tokens: **{rec.get('generation', {}).get('finish_reason') == 'length'}**",
             f"- prompt tokens: {rec.get('prompt', {}).get('tokens')}, "
             f"completion tokens: {rec.get('generation', {}).get('completion_tokens')}",
             f"- gold repos: {rubric.get('gold_repos')}",
             f"- acceptable repos: {rubric.get('acceptable_repos')}", ""]
    lines += ["## Answer", "```text", rec.get("answer") or "(empty)", "```", ""]
    lines += ["## Passages sent to the model", ""]
    cited = set()
    for b in rec.get("evidence") or []:
        cited.update()
    # which blocks are cited anywhere in the answer
    for b in rec.get("evidence") or []:
        lines.append(f"- [{b['cite']}] `{b['repo']}` — {b['heading_path']}"
                     f"  (quote {len(b['quote'])} chars, truncated={b['truncated']})")
    lines += ["", "## Full text of the passages that matter", ""]
    want = set()
    for f in rubric.get("facts") or []:
        m = mech_by_fact.get((qid, f["fact_id"])) or {}
        want.update(m.get("prompt_cites") or [])
    for u in units(rec.get("answer") or ""):
        want.update(n for n in u["citations"] if 1 <= n <= len(rec.get("evidence") or []))
    if not want:
        want.update(b["cite"] for b in rec.get("evidence") or [])
    for n in sorted(want):
        b = block_text(rec, n)
        if not b:
            continue
        lines += [f"### [{n}] {b['repo']} — {b['heading_path']}",
                  "```text", b["quote"], "```", ""]
    lines += ["## Facts to adjudicate", ""]
    for f in rubric.get("facts") or []:
        m = mech_by_fact.get((qid, f["fact_id"])) or {}
        lines.append(fact_block(f, m, rec, acceptable))
        lines.append("")
    if rubric.get("unknowns"):
        lines += ["## Unknown conditions", ""]
        for u in rubric["unknowns"]:
            lines.append(f"- {u['unknown_id']}: expected `{u['expected']}` — {u['asks']} "
                         f"({u.get('note') or ''})")
        lines.append("")
    if rec.get("checks"):
        chk = rec["checks"]
        lines += ["## Automatic flags (not verdicts)", "",
                  f"- invalid citation numbers: {chk.get('invalid_numbers')}",
                  f"- cross-repository attribution conflicts: "
                  f"{len(chk.get('attribution_conflicts') or [])}",
                  f"- identifiers not present in the cited passage: "
                  f"{len(chk.get('unverified_identifiers') or [])}",
                  f"- uncited claims: {len(chk.get('uncited_claims') or [])} / "
                  f"{chk.get('n_sentences')} sentences"]
        for c in (chk.get("attribution_conflicts") or [])[:3]:
            lines.append(f"  - attribution: \"{c['sentence'][:200]}\" cites {c['cited_repos']}, "
                         f"names {c['named_repos']}")
        for c in (chk.get("unverified_identifiers") or [])[:3]:
            lines.append(f"  - unverified identifiers {c['identifiers']} in "
                         f"\"{c['sentence'][:200]}\"")
        for c in (chk.get("uncited_claims") or [])[:3]:
            lines.append(f"  - uncited claim: \"{c[:200]}\"")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", dest="print_qid", default=None)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    rubric_rows = L.load_rubric()
    rubric = {r["query_id"]: r for r in rubric_rows}
    recs = {}
    for r in rubric_rows:
        path = os.path.join(L.RECORD_DIR, f"{r['query_id']}.json")
        if not os.path.isfile(path):
            continue
        recs[r["query_id"]] = json.load(open(path, "r", encoding="utf-8"))

    mech_rows = []
    mech_by_fact = {}
    for qid, rub in rubric.items():
        rec = recs.get(qid)
        if not rec:
            continue
        for fact in rub.get("facts") or []:
            m = fact_mechanical(fact, rec)
            mech_rows.append(m)
            mech_by_fact[(qid, fact["fact_id"])] = m

    if args.print_qid:
        qid = args.print_qid
        if qid not in recs:
            raise SystemExit(f"no record for {qid}")
        print(question_packet(recs[qid], rubric[qid], mech_by_fact))
        return 0

    dsrlib.ensure_dir(PACKET_DIR)
    plan = json.load(open(PLAN_PATH, "r", encoding="utf-8"))
    written = 0
    for b in plan:
        for qid in b["query_ids"]:
            if qid not in recs:
                continue
            path = os.path.join(PACKET_DIR, f"{qid}.md")
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(question_packet(recs[qid], rubric[qid], mech_by_fact))
            written += 1
    dsrlib.write_jsonl(MECH_PATH, mech_rows)
    print(json.dumps({"packets": written, "facts_mechanical": len(mech_rows),
                      "records": len(recs)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
