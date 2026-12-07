#!/usr/bin/env python3
"""Build the Phase 3C dev candidate pool from BM25, the frozen dense model and the frozen hybrid.

What is produced
----------------
* ``phase3c_pool_dev_v1.jsonl``        full provenance view: which system found a
  repository, at what rank, in which of the three systems, plus the chunk used as
  the judge's reading material.
* ``phase3c_pool_dev_v1_blind.jsonl``  the judging view: identical cards, but the
  source systems and their ranks are **removed** and the per-query order is a
  salted hash, per ``reports/PHASE3_EVALUATION_PROTOCOL.md`` §4.
* ``phase3c_pool_manifest.json``       counts, the split between inheritable
  judgments and genuinely new pairs, and the fingerprints needed to reproduce it.

Pooling depth follows the existing protocol: 10 repositories for
``plugin_discovery``, 5 for ``documentation_qa``. Because all three systems emit
10 repositories, the manifest also reports how many extra new pairs a uniform
depth-10 pool would add, without building it.

    python scripts/build_phase3c_pool.py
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
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybrid_eval as he  # noqa: E402
import hybridlib  # noqa: E402
import judgments  # noqa: E402

OUT_DIR = hybridlib.RESULTS_DIR
SALT = "phase3c-dsh-readme-dev-2026-12-05"

DEPTH_BY_TASK = {"plugin_discovery": 10, "documentation_qa": 5}
DEFAULT_DEPTH = 10


def shuffled_key(qid: str, repo: str) -> str:
    return hashlib.sha256(f"{qid}\x1f{repo}\x1f{SALT}".encode("utf-8")).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=OUT_DIR)
    ap.add_argument("--salt", default=SALT)
    args = ap.parse_args()

    dsrlib.load_frozen()
    cfg = hybridlib.load_config()
    sel = hybridlib.load_selection(cfg)
    ctx = he.load_dev_context(cfg)
    cache = hybridlib.load_rankings_cache()

    system_specs = {
        "bm25": {"kind": "single", "name": "bm25"},
        "dense": {"kind": "single", "name": "dense"},
        "hybrid": {"kind": "hybrid", "weights": sel["weights"], "rrf_k": sel["rrf_k"]},
    }
    preds = {name: he.predictions_for_system(cache, ctx, spec)
             for name, spec in system_specs.items()}
    meta = he.load_chunk_meta_union(preds, cfg)

    merged = ctx["judged"]
    judged_pairs = set(merged["pairs"])
    qmap = ctx["per_query"]

    pool: dict[tuple[str, str], dict] = {}
    depth_of_task = Counter()
    depth10_extra = set()

    for qid, qctx in qmap.items():
        task = qctx["query"].get("task_type")
        depth = DEPTH_BY_TASK.get(task, DEFAULT_DEPTH)
        depth_of_task[f"{task}@{depth}"] += 1
        for name in ("bm25", "dense", "hybrid"):
            ranked = preds[name][qid]["ranked"]
            for rank, repo in enumerate(ranked, 1):
                if rank > depth:
                    continue
                key = (qid, repo)
                ent = pool.get(key)
                if ent is None:
                    ent = {
                        "pair_id": f"{qid}__{repo.replace('/', '_')}",
                        "query_id": qid,
                        "query": qctx["query"]["query"],
                        "task_type": task,
                        "subtype": qctx["query"].get("subtype"),
                        "difficulty": qctx["query"].get("difficulty"),
                        "split": "dev",
                        "repo": repo,
                        "found_by": [],
                        "ranks": {},
                    }
                    pool[key] = ent
                if name not in ent["ranks"]:
                    ent["found_by"].append(name)
                    ent["ranks"][name] = rank
            # bookkeeping for the depth-10 superset question
            for rank, repo in enumerate(ranked, 1):
                if rank > depth:
                    key = (qid, repo)
                    if key not in judged_pairs:
                        depth10_extra.add(key)

    # attach reading material + inherited label for every pooled pair
    for (qid, repo), ent in pool.items():
        ent["found_by"] = sorted(ent["found_by"])
        ent["best_rank"] = min(ent["ranks"].values())
        ent["n_systems"] = len(ent["ranks"])
        if (qid, repo) in judged_pairs:
            rec = merged["pairs"][(qid, repo)]
            ent["pool_status"] = "inherited_judgment"
            ent["inherited_label"] = rec["label"]
            ent["inherited_source"] = rec["source"]
        else:
            ent["pool_status"] = "new_to_judge"
            ent["inherited_label"] = None
            ent["inherited_source"] = None
        # pick the chunk a judge should read: the best-ranked chunk for this repo
        # across the two single retrievers (fusion does not add chunks by itself)
        best = None
        for name in ("bm25", "dense"):
            for c in cache[qid]["retrievers"][name]["chunk_ranking"]:
                if c["repo"] != repo:
                    continue
                if best is None or c["rank"] < best[0]:
                    best = (c["rank"], c["chunk_id"])
                break  # the first hit per retriever is that retriever's best chunk
        if best is not None:
            cm = meta.get(best[1], {})
            ent["chunk_id"] = best[1]
            ent["heading_path"] = cm.get("heading_path")
            ent["chunk_preview"] = (cm.get("text") or "")[:700]
            ent["readme_url"] = cm.get("readme_url")
        else:
            ent["chunk_id"] = None
            ent["heading_path"] = None
            ent["chunk_preview"] = ""
            ent["readme_url"] = None
        ent["is_seed"] = repo in set(qmap[qid]["query"].get("seed_repos") or [])

    ordered = sorted(pool.values(), key=lambda e: (e["query_id"], e["best_rank"], e["repo"]))
    provenance_rows = ordered
    blind_rows = []
    by_q = defaultdict(list)
    for e in ordered:
        by_q[e["query_id"]].append(e)
    for qid in sorted(by_q):
        for e in sorted(by_q[qid], key=lambda x: shuffled_key(qid, x["repo"])):
            blind_rows.append({
                "card_id": shuffled_key(qid, e["repo"])[:16],
                "query_id": qid,
                "query": e["query"],
                "task_type": e["task_type"],
                "subtype": e["subtype"],
                "repo": e["repo"],
                "chunk_id": e["chunk_id"],
                "heading_path": e["heading_path"],
                "chunk_preview": e["chunk_preview"],
                "readme_url": e["readme_url"],
                "judged_before": e["pool_status"] == "inherited_judgment",
                "instruction": "Judge only whether this repository satisfies the query. "
                               "Do not assume it is relevant or irrelevant.",
            })

    dsrlib.ensure_dir(args.out_dir)
    prov_path = os.path.join(args.out_dir, "phase3c_pool_dev_v1.jsonl")
    blind_path = os.path.join(args.out_dir, "phase3c_pool_dev_v1_blind.jsonl")
    dsrlib.write_jsonl(prov_path, provenance_rows)
    dsrlib.write_jsonl(blind_path, blind_rows)

    new_pairs = [e for e in provenance_rows if e["pool_status"] == "new_to_judge"]
    inherited = [e for e in provenance_rows if e["pool_status"] == "inherited_judgment"]
    task_counts = Counter(e["task_type"] for e in provenance_rows)
    new_by_task = Counter(e["task_type"] for e in new_pairs)
    found_by_dist = Counter(tuple(e["found_by"]) for e in provenance_rows)

    manifest = {
        "pool_version": "phase3c-pool-dev/v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "split": "dev",
        "queries": len(qmap),
        "systems": ["bm25", "dense (qwen3_emb_06b_hctx)", f"hybrid (rrf k={sel['rrf_k']}, "
                    f"w_bm25={sel['weights']['bm25']}, w_dense={sel['weights']['dense']})"],
        "hybrid_selection": sel,
        "config_sha256": hybridlib.config_sha256(),
        "pooling_depth": {"rule": "plugin_discovery 10, documentation_qa 5 (Phase 3 protocol §3.1)",
                          "queries_per_task": dict(depth_of_task)},
        "totals": {
            "pooled_pairs": len(provenance_rows),
            "inherited_judgments": len(inherited),
            "new_to_judge": len(new_pairs),
            "by_task_type": dict(task_counts),
            "new_by_task_type": dict(new_by_task),
            "by_found_by": {"+".join(k): v for k, v in found_by_dist.items()},
            "distinct_repos": len({e["repo"] for e in provenance_rows}),
            "seed_pairs": sum(1 for e in provenance_rows if e["is_seed"]),
        },
        "depth10_superset": {
            "extra_new_pairs_if_depth_10_everywhere": len(depth10_extra),
            "note": "not built; reported so the judging budget can be sized",
        },
        "judged_set": {
            "pairs": ctx["judged_pairs"],
            "precedence": merged["precedence"],
        },
        "blind_view": {
            "path": os.path.basename(blind_path),
            "hidden_fields": ["found_by", "ranks", "best_rank", "n_systems",
                              "inherited_label", "inherited_source"],
            "order": "sha256(query_id + repo + salt), per query",
            "salt": args.salt,
            "salt_policy": "publish after judging; needed only to reproduce the card order",
        },
        "provenance_view": {
            "path": os.path.basename(prov_path),
            "kept_fields": ["found_by", "ranks", "best_rank", "n_systems",
                            "inherited_label", "inherited_source"],
        },
        "files": {
            os.path.basename(prov_path): {"bytes": os.path.getsize(prov_path),
                                          "sha256": dsrlib.sha256_file(prov_path)},
            os.path.basename(blind_path): {"bytes": os.path.getsize(blind_path),
                                           "sha256": dsrlib.sha256_file(blind_path)},
        },
    }
    man_path = os.path.join(args.out_dir, "phase3c_pool_manifest.json")
    dsrlib.write_json(man_path, manifest)

    print(f"pooled pairs           : {len(provenance_rows)}")
    print(f"  inherited judgments  : {len(inherited)}")
    print(f"  new to judge         : {len(new_pairs)}")
    print(f"  by task type         : {dict(task_counts)}")
    print(f"  new by task type     : {dict(new_by_task)}")
    print(f"  by found_by          : {dict(manifest['totals']['by_found_by'])}")
    print(f"  extra at depth 10    : {len(depth10_extra)}")
    print(f"\nwrote {prov_path}\n      {blind_path}\n      {man_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
