#!/usr/bin/env python3
"""Smoke test for the frozen Tier A corpus.

Re-reads the processed corpus end to end and checks that what is on disk still
matches the frozen dataset manifest: record count, SHA-256, schema fields, tier,
uniqueness, README text integrity.

    python scripts/smoke_test.py

Exit code 0 = frozen dataset is intact, 1 = something drifted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

# Fallback required-field list; the authoritative copy is read from the snapshot
# schema when it is reachable (see load_required_fields).
EMBEDDED_REQUIRED_FIELDS = [
    "schema_version",
    "repo_id",
    "full_name",
    "repo_url",
    "discovery_sources",
    "readme_path",
    "readme_url",
    "readme_sha256",
    "content_sha256",
    "acquired_at",
    "validated_at",
    "validity",
    "tier",
    "quality_score",
    "has_dsh_manifest",
    "relevance_evidence",
    "readme_stats",
    "readme",
]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_required_fields(here: str) -> list[str]:
    pointer = os.path.join(here, "corpus", "source", "SOURCE_POINTER.json")
    try:
        with open(pointer, "r", encoding="utf-8") as fh:
            snap = json.load(fh).get("snapshot_path")
        with open(os.path.join(snap, "schema", "schema.json"), "r", encoding="utf-8") as fh:
            return list(json.load(fh).get("required_fields") or EMBEDDED_REQUIRED_FIELDS)
    except (OSError, TypeError, ValueError):
        return EMBEDDED_REQUIRED_FIELDS


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=None,
                    help="default: <repo>/datasets/FROZEN_DATASET_MANIFEST.json")
    ap.add_argument("--skip-hash", action="store_true", help="skip the SHA-256 pass (fast mode)")
    args = ap.parse_args()

    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    manifest_path = os.path.abspath(
        args.manifest or os.path.join(here, "datasets", "FROZEN_DATASET_MANIFEST.json")
    )
    with open(manifest_path, "r", encoding="utf-8") as fh:
        frozen = json.load(fh)

    corpus_rel = frozen["processed_corpus"]["path"]
    corpus_path = os.path.join(here, corpus_rel)
    required_fields = load_required_fields(here)

    checks: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, bool(ok), detail))

    check("manifest readable", True, manifest_path)
    check("corpus file exists", os.path.isfile(corpus_path), corpus_path)
    if not os.path.isfile(corpus_path):
        report(checks)
        return 1

    expected_records = frozen["processed_corpus"]["records"]
    expected_sha = frozen["processed_corpus"]["sha256"]
    expected_size = frozen["processed_corpus"].get("size_bytes")

    actual_size = os.path.getsize(corpus_path)
    if expected_size is not None:
        check("file size matches manifest", actual_size == expected_size,
              f"{actual_size} vs {expected_size}")

    if not args.skip_hash:
        actual_sha = sha256_file(corpus_path)
        check("sha256 matches manifest", actual_sha == expected_sha, actual_sha)

    n = 0
    bad_json = 0
    bad_field = 0
    bad_tier = 0
    empty_readme = 0
    length_mismatch = 0
    repo_ids: set[str] = set()
    full_names: set[str] = set()
    content_hashes: set[str] = set()
    tiers: set[str] = set()
    schema_versions: set[str] = set()
    readmes_bytes = 0

    with open(corpus_path, "rb") as fh:
        for lineno, raw in enumerate(fh, 1):
            if not raw.strip():
                continue
            try:
                obj = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                bad_json += 1
                continue
            n += 1
            for f in required_fields:
                v = obj.get(f)
                if f not in obj or v is None:
                    bad_field += 1
                    break
            tiers.add(obj.get("tier"))
            schema_versions.add(obj.get("schema_version"))
            if obj.get("tier") != "A":
                bad_tier += 1
            readme = obj.get("readme")
            if not isinstance(readme, str) or not readme.strip():
                empty_readme += 1
            else:
                readmes_bytes += len(readme.encode("utf-8"))
                if obj.get("readme_chars") is not None and obj["readme_chars"] != len(readme):
                    length_mismatch += 1
            repo_ids.add(obj.get("repo_id"))
            full_names.add(obj.get("full_name"))
            content_hashes.add(obj.get("content_sha256"))

    check("record count matches manifest", n == expected_records, f"{n} vs {expected_records}")
    check("no JSON parse errors", bad_json == 0, f"{bad_json} bad lines")
    check("all required fields present", bad_field == 0, f"{bad_field} records with gaps")
    check("every record is Tier A", bad_tier == 0 and tiers == {"A"}, f"tiers={sorted(t for t in tiers if t)}")
    check("no empty README text", empty_readme == 0, f"{empty_readme} empty")
    check("readme_chars == len(readme)", length_mismatch == 0, f"{length_mismatch} mismatches")
    check("repo_id unique", len(repo_ids) == n, f"{len(repo_ids)} unique / {n}")
    check("content_sha256 unique", len(content_hashes) == n, f"{len(content_hashes)} unique / {n}")
    check("single schema_version", len(schema_versions) == 1, f"{sorted(v for v in schema_versions if v)}")

    # companion manifest + holdout
    man = frozen.get("processed_manifest") or {}
    man_path = os.path.join(here, man.get("path", ""))
    if man.get("path"):
        check("processed manifest exists", os.path.isfile(man_path), man_path)
        if os.path.isfile(man_path) and not args.skip_hash:
            check("processed manifest sha256", sha256_file(man_path) == man.get("sha256"),
                  man.get("sha256", ""))
    hold = frozen.get("holdout_corpus") or {}
    hold_path = os.path.join(here, hold.get("path", ""))
    if hold.get("path"):
        check("tier B holdout exists", os.path.isfile(hold_path), hold_path)
        if os.path.isfile(hold_path):
            hold_n = sum(1 for line in open(hold_path, "rb") if line.strip())
            check("tier B holdout count", hold_n == hold.get("records"),
                  f"{hold_n} vs {hold.get('records')}")

    excl = frozen.get("excluded_corpus") or {}
    excl_path = os.path.join(here, excl.get("path", ""))
    if excl.get("path"):
        check("excluded audit file exists", os.path.isfile(excl_path), excl_path)
        if os.path.isfile(excl_path):
            excl_n = sum(1 for line in open(excl_path, "rb") if line.strip())
            check("excluded audit count", excl_n == excl.get("records"),
                  f"{excl_n} vs {excl.get('records')}")
            if not args.skip_hash:
                check("excluded audit sha256", sha256_file(excl_path) == excl.get("sha256"),
                      excl.get("sha256", ""))
            # no excluded repo may appear in the main corpus
            excluded_names = list((excl.get("reason_by_repo") or {}).keys())
            present = [f for f in excluded_names if f in full_names]
            check("excluded repos absent from main corpus", not present, ", ".join(present))

    print("frozen dataset :", frozen.get("dataset_id"))
    print("corpus         :", corpus_path)
    print("records        :", n)
    print("readme bytes   :", readmes_bytes)
    return report(checks)


def report(checks: list[tuple[str, bool, str]]) -> int:
    failures = [c for c in checks if not c[1]]
    print("\n--- smoke test ---")
    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
    print(f"\n{len(checks) - len(failures)}/{len(checks)} checks passed")
    if failures:
        print("RESULT: FAILED", file=sys.stderr)
        return 1
    print("RESULT: OK — frozen dataset is intact")
    return 0


if __name__ == "__main__":
    sys.exit(main())
