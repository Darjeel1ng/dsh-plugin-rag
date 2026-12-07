#!/usr/bin/env python3
"""Assemble audit batches for independent review agents.

Each batch carries everything a reviewer needs to judge one query: the query text
itself, the current labels, why each label was assigned (validator / expansion
judge reasons), the evidence, and the automated signals from audit_stats.py.

    python scripts/build_audit_inputs.py --batch-size 25

Writes data/audit/input/batch_NN.jsonl + MANIFEST.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402


def load_dir(path: str, prefix: str) -> list[dict]:
    out = []
    if not os.path.isdir(path):
        return out
    for name in sorted(os.listdir(path)):
        if name.startswith(prefix) and name.endswith(".jsonl"):
            out.extend(dsrlib.read_jsonl(os.path.join(path, name)))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-size", type=int, default=25)
    ap.add_argument("--out-dir", default=os.path.join(dsrlib.DATA, "audit", "input"))
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()
    dev = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl")))
    test = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))
    queries = dev + test

    stats_path = os.path.join(dsrlib.RESULTS, "audit_stats.json")
    with open(stats_path, "r", encoding="utf-8") as fh:
        per_query_signals = {r["query_id"]: r for r in json.load(fh)["per_query"]}
    with open(os.path.join(dsrlib.DATA, "audit", "pooling_simulation.json"), "r",
              encoding="utf-8") as fh:
        pooling = json.load(fh)

    validation = {}
    for v in load_dir(os.path.join(dsrlib.EVAL_WORK, "validate"), "verdicts_"):
        validation[v["cand_id"]] = v
    expansion = defaultdict(list)
    for v in load_dir(os.path.join(dsrlib.EVAL_WORK, "expand"), "verdicts_"):
        expansion[v["query_id"]].append(v)

    os.makedirs(args.out_dir, exist_ok=True)
    rows = []
    for q in sorted(queries, key=lambda r: r["query_id"]):
        qid = q["query_id"]
        cand_id = q["provenance"]["cand_id"]
        ev_by_repo = defaultdict(list)
        for e in q.get("evidence") or []:
            ev_by_repo[e.get("repo")].append({
                "readme_section": e.get("readme_section"),
                "evidence_text": e.get("evidence_text"),
                "source_url": e.get("source_url"),
            })
        judge_by_repo = {}
        for v in expansion.get(qid, []):
            judge_by_repo[v["repo"]] = {"label": v.get("label"), "reason": v.get("reason")}

        rel_detail = []
        for r in q["relevant_repos"]:
            origin = "seed" if r in q["seed_repos"] else "expansion"
            j = judge_by_repo.get(r, {})
            rel_detail.append({
                "repo": r,
                "origin": origin,
                "phase2_label": "relevant",
                "reason": j.get("reason") or ("seed repo supplied by the query generator"
                                              if origin == "seed" else ""),
                "evidence": ev_by_repo.get(r, []),
            })
        amb_detail = []
        for r in q.get("ambiguous_repos") or []:
            j = judge_by_repo.get(r, {})
            amb_detail.append({
                "repo": r,
                "phase2_label": "ambiguous",
                "reason": j.get("reason", ""),
                "evidence": ev_by_repo.get(r, []),
            })

        sig = per_query_signals.get(qid, {})
        rows.append({
            "query_id": qid,
            "query": q["query"],
            "split": q.get("split"),
            "task_type": q["task_type"],
            "subtype": q["subtype"],
            "difficulty": q.get("difficulty"),
            "specificity": q.get("specificity"),
            "generation_role": q.get("generation_role"),
            "seed_repos": q["seed_repos"],
            "relevant_repos": rel_detail,
            "ambiguous_repos": amb_detail,
            "validator": {
                "verdict": validation.get(cand_id, {}).get("verdict"),
                "reason": validation.get(cand_id, {}).get("reason"),
                "flags": validation.get(cand_id, {}).get("flags", []),
            },
            "auto_signals": {
                "constraints_detected": sig.get("constraints", []),
                "n_constraints": sig.get("n_constraints"),
                "n_identifiers": sig.get("n_identifiers"),
                "words": sig.get("words"),
                "seed_cjk_ratio": sig.get("seed_cjk_ratio"),
                "evidence_only_on_seed": sig.get("evidence_on_seed_only"),
                "n_relevant": sig.get("n_relevant"),
                "n_ambiguous": sig.get("n_ambiguous"),
            },
            "phase2_context": {
                "expansion_method": f"BM25 md_cap512 top-6 non-seed candidates, judged by independent agents",
                "pool_union_mean": pooling["union"]["mean_union_repos_per_query"],
            },
        })

    batches = [rows[i:i + args.batch_size] for i in range(0, len(rows), args.batch_size)]
    manifest = {"dataset_id": frozen["dataset_id"], "queries": len(rows), "batches": []}
    for i, batch in enumerate(batches, 1):
        path = os.path.join(args.out_dir, f"batch_{i:02d}.jsonl")
        n = dsrlib.write_jsonl(path, batch)
        manifest["batches"].append({"batch": i, "path": os.path.relpath(path, dsrlib.ROOT),
                                    "n": n, "sha256": dsrlib.sha256_file(path)})
        print(f"batch {i:02d}: {n} queries")
    dsrlib.write_json(os.path.join(args.out_dir, "MANIFEST.json"), manifest)
    print(f"total {len(rows)} queries in {len(batches)} batches -> {args.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
