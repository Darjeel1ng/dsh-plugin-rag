#!/usr/bin/env python3
"""Temporary validator for batch_068 judgments (not part of the pipeline)."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import content_store  # noqa: E402

BATCH = os.path.join(ROOT, "data", "phase3c", "batches", "batch_068.json")
OUT = os.path.join(ROOT, "data", "phase3c", "out", "batch_068.jsonl")
LABELS = {"relevant", "partially_relevant", "not_relevant", "ambiguous"}
STATUSES = {"satisfied", "missing", "unconfirmed"}
WS = re.compile(r"\s+")


def norm(s):
    return WS.sub(" ", s).strip()


def main():
    batch = json.load(open(BATCH, encoding="utf-8"))
    cards = batch["cards"]
    by_pair = {c["pair_id"]: c for c in cards}
    lines = [l for l in open(OUT, encoding="utf-8").read().splitlines() if l.strip()]
    problems = []
    if len(lines) != len(cards):
        problems.append(f"record count {len(lines)} != cards {len(cards)}")
    records = []
    for i, line in enumerate(lines):
        try:
            records.append(json.loads(line))
        except Exception as exc:
            problems.append(f"line {i+1}: invalid JSON: {exc}")
    seen = set()
    counts = {k: 0 for k in LABELS}
    con = content_store.connect()
    for i, r in enumerate(records):
        tag = f"record {i+1} ({r.get('pair_id')})"
        pid = r.get("pair_id")
        if pid not in by_pair:
            problems.append(f"{tag}: unknown pair_id")
            continue
        if pid in seen:
            problems.append(f"{tag}: duplicate pair_id")
        seen.add(pid)
        card = by_pair[pid]
        repo = card["repo"]
        if r.get("schema") != "phase3c-judgment/v1":
            problems.append(f"{tag}: bad schema {r.get('schema')!r}")
        label = r.get("label")
        if label not in LABELS:
            problems.append(f"{tag}: bad label {label!r}")
            continue
        counts[label] += 1
        rationale = r.get("rationale") or ""
        if not (8 <= len(rationale) <= 400):
            problems.append(f"{tag}: rationale length {len(rationale)}")
        if r.get("context_used") not in ("excerpt", "full_readme"):
            problems.append(f"{tag}: bad context_used {r.get('context_used')!r}")
        if not r.get("judge"):
            problems.append(f"{tag}: missing judge")
        cons = r.get("constraints")
        if not isinstance(cons, list):
            problems.append(f"{tag}: constraints not a list")
        else:
            for j, item in enumerate(cons):
                if set(item) != {"constraint", "status", "note"}:
                    problems.append(f"{tag}: constraint {j} keys {sorted(item)}")
                if item.get("status") not in STATUSES:
                    problems.append(f"{tag}: constraint {j} bad status {item.get('status')!r}")
        ev = r.get("evidence")
        if not isinstance(ev, list):
            problems.append(f"{tag}: evidence not a list")
            ev = []
        if label in ("relevant", "partially_relevant"):
            if not any((x.get("quote") or "").strip() for x in ev):
                problems.append(f"{tag}: {label} with no quote")
        readme = content_store.get_repo(repo, con)["readme"] or ""
        nreadme = norm(readme)
        for j, item in enumerate(ev):
            q = item.get("quote") or ""
            if not (12 <= len(q) <= 400):
                problems.append(f"{tag}: evidence {j} quote length {len(q)}")
            if norm(q) not in nreadme:
                problems.append(f"{tag}: evidence {j} quote not in README: {q[:80]!r}")
            ch = content_store.get_chunk(item.get("chunk_id"), con)
            if not ch:
                problems.append(f"{tag}: evidence {j} missing chunk {item.get('chunk_id')!r}")
            else:
                if ch["repo"] != repo:
                    problems.append(f"{tag}: evidence {j} chunk repo {ch['repo']} != {repo}")
                if item.get("heading_path") != ch["heading_path"]:
                    problems.append(f"{tag}: evidence {j} heading {item.get('heading_path')!r} != {ch['heading_path']!r}")
                if norm(q) not in norm(ch["text"]):
                    problems.append(f"{tag}: evidence {j} quote not in cited chunk")
    con.close()
    print(f"records={len(records)} unique_pair_ids={len(seen)} expected={len(cards)}")
    print("labels: " + " ".join(f"{k}={counts[k]}" for k in ("relevant", "partially_relevant", "not_relevant", "ambiguous")))
    if problems:
        print(f"PROBLEMS ({len(problems)}):")
        for p in problems:
            print(" -", p)
        return 1
    print("OK: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
