#!/usr/bin/env python3
"""Lookup + validation helpers for the frozen Phase 4 test rubric.

  python scripts/phase4_test_en_support.py --chunk md_cap512-3c2caaa86c1d44b1
  python scripts/phase4_test_en_support.py --repo dsh-external/dsh-openpencil
  python scripts/phase4_test_en_support.py --grep "allowBuilds" --repo dsh-external/dsh-openpencil
  python scripts/phase4_test_en_support.py --validate            # validate the frozen rubric
  python scripts/phase4_test_en_support.py --validate path.jsonl

The validator is the mechanical half of the rubric freeze: it proves that every
support quote is a literal substring of the frozen chunk it claims, that the
chunk belongs to the stated repository, that the question inventory is exactly
164 / 93 / 71, and that every fact has an acceptance description.
"""

from __future__ import annotations

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store  # noqa: E402
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def cmd_chunk(args) -> int:
    con = content_store.connect()
    if args.chunk:
        ch = content_store.get_chunk(args.chunk, con)
        if not ch:
            print(f"chunk not found: {args.chunk}")
            return 1
        print(f"repo: {ch['repo']}")
        print(f"heading: {ch['heading_path']}")
        print(f"chunk_index: {ch['chunk_index']}  tokens: {ch['token_count']}")
        print("-" * 90)
        print(ch["text"])
        return 0
    for sec in content_store.repo_sections(args.repo, con):
        print(f"{sec['chunk_index']:>3}  {sec['chunk_id']}  tokens={sec['token_count']}  "
              f"{sec['heading_path']}")
    return 0


def cmd_grep(args) -> int:
    con = content_store.connect()
    needle = args.grep.lower()
    for sec in content_store.repo_sections(args.repo, con):
        ch = content_store.get_chunk(sec["chunk_id"], con)
        if not ch:
            continue
        text = ch["text"]
        low = text.lower()
        idx = low.find(needle)
        if idx < 0:
            continue
        lo = max(0, idx - args.before)
        hi = min(len(text), idx + len(needle) + args.after)
        print(f"--- {ch['chunk_id']}  {ch['heading_path']}")
        print(text[lo:hi].replace("\n", " "))
        print()
    return 0


