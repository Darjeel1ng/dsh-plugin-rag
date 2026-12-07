#!/usr/bin/env python3
"""Collect every Phase 3C revision artifact with a hash into one manifest.

    python scripts/make_phase3c1_manifest.py
"""

from __future__ import annotations

import glob
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402

PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
V31_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3_1")
REV = os.path.join(dsrlib.DATA, "phase3c", "revision")
OUT = os.path.join(PHASE3C, "PHASE3C1_ARTIFACTS.json")

SCRIPTS = ["scripts/phase3c1_prepare.py", "scripts/phase3c1_build.py",
           "scripts/phase3c1_evaluate.py", "scripts/make_phase3c1_tables.py",
           "scripts/smoke_test_phase3c1.py", "scripts/make_phase3c1_manifest.py",
           "scripts/phase3c_judging.py", "scripts/content_store.py", "scripts/dense_metrics.py"]
CONFIGS = ["configs/phase3c1_revision_prompt.md", "configs/phase3c_judging.json"]


def sha(path: str) -> dict:
    p = os.path.join(dsrlib.ROOT, path)
    if not os.path.isfile(p):
        return {"path": path, "exists": False}
    return {"path": path, "exists": True, "bytes": os.path.getsize(p),
            "sha256": dsrlib.sha256_file(p)}


def files(pattern: str) -> list[dict]:
    out = []
    for p in sorted(glob.glob(pattern)):
        if os.path.isfile(p):
            out.append({"path": os.path.relpath(p, dsrlib.ROOT).replace("\\", "/"),
                        "bytes": os.path.getsize(p), "sha256": dsrlib.sha256_file(p)})
    return out


def main() -> int:
    dsrlib.load_frozen()
    man31 = {}
    p31 = os.path.join(V31_DIR, "EVAL_MANIFEST_V31.json")
    if os.path.isfile(p31):
        with open(p31, "r", encoding="utf-8") as fh:
            man31 = json.load(fh)
    man3 = {}
    p3 = os.path.join(V3_DIR, "EVAL_MANIFEST_V3.json")
    if os.path.isfile(p3):
        with open(p3, "r", encoding="utf-8") as fh:
            man3 = json.load(fh)

    payload = {
        "manifest_version": "phase3c1-artifacts/v1",
        "phase": "Phase 3C targeted revision - docQA object identity, v3.1-dev, re-evaluation",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "contracts": {
            "dataset_id": dsrlib.dataset_id(),
            "split": "dev",
            "queries": 171,
            "parent_qrels": "dsh-readme-eval/v3",
            "parent_dev_sha256": (man3.get("files", {}).get("eval_dev.jsonl", {}) or {}).get("sha256"),
            "new_qrels": "dsh-readme-eval/v3.1",
            "v31_dev_sha256": (man31.get("files", {}).get("eval_dev.jsonl", {}) or {}).get("sha256"),
            "systems": "BM25 md_cap512 k1=2.0 b=0.75; dense qwen3_emb_06b_hctx; hybrid RRF k=10 w_bm25=1.5",
            "rankings": "frozen Phase 3B per-query files, no re-retrieval",
            "test_policy": "test never retrieved in this revision",
        },
        "review": man31.get("review"),
        "counts": man31.get("counts"),
        "acceptance_checks": man31.get("acceptance_checks"),
        "heading_corrections": man31.get("heading_corrections"),
        "scripts": [sha(p) for p in SCRIPTS],
        "configs": [sha(p) for p in CONFIGS],
        "v31_qrels": files(os.path.join(V31_DIR, "*")),
        "review_records": files(os.path.join(REV, "out", "*.jsonl")),
        "edge_cases": sha("data/phase3c/revision/edge_cases.json"),
        "control": files(os.path.join(REV, "control", "out", "*.jsonl")),
        "results": files(os.path.join(PHASE3C, "evaluation_v31.json"))
        + files(os.path.join(PHASE3C, "phase3c1_*.json*"))
        + files(os.path.join(PHASE3C, "per_query_v3_1_*.jsonl"))[:6],
        "reports": [sha("reports/PHASE3C_REVISION_REPORT.md"), sha("reports/PHASE3C_REPORT.md")],
    }
    payload["results"] = [r for r in payload["results"]
                          if not r["path"].endswith("PHASE3C1_ARTIFACTS.json")]
    dsrlib.write_json(OUT, payload)
    print(f"wrote {OUT}")
    print(f"  scripts {len(payload['scripts'])}, configs {len(payload['configs'])}, "
          f"review records {len(payload['review_records'])}, v3.1 files {len(payload['v31_qrels'])}")
    print(f"  197 pairs changed {payload['review']['changed']}; "
          f"strict relevant {payload['counts']['strict_relevant_pairs_v3']} -> "
          f"{payload['counts']['strict_relevant_pairs']}")
    print(f"  v3.1 dev sha256 {payload['contracts']['v31_dev_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
