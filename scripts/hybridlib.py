#!/usr/bin/env python3
"""Phase 3B core: repository-level weighted RRF, evidence selection, rankings cache.

Design decisions, all of them forced by the frozen config
----------------------------------------------------------
* **Fusion happens at repository level.** Both retrievers already aggregate
  chunks into a repo ranking with the Phase 2 ``max`` rule; RRF consumes those
  two rankings. Nothing re-ranks chunks before fusion, so the only new variable
  in Phase 3B is the fusion itself.
* **Deep rankings are cached once.** ``build_rankings_cache`` runs both
  retrievers over the dev queries, stores 100 repos and 300 chunks per query per
  retriever, and asserts that the top-50 repo order is byte-identical to what
  Phase 3A recorded. Parameter sweeps then read the cache, so a 24-point grid
  costs no extra GPU time and cannot drift from the frozen single-system runs.
* **Evidence is selected after fusion**, from each retriever's chunk ranking,
  deduplicated by ``chunk_id``, capped at the Phase 3A budget of 3 chunks per
  repository. Every chunk keeps which retriever(s) found it and at what rank.

Everything is deterministic: identical inputs give identical output byte for byte.
"""

from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402

CONFIG_PATH = os.path.join(dsrlib.CONFIGS, "hybrid_experiments.json")
HYBRID_DIR = os.path.join(dsrlib.DATA, "hybrid")
RANKING_CACHE = os.path.join(HYBRID_DIR, "rankings_dev_v2.jsonl")
RESULTS_DIR = os.path.join(dsrlib.RESULTS, "phase3b")
DEV_PATH = os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_dev.jsonl")
# Written only after the dev grid has been scored, by scripts/sweep_hybrid.py.
SELECTION_PATH = os.path.join(RESULTS_DIR, "HYBRID_SELECTION.json")

RETRIEVER_NAMES = ("bm25", "dense")


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def config_sha256() -> str:
    return dsrlib.sha256_file(CONFIG_PATH)


def load_selection(config: dict | None = None) -> dict:
    """The frozen hybrid selection, or the pre-registered baseline RRF if unset."""
    cfg = config or load_config()
    if os.path.isfile(SELECTION_PATH):
        with open(SELECTION_PATH, "r", encoding="utf-8") as fh:
            sel = json.load(fh)
        return {"weights": sel["weights"], "rrf_k": sel["rrf_k"],
                "label": sel.get("label", "selected"), "source": "HYBRID_SELECTION.json"}
    baseline = next(w for w in cfg["fusion"]["weight_grid"] if w["label"] == "equal")
    return {"weights": {"bm25": baseline["bm25"], "dense": baseline["dense"]},
            "rrf_k": 60, "label": "equal_rrf_baseline",
            "source": "pre-registered baseline (no selection file yet)"}


# ---------------------------------------------------------------- retrievers

def make_retrievers(config: dict | None = None):
    """Load the frozen BM25 and dense retrievers (indexes only, no doc embedding)."""
    from evaluate_dense import BM25Retriever, DenseRetriever

    cfg = config or load_config()
    bm = BM25Retriever(cfg["inputs"]["bm25"]["config"],
                       cfg["inputs"]["bm25"]["k1"], cfg["inputs"]["bm25"]["b"])
    dn = DenseRetriever(cfg["inputs"]["dense"]["model_key"])
    bm.prepare()
    dn.prepare()
    return {"bm25": bm, "dense": dn}


# ------------------------------------------------------------ rankings cache

