#!/usr/bin/env python3
"""Extract the Tier A main corpus from the DSH plugin README snapshot.

This is the single entry point for (re)generating the processed dataset:

    python scripts/prepare_corpus.py

It reads the snapshot read-only, streams ``readme_corpus.jsonl`` once, and writes:

    data/processed/tier_a_corpus.jsonl    full records (README text included)
    data/processed/tier_a_manifest.jsonl  same records without the ``readme`` field
    data/processed/tier_a_stats.json      length / provenance / version statistics
    data/holdout/tier_b_corpus.jsonl      Tier B, kept but excluded from the main corpus
    data/holdout/excluded_corpus.jsonl    explicitly excluded Tier A records (audit trail)
    datasets/FROZEN_DATASET_MANIFEST.json dataset manifest with hashes

Design rules
------------
* Deterministic: records keep the source file order, are re-serialised canonically
  (UTF-8, compact separators, source key order, ``\\n`` line endings) and contain no
  timestamps. Re-running against the same snapshot reproduces the same bytes.
* Never mutates the source snapshot. Fields are copied through untouched: no
  re-classification, no re-validation, no text edits.
* Streaming: README text is written out immediately; only identifiers and hash sets
  are kept in memory.
* Atomic: output is written to ``*.tmp`` and ``os.replace``d into place, so a failed
  run never leaves a half-written corpus behind.

Exit codes: 0 success, 2 unreadable/unparseable source, 3 hard check failure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from collections import Counter

MAIN_TIER = "A"
HOLDOUT_TIER = "B"

# Repositories deliberately removed from the main corpus. Keyed by full_name so the
# decision stays human-readable; the record itself is preserved verbatim in
# data/holdout/excluded_corpus.jsonl rather than dropped.
EXCLUDED_REPOS = {
    "losebird/dsh-plugin-market": (
        "README truncated by the 2.5 MB fetch cap (raw.truncated=true); cleaned length "
        "2,097,323 chars is a 4.8x outlier against the next longest README (437,293), and "
        "the captured text is provably incomplete"
    ),
}

# Lineage of the frozen dataset. The 24,340-record version was frozen first, then one
# repo was deliberately removed. Nothing else changed between the two versions.
PREVIOUS_DATASET = {
    "dataset_id": "sha256:ca29cfdde9682b0817c6462a76206f6bd45f7d54151142c53d1e10e7ec560962",
    "records": 24340,
    "created_at": "2026-11-20T04:53:37Z",
}


def resolve_source(explicit: str | None, here: str) -> str:
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
    candidates.append(os.path.join(here, "corpus", "source"))
    candidates.append(os.environ.get("DSH_CORPUS_SNAPSHOT", ""))

    for cand in candidates:
        if not cand:
            continue
        cand = os.path.abspath(cand)
        if os.path.isfile(os.path.join(cand, "readme_corpus.jsonl")):
            return cand
        pointer = os.path.join(cand, "SOURCE_POINTER.json")
        if os.path.isfile(pointer):
            with open(pointer, "r", encoding="utf-8") as fh:
                snap = json.load(fh).get("snapshot_path")
            if snap and os.path.isfile(os.path.join(snap, "readme_corpus.jsonl")):
                return os.path.abspath(snap)
    raise SystemExit("could not resolve snapshot; pass --source <dir with readme_corpus.jsonl>")


def canonical_line(obj: dict) -> bytes:
    """Deterministic one-line JSON encoding (no trailing whitespace, '\\n' terminated)."""
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def percentile(sorted_vals: list[int], q: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def norm_counter(counter: Counter, limit: int | None = None) -> dict:
    """Counter -> JSON-safe dict, most common first, None keys labelled 'unknown'."""
    items = counter.most_common(limit)
    return {("unknown" if k is None else str(k)): v for k, v in items}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=None, help="snapshot dir (default: corpus/source pointer)")
    ap.add_argument("--out-dir", default=None, help="default: <repo>/data/processed")
    ap.add_argument("--holdout-dir", default=None, help="default: <repo>/data/holdout")
    ap.add_argument("--manifest-out", default=None, help="default: <repo>/datasets/FROZEN_DATASET_MANIFEST.json")
    ap.add_argument("--expected-tier-a", type=int, default=24339)
    ap.add_argument("--expected-tier-b", type=int, default=233)
    ap.add_argument("--generated-at", default=None, help="override timestamp (for byte-identical reruns)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    started = time.time()
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src = resolve_source(args.source, here)
    out_dir = os.path.abspath(args.out_dir or os.path.join(here, "data", "processed"))
    holdout_dir = os.path.abspath(args.holdout_dir or os.path.join(here, "data", "holdout"))
    manifest_out = os.path.abspath(
        args.manifest_out or os.path.join(here, "datasets", "FROZEN_DATASET_MANIFEST.json")
    )
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(holdout_dir, exist_ok=True)
    os.makedirs(os.path.dirname(manifest_out), exist_ok=True)

    corpus_path = os.path.join(src, "readme_corpus.jsonl")
    manifest_src = os.path.join(src, "manifest.jsonl")
    schema_path = os.path.join(src, "schema", "schema.json")
    schema = json.load(open(schema_path, "r", encoding="utf-8"))
    required_fields = list(schema.get("required_fields", []))

    out_corpus = os.path.join(out_dir, "tier_a_corpus.jsonl")
    out_manifest = os.path.join(out_dir, "tier_a_manifest.jsonl")
    out_stats = os.path.join(out_dir, "tier_a_stats.json")
    holdout_corpus = os.path.join(holdout_dir, "tier_b_corpus.jsonl")
    excluded_corpus = os.path.join(holdout_dir, "excluded_corpus.jsonl")
    tmp_suffix = ".tmp"

    if not args.quiet:
        print(f"source snapshot : {src}")
        print(f"schema          : {schema.get('schema_version')}")
        print(f"output          : {out_dir}")

    # ------------------------------------------------------------------ accumulators
    n_total = 0
    n_a = 0
    n_b = 0
    n_excluded = 0
    n_other = 0
    excluded_seen: set[str] = set()
    parse_errors: list[str] = []
    encoding_errors: list[str] = []
    missing_required: Counter = Counter()
    empty_required: Counter = Counter()
    missing_required_a: Counter = Counter()
    empty_required_a: Counter = Counter()
    tier_counter: Counter = Counter()
    fetch_via: Counter = Counter()
    readme_path: Counter = Counter()
    version_type: Counter = Counter()
    language: Counter = Counter()
    dup_repo_id = 0
    dup_content_sha = 0
    empty_readme = 0
    with_commit = 0
    a_chars: list[int] = []
    a_bytes = 0
    a_sources: Counter = Counter()

    repo_ids: set[str] = set()
    content_hashes: set[str] = set()

    src_hasher = hashlib.sha256()
    src_size = os.path.getsize(corpus_path)

    corpus_tmp = out_corpus + tmp_suffix
    manifest_tmp = out_manifest + tmp_suffix
    holdout_tmp = holdout_corpus + tmp_suffix
    excluded_tmp = excluded_corpus + tmp_suffix
    a_hasher = hashlib.sha256()
    am_hasher = hashlib.sha256()
    b_hasher = hashlib.sha256()
    e_hasher = hashlib.sha256()

    with open(corpus_path, "rb") as fin, \
            open(corpus_tmp, "wb") as fa, \
            open(manifest_tmp, "wb") as fam, \
            open(holdout_tmp, "wb") as fb, \
            open(excluded_tmp, "wb") as fe:
        for lineno, raw in enumerate(fin, 1):
            src_hasher.update(raw)
            if not raw.strip():
                continue
            try:
                obj = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                if len(parse_errors) < 20:
                    parse_errors.append(f"line {lineno}: {exc}")
                n_total += 1
                continue
            n_total += 1

            for f in required_fields:
                if f not in obj or obj.get(f) is None:
                    missing_required[f] += 1
                elif obj.get(f) in ("", []):
                    empty_required[f] += 1

            tier = obj.get("tier")
            tier_counter[tier] += 1

            full_name = obj.get("full_name")
            if tier == MAIN_TIER and full_name in EXCLUDED_REPOS:
                n_excluded += 1
                excluded_seen.add(full_name)
                eline = canonical_line(obj)
                e_hasher.update(eline)
                fe.write(eline)
                continue

            if tier == MAIN_TIER:
                n_a += 1
                for f in required_fields:
                    if f not in obj or obj.get(f) is None:
                        missing_required_a[f] += 1
                    elif obj.get(f) in ("", []):
                        empty_required_a[f] += 1
                repo_id = obj.get("repo_id")
                content_sha = obj.get("content_sha256")
                if repo_id in repo_ids:
                    dup_repo_id += 1
                repo_ids.add(repo_id)
                if content_sha in content_hashes:
                    dup_content_sha += 1
                content_hashes.add(content_sha)

                readme = obj.get("readme")
                if not isinstance(readme, str) or not readme.strip():
                    empty_readme += 1
                    a_chars.append(0)
                else:
                    a_chars.append(len(readme))
                    a_bytes += len(readme.encode("utf-8"))
                if obj.get("commit_sha"):
                    with_commit += 1
                fetch_via[obj.get("readme_fetch_via")] += 1
                readme_path[obj.get("readme_path")] += 1
                version_type[obj.get("version_type")] += 1
                language[obj.get("language")] += 1
                for s in obj.get("discovery_sources") or []:
                    a_sources[s] += 1
                line = canonical_line(obj)
                a_hasher.update(line)
                fa.write(line)
                meta = {k: v for k, v in obj.items() if k != "readme"}
                mline = canonical_line(meta)
                am_hasher.update(mline)
                fam.write(mline)
            elif tier == HOLDOUT_TIER:
                n_b += 1
                line = canonical_line(obj)
                b_hasher.update(line)
                fb.write(line)
            else:
                n_other += 1

    if parse_errors:
        for suffix_path in (corpus_tmp, manifest_tmp, holdout_tmp, excluded_tmp):
            try:
                os.remove(suffix_path)
            except OSError:
                pass
        print("FATAL: source JSONL has parse errors; no output written", file=sys.stderr)
        for e in parse_errors:
            print("  " + e, file=sys.stderr)
        return 2

    os.replace(corpus_tmp, out_corpus)
    os.replace(manifest_tmp, out_manifest)
    os.replace(holdout_tmp, holdout_corpus)
    os.replace(excluded_tmp, excluded_corpus)

    a_sorted = sorted(a_chars)
    stats = {
        "tier": MAIN_TIER,
        "records": n_a,
        "readme_chars": {
            "min": a_sorted[0] if a_sorted else 0,
            "median": round(percentile(a_sorted, 0.5), 1),
            "p90": round(percentile(a_sorted, 0.90), 1),
            "p99": round(percentile(a_sorted, 0.99), 1),
            "max": a_sorted[-1] if a_sorted else 0,
            "mean": round(sum(a_sorted) / len(a_sorted), 2) if a_sorted else 0,
            "total": sum(a_sorted),
            "bytes_total": a_bytes,
        },
        "empty_readme": empty_readme,
        "unique_repo_id": len(repo_ids),
        "unique_content_sha256": len(content_hashes),
        "with_commit_sha": with_commit,
        "commit_coverage": round(with_commit / n_a, 4) if n_a else 0,
        "version_type": norm_counter(version_type),
        "readme_fetch_via": norm_counter(fetch_via),
        "readme_path": norm_counter(readme_path),
        "top_languages": norm_counter(language, 15),
        "by_discovery_source": norm_counter(a_sources),
        "missing_required_field_counts": dict(missing_required_a),
        "empty_but_present_required_field_counts": dict(empty_required_a),
    }
    with open(out_stats + tmp_suffix, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(stats, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(out_stats + tmp_suffix, out_stats)

    checks = {
        "expected_tier_a": args.expected_tier_a,
        "expected_tier_b": args.expected_tier_b,
        "tier_a_matches": n_a == args.expected_tier_a,
        "tier_b_matches": n_b == args.expected_tier_b,
        "no_duplicate_repo_id_in_tier_a": dup_repo_id == 0,
        "no_duplicate_content_sha256_in_tier_a": dup_content_sha == 0,
        "no_empty_readme_in_tier_a": empty_readme == 0,
        "no_missing_required_fields_in_source": not missing_required,
        "excluded_records": n_excluded,
        "exclusion_list_fully_applied": excluded_seen == set(EXCLUDED_REPOS),
        "all_records_routed": n_a + n_b + n_excluded + n_other == n_total,
    }

    corpus_sha = a_hasher.hexdigest()
    archive_sha = None
    archive_path = None
    snapshot_name = os.path.basename(src)
    for p in (os.path.join(src, "SOURCE_POINTER.json"),
              os.path.join(here, "corpus", "source", "SOURCE_POINTER.json")):
        if os.path.isfile(p):
            with open(p, "r", encoding="utf-8") as fh:
                pj = json.load(fh)
            archive_sha = pj.get("distribution_archive_sha256")
            archive_path = pj.get("distribution_archive")
            snapshot_name = pj.get("snapshot_name", snapshot_name)
            break

    generated_at = args.generated_at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    script_path = os.path.abspath(__file__)
    frozen = {
        "dataset_manifest_version": "dsh-readme-rag/frozen-dataset/v1",
        "dataset_id": "sha256:" + corpus_sha,
        "generated_at": generated_at,
        "source_snapshot": {
            "snapshot_name": snapshot_name,
            "snapshot_path": src,
            "schema_version": schema.get("schema_version"),
            "readme_corpus": {
                "file": "readme_corpus.jsonl",
                "size_bytes": src_size,
                "sha256": src_hasher.hexdigest(),
            },
            "distribution_archive": archive_path,
            "distribution_archive_sha256": archive_sha,
            "per_file_checksums": "checksums.sha256 (shipped inside the snapshot)",
            "modified": False,
        },
        "processed_corpus": {
            "path": os.path.relpath(out_corpus, here).replace("\\", "/"),
            "size_bytes": os.path.getsize(out_corpus),
            "sha256": corpus_sha,
            "records": n_a,
            "format": "JSON Lines, UTF-8, one object per line, '\\n' terminated",
            "record_order": "source readme_corpus.jsonl order (stable for a fixed snapshot)",
            "fields": "all source fields preserved verbatim; see schema_version",
        },
        "processed_manifest": {
            "path": os.path.relpath(out_manifest, here).replace("\\", "/"),
            "size_bytes": os.path.getsize(out_manifest),
            "sha256": am_hasher.hexdigest(),
            "records": n_a,
            "note": "identical to processed_corpus minus the 'readme' field",
        },
        "holdout_corpus": {
            "path": os.path.relpath(holdout_corpus, here).replace("\\", "/"),
            "size_bytes": os.path.getsize(holdout_corpus),
            "sha256": b_hasher.hexdigest(),
            "records": n_b,
            "tier": HOLDOUT_TIER,
            "status": "retained, excluded from the main experiment corpus",
        },
        "excluded_corpus": {
            "path": os.path.relpath(excluded_corpus, here).replace("\\", "/"),
            "size_bytes": os.path.getsize(excluded_corpus),
            "sha256": e_hasher.hexdigest(),
            "records": n_excluded,
            "status": "deliberately removed from the main corpus; kept verbatim for audit",
            "reason_by_repo": EXCLUDED_REPOS,
        },
        "lineage": {
            "previous_dataset": PREVIOUS_DATASET,
            "current_dataset": {"dataset_id": "sha256:" + corpus_sha, "records": n_a},
            "removed_repos": sorted(EXCLUDED_REPOS),
            "removal_reason": "source README acquisition truncation (2.5 MB fetch cap)",
            "change_type": "exclusion_only",
            "note": (
                "One repository was removed from the main corpus. No record was "
                "re-classified, re-validated, edited, or otherwise changed; the excluded "
                "record is preserved verbatim in excluded_corpus."
            ),
        },
        "counts": {
            "source_records": n_total,
            "tier_a": n_a,
            "tier_b": n_b,
            "excluded_tier_a": n_excluded,
            "other_tier": n_other,
        },
        "checks": checks,
        "generation": {
            "script": os.path.relpath(script_path, here).replace("\\", "/"),
            "script_sha256": sha256_file(script_path),
            "command": " ".join([os.path.basename(sys.executable), "scripts/prepare_corpus.py"]
                                + sys.argv[1:]),
            "python": platform.python_version(),
            "cwd": os.getcwd(),
            "duration_seconds": round(time.time() - started, 1),
            "deterministic": True,
            "determinism_note": (
                "Corpus bytes are reproducible for a fixed snapshot. generated_at, "
                "duration_seconds and command are run metadata and are not part of the "
                "corpus; pass --generated-at to reproduce this manifest byte-for-byte."
            ),
        },
        "schema_version": schema.get("schema_version"),
        "tier_a_stats_file": os.path.relpath(out_stats, here).replace("\\", "/"),
    }
    with open(manifest_out + tmp_suffix, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(frozen, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(manifest_out + tmp_suffix, manifest_out)

    if not args.quiet:
        print(f"records read    : {n_total}")
        print(f"Tier A written  : {n_a}  -> {out_corpus}")
        print(f"Tier B holdout  : {n_b}  -> {holdout_corpus}")
        print(f"excluded (Tier A): {n_excluded}  -> {excluded_corpus}")
        print(f"other tier      : {n_other}")
        print(f"tier A sha256   : {corpus_sha}")
        print(f"tier A size     : {os.path.getsize(out_corpus):,} bytes")
        print(f"manifest        : {manifest_out}")
        bad = [k for k, v in checks.items() if v is False]
        if bad:
            print("CHECK FAILED   : " + ", ".join(bad), file=sys.stderr)
            return 3
        print("checks          : all OK")
        print(f"elapsed         : {time.time() - started:.1f}s")

    return 0


if __name__ == "__main__":
    sys.exit(main())
