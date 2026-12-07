#!/usr/bin/env python3
"""Phase 3D — retrieve the 164 test queries with the three frozen systems.

One run only, after the protocol freeze. The script is resumable at query
granularity so an interrupted run continues instead of restarting; a query that
is already in the cache is never re-retrieved.

Pipeline
--------
1. ``--build-cache``: BM25 and dense each produce a 100-deep repository ranking
   and a 300-deep chunk ranking for every test query. Hybrid reuses these two.
2. ``--rankings``: write the three per-query systems (top-10 output + evidence
   chunks), reusing the cache. Fusion is the frozen repository-level weighted
   RRF (k=10, w_bm25=1.5, w_dense=1.0, candidate depth 100).
3. ``--verify``: independent checks (counts, ranks, monotonic scores, hybrid
   recomputation from the saved base rankings, evidence chunk resolution).

    python scripts/phase3d_retrieve.py --build-cache
    python scripts/phase3d_retrieve.py --rankings
    python scripts/phase3d_retrieve.py --verify
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybrid_eval as he  # noqa: E402
import hybridlib  # noqa: E402

TEST = os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_test.jsonl")
DATA_DIR = os.path.join(dsrlib.DATA, "phase3d_test")
CACHE = os.path.join(DATA_DIR, "rankings_test_v1.jsonl")
RESULTS = os.path.join(dsrlib.RESULTS, "phase3d_test")
RANK_DIR = os.path.join(RESULTS, "rankings")
VALIDATION = os.path.join(RANK_DIR, "RANKING_VALIDATION.json")
SYS = ("bm25", "dense", "hybrid")


def load_queries() -> list[dict]:
    rows = list(dsrlib.read_jsonl(TEST))
    if len(rows) != 164:
        raise SystemExit(f"expected 164 test queries, got {len(rows)}")
    return rows


def build_cache(log=print) -> dict:
    dsrlib.ensure_dir(DATA_DIR)
    cfg = hybridlib.load_config()
    queries = load_queries()
    depth = cfg["retrieval"]["candidate_depth"]
    chunk_topk = cfg["retrieval"]["chunk_topk"]

    done = {}
    if os.path.isfile(CACHE):
        for r in dsrlib.read_jsonl(CACHE):
            if r.get("config_sha256") != hybridlib.config_sha256():
                raise SystemExit("cache was built with a different frozen config; refusing to mix")
            done[r["query_id"]] = r
        log(f"resume: {len(done)} queries already cached")

    todo = [q for q in queries if q["query_id"] not in done]
    if not todo:
        log("cache already complete")
        return {"queries": len(done), "retrieved": 0, "reused": True}

    retrievers = hybridlib.make_retrievers(cfg)
    bm, dn = retrievers["bm25"], retrievers["dense"]
    sha = hybridlib.config_sha256()
    t0 = time.time()
    rows = list(done.values())
    for i, q in enumerate(todo, 1):
        per = {}
        for name, ret in (("bm25", bm), ("dense", dn)):
            chunk_idx, chunk_scores, _ = ret.retrieve(q["query"], chunk_topk)
            ranked = denselib.aggregate_repos(
                ret.repo_of_chunk, ret.repo_names, ret.chunk_ids,
                chunk_idx, chunk_scores, agg=cfg["retrieval"]["aggregation"],
                topn=cfg["inputs"][name]["agg_topn"], min_score=ret.min_score)
            per[name] = {
                "repo_ranking": [
                    {"repo": r["repo"], "score": r["score"], "rank": k + 1,
                     "top_chunk_id": r["top_chunk_id"], "n_hit_chunks": r["n_hit_chunks"]}
                    for k, r in enumerate(ranked[:depth])],
                "chunk_ranking": [
                    {"chunk_id": ret.chunk_ids[int(ci)],
                     "repo": ret.repo_names[int(ret.repo_of_chunk[int(ci)])],
                     "score": round(float(sc), 6), "rank": k + 1}
                    for k, (ci, sc) in enumerate(
                        zip(chunk_idx.tolist(), chunk_scores.tolist()))],
            }
        rows.append({
            "query_id": q["query_id"], "query": q["query"],
            "task_type": q.get("task_type"), "subtype": q.get("subtype"),
            "difficulty": q.get("difficulty"), "specificity": q.get("specificity"),
            "config_sha256": sha, "retrievers": per,
        })
        if i % 10 == 0 or i == len(todo):
            # atomic checkpoint: an interruption loses at most the current query
            dsrlib.write_jsonl(CACHE, sorted(rows, key=lambda r: r["query_id"]))
            log(f"  retrieved {i}/{len(todo)} ({time.time() - t0:.1f}s)")

    dsrlib.write_jsonl(CACHE, sorted(rows, key=lambda r: r["query_id"]))
    return {"queries": len(rows), "retrieved": len(todo), "reused": False,
            "seconds": round(time.time() - t0, 1), "path": CACHE}


def load_cache() -> dict[str, dict]:
    if not os.path.isfile(CACHE):
        raise SystemExit(f"missing ranking cache {CACHE}")
    return {r["query_id"]: r for r in dsrlib.read_jsonl(CACHE)}


def build_rankings(log=print) -> dict:
    dsrlib.ensure_dir(RANK_DIR)
    cfg = hybridlib.load_config()
    sel = hybridlib.load_selection(cfg)
    cache = load_cache()
    queries = {q["query_id"]: q for q in load_queries()}
    if set(cache) != set(queries):
        raise SystemExit(f"cache/query mismatch: {len(cache)} vs {len(queries)}")

    ctx = {"config": cfg}
    specs = {
        "bm25": {"kind": "single", "name": "bm25"},
        "dense": {"kind": "single", "name": "dense"},
        "hybrid": {"kind": "hybrid", "weights": sel["weights"], "rrf_k": sel["rrf_k"]},
    }
    preds = {name: he.predictions_for_system(cache, ctx, spec)
             for name, spec in specs.items()}
    meta = he.load_chunk_meta_union(preds, cfg)
    log(f"chunk metadata: {len(meta):,}")

    counts = {}
    for name in SYS:
        rows = []
        for qid in sorted(queries):
            q = queries[qid]
            p = preds[name][qid]
            ranked = p["ranked"][:cfg["retrieval"]["final_depth"]]
            evidence = []
            repo_scores = {}
            for repo in ranked:
                if name == "hybrid":
                    prov = (p.get("provenance") or {}).get(repo, {})
                    repo_scores[repo] = {"rrf_score": prov.get("rrf_score"),
                                         "ranks": prov.get("ranks"),
                                         "contrib": prov.get("contrib"),
                                         "found_by": prov.get("found_by")}
                else:
                    row = next((x for x in cache[qid]["retrievers"][name]["repo_ranking"]
                                if x["repo"] == repo), None)
                    repo_scores[repo] = {"score": row["score"] if row else None,
                                         "rank": row["rank"] if row else None,
                                         "top_chunk_id": row["top_chunk_id"] if row else None}
                for cid in (p["repo_chunks"].get(repo) or [])[:cfg["evidence"]["budget_chunks_per_repo"]]:
                    cm = meta.get(cid) or {}
                    evidence.append({
                        "repo": repo, "chunk_id": cid,
                        "heading_path": cm.get("heading_path"),
                        "chunk_preview": (cm.get("text") or "")[:400],
                        "readme_url": cm.get("readme_url"),
                    })
            rows.append({
                "query_id": qid, "query": q.get("query"),
                "task_type": q.get("task_type"), "subtype": q.get("subtype"),
                "difficulty": q.get("difficulty"), "specificity": q.get("specificity"),
                "system": name,
                "selection": sel if name == "hybrid" else None,
                "ranked_repos": ranked,
                "ranked_full": p["ranked_full"],
                "repo_scores": repo_scores,
                "repo_provenance": p.get("provenance"),
                "repo_top_chunks": p["repo_chunks"],
                "evidence": evidence,
            })
        path = os.path.join(RANK_DIR, f"{name}_test_per_query.jsonl")
        dsrlib.write_jsonl(path, rows)
        counts[name] = {"queries": len(rows), "path": os.path.relpath(path, dsrlib.ROOT),
                        "bytes": os.path.getsize(path), "sha256": dsrlib.sha256_file(path)}
        log(f"wrote {path} ({len(rows)} rows)")

    manifest = {
        "rankings_version": "phase3d-rankings/v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "split": "test", "queries": len(queries), "systems": counts,
        "config_sha256": hybridlib.config_sha256(),
        "selection": sel,
        "cache": {"path": os.path.relpath(CACHE, dsrlib.ROOT).replace("\\", "/"),
                  "sha256": dsrlib.sha256_file(CACHE),
                  "bytes": os.path.getsize(CACHE)},
    }
    dsrlib.write_json(os.path.join(RANK_DIR, "RANKINGS_MANIFEST.json"), manifest)
    return manifest


def _independent_rrf(cache_row: dict, weights: dict, rrf_k: int,
                     candidate_depth: int, final_depth: int) -> list[str]:
    """Second, deliberately separate implementation of the frozen fusion rule."""
    fused: dict[str, dict] = {}
    for name in ("bm25", "dense"):
        w = float(weights[name])
        repo_ranking = cache_row["retrievers"][name]["repo_ranking"][:candidate_depth]
        for pos, entry in enumerate(repo_ranking, 1):
            repo = entry["repo"]
            fused.setdefault(repo, {"score": 0.0, "best": 1 << 30})
            fused[repo]["score"] += w / (rrf_k + pos)
            fused[repo]["best"] = min(fused[repo]["best"], pos)
    ordered = sorted(fused.items(), key=lambda kv: (-kv[1]["score"], kv[1]["best"], kv[0]))
    return [repo for repo, _ in ordered[:final_depth]]


def verify(log=print) -> dict:
    cfg = hybridlib.load_config()
    sel = hybridlib.load_selection(cfg)
    queries = {q["query_id"]: q for q in load_queries()}
    cache = load_cache()
    runs = {s: {r["query_id"]: r for r in dsrlib.read_jsonl(
        os.path.join(RANK_DIR, f"{s}_test_per_query.jsonl"))} for s in SYS}
    checks = []
    problems = []

    def check(name: str, ok: bool, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            problems.append({"check": name, "detail": detail})

    for s in SYS:
        check(f"{s}:queries_164", len(runs[s]) == 164, str(len(runs[s])))
        check(f"{s}:query_ids_match", set(runs[s]) == set(queries))
        bad = [qid for qid, r in runs[s].items()
               if len(r["ranked_repos"]) != 10 or len(set(r["ranked_repos"])) != 10]
        check(f"{s}:ten_unique_repos", not bad, str(bad[:5]))

    # base ranking monotonicity + cache depth
    mono_bad = []
    min_depth = {}
    for qid, row in cache.items():
        for name in ("bm25", "dense"):
            rr = row["retrievers"][name]["repo_ranking"]
            scores = [x["score"] for x in rr]
            min_depth[name] = min(min_depth.get(name, 10 ** 9), len(rr))
            # dense can surface fewer than 100 distinct repositories when the
            # top-300 chunks concentrate in fewer repos; "candidate depth 100"
            # is an upper bound, not a guarantee
            if not (cfg["retrieval"]["final_depth"] <= len(rr)
                    <= cfg["retrieval"]["candidate_depth"]):
                mono_bad.append((qid, name, "depth", len(rr)))
            if any(scores[i] < scores[i + 1] - 1e-12 for i in range(len(scores) - 1)):
                mono_bad.append((qid, name, "score_not_monotonic"))
            if [x["rank"] for x in rr] != list(range(1, len(rr) + 1)):
                mono_bad.append((qid, name, "rank_sequence"))
            cr = row["retrievers"][name]["chunk_ranking"]
            if len(cr) != cfg["retrieval"]["chunk_topk"]:
                mono_bad.append((qid, name, "chunk_depth", len(cr)))
    check("base_rankings_monotonic_and_deep", not mono_bad, str(mono_bad[:5]))

    # hybrid recomputation, independent implementation
    mism = []
    for qid in sorted(queries):
        expected = _independent_rrf(cache[qid], sel["weights"], sel["rrf_k"],
                                    cfg["retrieval"]["candidate_depth"],
                                    cfg["retrieval"]["final_depth"])
        got = runs["hybrid"][qid]["ranked_repos"]
        if expected != got:
            mism.append({"query_id": qid, "expected": expected, "got": got})
    check("hybrid_recomputed_from_base_rankings", not mism, str(mism[:2]))

    # evidence resolution against the frozen content store
    con = cs.connect()
    ev_total = ev_bad = 0
    for s in SYS:
        for qid, row in runs[s].items():
            for ev in row["evidence"]:
                ev_total += 1
                chunk = cs.get_chunk(ev["chunk_id"], con)
                if not chunk or chunk["repo"] != ev["repo"]:
                    ev_bad += 1
                    if ev_bad <= 5:
                        problems.append({"check": "evidence_chunk", "query_id": qid,
                                         "repo": ev["repo"], "chunk_id": ev["chunk_id"]})
            for repo, cids in row["repo_top_chunks"].items():
                if len(cids) > cfg["evidence"]["budget_chunks_per_repo"]:
                    ev_bad += 1
    con.close()
    check("evidence_chunks_resolve_to_their_repo", ev_bad == 0,
          f"{ev_total} evidence chunks checked, {ev_bad} bad")

    # query text untouched
    same_text = all(runs[s][qid]["query"] == queries[qid]["query"]
                    for s in SYS for qid in queries)
    check("query_text_unmodified", same_text)

    report = {
        "validation_version": "phase3d-ranking-validation/v1",
        "validated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "checks_total": len(checks),
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "all_ok": all(c["ok"] for c in checks),
        "checks": checks,
        "problems": problems,
        "counts": {s: len(runs[s]) for s in SYS},
        "min_base_repo_depth": min_depth,
        "depth_note": ("candidate_depth=100 is an upper bound; one dense query surfaced 85 "
                       "distinct repositories because its top-300 chunks concentrated there"),
        "evidence_chunks_checked": ev_total,
        "files": {
            s: {"path": os.path.relpath(os.path.join(RANK_DIR, f"{s}_test_per_query.jsonl"),
                                        dsrlib.ROOT).replace("\\", "/"),
                "sha256": dsrlib.sha256_file(os.path.join(RANK_DIR, f"{s}_test_per_query.jsonl"))}
            for s in SYS},
        "cache_sha256": dsrlib.sha256_file(CACHE),
    }
    dsrlib.write_json(VALIDATION, report)
    for c in checks:
        if not c["ok"]:
            log(f"[FAIL] {c['check']} {c['detail']}")
    log(f"{report['checks_passed']}/{report['checks_total']} checks passed")
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-cache", action="store_true")
    ap.add_argument("--rankings", action="store_true")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.build_cache:
        print(json.dumps(build_cache(), indent=2))
    if args.rankings:
        print(json.dumps(build_rankings(), indent=2))
    if args.verify:
        rep = verify()
        return 0 if rep["all_ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
