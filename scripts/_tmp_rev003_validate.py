#!/usr/bin/env python3
"""rev_003: independent validator for the written JSONL (reads output only)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402

BASE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BATCH = os.path.join(BASE, "data", "phase3c", "revision", "batches", "rev_003.json")
OUT = os.path.join(BASE, "data", "phase3c", "revision", "out", "rev_003.jsonl")

LABELS = {"relevant", "partially_relevant", "not_relevant", "ambiguous"}
OBJ = {"same", "different", "unclear"}
ANS = {"full", "partial", "none"}
FIELDS = ["schema", "pair_id", "query_id", "question_scope", "object_match",
          "object_evidence", "answers", "label", "rationale", "evidence", "judge"]

with open(BATCH, "r", encoding="utf-8") as fh:
    batch = json.load(fh)
cards = {}
for card in batch["cards"]:
    for cand in card["candidates"]:
        cards[cand["pair_id"]] = (card["query_id"], cand["repo"])

recs = []
with open(OUT, "r", encoding="utf-8") as fh:
    for i, line in enumerate(fh, 1):
        line = line.strip()
        if not line:
            continue
        try:
            recs.append(json.loads(line))
        except Exception as exc:
            print(f"line {i}: bad JSON: {exc}")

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
    if r.get("question_scope") not in {"plugin_specific", "open_ended"}:
        problems.append(f"{pid}: bad question_scope {r.get('question_scope')!r}")
    if r.get("object_match") not in OBJ:
        problems.append(f"{pid}: bad object_match")
    if r.get("answers") not in ANS:
        problems.append(f"{pid}: bad answers")
    if r.get("label") not in LABELS:
        problems.append(f"{pid}: bad label")
    rat = r.get("rationale") or ""
    if not (8 <= len(rat) <= 400):
        problems.append(f"{pid}: rationale length {len(rat)}")
    # label vs object/answers consistency per prompt table
    om, an, lb = r.get("object_match"), r.get("answers"), r.get("label")
    expect = {
        ("same", "full"): "relevant",
        ("same", "partial"): "partially_relevant",
        ("different", "full"): "not_relevant",
        ("different", "partial"): "not_relevant",
        ("different", "none"): "not_relevant",
    }.get((om, an))
    if expect and lb != expect:
        problems.append(f"{pid}: label {lb} inconsistent with {om}/{an} (expected {expect})")
    readme = cs.get_repo(repo, con)["readme"]
    oe = r.get("object_evidence") or ""
    if oe and oe not in readme:
        problems.append(f"{pid}: object_evidence not in README")
    if lb in ("relevant", "partially_relevant") and not r.get("evidence"):
        problems.append(f"{pid}: positive without evidence")
    if om == "different" and not oe:
        problems.append(f"{pid}: object mismatch without object_evidence")
    for ev in r.get("evidence") or []:
        for f in ("chunk_id", "heading_path", "quote"):
            if f not in ev:
                problems.append(f"{pid}: evidence missing {f}")
                continue
        q = ev.get("quote") or ""
        if not (12 <= len(q) <= 400):
            problems.append(f"{pid}: evidence quote length {len(q)}")
        if q and q not in readme:
            problems.append(f"{pid}: evidence quote not in README: {q[:40]!r}")
        ch = cs.get_chunk(ev.get("chunk_id") or "", con)
        if not ch:
            problems.append(f"{pid}: unknown chunk_id {ev.get('chunk_id')!r}")
            continue
        if ch["repo"] != repo:
            problems.append(f"{pid}: chunk belongs to {ch['repo']}")
        if ch["heading_path"] != ev.get("heading_path"):
            problems.append(f"{pid}: heading_path mismatch ({ch['heading_path']!r} vs {ev.get('heading_path')!r})")
        if q and q not in ch["text"]:
            problems.append(f"{pid}: quote not in chunk text")
con.close()

print(f"records={len(recs)} candidates={len(cards)}")
if problems:
    print("PROBLEMS:")
    for p in problems:
        print("  ", p)
    sys.exit(1)
print("ALL CHECKS PASS")
