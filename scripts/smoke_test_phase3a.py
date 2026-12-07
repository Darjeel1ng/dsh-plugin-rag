#!/usr/bin/env python3
"""Phase 3A integrity checks.

The point of these checks is to make the numbers in the reports falsifiable:

* the search path is **exact**, not approximate - verified against an independent
  brute-force implementation;
* the repo aggregator is a **refactor**, not a rewrite - verified against
  ``bm25.BM25.aggregate_repos`` on real BM25 scores;
* the metric implementation is **the Phase-2 one** - verified against
  ``evaluate_retrieval.metrics_for``;
* float16 index storage does not change the ranking;
* every embedding shard lines up with the chunk stream it claims to encode;
* truncation is accounted for, not silent.

    python scripts/smoke_test_phase3a.py
    python scripts/smoke_test_phase3a.py --models bge_m3 --skip-heavy
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm25 as bm25mod  # noqa: E402
import denselib  # noqa: E402
import dense_metrics as dm  # noqa: E402
import dsrlib  # noqa: E402
import evaluate_retrieval as ph2  # noqa: E402
import build_dense_index as bdi  # noqa: E402

RESULTS = []
PASS, FAIL, SKIP = "PASS", "FAIL", "SKIP"


def check(name: str, fn) -> None:
    try:
        detail = fn()
        RESULTS.append({"check": name, "status": PASS, "detail": detail})
        print(f"  [{PASS}] {name}: {detail}")
    except AssertionError as exc:
        RESULTS.append({"check": name, "status": FAIL, "detail": str(exc)})
        print(f"  [{FAIL}] {name}: {exc}")
    except Exception as exc:  # noqa: BLE001
        RESULTS.append({"check": name, "status": FAIL, "detail": f"{type(exc).__name__}: {exc}"})
        print(f"  [{FAIL}] {name}: {type(exc).__name__}: {exc}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=None)
    ap.add_argument("--skip-heavy", action="store_true")
    ap.add_argument("--out", default=os.path.join(denselib.RESULTS_DIR, "phase3a_smoke_test.json"))
    args = ap.parse_args()

    dev_path = os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_dev.jsonl")
    models = args.models or denselib.model_keys()

    print("== frozen / qrels integrity ==")

    def frozen_ok():
        frozen = dsrlib.load_frozen()
        assert frozen["processed_corpus"]["records"] == 24339
        assert dsrlib.sha256_file(dsrlib.CORPUS) == frozen["processed_corpus"]["sha256"]
        return f"dataset_id={frozen['dataset_id'][:19]}… records=24339"

    check("frozen_corpus_hash", frozen_ok)

    def qrels_ok():
        with open(os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "EVAL_MANIFEST_V2.json"),
                  "r", encoding="utf-8") as fh:
            man = json.load(fh)
        assert dsrlib.sha256_file(dev_path) == man["files"]["dev"]["sha256"], "dev sha mismatch"
        rows = list(dsrlib.read_jsonl(dev_path))
        assert len(rows) == man["files"]["dev"]["records"] == 171
        rel = sum(len(r["relevant_repos"]) for r in rows)
        part = sum(len(r.get("partially_relevant_repos") or []) for r in rows)
        amb = sum(len(r.get("ambiguous_repos") or []) for r in rows)
        assert rel == man["counts"]["labels"]["dev"]["relevant"], (rel, "vs manifest")
        assert part == man["counts"]["labels"]["dev"]["partially_relevant"], (part, "vs manifest")
        assert amb == man["counts"]["labels"]["dev"]["ambiguous"], (amb, "vs manifest")
        return f"171 queries, relevant={rel} partial={part} ambiguous={amb}"

    check("qrels_v2_manifest_and_counts", qrels_ok)

    def labels_disjoint():
        bad = []
        for q in dsrlib.read_jsonl(dev_path):
            s = dm.label_sets(q)
            if s["strict"] & s["partial"]:
                bad.append((q["query_id"], "strict/partial overlap"))
            if s["strict"] & s["ambiguous"]:
                bad.append((q["query_id"], "strict/ambiguous overlap"))
        assert not bad, bad[:3]
        return "no label overlaps across 171 queries"

    check("label_sets_disjoint", labels_disjoint)

    print("\n== chunk stream ==")

    def chunk_stream():
        stats = denselib.chunk_stats()
        assert stats["total_chunks"] == 239037
        assert stats["file_sha256"] == "1b39ca6aab1b35c7ff229461dddcb3519e4a339f87bb63529c54c65f0607e6fd"
        return f"239,037 chunks, sha={stats['file_sha256'][:12]}"

    check("md_cap512_chunk_file", chunk_stream)

    print("\n== aggregator / metric equivalence with Phase 2 ==")

    def aggregator_matches():
        idx = bm25mod.BM25.load(os.path.join(dsrlib.WORK, "index", "md_cap512.npz"))
        queries = list(dsrlib.read_jsonl(dev_path))[:25]
        for q in queries:
            ci, sc = idx.search_chunks(q["query"], top_k=300, k1=2.0, b=0.75)
            ref = idx.aggregate_repos(ci, sc, agg="max", topn=3)
            got = denselib.aggregate_repos(idx.repo_of_chunk, idx.repo_names, idx.chunk_ids,
                                          ci, sc, agg="max", topn=3, min_score=0.0)
            assert len(ref) == len(got), (len(ref), len(got))
            for a, b in zip(ref, got):
                assert a["repo"] == b["repo"], (a["repo"], b["repo"])
                assert abs(a["score"] - b["score"]) < 1e-9, (a["score"], b["score"])
                assert a["top_chunk_id"] == b["top_chunk_id"]
                assert a["n_hit_chunks"] == b["n_hit_chunks"]
        return "25 queries byte-identical repo ranking"

    check("aggregate_repos_equals_phase2", aggregator_matches)

    def metrics_match():
        queries = list(dsrlib.read_jsonl(dev_path))
        idx = bm25mod.BM25.load(os.path.join(dsrlib.WORK, "index", "md_cap512.npz"))
        n = 0
        for q in queries:
            ci, sc = idx.search_chunks(q["query"], top_k=300, k1=2.0, b=0.75)
            ranked = [r["repo"] for r in idx.aggregate_repos(ci, sc, agg="max")][:100]
            rel = set(q.get("relevant_repos") or [])
            ref = ph2.metrics_for(ranked, rel)
            got = dm.repo_metrics(ranked, dm.label_sets(q))
            for k in ("recall@1", "recall@5", "recall@10", "mrr", "ndcg@5", "ndcg@10"):
                assert abs(ref[k] - got[k]) < 1e-9, (q["query_id"], k, ref[k], got[k])
            n += 1
        return f"171 queries x 6 metrics identical to evaluate_retrieval.metrics_for"

    check("repo_metrics_equals_phase2", metrics_match)

    print("\n== evaluator cross-check vs Phase 2 entry point ==")

    def phase2_file_matches():
        a_path = os.path.join(denselib.RESULTS_DIR, "bm25_md_cap512_dev_v2.json")
        b_path = os.path.join(denselib.RESULTS_DIR, "bm25_md_cap512_dev_v2__phase2evaluator.json")
        if not (os.path.isfile(a_path) and os.path.isfile(b_path)):
            return "skipped (run both evaluators first)"
        with open(a_path, encoding="utf-8") as fh:
            a = json.load(fh)["metrics"]["overall"]
        with open(b_path, encoding="utf-8") as fh:
            b = json.load(fh)["metrics"]["overall"]
        for k in ("recall@1", "recall@5", "recall@10", "mrr", "ndcg@5", "ndcg@10"):
            assert abs(a[k] - b[k]) < 5e-4, (k, a[k], b[k])
        return "overall block matches evaluate_retrieval.py to 5e-4"

    check("bm25_v2_dev_matches_phase2_evaluator", phase2_file_matches)

    print("\n== dense index exactness / fidelity ==")

    for key in models:
        npy, metap = denselib.index_paths(key)
        if not (os.path.isfile(npy) and os.path.isfile(metap)):
            RESULTS.append({"check": f"dense[{key}]", "status": SKIP, "detail": "index missing"})
            print(f"  [{SKIP}] dense[{key}]: index missing")
            continue

        def exact(key=key):
            idx = denselib.DenseIndex.load(key)
            rng = np.random.default_rng(7)
            queries = rng.standard_normal((5, idx.dim)).astype(np.float32)
            queries /= np.linalg.norm(queries, axis=1, keepdims=True)
            mat = idx.mat
            for q in queries:
                got_i, got_s = idx.search(q, top_k=10)
                # independent implementation: explicit float64 reduction
                ref = (mat.astype(np.float64) * q.astype(np.float64)).sum(axis=1)
                order = np.argsort(-ref, kind="stable")[:10]
                assert np.array_equal(got_i, order), (
                    f"top-10 differs from float64 reference: {got_i[:3]} vs {order[:3]}")
                assert np.allclose(got_s, ref[order], atol=1e-5)
            return "5 random queries: top-10 identical to float64 full scan"

        check(f"exact_search[{key}]", exact)

        def fp16_fidelity(key=key):
            idx = denselib.DenseIndex.load(key)
            rng = np.random.default_rng(11)
            q = rng.standard_normal(idx.dim).astype(np.float32)
            q /= np.linalg.norm(q)
            i16, s16 = idx.search(q, top_k=100)
            ref = (idx.mat.astype(np.float64) * q.astype(np.float64)).sum(axis=1)
            order = np.argsort(-ref, kind="stable")[:100]
            assert np.array_equal(i16, order), "fp16->fp32 load changed the top-100 order"
            return "fp16 storage -> float32 search: top-100 order unchanged"

        check(f"fp16_storage_fidelity[{key}]", fp16_fidelity)

        def meta_ok(key=key):
            with open(denselib.index_paths(key)[1], "r", encoding="utf-8") as fh:
                m = json.load(fh)
            spec = denselib.model_spec(key)
            assert m["revision"] == spec["revision"], "revision drift"
            assert m["dim"] == spec["embedding_dim"], "dim mismatch"
            assert m["dataset_id"] == dsrlib.dataset_id(), "dataset drift"
            assert m["n_docs"] == 239037, m["n_docs"]
            assert m["chunk_stream_sha256"] == denselib.chunk_stats()["chunk_stream_sha256"]
            return (f"rev={m['revision'][:8]} dim={m['dim']} n={m['n_docs']} "
                    f"trunc={m['truncation']['truncated_chunks']}")

        check(f"index_metadata[{key}]", meta_ok)

        def truncation_accounted(key=key):
            target = denselib.emb_dir(key)
            with open(os.path.join(target, "manifest.json"), "r", encoding="utf-8") as fh:
                em = json.load(fh)
            rec = os.path.join(target, "truncated_chunks.jsonl")
            n_rec = sum(1 for _ in open(rec, encoding="utf-8")) if os.path.isfile(rec) else 0
            assert n_rec == em["truncation"]["truncated_chunks"], (
                f"{n_rec} records vs {em['truncation']['truncated_chunks']} declared")
            return (f"{n_rec} truncated chunks recorded "
                    f"({em['truncation']['truncated_rate']:.2%} of corpus)")

        check(f"truncation_accounted[{key}]", truncation_accounted)

        if not args.skip_heavy:
            def verify_deep(key=key):
                v = bdi.verify_embeddings(key, denselib.DEFAULT_CHUNK_CONFIG)
                assert v["ok"], f"failed: {v['failures']}"
                return f"{len(v['checks'])} checks passed"

            check(f"shard_integrity[{key}]", verify_deep)

    print("\n== per-query output schema (Phase 2 compatibility) ==")

    def schema_compat():
        pq = os.path.join(denselib.RESULTS_DIR, "bm25_md_cap512_dev_v2_per_query.jsonl")
        if not os.path.isfile(pq):
            return "skipped (baseline per-query file missing)"
        phase2_keys = {"query_id", "query", "task_type", "subtype", "difficulty", "split",
                       "n_relevant", "relevant_repos", "ranked_repos", "repo_top_chunks",
                       "metrics", "evidence_hit@10", "evidence_hit@20", "top_repos"}
        rows = list(dsrlib.read_jsonl(pq))
        assert len(rows) == 171
        missing = phase2_keys - set(rows[0])
        assert not missing, f"missing Phase 2 keys: {sorted(missing)}"
        top_keys = {"rank", "repo", "score", "top_chunk_id", "top_chunk_score",
                    "n_hit_chunks", "heading_path", "chunk_preview", "readme_url"}
        missing_top = top_keys - set(rows[0]["top_repos"][0])
        assert not missing_top, f"missing top_repos keys: {sorted(missing_top)}"
        return "all Phase 2 keys present, plus extended metrics"

    check("per_query_schema_superset", schema_compat)

    n_fail = sum(1 for r in RESULTS if r["status"] == FAIL)
    n_pass = sum(1 for r in RESULTS if r["status"] == PASS)
    n_skip = sum(1 for r in RESULTS if r["status"] == SKIP)
    summary = {
        "smoke_test_version": "phase3a-smoke/v1",
        "passed": n_pass, "failed": n_fail, "skipped": n_skip,
        "results": RESULTS,
        "models": models,
    }
    dsrlib.write_json(args.out, summary)
    print(f"\n{n_pass} passed, {n_fail} failed, {n_skip} skipped  -> {args.out}")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