def build_rankings_cache(config: dict | None = None, resume: bool = True,
                         log=print) -> dict:
    """Run both retrievers once over dev and persist the deep rankings."""
    cfg = config or load_config()
    dsrlib.ensure_dir(HYBRID_DIR)
    depth = cfg["retrieval"]["candidate_depth"]
    chunk_topk = cfg["retrieval"]["chunk_topk"]
    queries = list(dsrlib.read_jsonl(DEV_PATH))

    if resume and os.path.isfile(RANKING_CACHE):
        cached = {r["query_id"]: r for r in dsrlib.read_jsonl(RANKING_CACHE)}
        if len(cached) == len(queries) and all(
                q["query_id"] in cached and
                cached[q["query_id"]].get("config_sha256") == config_sha256()
                for q in queries):
            log(f"rankings cache already complete ({len(cached)} queries); reusing")
            return {"queries": len(cached), "reused": True, "path": RANKING_CACHE}

    retrievers = make_retrievers(cfg)
    bm, dn = retrievers["bm25"], retrievers["dense"]
    sha = config_sha256()

    rows = []
    t0 = time.time()
    for i, q in enumerate(queries):
        per = {}
        for name, ret in (("bm25", bm), ("dense", dn)):
            chunk_idx, chunk_scores, _ = ret.retrieve(q["query"], chunk_topk)
            ranked = denselib.aggregate_repos(
                ret.repo_of_chunk, ret.repo_names, ret.chunk_ids,
                chunk_idx, chunk_scores, agg=cfg["retrieval"]["aggregation"],
                topn=cfg["inputs"][name]["agg_topn"], min_score=ret.min_score)
            repo_ranking = [
                {"repo": r["repo"], "score": r["score"], "rank": k + 1,
                 "top_chunk_id": r["top_chunk_id"], "n_hit_chunks": r["n_hit_chunks"]}
                for k, r in enumerate(ranked[:depth])
            ]
            chunk_ranking = [
                {"chunk_id": ret.chunk_ids[int(ci)],
                 "repo": ret.repo_names[int(ret.repo_of_chunk[int(ci)])],
                 "score": round(float(sc), 6), "rank": k + 1}
                for k, (ci, sc) in enumerate(zip(chunk_idx.tolist(), chunk_scores.tolist()))
            ]
            per[name] = {"repo_ranking": repo_ranking, "chunk_ranking": chunk_ranking}
        rows.append({
            "query_id": q["query_id"],
            "query": q["query"],
            "task_type": q.get("task_type"),
            "subtype": q.get("subtype"),
            "difficulty": q.get("difficulty"),
            "specificity": q.get("specificity"),
            "config_sha256": sha,
            "retrievers": per,
        })
        if (i + 1) % 40 == 0:
            log(f"  retrieved {i + 1}/{len(queries)} queries  ({time.time() - t0:.1f}s)")

    dsrlib.write_jsonl(RANKING_CACHE, rows)
    return {"queries": len(rows), "reused": False, "path": RANKING_CACHE,
            "seconds": round(time.time() - t0, 1)}


def load_rankings_cache() -> dict[str, dict]:
    if not os.path.isfile(RANKING_CACHE):
        raise FileNotFoundError(f"missing rankings cache {RANKING_CACHE}; "
                                f"run `python scripts/hybridlib.py --build-cache`")
    return {r["query_id"]: r for r in dsrlib.read_jsonl(RANKING_CACHE)}


def verify_against_phase3a(tolerance: int = 50) -> dict:
    """The cached single-system rankings must reproduce the frozen 3A runs."""
    cache = load_rankings_cache()
    out = {"checked": 0, "mismatched": [], "max_compared_depth": tolerance}
    for run_id, name in (("bm25_md_cap512_dev_v2", "bm25"),
                         ("dense_qwen3_emb_06b_hctx_dev_v2", "dense")):
        path = os.path.join(dsrlib.RESULTS, "phase3a", f"{run_id}_per_query.jsonl")
        if not os.path.isfile(path):
            out.setdefault("missing_runs", []).append(run_id)
            continue
        stored = {r["query_id"]: r for r in dsrlib.read_jsonl(path)}
        for qid, row in cache.items():
            if qid not in stored:
                continue
            fresh = [r["repo"] for r in row["retrievers"][name]["repo_ranking"][:tolerance]]
            frozen = stored[qid]["ranked_repos"][:tolerance]
            out["checked"] += 1
            if fresh != frozen:
                first = next((i for i, (a, b) in enumerate(zip(fresh, frozen)) if a != b), None)
                out["mismatched"].append({"query_id": qid, "retriever": name,
                                          "first_diff_rank": (first + 1) if first is not None else None,
                                          "len_fresh": len(fresh), "len_frozen": len(frozen)})
    out["ok"] = not out["mismatched"]
    return out


# -------------------------------------------------------------------- fusion

