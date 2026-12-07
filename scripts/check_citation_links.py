#!/usr/bin/env python3
"""Spot-check that a citation link really opens the text it claims.

Two sources of citations can be checked:

* ``--acceptance`` re-checks every passage the four acceptance answers cited;
* ``--query-json`` re-checks the evidence returned by ``scripts/query_hybrid.py
  --json`` (the retriever-facing half of the same citation code).

For each citation this fetches ``raw.githubusercontent.com/<repo>/<rev>/<path>``,
compares the sha256 of the bytes with the frozen ``readme_sha256``, and measures
how much of the quoted passage appears verbatim in the fetched file. ``ok`` is
only ``true`` for ``pinned_commit`` citations; ``head_only`` ones are reported as
``verifiable: false`` because the URL points at a branch that can move.

    python scripts/check_citation_links.py --acceptance results/phase4a/acceptance \
        --query-json results/phase4a/query_hybrid_example.json \
        --out results/phase4a/citation_link_check.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import citationlib  # noqa: E402
import content_store  # noqa: E402
import dsrlib  # noqa: E402


def from_acceptance(path: str) -> list[tuple[str, str, str]]:
    """(repo, chunk_id, heading) for every citation the answers used."""
    out = []
    for name in sorted(os.listdir(path)):
        if not name.endswith(".json") or name in {"ACCEPTANCE.json", "RUN_INDEX.json"}:
            continue
        with open(os.path.join(path, name), "r", encoding="utf-8") as fh:
            rec = json.load(fh)
        for cite in rec.get("checks", {}).get("citations", []):
            block = next((b for b in rec["evidence"] if b["cite"] == cite["number"]), None)
            if block:
                out.append((cite["repo"], cite["chunk_id"], block["heading_path"]))
    return out


def from_query_json(path: str, limit: int) -> list[tuple[str, str, str]]:
    with open(path, "r", encoding="utf-8") as fh:
        payload = json.load(fh)
    out = []
    for res in payload.get("results", []):
        for ev in res.get("evidence", [])[:2]:
            out.append((res["repo"], ev["chunk_id"], ev.get("heading_path")))
            if len(out) >= limit:
                return out
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--acceptance", default=None)
    ap.add_argument("--query-json", default=None)
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    targets: list[tuple[str, str, str]] = []
    if args.acceptance:
        targets += from_acceptance(args.acceptance)
    if args.query_json:
        targets += from_query_json(args.query_json, args.limit)

    seen, picked = set(), []
    for repo, cid, heading in targets:
        if (repo, cid) in seen:
            continue
        seen.add((repo, cid))
        picked.append((repo, cid, heading))
    picked = picked[:args.limit]

    con = content_store.connect()
    results = []
    for repo, cid, heading in picked:
        row = content_store.get_chunk(cid, con)
        if not row:
            results.append({"repo": repo, "chunk_id": cid, "ok": False,
                            "reason": "chunk_missing_from_store"})
            continue
        readme = (content_store.get_repo(repo, con) or {}).get("readme")
        cit = citationlib.build_citation(repo, row.get("text") or "",
                                         row.get("heading_path") or heading, readme)
        res = citationlib.verify_link(cit)
        res.update(chunk_id=cid, heading_path=row.get("heading_path"),
                   quote_chars=len(cit.get("quote") or ""),
                   quote_in_frozen_readme=cit.get("quote_in_frozen_readme"))
        res.pop("frozen_readme_sha256", None)
        results.append(res)
        print(f"  {'OK ' if res.get('ok') else ('-- ' if res.get('ok') is None else 'BAD')} "
              f"{repo} {res.get('status')} sha256_match={res.get('sha256_match')} "
              f"quote_lines={res.get('quote_line_coverage')}", flush=True)

    summary = {
        "checked": len(results),
        "pinned_ok": sum(1 for r in results if r.get("ok") is True),
        "pinned_bad": sum(1 for r in results if r.get("ok") is False),
        "head_only_not_verifiable": sum(1 for r in results if r.get("verifiable") is False),
        "sha256_match": sum(1 for r in results if r.get("sha256_match")),
        "quote_present_full": sum(1 for r in results if r.get("quote_line_coverage") == 1.0),
        "missing": sum(1 for r in results if r.get("reason") == "chunk_missing_from_store"),
    }
    payload = {
        "phase": "4A",
        "what": ("each citation link is fetched as raw text at its own revision; "
                 "sha256 is compared with the frozen readme_sha256 and the quoted "
                 "passage is looked up line by line in the fetched file"),
        "summary": summary,
        "results": results,
    }
    if args.out:
        dsrlib.write_json(args.out, payload)
        print(f"wrote {args.out}")
    print(json.dumps(summary, indent=2))
    return 0 if summary["pinned_bad"] == 0 and summary["missing"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
