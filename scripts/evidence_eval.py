#!/usr/bin/env python3
"""Recompute evidence-level metrics from frozen rankings, with the corrected matcher.

The frozen per-query files under ``results/phase3b/`` store the ranked
repositories and, for each, the chunk ids the systems would cite. Evidence
metrics can therefore be recomputed without re-running retrieval — which is what
makes the v2-corrected and v3 comparison a like-for-like comparison: identical
rankings, identical chunk budget, only the judgment set and the matcher differ.

    python scripts/evidence_eval.py --check          # regression check vs expected
    python scripts/evidence_eval.py --runs bm25 dense hybrid_selected
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dense_metrics as dm  # noqa: E402
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402

RESULTS_DIR = hybridlib.RESULTS_DIR
RUNS = {
    "bm25": "bm25_dev_v2_per_query.jsonl",
    "dense": "dense_dev_v2_per_query.jsonl",
    "rrf_equal_k60": "rrf_equal_k60_dev_v2_per_query.jsonl",
    "rrf_equal_k10": "rrf_equal_k10_dev_v2_per_query.jsonl",
    "hybrid_selected": "hybrid_selected_dev_v2_per_query.jsonl",
}

# Frozen reference values from the Phase 3C task statement (corrected matcher).
EXPECTED_V2 = {
    "hybrid_selected": {"evidence_hit@10": 0.8187, "span_recall@10": 0.7954},
    "bm25": {"evidence_hit@10": 0.7427, "span_recall@10": 0.7252},
}


def evidence_map(split: str = "dev", path: str | None = None) -> dict[str, list[dict]]:
    """Annotated spans per query, from the v2 or v3 qrels file."""
    if path is None:
        path = hybridlib.DEV_PATH if split == "dev" else path
    out = {}
    for q in dsrlib.read_jsonl(path):
        out[q["query_id"]] = q.get("evidence") or []
    return out


def load_chunk_meta(needed: set[str], config: dict | None = None) -> dict:
    from evaluate_retrieval import load_chunk_meta as lcm

    cfg = config or hybridlib.load_config()
    path = os.path.join(dsrlib.CHUNKS, f"{cfg['inputs']['chunk_config']}.jsonl.gz")
    return lcm(path, needed)


def recompute(run_ids: list[str], ev_map: dict, require_repo_match: bool = True,
              k: int = 10) -> dict:
    rows_by_run: dict[str, list[dict]] = {}
    needed: set[str] = set()
    per_query_cache: dict[str, dict] = {}
    for run_id in run_ids:
        path = os.path.join(RESULTS_DIR, RUNS[run_id])
        rows = list(dsrlib.read_jsonl(path))
        per_query_cache[run_id] = rows
        for r in rows:
            for lst in (r.get("repo_top_chunks") or {}).values():
                needed.update(lst)

    meta = load_chunk_meta(needed)
    out = {}
    for run_id in run_ids:
        scored = []
        for r in per_query_cache[run_id]:
            spans = ev_map.get(r["query_id"], [])
            ev = dm.evidence_metrics(
                spans, r["ranked_repos"], r.get("repo_top_chunks") or {}, meta,
                k_values=(5, 10), max_chunks_per_repo=3,
                require_repo_match=require_repo_match, allow_section=False)
            scored.append({
                "query_id": r["query_id"],
                "task_type": r.get("task_type"),
                "subtype": r.get("subtype"),
                "n_spans": ev.get("n_spans", 0),
                "evidence_hit@5": ev.get("evidence_hit@5"),
                "evidence_hit@10": ev.get("evidence_hit@10"),
                "span_recall@5": ev.get("span_recall@5"),
                "span_recall@10": ev.get("span_recall@10"),
                "full_evidence@10": ev.get("full_evidence@10"),
            })
        rows_by_run[run_id] = scored
    out["per_query"] = rows_by_run
    out["summary"] = {}
    for run_id, rows in rows_by_run.items():
        annotated = [r for r in rows if r["n_spans"]]
        summary = {"n_queries": len(rows), "n_queries_with_spans": len(annotated),
                   "n_spans": sum(r["n_spans"] for r in rows)}
        for key in ("evidence_hit@5", "evidence_hit@10", "span_recall@5",
                    "span_recall@10", "full_evidence@10"):
            vals = [r[key] for r in annotated if r[key] is not None]
            summary[key] = round(sum(vals) / len(vals), 4) if vals else None
        for task in ("plugin_discovery", "documentation_qa"):
            sel = [r for r in annotated if r["task_type"] == task]
            for key in ("evidence_hit@10", "span_recall@10"):
                vals = [r[key] for r in sel if r[key] is not None]
                summary[f"{task}:{key}"] = round(sum(vals) / len(vals), 4) if vals else None
        semi = [r for r in annotated
                if r["task_type"] == "plugin_discovery" and r["subtype"] == "semantic"]
        summary["semantic:evidence_hit@10"] = (
            round(sum(r["evidence_hit@10"] for r in semi) / len(semi), 4) if semi else None)
        out["summary"][run_id] = summary
    return out


def q_beginner_009(trace: bool = True) -> dict:
    """Regression case: cross-repository text must not satisfy a span."""
    ev_map = evidence_map()
    qid = "q-beginner-009"
    spans = ev_map.get(qid, [])
    out = {"query_id": qid, "spans": [{"repo": s.get("repo"),
                                       "section": s.get("readme_section"),
                                       "text": (s.get("evidence_text") or "")[:160]}
                                      for s in spans]}
    if not trace:
        return out
    detail = {}
    for run_id in ("bm25", "hybrid_selected"):
        rows = {r["query_id"]: r for r in
                dsrlib.read_jsonl(os.path.join(RESULTS_DIR, RUNS[run_id]))}
        r = rows[qid]
        detail[run_id] = {"ranked_repos": r["ranked_repos"][:10],
                          "repo_top_chunks": r.get("repo_top_chunks") or {}}
        out[run_id] = detail[run_id]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="*", default=["bm25", "dense", "hybrid_selected"])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--regression", action="store_true")
    ap.add_argument("--out", default=os.path.join(RESULTS_DIR, "evidence_v2_corrected.json"))
    args = ap.parse_args()
    dsrlib.load_frozen()

    if args.regression:
        print(json.dumps(q_beginner_009(), indent=2, ensure_ascii=False)[:4000])
        return 0

    ev_map = evidence_map("dev")
    fixed = recompute(args.runs, ev_map, require_repo_match=True)
    legacy = recompute(args.runs, ev_map, require_repo_match=False)

    print(f"{'run':<18}{'evHit@10 fixed':>16}{'legacy':>10}{'spanR@10 fixed':>17}{'legacy':>10}")
    for run_id in args.runs:
        f = fixed["summary"][run_id]
        l = legacy["summary"][run_id]
        print(f"{run_id:<18}{f['evidence_hit@10']:>16.4f}{l['evidence_hit@10']:>10.4f}"
              f"{f['span_recall@10']:>17.4f}{l['span_recall@10']:>10.4f}")

    payload = {"evidence_eval_version": "phase3c-evidence/v1",
               "matcher": "repo identity + body-text containment (require_repo_match=True)",
               "legacy_matcher": "body-text containment across any top-k repo (Phase 3A/3B behaviour)",
               "qrels": "dsh-readme-eval/v2 dev",
               "fixed": fixed, "legacy": legacy}
    dsrlib.write_json(args.out, payload)

    if args.check:
        ok = True
        for run_id, expect in EXPECTED_V2.items():
            got = fixed["summary"][run_id]
            for key, want in expect.items():
                delta = abs(got[key] - want)
                flag = "OK " if delta <= 5e-4 else "MISMATCH"
                if delta > 5e-4:
                    ok = False
                print(f"  [{flag}] {run_id:<18} {key:<16} got {got[key]:.4f} expected {want:.4f}")
        print("regression check:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