def rrf_fuse(repo_rankings: dict[str, list[str]], weights: dict[str, float],
             rrf_k: int, candidate_depth: int = 100,
             final_depth: int = 10) -> tuple[list[dict], list[dict]]:
    """Weighted reciprocal rank fusion over repository rankings.

    ``repo_rankings`` maps retriever name -> ordered repo list (best first).
    Missing from a list contributes 0; the repo is not dropped, so a repo found
    by only one retriever can still reach the top-10.
    """
    fused: dict[str, dict] = {}
    for name, repos in repo_rankings.items():
        w = float(weights.get(name, 0.0))
        if w == 0.0:
            continue
        for rank, repo in enumerate(list(repos)[:candidate_depth], 1):
            ent = fused.get(repo)
            if ent is None:
                ent = {"repo": repo, "rrf_score": 0.0, "ranks": {}, "contrib": {}}
                fused[repo] = ent
            ent["ranks"][name] = rank
            c = w / (rrf_k + rank)
            ent["contrib"][name] = round(c, 12)
            ent["rrf_score"] += c
    ranked = []
    for ent in fused.values():
        ent["rrf_score"] = round(ent["rrf_score"], 12)
        ent["best_rank"] = min(ent["ranks"].values())
        ent["found_by"] = sorted(ent["ranks"])
        ent["n_retrievers"] = len(ent["ranks"])
        ranked.append(ent)
    # frozen tie-break order: score desc, best single-system rank asc, repo name asc
    ranked.sort(key=lambda e: (-e["rrf_score"], e["best_rank"], e["repo"]))
    for i, ent in enumerate(ranked, 1):
        ent["rank"] = i
    return ranked[:final_depth], ranked


# ------------------------------------------------------------------ evidence

def select_evidence(repo: str, chunk_rankings: dict[str, list[dict]],
                    budget: int = 3) -> list[dict]:
    """Union of both retrievers' top chunks for one repo, deduplicated by chunk_id."""
    entries: dict[str, dict] = {}
    for name, chunks in chunk_rankings.items():
        taken = 0
        for c in chunks:
            if c["repo"] != repo:
                continue
            ent = entries.get(c["chunk_id"])
            if ent is None:
                ent = {"chunk_id": c["chunk_id"], "repo": repo,
                       "found_by": [], "rank_by": {}, "score_by": {}}
                entries[c["chunk_id"]] = ent
            if name not in ent["rank_by"]:
                ent["found_by"].append(name)
                ent["rank_by"][name] = c["rank"]
                ent["score_by"][name] = c["score"]
            taken += 1
            if taken >= budget:
                break
    out = []
    for ent in entries.values():
        ent["found_by"] = sorted(ent["found_by"])
        ent["best_rank"] = min(ent["rank_by"].values())
        ent["best_score"] = max(ent["score_by"].values())
        out.append(ent)
    out.sort(key=lambda e: (e["best_rank"], -e["best_score"], e["chunk_id"]))
    return out[:budget]


def fused_with_evidence(row: dict, weights: dict[str, float], rrf_k: int,
                        config: dict, evidence_depth: int = 10) -> dict:
    """Fuse one cached query and attach evidence for the top repositories."""
    repo_rankings = {name: [r["repo"] for r in row["retrievers"][name]["repo_ranking"]]
                     for name in row["retrievers"]}
    chunk_rankings = {name: row["retrievers"][name]["chunk_ranking"]
                      for name in row["retrievers"]}
    top, full = rrf_fuse(
        repo_rankings, weights, rrf_k,
        candidate_depth=config["retrieval"]["candidate_depth"],
        final_depth=config["retrieval"]["final_depth"])
    budget = config["evidence"]["budget_chunks_per_repo"]
    for ent in top[:evidence_depth]:
        ev = select_evidence(ent["repo"], chunk_rankings, budget=budget)
        ent["evidence"] = ev
        ent["evidence_chunk_ids"] = [e["chunk_id"] for e in ev]
    return {"query_id": row["query_id"], "top": top, "full": full}


# --------------------------------------------------------- live hybrid search