def validate(rows: list[dict], eval_rows: list[dict], full: bool = True) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    con = content_store.connect()
    chunk_cache: dict[str, dict] = {}

    scope_path = os.path.join(dsrlib.DATA, "phase3d_test", "object_scope",
                              "docqa_object_scope.jsonl")
    scope = {r["query_id"]: r for r in dsrlib.read_jsonl(scope_path)} \
        if os.path.isfile(scope_path) else {}

    def chunk(cid: str):
        if cid not in chunk_cache:
            chunk_cache[cid] = content_store.get_chunk(cid, con)
        return chunk_cache[cid]

    eval_by_id = {r["query_id"]: r for r in eval_rows}
    seen = set()
    facts_total = 0
    fact_ids_total = 0
    for row in rows:
        qid = row.get("query_id")
        if qid not in eval_by_id:
            errors.append(f"unknown query_id {qid}")
            continue
        if qid in seen:
            errors.append(f"duplicate question {qid}")
        seen.add(qid)
        ev = eval_by_id[qid]
        if norm(row.get("question")) != norm(ev["query"]):
            errors.append(f"{qid}: question text differs from eval_test")
        if row.get("task_type") != ev["task_type"]:
            errors.append(f"{qid}: task_type differs")
        gold = set(ev["relevant_repos"])
        covered = set(ev["relevant_repos"]) | set(ev.get("partially_relevant_repos") or [])
        matched = set((scope.get(qid) or {}).get("matched_repos") or [])
        if ev["task_type"] == "documentation_qa":
            covered |= matched
        if set(row.get("gold_repos") or []) != gold and not (
                not gold and set(row.get("gold_repos") or []) <= covered):
            errors.append(f"{qid}: gold_repos {sorted(set(row.get('gold_repos') or []))} "
                          f"!= relevant_repos {sorted(gold)}")
        bad_accept = sorted(set(row.get("acceptable_repos") or []) - covered)
        if bad_accept:
            errors.append(f"{qid}: acceptable_repos not in relevant/partial/matched: {bad_accept}")
        facts = row.get("facts") or []
        if not facts:
            errors.append(f"{qid}: no facts")
        ids = [f.get("fact_id") for f in facts]
        if len(ids) != len(set(ids)):
            errors.append(f"{qid}: duplicate fact_id {ids}")
        facts_total += len(facts)
        acceptable = set(row.get("acceptable_repos") or [])
        disc = row.get("discovery") or {}
        cand_repos = {c.get("repo") for c in (disc.get("acceptable_candidates") or [])}
        for f in facts:
            fact_ids_total += 1
            fid = f.get("fact_id")
            for key in ("asks", "repo", "accept_note", "support", "kind"):
                if not f.get(key):
                    errors.append(f"{qid}/{fid}: missing {key}")
            if f.get("kind") not in ("fact", "recommendation", "condition"):
                errors.append(f"{qid}/{fid}: bad kind {f.get('kind')!r}")
            if not f.get("needles"):
                warnings.append(f"{qid}/{fid}: empty needles")
            supports = f.get("support") or []
            if not supports:
                errors.append(f"{qid}/{fid}: no support")
            for s in supports:
                cid, quote = s.get("chunk_id"), s.get("quote")
                ch = chunk(cid)
                if not ch:
                    errors.append(f"{qid}/{fid}: chunk {cid} not in content store")
                    continue
                if ch["repo"] != s.get("repo"):
                    errors.append(f"{qid}/{fid}: support.repo {s.get('repo')} != chunk repo "
                                  f"{ch['repo']} for {cid}")
                f_repo = f.get("repo")
                if f_repo == "any_acceptable":
                    if ch["repo"] not in acceptable and ch["repo"] not in cand_repos:
                        errors.append(f"{qid}/{fid}: support repo {ch['repo']} is neither "
                                      f"acceptable nor a listed candidate")
                elif ch["repo"] != f_repo:
                    errors.append(f"{qid}/{fid}: chunk {cid} belongs to {ch['repo']}, "
                                  f"fact says {f_repo}")
                if not quote or norm(quote) not in norm(ch["text"]):
                    errors.append(f"{qid}/{fid}: quote not a literal substring of {cid}: "
                                  f"{(quote or '')[:80]!r}")
        for u in row.get("unknowns") or []:
            if not u.get("unknown_id") or not u.get("asks"):
                errors.append(f"{qid}: incomplete unknown {u}")
        disc = row.get("discovery")
        if ev["task_type"] == "plugin_discovery" and disc:
            acceptable = disc.get("acceptable_candidates") or []
            if not acceptable:
                errors.append(f"{qid}: discovery without acceptable candidates")
            for c in acceptable:
                cid = c.get("chunk_id")
                ch = chunk(cid)
                if not ch:
                    errors.append(f"{qid}: candidate chunk {cid} not found")
                    continue
                if ch["repo"] != c.get("repo"):
                    errors.append(f"{qid}: candidate {c.get('repo')} chunk belongs to {ch['repo']}")
                if not c.get("quote") or norm(c["quote"]) not in norm(ch["text"]):
                    errors.append(f"{qid}: candidate quote not in {cid}")
        if ev["task_type"] == "documentation_qa":
            if not row.get("acceptable_repos"):
                errors.append(f"{qid}: docqa without acceptable_repos")

    expected = {r["query_id"] for r in eval_rows}
    missing = sorted(expected - seen)
    if missing and full:
        errors.append(f"missing questions: {missing[:10]} ({len(missing)})")
    extra = sorted(seen - expected)
    if extra:
        errors.append(f"extra questions: {extra[:10]}")
    by_type = {}
    for r in rows:
        by_type[r.get("task_type")] = by_type.get(r.get("task_type"), 0) + 1
    if full:
        if by_type.get("plugin_discovery") != L.EXPECTED_COUNTS["plugin_discovery"]:
            errors.append(f"discovery count {by_type.get('plugin_discovery')}")
        if by_type.get("documentation_qa") != L.EXPECTED_COUNTS["documentation_qa"]:
            errors.append(f"docqa count {by_type.get('documentation_qa')}")

    return {"questions": len(rows), "by_task_type": by_type, "facts": facts_total,
            "fact_records": fact_ids_total, "errors": errors, "warnings": warnings,
            "ok": not errors}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunk", default=None)
    ap.add_argument("--repo", default=None)
    ap.add_argument("--grep", default=None)
    ap.add_argument("--before", type=int, default=200)
    ap.add_argument("--after", type=int, default=400)
    ap.add_argument("--validate", nargs="?", const=L.RUBRIC_PATH, default=None)
    ap.add_argument("--one", action="store_true", help="validate a partial file (rubric drafts)")
    args = ap.parse_args()
    if args.validate:
        rows = read_any(args.validate)
        report = validate(rows, L.load_eval_rows(), full=not args.one)
        print(json_dumps({"file": args.validate, **report}))
        return 0 if report["ok"] else 1
    if args.grep:
        return cmd_grep(args)
    if args.chunk or args.repo:
        return cmd_chunk(args)
    ap.print_help()
    return 1


def json_dumps(obj) -> str:
    import json

    return json.dumps(obj, ensure_ascii=False, indent=1)


def read_any(path: str) -> list[dict]:
    """Read a JSONL file, a JSON array, or a single JSON object."""
    import json

    text = open(path, "r", encoding="utf-8").read().strip()
    if not text:
        return []
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return list(dsrlib.read_jsonl(path))
    if isinstance(payload, dict):
        return [payload]
    return list(payload)


if __name__ == "__main__":
    sys.exit(main())
