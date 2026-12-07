#!/usr/bin/env python3
"""Phase 3D — build the test candidate pool from the three frozen systems.

Pool depth is the frozen rule: discovery top-10, docQA top-5, union over the
three systems, deduplicated by (query_id, repo). The provenance view keeps who
found what at which rank; the blind view drops all of it and orders cards by a
salted hash so a judge cannot infer rank from position.

    python scripts/phase3d_pool.py --build
    python scripts/phase3d_pool.py --verify
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402

TEST = os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_test.jsonl")
RANK_DIR = os.path.join(dsrlib.RESULTS, "phase3d_test", "rankings")
CACHE = os.path.join(dsrlib.DATA, "phase3d_test", "rankings_test_v1.jsonl")
OUT_DIR = os.path.join(dsrlib.RESULTS, "phase3d_test", "pool")
INHERIT = os.path.join(dsrlib.DATA, "phase3d_test", "inheritance", "inherited_pairs.jsonl")
SALT = "phase3d-dsh-readme-test-2026-12-06"
DEPTH = {"plugin_discovery": 10, "documentation_qa": 5}
SYSTEMS = ("bm25", "dense", "hybrid")


def pair_id(qid: str, repo: str) -> str:
    return f"{qid}__{repo.replace('/', '_')}"


def shuffled_key(qid: str, repo: str) -> str:
    return hashlib.sha256(f"{qid}\x1f{repo}\x1f{SALT}".encode("utf-8")).hexdigest()


def load_rankings() -> dict:
    out = {}
    for s in SYSTEMS:
        path = os.path.join(RANK_DIR, f"{s}_test_per_query.jsonl")
        rows = list(dsrlib.read_jsonl(path))
        if len(rows) != 164:
            raise SystemExit(f"{path}: {len(rows)} rows, expected 164")
        out[s] = {r["query_id"]: r for r in rows}
    return out


def build() -> dict:
    dsrlib.ensure_dir(OUT_DIR)
    queries = {q["query_id"]: q for q in dsrlib.read_jsonl(TEST)}
    runs = load_rankings()
    inherited = {r["pair_id"]: r for r in dsrlib.read_jsonl(INHERIT)}

    pool: dict[tuple[str, str], dict] = {}
    depth_seen = Counter()
    extra_depth10 = set()

    for qid in sorted(queries):
        q = queries[qid]
        task = q["task_type"]
        depth = DEPTH.get(task, 10)
        depth_seen[f"{task}@{depth}"] += 1
        for s in SYSTEMS:
            row = runs[s][qid]
            for rank, repo in enumerate(row["ranked_repos"], 1):
                if rank > depth:
                    if (qid, repo) not in inherited:
                        extra_depth10.add((qid, repo))
                    continue
                key = (qid, repo)
                ent = pool.get(key)
                if ent is None:
                    ent = {
                        "pair_id": pair_id(qid, repo), "query_id": qid,
                        "query": q["query"], "task_type": task,
                        "subtype": q.get("subtype"), "difficulty": q.get("difficulty"),
                        "split": "test", "repo": repo,
                        "found_by": [], "ranks": {}, "scores": {},
                        "evidence_chunks": {},
                    }
                    pool[key] = ent
                if s not in ent["ranks"]:
                    ent["found_by"].append(s)
                    ent["ranks"][s] = rank
                    if s == "hybrid":
                        ent["scores"][s] = (row["repo_scores"].get(repo) or {}).get("rrf_score")
                    else:
                        ent["scores"][s] = (row["repo_scores"].get(repo) or {}).get("score")
                for ev in row["evidence"]:
                    if ev["repo"] == repo:
                        ent["evidence_chunks"].setdefault(ev["chunk_id"], ev)

    # attach the reading chunk: best-ranked chunk across the two base retrievers,
    # read from the full 300-deep chunk rankings (fusion does not add chunks)
    cache = {r["query_id"]: r for r in dsrlib.read_jsonl(CACHE)}
    con = cs.connect()
    for (qid, repo), ent in pool.items():
        best = None
        for s in ("bm25", "dense"):
            for c in cache[qid]["retrievers"][s]["chunk_ranking"]:
                if c["repo"] == repo:
                    if best is None or c["rank"] < best[0]:
                        best = (c["rank"], c["chunk_id"])
                    break
        if best is not None:
            chunk = cs.get_chunk(best[1], con)
            if chunk and chunk["repo"] == repo:
                ent["chunk_id"] = chunk["chunk_id"]
                ent["heading_path"] = chunk["heading_path"]
                ent["chunk_preview"] = (chunk["text"] or "")[:700]
                ent["readme_url"] = None
            else:
                ent["chunk_id"] = ent["heading_path"] = ent["chunk_preview"] = None
                ent["readme_url"] = None
        else:
            ent["chunk_id"] = ent["heading_path"] = ent["chunk_preview"] = None
            ent["readme_url"] = None
        ent["found_by"] = sorted(ent["found_by"])
        ent["best_rank"] = min(ent["ranks"].values())
        ent["n_systems"] = len(ent["ranks"])
        seed = set(queries[qid].get("seed_repos") or [])
        ent["is_seed"] = repo in seed
        rec = inherited.get(ent["pair_id"])
        if rec:
            ent["pool_status"] = "inherited_judgment"
            ent["inherited_label"] = rec["final_label"]
            ent["inherited_source"] = rec["final_source"]
        else:
            ent["pool_status"] = "new_to_judge"
            ent["inherited_label"] = None
            ent["inherited_source"] = None
    con.close()

    ordered = sorted(pool.values(), key=lambda e: (e["query_id"], e["best_rank"], e["repo"]))
    blind = []
    by_q = defaultdict(list)
    for e in ordered:
        by_q[e["query_id"]].append(e)
    for qid in sorted(by_q):
        for e in sorted(by_q[qid], key=lambda x: shuffled_key(qid, x["repo"])):
            blind.append({
                "card_id": shuffled_key(qid, e["repo"])[:16],
                "query_id": qid, "query": e["query"],
                "task_type": e["task_type"], "subtype": e["subtype"],
                "repo": e["repo"], "chunk_id": e["chunk_id"],
                "heading_path": e["heading_path"], "chunk_preview": e["chunk_preview"],
                "readme_url": e["readme_url"],
                "instruction": "Judge only whether this repository satisfies the question as asked.",
            })

    prov_path = os.path.join(OUT_DIR, "phase3d_pool_test_v1.jsonl")
    blind_path = os.path.join(OUT_DIR, "phase3d_pool_test_v1_blind.jsonl")
    dsrlib.write_jsonl(prov_path, ordered)
    dsrlib.write_jsonl(blind_path, blind)

    in_pool_ids = {e["pair_id"] for e in ordered}
    out_of_pool = [r for r in inherited.values()
                   if r["pair_id"] not in in_pool_ids
                   and r["final_label"] in ("relevant", "partially_relevant")]
    out_neg = [r for r in inherited.values()
               if r["pair_id"] not in in_pool_ids and r["final_label"] == "not_relevant"]
    dsrlib.write_jsonl(os.path.join(OUT_DIR, "out_of_pool_inherited.jsonl"),
                       sorted(out_of_pool + out_neg, key=lambda r: r["pair_id"]))

    new_by_task = Counter(e["task_type"] for e in ordered
                          if e["pool_status"] == "new_to_judge")
    inherited_by_task = Counter(e["task_type"] for e in ordered
                                if e["pool_status"] == "inherited_judgment")
    found_by = Counter("+".join(e["found_by"]) for e in ordered)
    manifest = {
        "pool_version": "phase3d-pool-test/v1",
        "split": "test", "queries": len(queries),
        "pooling_depth": {"rule": "plugin_discovery 10, documentation_qa 5",
                          "queries_per_task": dict(depth_seen)},
        "totals": {
            "pooled_pairs": len(ordered),
            "inherited_judgments": sum(1 for e in ordered if e["pool_status"] == "inherited_judgment"),
            "new_to_judge": sum(1 for e in ordered if e["pool_status"] == "new_to_judge"),
            "by_task_type": dict(Counter(e["task_type"] for e in ordered)),
            "new_by_task_type": dict(new_by_task),
            "inherited_by_task_type": dict(inherited_by_task),
            "by_found_by": dict(found_by),
            "distinct_repos": len({e["repo"] for e in ordered}),
            "seed_pairs": sum(1 for e in ordered if e["is_seed"]),
        },
        "depth10_superset": {
            "extra_new_pairs_if_docqa_depth_10": len(extra_depth10),
            "note": "reported only; docQA stays at depth 5 per protocol",
        },
        "inherited": {
            "total_inherited_pairs": len(inherited),
            "out_of_pool_positive": len(out_of_pool),
            "out_of_pool_negative": len(out_neg),
            "out_of_pool_positive_ids": sorted(r["pair_id"] for r in out_of_pool),
        },
        "blind_view": {
            "path": os.path.basename(blind_path),
            "hidden_fields": ["found_by", "ranks", "scores", "best_rank", "n_systems",
                              "inherited_label", "inherited_source", "is_seed", "pool_status"],
            "order": "sha256(query_id + repo + salt), per query",
            "salt": SALT,
            "salt_policy": "published with this manifest after retrieval; used only for card order",
        },
        "files": {
            os.path.basename(prov_path): {"bytes": os.path.getsize(prov_path),
                                          "sha256": dsrlib.sha256_file(prov_path)},
            os.path.basename(blind_path): {"bytes": os.path.getsize(blind_path),
                                           "sha256": dsrlib.sha256_file(blind_path)},
        },
    }
    dsrlib.write_json(os.path.join(OUT_DIR, "phase3d_pool_manifest.json"), manifest)
    return manifest


def verify() -> dict:
    prov = list(dsrlib.read_jsonl(os.path.join(OUT_DIR, "phase3d_pool_test_v1.jsonl")))
    blind = list(dsrlib.read_jsonl(os.path.join(OUT_DIR, "phase3d_pool_test_v1_blind.jsonl")))
    queries = {q["query_id"]: q for q in dsrlib.read_jsonl(TEST)}
    inherited = {r["pair_id"]: r for r in dsrlib.read_jsonl(INHERIT)}
    checks = {
        "pairs_unique": len({e["pair_id"] for e in prov}) == len(prov),
        "blind_matches_provenance": len(blind) == len(prov)
        and {e["pair_id"] for e in prov} == {pair_id(b["query_id"], b["repo"]) for b in blind},
        "all_queries_present": set(e["query_id"] for e in prov) == set(queries),
        "depths_respected": all(
            e["best_rank"] <= DEPTH.get(e["task_type"], 10) for e in prov),
        "status_explicit": all(e["pool_status"] in ("inherited_judgment", "new_to_judge")
                               for e in prov),
        "inherited_status_matches_table": all(
            (e["pair_id"] in inherited) == (e["pool_status"] == "inherited_judgment")
            for e in prov),
        "new_pairs_not_inherited": all(e["pair_id"] not in inherited for e in prov
                                       if e["pool_status"] == "new_to_judge"),
        "provenance_only_in_prov_view": all(
            "found_by" not in b and "ranks" not in b and "is_seed" not in b
            and "pool_status" not in b for b in blind),
        "evidence_chunk_present": all(e["chunk_id"] for e in prov),
    }
    manifest = json.load(open(os.path.join(OUT_DIR, "phase3d_pool_manifest.json"),
                              encoding="utf-8"))
    report = {"verified_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "checks": checks, "all_ok": all(checks.values()),
              "pooled_pairs": len(prov), "new_to_judge": manifest["totals"]["new_to_judge"],
              "inherited": manifest["totals"]["inherited_judgments"]}
    dsrlib.write_json(os.path.join(OUT_DIR, "POOL_VERIFICATION.json"), report)
    print(json.dumps(report, indent=2))
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.build:
        man = build()
        print(json.dumps(man, indent=2)[:4000])
    if args.verify:
        rep = verify()
        return 0 if rep["all_ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