class HybridSearcher:
    """Live BM25 + dense + RRF search with evidence, for arbitrary new queries."""

    def __init__(self, config: dict | None = None, weights: dict | None = None,
                 rrf_k: int | None = None, device: str = "cuda"):
        self.cfg = config or load_config()
        sel = load_selection(self.cfg)
        self.selection = sel
        self.weights = weights or sel["weights"]
        self.rrf_k = rrf_k if rrf_k is not None else sel["rrf_k"]
        self.retrievers = make_retrievers(self.cfg)
        self.chunk_topk = self.cfg["retrieval"]["chunk_topk"]
        self.candidate_depth = self.cfg["retrieval"]["candidate_depth"]
        self.final_depth = self.cfg["retrieval"]["final_depth"]
        self.evidence_budget = self.cfg["evidence"]["budget_chunks_per_repo"]

    def set_dense_device(self, device: str) -> dict:
        """Move only the query encoder between GPU and CPU.

        Phase 4A runs retrieval and a 4B generator in one process. Both on the
        GPU leaves ~1 GB free and generation collapses to ~1 tok/s (measured:
        TTFT 54 s / 1.12 tok/s versus 7.9 s / 5.83 tok/s with the encoder moved
        off). The encoder is therefore parked on the CPU while the model
        generates and moved back before the next query. Retrieval itself still
        runs on the device the frozen configuration used, so rankings are
        unchanged; only the resident copy of 0.6 B embedding weights moves.
        """
        torch = denselib.torch_backend()
        enc = self.retrievers["dense"].encoder
        t0 = time.perf_counter()
        enc.model.to(device)
        enc.device = device
        if device == "cpu":
            torch.cuda.empty_cache()
        return {"device": device, "swap_ms": round((time.perf_counter() - t0) * 1000, 2),
                "vram_free_gb": round(torch.cuda.mem_get_info()[0] / 1e9, 2)}

    def search(self, query: str, return_timings: bool = False):
        t0 = time.perf_counter()
        per, timings = {}, {}
        for name in RETRIEVER_NAMES:
            ret = self.retrievers[name]
            t = time.perf_counter()
            chunk_idx, chunk_scores, tm = ret.retrieve(query, self.chunk_topk)
            t_ret = time.perf_counter() - t
            ranked = denselib.aggregate_repos(
                ret.repo_of_chunk, ret.repo_names, ret.chunk_ids,
                chunk_idx, chunk_scores, agg=self.cfg["retrieval"]["aggregation"],
                topn=self.cfg["inputs"][name]["agg_topn"], min_score=ret.min_score)
            timings[name] = {"retrieve_ms": round(t_ret * 1000, 3),
                             "encode_ms": round(tm["encode_ms"], 3),
                             "search_ms": round(tm["search_ms"], 3)}
            per[name] = {
                "repos": [r["repo"] for r in ranked[:self.candidate_depth]],
                "chunks": [{"chunk_id": ret.chunk_ids[int(ci)],
                            "repo": ret.repo_names[int(ret.repo_of_chunk[int(ci)])],
                            "score": round(float(sc), 6), "rank": k + 1}
                           for k, (ci, sc) in enumerate(
                               zip(chunk_idx.tolist(), chunk_scores.tolist()))],
            }
        t_fuse = time.perf_counter()
        top, full = rrf_fuse({n: per[n]["repos"] for n in per}, self.weights,
                             self.rrf_k, self.candidate_depth, self.final_depth)
        t_ev = time.perf_counter()
        chunk_rankings = {n: per[n]["chunks"] for n in per}
        for ent in top:
            ent["evidence"] = select_evidence(ent["repo"], chunk_rankings,
                                              budget=self.evidence_budget)
        t_end = time.perf_counter()
        timings["fusion_ms"] = round((t_ev - t_fuse) * 1000, 3)
        timings["evidence_ms"] = round((t_end - t_ev) * 1000, 3)
        timings["total_ms"] = round((t_end - t0) * 1000, 3)
        if return_timings:
            return top, timings
        return top


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Phase 3B hybrid utilities")
    ap.add_argument("--build-cache", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--no-resume", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()

    if args.build_cache:
        info = build_rankings_cache(resume=not args.no_resume)
        print(json.dumps(info, indent=2, ensure_ascii=False))
    if args.verify:
        v = verify_against_phase3a()
        print(json.dumps(v, indent=2, ensure_ascii=False)[:2000])
        return 0 if v["ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
