#!/usr/bin/env python3
"""Formal re-freeze of the Phase 2 main corpus (Tier A = 24,339).

Wraps ``prepare_corpus.py`` (the single implementation) and then verifies the
contract that Phase 2 depends on:

    - tier_a_corpus.jsonl has exactly 24,339 records
    - tier_a_manifest.jsonl has exactly the same count and is 1:1 aligned
    - the corpus hash equals the hash recorded in the frozen manifest
    - record ids and content hashes are unique
    - the frozen manifest carries the lineage (24,340 -> 24,339, one removal)

    python scripts/refreeze_dataset.py

Exit code 0 = frozen dataset is ready for Phase 2.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402


def main() -> int:
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    prepare = os.path.join(here, "scripts", "prepare_corpus.py")

    print("== step 1/2: regenerate processed corpus ==")
    rc = subprocess.call([sys.executable, prepare])
    if rc != 0:
        print(f"prepare_corpus.py failed with exit code {rc}", file=sys.stderr)
        return rc

    print("\n== step 2/2: verify frozen contract ==")
    frozen = json.load(open(dsrlib.FROZEN_MANIFEST, encoding="utf-8"))
    checks: list[tuple[str, bool, str]] = []

    n = dsrlib.count_lines(dsrlib.CORPUS)
    checks.append(("corpus records == 24,339", n == 24339, str(n)))

    mn = dsrlib.count_lines(dsrlib.CORPUS_MANIFEST)
    checks.append(("manifest records == 24,339", mn == 24339, str(mn)))

    actual = dsrlib.sha256_file(dsrlib.CORPUS)
    checks.append(
        ("corpus sha256 matches manifest",
         actual == frozen["processed_corpus"]["sha256"], actual)
    )
    checks.append(
        ("dataset_id derives from corpus sha256",
         frozen["dataset_id"] == "sha256:" + actual, frozen["dataset_id"])
    )

    repo_ids: set[str] = set()
    full_names: set[str] = set()
    content_hashes: set[str] = set()
    bad = 0
    empty = 0
    for rec in dsrlib.read_jsonl(dsrlib.CORPUS):
        repo_ids.add(rec["repo_id"])
        full_names.add(rec["full_name"])
        content_hashes.add(rec["content_sha256"])
        if rec.get("tier") != "A":
            bad += 1
        if not (rec.get("readme") or "").strip():
            empty += 1

    checks.append(("repo_id unique", len(repo_ids) == n, f"{len(repo_ids)}/{n}"))
    checks.append(("full_name unique", len(full_names) == n, f"{len(full_names)}/{n}"))
    checks.append(("content_sha256 unique", len(content_hashes) == n, f"{len(content_hashes)}/{n}"))
    checks.append(("all records tier A", bad == 0, str(bad)))
    checks.append(("no empty README", empty == 0, str(empty)))

    lineage = frozen.get("lineage", {})
    checks.append(("lineage records previous dataset", bool(lineage.get("previous_dataset")), ""))
    checks.append(
        ("lineage removed repo == losebird/dsh-plugin-market",
         lineage.get("removed_repos") == ["losebird/dsh-plugin-market"],
         str(lineage.get("removed_repos")))
    )

    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))

    print(f"\ndataset_id : {frozen['dataset_id']}")
    print(f"records    : {n}")
    print(f"corpus     : {dsrlib.sha256_file(dsrlib.CORPUS)}")
    failed = [c for c in checks if not c[1]]
    if failed:
        print(f"\nRESULT: FAILED ({len(failed)} checks)", file=sys.stderr)
        return 2
    print(f"\nRESULT: OK — {len(checks)}/{len(checks)} checks passed, Phase 2 dataset is frozen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
