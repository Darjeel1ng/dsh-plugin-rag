#!/usr/bin/env python3
"""Independent validation of the open-ended control output."""
import json
import os
import re
import sys

BASE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(BASE, "scripts"))
import content_store as cs  # noqa: E402

BATCH = os.path.join(BASE, "data", "phase3c", "revision", "control", "open_ended.json")
OUT = os.path.join(BASE, "data", "phase3c", "revision", "control", "out", "open_ended.jsonl")
WS = re.compile(r"\s+")
LABELS = {"relevant", "partially_relevant", "not_relevant", "ambiguous"}
OBJ = {"same", "different", "unclear"}
ANS = {"full", "partial", "none"}
FIELDS = ["schema", "pair_id", "query_id", "question_scope", "object_match",
          "object_evidence", "answers", "label", "rationale", "evidence", "judge"]

with open(BATCH, encoding="utf-8") as fh:
    batch = json.load(fh)
cards = {}
for card in batch["cards"]:
    for cand in card["candidates"]:
        cards[cand["pair_id"]] = (card["query_id"], cand["repo"])

recs = []
with open(OUT, encoding="utf-8") as fh:
    for i, line in enumerate(fh, 1):
        line = line.strip()
        if not line:
            continue
        try:
            recs.append(json.loads(line))
        except Exception as exc:
            print(f"line {i}: bad JSON: {exc}")
            sys.exit(1)

problems = []
if len(recs) != batch["n_pairs"]:
    problems.append(f"record count {len(recs)} != n_pairs {batch['n_pairs']}")
pids = [r.get("pair_id") for r in recs]
if len(pids) != len(set(pids)):
    problems.append("duplicate pair_id")
missing = set(cards) - set(pids)
extra = set(pids) - set(cards)
if missing:
    problems.append(f"missing pair_ids: {sorted(missing)}")
if extra:
    problems.append(f"unknown pair_ids: {sorted(extra)}")

con = cs.connect()
pos_by_q = {}
for r in recs:
    pid = r.get("pair_id")
    if pid not in cards:
        continue
    qid, repo = cards[pid]
    for f in FIELDS:
        if f not in r:
            problems.append(f"{pid}: missing field {f}")
    if r.get("schema") != "phase3c1-review/v1":
        problems.append(f"{pid}: bad schema {r.get('schema')!r}")
    if r.get("query_id") != qid:
        problems.append(f"{pid}: query_id mismatch")
    if r.get("question_scope") != "open_ended":
        problems.append(f"{pid}: bad question_scope {r.get('question_scope')!r}")
    if r.get("object_match") not in OBJ:
        problems.append(f"{pid}: bad object_match")
    if r.get("answers") not in ANS:
        problems.append(f"{pid}: bad answers")
    if r.get("label") not in LABELS:
        problems.append(f"{pid}: bad label")
    if not (8 <= len(r.get("rationale") or "") <= 400):
        problems.append(f"{pid}: rationale length {len(r.get('rationale') or '')}")
    readme = (cs.get_repo(repo, con) or {}).get("readme") or ""
    oe = r.get("object_evidence") or ""
    if not oe:
        problems.append(f"{pid}: empty object_evidence")
    elif WS.sub(" ", oe) not in WS.sub(" ", readme):
        problems.append(f"{pid}: object_evidence not in README (normalized)")
    label = r.get("label")
    if label in ("relevant", "partially_relevant") and not r.get("evidence"):
        problems.append(f"{pid}: positive without evidence")
    if label == "relevant" and r.get("answers") != "full":
        problems.append(f"{pid}: relevant with answers={r.get('answers')}")
    if label == "partially_relevant" and r.get("answers") != "partial":
        problems.append(f"{pid}: partial with answers={r.get('answers')}")
    if label == "not_relevant" and r.get("object_match") != "different":
        problems.append(f"{pid}: negative with object_match={r.get('object_match')}")
    for ev in r.get("evidence") or []:
        for f in ("chunk_id", "heading_path", "quote"):
            if f not in ev:
                problems.append(f"{pid}: evidence missing {f}")
                continue
        q = ev.get("quote") or ""
        if not (12 <= len(q) <= 400):
            problems.append(f"{pid}: quote length {len(q)}")
        if q not in readme:
            problems.append(f"{pid}: quote not an exact README substring: {q[:50]!r}")
        ch = cs.get_chunk(ev.get("chunk_id") or "", con)
        if not ch:
            problems.append(f"{pid}: unknown chunk_id {ev.get('chunk_id')!r}")
            continue
        if ch["repo"] != repo:
            problems.append(f"{pid}: chunk belongs to {ch['repo']}")
        if ch["heading_path"] != ev.get("heading_path"):
            problems.append(f"{pid}: heading mismatch {ch['heading_path']!r} vs {ev.get('heading_path')!r}")
        if q and q not in ch["text"]:
            problems.append(f"{pid}: quote not in chunk text")
    if label in ("relevant", "partially_relevant"):
        pos_by_q[qid] = pos_by_q.get(qid, 0) + 1
con.close()

print(f"records={len(recs)} candidates={len(cards)}")
for qid in dict.fromkeys(c[0] for c in cards.values()):
    tot = sum(1 for c in cards.values() if c[0] == qid)
    print(f"{qid}: positive={pos_by_q.get(qid, 0)}/{tot}")
kept = sum(1 for qid in dict.fromkeys(c[0] for c in cards.values()) if pos_by_q.get(qid, 0) >= 2)
print(f"CONTROL: {kept}/3 questions kept >=2 positives")
if problems:
    print("PROBLEMS:")
    for p in problems:
        print("  ", p)
    sys.exit(1)
print("ALL CHECKS PASS")
