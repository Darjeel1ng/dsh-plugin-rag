#!/usr/bin/env python3
"""Ask the frozen Phase 3B hybrid retriever a new question.

This is the normal-query entry point: it loads the two frozen indexes, runs BM25
and the Qwen+heading dense retriever, fuses the two repository rankings with the
frozen RRF configuration, and returns ranked repositories with README evidence.

    python scripts/query_hybrid.py --query "插件崩了 web UI，想只扫描我装的插件并隔离坏掉的那个"
    python scripts/query_hybrid.py --query "..." --json
    python scripts/query_hybrid.py --query "..." --no-evidence --depth 5
    python scripts/query_hybrid.py                    # interactive loop
    python scripts/query_hybrid.py --query "..." --timings

Nothing is tuned here: weights, rrf_k and depth come from the frozen selection
file written by ``scripts/sweep_hybrid.py``.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402


def format_result(result: list[dict], chunk_meta: dict, depth: int,
                  show_evidence: bool) -> str:
    lines = []
    for ent in result[:depth]:
        ranks = ", ".join(f"{k}#{v}" for k, v in sorted(ent["ranks"].items()))
        lines.append(f"{ent['rank']:>2}. {ent['repo']}")
        lines.append(f"    rrf={ent['rrf_score']:.6f}   ranks: {ranks}")
        if show_evidence:
            for i, ev in enumerate(ent.get("evidence") or [], 1):
                cm = chunk_meta.get(ev["chunk_id"], {})
                heading = cm.get("heading_path") or "(no heading)"
                found = "+".join(ev["found_by"])
                preview = (cm.get("text") or "").replace("\n", " ")[:180]
                lines.append(f"    [{i}] {ev['chunk_id']}  via {found}  {heading}")
                lines.append(f"        {preview}…")
                cit = cm.get("citation") or {}
                if cit.get("url"):
                    lines.append(f"        {cit['status']}: {cit['url']}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", default=None, help="a single question; omit for interactive mode")
    ap.add_argument("--query-file", default=None, help="read the question from a file")
    ap.add_argument("--depth", type=int, default=10)
    ap.add_argument("--no-evidence", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", default=None, help="with --json: write the payload to this file")
    ap.add_argument("--timings", action="store_true")
    ap.add_argument("--repeats", type=int, default=1,
                    help="run the query N times and report latency statistics")
    args = ap.parse_args()

    dsrlib.load_frozen()
    t0 = time.perf_counter()
    searcher = hybridlib.HybridSearcher()
    load_s = time.perf_counter() - t0

    query = args.query
    if args.query_file:
        with open(args.query_file, "r", encoding="utf-8") as fh:
            query = fh.read().strip()
    if not query:
        print(f"hybrid ready in {load_s:.2f}s  "
              f"(weights={searcher.weights}, rrf_k={searcher.rrf_k})")
        print("type a question, or Ctrl-C / empty line to quit\n")
        while True:
            try:
                query = input("query> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not query:
                break
            top, timings = searcher.search(query, return_timings=True)
            meta = _chunk_meta(top)
            print()
            print(format_result(top, meta, args.depth, not args.no_evidence))
            print(f"\n  ({timings['total_ms']:.1f} ms)\n")
        return 0

    runs = []
    top = None
    for _ in range(max(1, args.repeats)):
        t_start = time.perf_counter()
        top, timings = searcher.search(query, return_timings=True)
        timings["search_and_fuse_ms"] = round((time.perf_counter() - t_start) * 1000, 3)
        meta = {} if args.no_evidence else _chunk_meta(top)
        timings["evidence_text_ms"] = round(
            (time.perf_counter() - t_start) * 1000 - timings["search_and_fuse_ms"], 3)
        timings["to_citable_ms"] = round((time.perf_counter() - t_start) * 1000, 3)
        timings["evidence_chunks"] = sum(len(e.get("evidence") or []) for e in top)
        runs.append(timings)

    meta = {} if args.no_evidence else _chunk_meta(top)
    if args.json:
        payload = {
            "query": query,
            "hybrid": {"weights": searcher.weights, "rrf_k": searcher.rrf_k,
                       "selection": searcher.selection},
            "results": [{
                "rank": e["rank"], "repo": e["repo"], "rrf_score": e["rrf_score"],
                "ranks": e["ranks"], "contrib": e["contrib"], "found_by": e["found_by"],
                "evidence": [{
                    "chunk_id": ev["chunk_id"],
                    "repo": e["repo"],
                    "heading_path": meta.get(ev["chunk_id"], {}).get("heading_path"),
                    "found_by": ev["found_by"], "rank_by": ev["rank_by"],
                    "score_by": ev["score_by"],
                    # preview only: Phase 4A re-reads the full text by chunk_id
                    "chunk_preview": (meta.get(ev["chunk_id"], {}).get("text") or "")[:400],
                    "readme_url": meta.get(ev["chunk_id"], {}).get("readme_url"),
                    "readme_url_raw": (meta.get(ev["chunk_id"], {}).get("citation") or {}).get("readme_url_raw"),
                    "readme_sha256": (meta.get(ev["chunk_id"], {}).get("citation") or {}).get("readme_sha256"),
                    "commit_sha": (meta.get(ev["chunk_id"], {}).get("citation") or {}).get("commit_sha"),
                    "citation_status": (meta.get(ev["chunk_id"], {}).get("citation") or {}).get("status"),
                    "heading_anchor": (meta.get(ev["chunk_id"], {}).get("citation") or {}).get("heading_anchor"),
                } for ev in (e.get("evidence") or [])],
            } for e in top[:args.depth]],
        }
        if args.timings or args.repeats > 1:
            payload["timings"] = runs
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        if args.out:
            dsrlib.ensure_dir(os.path.dirname(os.path.abspath(args.out)))
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text + "\n")
            print(f"wrote {args.out}")
        else:
            print(text)
        return 0

    print(format_result(top, meta, args.depth, not args.no_evidence))
    if args.timings or args.repeats > 1:
        t = [r["total_ms"] for r in runs]
        print(f"\nlatency over {len(t)} run(s): min={min(t):.1f} ms  "
              f"median={sorted(t)[len(t)//2]:.1f} ms  max={max(t):.1f} ms")
        print(f"  breakdown (last run): {json.dumps(runs[-1], ensure_ascii=False)}")
    print(f"\nhybrid: weights={searcher.weights} rrf_k={searcher.rrf_k} "
          f"(from {searcher.selection['source']})")
    return 0


def _chunk_meta(result: list[dict]) -> dict:
    """Fetch the cited chunk text and its citation link through the shared store.

    Phase 3B streamed the whole 239,037-chunk gzip file here (~10 s per call);
    Phase 3C resolves the same ids with a primary-key lookup so the judges and
    this entry point use one verified path.

    Phase 4A fix: ``readme_url`` used to be the literal ``None``. It is now built
    by :mod:`citationlib` from the frozen crawl manifest, which records the
    canonical GitHub URL, the README path and — for 28.8% of repos — the commit
    SHA. Pinned revisions get a commit URL; the rest are labelled ``head_only``
    rather than dressed up as a frozen link. See ``reports/PHASE4A_REPORT.md``.
    """
    import citationlib
    import content_store

    ids = {ev["chunk_id"] for ent in result for ev in (ent.get("evidence") or [])}
    if not ids:
        return {}
    rows = content_store.get_chunks(sorted(ids))
    readmes: dict[str, str] = {}
    for row in rows.values():
        repo = row.get("repo")
        if repo and repo not in readmes:
            cached = content_store.get_repo(repo)
            readmes[repo] = (cached or {}).get("readme") or ""
    out = {}
    for cid, row in rows.items():
        repo = row.get("repo")
        text = row.get("text") or ""
        heading = row.get("heading_path")
        citation = citationlib.build_citation(repo, text, heading, readmes.get(repo))
        out[cid] = {"chunk_id": cid, "repo": repo, "heading_path": heading,
                    "text": text, "readme_url": citation.get("url"),
                    "citation": citation}
    return out


if __name__ == "__main__":
    sys.exit(main())
