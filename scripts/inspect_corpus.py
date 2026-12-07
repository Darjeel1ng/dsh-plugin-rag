#!/usr/bin/env python3
"""Streaming inspection of the DSH plugin README corpus snapshot.

Read-only: this script never writes into the source snapshot. It streams
``readme_corpus.jsonl`` once (hashing the raw bytes in the same pass) and then
streams ``manifest.jsonl`` in parallel to verify the join.

Usage
-----
    python scripts/inspect_corpus.py --source <snapshot-dir> --json-out reports/inspection_stats.json

Exit code is 0 whenever the inspection completed, even if it found mismatches
against the published numbers: mismatches are data to report, not crashes.
Exit code 2 means the corpus itself could not be read/parsed at all.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter

# ---------------------------------------------------------------- reported numbers
# Values published in FINAL_REPORT.md / stats/dataset_stats.json / stats/qa_validation.json.
# Kept here as literals on purpose: the point of the inspection is to compare the
# delivered files against what the package claims about itself.
REPORTED = {
    "total_accepted": 24573,
    "tier_a": 24340,
    "tier_b": 233,
    "unique_full_name": 24573,
    "unique_content_sha256": 24573,
    "unique_repo_id": 24573,
    "records_with_commit_sha": 7054,
    "commit_coverage": 0.2871,
    "readme_bytes_total": 275016092,
    "cleaned_chars_total": 193562974,
    "readme_chars_min": 504,
    "readme_chars_median": 5288,
    "readme_chars_p90": 15704,
    "readme_chars_p99": 41589,
    "readme_chars_max": 2097323,
    "readme_chars_mean": 7877,
    "fetch_via": {"raw": 14372, "githack": 4058, "cdn": 6143},
    "readme_paths": {"README.md": 24568, "readme.md": 4, "docs/README.md": 1},
}

# Fields that carry provenance. A null here is a provenance gap worth counting.
PROVENANCE_FIELDS = [
    "discovery_sources",
    "readme_path",
    "readme_url",
    "readme_canonical_url",
    "readme_sha256",
    "content_sha256",
    "acquired_at",
    "validated_at",
    "validity",
    "tier",
    "readme_fetch_via",
    "readme_http_status",
]

SHORT_TEXT_THRESHOLDS = [0, 50, 100, 250, 500]


class CorpusError(RuntimeError):
    pass


def resolve_source(explicit: str | None, here: str) -> str:
    """Resolve the snapshot directory.

    Order: --source, corpus/source/readme_corpus.jsonl, corpus/source/SOURCE_POINTER.json,
    DSH_CORPUS_SNAPSHOT env var.
    """
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
    pointer_dir = os.path.join(here, "corpus", "source")
    candidates.append(pointer_dir)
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

    raise SystemExit(
        "could not resolve snapshot directory; pass --source <dir containing readme_corpus.jsonl>"
    )


def iter_jsonl_with_hash(path: str, hasher: "hashlib._Hash"):
    """Yield (lineno, obj_or_None, error_or_None), updating hasher with raw bytes."""
    with open(path, "rb") as fh:
        for lineno, raw in enumerate(fh, 1):
            hasher.update(raw)
            if not raw.strip():
                yield lineno, None, None
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                yield lineno, None, f"invalid utf-8: {exc}"
                continue
            try:
                yield lineno, json.loads(text), None
            except json.JSONDecodeError as exc:
                yield lineno, None, f"json: {exc}"


def percentile(sorted_vals: list[int], q: float) -> float:
    """Linear-interpolated percentile (numpy's default 'linear' method)."""
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac


def nearest_rank(sorted_vals: list[int], q: float) -> int:
    if not sorted_vals:
        return 0
    idx = max(0, min(len(sorted_vals) - 1, int(round(q * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=None, help="snapshot dir containing readme_corpus.jsonl")
    ap.add_argument("--json-out", default=None, help="write full stats JSON here")
    ap.add_argument("--max-errors", type=int, default=20, help="how many parse errors to print")
    args = ap.parse_args()

    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src = resolve_source(args.source, here)
    corpus_path = os.path.join(src, "readme_corpus.jsonl")
    manifest_path = os.path.join(src, "manifest.jsonl")
    schema_path = os.path.join(src, "schema", "schema.json")

    schema = json.load(open(schema_path, "r", encoding="utf-8"))
    required_fields = list(schema.get("required_fields", []))
    schema_version = schema.get("schema_version")
    print(f"source            : {src}")
    print(f"schema_version    : {schema_version}")
    print(f"required_fields   : {len(required_fields)}")

    hasher = hashlib.sha256()
    size_bytes = os.path.getsize(corpus_path)

    # ---------------------------------------------------------------- accumulators
    total = 0
    parse_errors: list[str] = []
    blank_lines = 0
    tier_counter: Counter = Counter()
    validity_counter: Counter = Counter()
    version_type_counter: Counter = Counter()
    fetch_via_counter: Counter = Counter()
    readme_path_counter: Counter = Counter()
    missing_field_counter: Counter = Counter()
    empty_field_counter: Counter = Counter()
    provenance_null_counter: Counter = Counter()
    schema_version_counter: Counter = Counter()
    seen_keys: set[str] = set()

    repo_ids: set[str] = set()
    full_names: set[str] = set()
    content_hashes: set[str] = set()
    readme_hashes: set[str] = set()
    dup_examples: dict[str, list[str]] = {"repo_id": [], "full_name": [], "content_sha256": []}

    lengths: list[int] = []
    readme_stats_chars_diffs: list[int] = []
    empty_readme: list[str] = []
    whitespace_only: list[str] = []
    nul_bytes: list[str] = []
    short_examples: dict[int, list[dict]] = {t: [] for t in SHORT_TEXT_THRESHOLDS}
    short_counts: Counter = Counter()

    chars_total = 0
    bytes_total = 0
    declared_bytes_total = 0
    with_commit = 0
    acquired_null = 0
    validated_null = 0

    # ---------------------------------------------------------------- single pass
    for lineno, obj, err in iter_jsonl_with_hash(corpus_path, hasher):
        if err is not None:
            if len(parse_errors) < args.max_errors:
                parse_errors.append(f"line {lineno}: {err}")
            total += 1
            continue
        if obj is None:
            blank_lines += 1
            continue
        total += 1
        seen_keys.update(obj.keys())

        for f in required_fields:
            if f not in obj or obj.get(f) is None:
                missing_field_counter[f] += 1
            elif obj.get(f) in ("", []):
                # present but empty: legal for relevance_evidence on manifest-derived
                # Tier A records, so counted separately from a true gap
                empty_field_counter[f] += 1

        repo_id = obj.get("repo_id")
        full_name = obj.get("full_name")
        content_sha = obj.get("content_sha256")
        readme_sha = obj.get("readme_sha256")

        if repo_id in repo_ids and len(dup_examples["repo_id"]) < 5:
            dup_examples["repo_id"].append(str(full_name))
        repo_ids.add(repo_id)
        if full_name in full_names and len(dup_examples["full_name"]) < 5:
            dup_examples["full_name"].append(str(full_name))
        full_names.add(full_name)
        if content_sha in content_hashes and len(dup_examples["content_sha256"]) < 5:
            dup_examples["content_sha256"].append(str(full_name))
        content_hashes.add(content_sha)
        readme_hashes.add(readme_sha)

        tier_counter[obj.get("tier")] += 1
        validity_counter[obj.get("validity")] += 1
        schema_version_counter[obj.get("schema_version")] += 1
        version_type_counter[obj.get("version_type")] += 1
        fetch_via_counter[obj.get("readme_fetch_via")] += 1
        readme_path_counter[obj.get("readme_path")] += 1

        for f in PROVENANCE_FIELDS:
            if obj.get(f) in (None, "", []):
                provenance_null_counter[f] += 1

        if obj.get("commit_sha"):
            with_commit += 1
        if not obj.get("acquired_at"):
            acquired_null += 1
        if not obj.get("validated_at"):
            validated_null += 1

        readme = obj.get("readme")
        if not isinstance(readme, str):
            empty_readme.append(str(full_name))
            n_chars = 0
        else:
            n_chars = len(readme)
            if n_chars == 0:
                empty_readme.append(str(full_name))
            elif not readme.strip():
                whitespace_only.append(str(full_name))
            if "\x00" in readme:
                nul_bytes.append(str(full_name))
        lengths.append(n_chars)
        chars_total += n_chars
        bytes_total += len(readme.encode("utf-8")) if isinstance(readme, str) else 0
        declared_bytes_total += obj.get("readme_bytes") or 0

        for t in SHORT_TEXT_THRESHOLDS:
            if n_chars < t:
                short_counts[t] += 1
        if n_chars < 500 and len(short_examples[500]) < 10:
            short_examples[500].append({"full_name": full_name, "chars": n_chars})

        declared = (obj.get("readme_stats") or {}).get("chars")
        if isinstance(declared, int):
            readme_stats_chars_diffs.append(declared - n_chars)

    corpus_sha256 = hasher.hexdigest()
    lengths_sorted = sorted(lengths)

    def pct_variants(vals: list[int], q: float) -> dict:
        """Same percentile under three common definitions, so the report can be
        reconciled on the definition rather than on the data."""
        if not vals:
            return {"nearest_rank": 0, "linear": 0.0, "int_n": 0}
        return {
            "nearest_rank": nearest_rank(vals, q),
            "linear": round(percentile(vals, q), 2),
            "int_n": vals[min(len(vals) - 1, int(q * len(vals)))],
        }

    lengths_block = {
        "count": len(lengths_sorted),
        "min": lengths_sorted[0] if lengths_sorted else 0,
        "max": lengths_sorted[-1] if lengths_sorted else 0,
        "mean": round(sum(lengths_sorted) / len(lengths_sorted), 2) if lengths_sorted else 0,
        "chars_total": chars_total,
        "declared_bytes_total": declared_bytes_total,
        "cleaned_utf8_bytes_total": bytes_total,
        "median": pct_variants(lengths_sorted, 0.5),
        "p90": pct_variants(lengths_sorted, 0.90),
        "p99": pct_variants(lengths_sorted, 0.99),
        "below_500": short_counts[500],
        "below_250": short_counts[250],
        "below_100": short_counts[100],
        "below_50": short_counts[50],
        "empty": len(empty_readme),
        "whitespace_only": len(whitespace_only),
        "with_nul_byte": len(nul_bytes),
    }

    # ---------------------------------------------------------------- manifest join
    # Both exports are written from the same ordered record list by 05_export.py;
    # verify strict 1:1 line alignment rather than assuming it.
    join = {
        "manifest_exists": os.path.isfile(manifest_path),
        "aligned_lines": 0,
        "mismatched": [],
        "manifest_only_fields": [],
        "corpus_only_fields": [],
        "field_value_diffs": [],
        "manifest_records": 0,
    }
    if join["manifest_exists"]:
        man_hasher = hashlib.sha256()
        with open(manifest_path, "rb") as mf, open(corpus_path, "rb") as cf:
            mline_iter = enumerate(mf, 1)
            for lineno, raw_c in enumerate(cf, 1):
                try:
                    mlineno, raw_m = next(mline_iter)
                except StopIteration:
                    join["mismatched"].append(f"corpus line {lineno}: manifest ended early")
                    break
                man_hasher.update(raw_m)
                join["manifest_records"] += 1
                c = json.loads(raw_c.decode("utf-8"))
                m = json.loads(raw_m.decode("utf-8"))
                if c.get("repo_id") != m.get("repo_id"):
                    if len(join["mismatched"]) < 5:
                        join["mismatched"].append(
                            f"line {lineno}: repo_id {c.get('repo_id')!r} != {m.get('repo_id')!r}"
                        )
                    continue
                c2 = {k: v for k, v in c.items() if k != "readme"}
                extra_m = set(m) - set(c2)
                extra_c = set(c2) - set(m)
                if extra_m and not join["manifest_only_fields"]:
                    join["manifest_only_fields"] = sorted(extra_m)
                if extra_c and not join["corpus_only_fields"]:
                    join["corpus_only_fields"] = sorted(extra_c)
                shared = (set(c2) & set(m)) - extra_m - extra_c
                diffs = [k for k in sorted(shared) if c2[k] != m[k]]
                if diffs and len(join["field_value_diffs"]) < 5:
                    join["field_value_diffs"].append({"line": lineno, "fields": diffs})
                join["aligned_lines"] += 1
            for _ in mline_iter:
                join["mismatched"].append("manifest has more lines than corpus")
                break
        join["manifest_sha256"] = man_hasher.hexdigest()
        join["manifest_size_bytes"] = os.path.getsize(manifest_path)

    # ---------------------------------------------------------------- vs reported
    observed = {
        "total_accepted": total,
        "tier_a": tier_counter.get("A", 0),
        "tier_b": tier_counter.get("B", 0),
        "unique_full_name": len(full_names),
        "unique_content_sha256": len(content_hashes),
        "unique_repo_id": len(repo_ids),
        "records_with_commit_sha": with_commit,
        "commit_coverage": round(with_commit / total, 4) if total else 0,
        "readme_bytes_total": declared_bytes_total,
        "cleaned_utf8_bytes_total": bytes_total,
        "cleaned_chars_total": chars_total,
        "readme_chars_min": lengths_block["min"],
        "readme_chars_median": lengths_block["median"],
        "readme_chars_p90": lengths_block["p90"],
        "readme_chars_p99": lengths_block["p99"],
        "readme_chars_max": lengths_block["max"],
        "readme_chars_mean": lengths_block["mean"],
    }
    comparisons = []
    for key, reported in REPORTED.items():
        if key in ("fetch_via", "readme_paths"):
            continue
        obs = observed.get(key)
        entry = {"metric": key, "reported": reported, "observed": obs}
        if isinstance(obs, dict):
            matched = [m for m, v in obs.items() if v == reported]
            entry["match"] = bool(matched)
            if matched:
                entry["matched_method"] = matched
        else:
            tol = 0.5 if key == "readme_chars_mean" else 0
            entry["match"] = obs is not None and abs(obs - reported) <= tol
            if entry["match"] and obs != reported:
                entry["note"] = "reported value is the rounded mean"
        comparisons.append(entry)
    for key, counter in (("fetch_via", fetch_via_counter), ("readme_paths", readme_path_counter)):
        reported = REPORTED[key]
        obs = {k: v for k, v in counter.items() if k is not None}
        if None in counter:
            obs["null"] = counter[None]
        comparisons.append(
            {
                "metric": key,
                "reported": reported,
                "observed": obs,
                "match": obs == reported,
            }
        )

    mismatches = [c for c in comparisons if not c["match"]]

    result = {
        "source": src,
        "source_readme_corpus": {
            "path": corpus_path,
            "size_bytes": size_bytes,
            "sha256": corpus_sha256,
        },
        "schema_version_in_schema_json": schema_version,
        "schema_version_observed": dict(schema_version_counter),
        "parse": {
            "records": total,
            "parse_errors_count": len(parse_errors),
            "parse_errors": parse_errors,
            "blank_lines": blank_lines,
        },
        "counts": {
            "total": total,
            "tier": dict(tier_counter),
            "validity": dict(validity_counter),
        },
        "uniqueness": {
            "unique_repo_id": len(repo_ids),
            "unique_full_name": len(full_names),
            "unique_content_sha256": len(content_hashes),
            "unique_readme_sha256": len(readme_hashes),
            "duplicate_repo_id": total - len(repo_ids),
            "duplicate_full_name": total - len(full_names),
            "duplicate_content_sha256": total - len(content_hashes),
            "duplicate_examples": dup_examples,
        },
        "fields": {
            "required_fields_declared": required_fields,
            "keys_observed_union": sorted(seen_keys),
            "keys_observed_union_count": len(seen_keys),
            "missing_or_null_required_field_counts": dict(missing_field_counter),
            "empty_but_present_required_field_counts": dict(empty_field_counter),
        },
        "readme_text": lengths_block,
        "readme_text_anomalies": {
            "empty_or_missing": empty_readme[:5],
            "empty_or_missing_count": len(empty_readme),
            "whitespace_only": whitespace_only[:5],
            "whitespace_only_count": len(whitespace_only),
            "with_nul_byte": nul_bytes[:5],
            "with_nul_byte_count": len(nul_bytes),
            "short_examples": {str(k): v for k, v in short_examples.items() if v},
            "readme_stats_chars_minus_readme_chars": {
                "records_compared": len(readme_stats_chars_diffs),
                "negative_count": sum(1 for d in readme_stats_chars_diffs if d < 0),
                "zero_count": sum(1 for d in readme_stats_chars_diffs if d == 0),
                "positive_count": sum(1 for d in readme_stats_chars_diffs if d > 0),
                "max": max(readme_stats_chars_diffs) if readme_stats_chars_diffs else 0,
            },
        },
        "provenance": {
            "null_counts": dict(provenance_null_counter),
            "acquired_at_null": acquired_null,
            "validated_at_null": validated_null,
            "readme_fetch_via": dict(fetch_via_counter),
            "readme_path": dict(readme_path_counter),
        },
        "version": {
            "version_type": dict(version_type_counter),
            "with_commit_sha": with_commit,
            "coverage": round(with_commit / total, 4) if total else 0,
        },
        "manifest_join": join,
        "reported_vs_observed": comparisons,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }

    # schema_version values actually seen in the records, collected during the single pass

    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
            fh.write("\n")

    # ---------------------------------------------------------------- console summary
    print("\n--- counts ---")
    print(f"records           : {total}")
    print(f"tier              : {dict(tier_counter)}")
    print(f"validity          : {dict(validity_counter)}")
    print(f"parse errors      : {len(parse_errors)}")
    print("\n--- uniqueness ---")
    print(f"repo_id           : {len(repo_ids)} unique ({total - len(repo_ids)} dup)")
    print(f"full_name         : {len(full_names)} unique ({total - len(full_names)} dup)")
    print(f"content_sha256    : {len(content_hashes)} unique ({total - len(content_hashes)} dup)")
    print("\n--- readme text ---")
    for k in ("min", "max", "mean", "chars_total", "declared_bytes_total"):
        print(f"{k:<22}: {lengths_block[k]}")
    for k in ("median", "p90", "p99"):
        print(f"{k:<22}: {lengths_block[k]}")
    print(f"below 500 chars   : {lengths_block['below_500']}")
    print(f"empty / ws-only   : {lengths_block['empty']} / {lengths_block['whitespace_only']}")
    print("\n--- provenance nulls ---")
    print(f"{dict(provenance_null_counter) or '{}'}")
    print("\n--- manifest join ---")
    print(f"aligned lines     : {join['aligned_lines']} / {total}")
    print(f"mismatched        : {len(join['mismatched'])}")
    print(f"field value diffs : {len(join['field_value_diffs'])}")
    print("\n--- reported vs observed ---")
    for c in comparisons:
        flag = "OK  " if c["match"] else "DIFF"
        print(f"{flag} {c['metric']:<24} reported={c['reported']!r} observed={c['observed']!r}")

    return 2 if parse_errors else 0


if __name__ == "__main__":
    sys.exit(main())
