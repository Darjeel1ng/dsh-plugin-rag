#!/usr/bin/env python3
"""Recompute every sha256 recorded in an artifact manifest and report drift.

Phase manifests (``results/*/PHASE*_ARTIFACTS.json``) record the byte size and
sha256 of every input, script, config and output.  A manifest is only useful if
it can be checked, so this script walks the same sections, rehashes the files on
disk and writes a machine-readable verification report next to the manifest.

    python scripts/verify_manifest.py results/phase3c/PHASE3C1_ARTIFACTS.json
    python scripts/verify_manifest.py results/phase3d_test/PHASE3D_ARTIFACTS.json --out ...

Exit status is 0 only when every recorded hash matches.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

SECTIONS = ("scripts", "configs", "v31_qrels", "review_records", "results", "reports",
            "control", "pool", "rankings", "judgments", "qrels", "tables", "protocol")
SINGLE = ("edge_cases",)


def entries(manifest: dict):
    out = []
    for sec in SECTIONS:
        for e in manifest.get(sec) or []:
            if isinstance(e, dict) and e.get("path"):
                out.append((sec, e))
    for sec in SINGLE:
        e = manifest.get(sec)
        if isinstance(e, dict) and e.get("path"):
            out.append((sec, e))
    return out


def verify(manifest_path: str, out_path: str | None = None) -> dict:
    manifest_path = os.path.abspath(manifest_path)
    with open(manifest_path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    rows = []
    for sec, e in entries(manifest):
        p = os.path.join(dsrlib.ROOT, e["path"].replace("/", os.sep))
        row = {"section": sec, "path": e["path"], "expected_sha256": e.get("sha256"),
               "expected_bytes": e.get("bytes")}
        if not os.path.isfile(p):
            row.update(status="missing", actual_sha256=None, actual_bytes=None)
        else:
            actual = dsrlib.sha256_file(p)
            size = os.path.getsize(p)
            row.update(actual_sha256=actual, actual_bytes=size,
                       status="ok" if actual == e.get("sha256") else "drift")
        rows.append(row)

    checked = len(rows)
    ok = sum(1 for r in rows if r["status"] == "ok")
    drift = [r for r in rows if r["status"] == "drift"]
    missing = [r for r in rows if r["status"] == "missing"]
    report = {
        "verification_version": "manifest-verify/v1",
        "verified_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "manifest": os.path.relpath(manifest_path, dsrlib.ROOT).replace("\\", "/"),
        "manifest_sha256": dsrlib.sha256_file(manifest_path),
        "checked": checked, "ok": ok, "drift": len(drift), "missing": len(missing),
        "all_ok": checked > 0 and ok == checked,
        "entries": rows,
        "drift_entries": drift,
    }
    if out_path:
        dsrlib.write_json(out_path, report)
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    rep = verify(args.manifest, args.out)
    for r in rep["entries"]:
        if r["status"] != "ok":
            print(f"[{r['status'].upper()}] {r['path']}")
    print(f"{rep['ok']}/{rep['checked']} entries match  ({rep['drift']} drift, "
          f"{rep['missing']} missing)")
    print(f"manifest sha256 {rep['manifest_sha256']}")
    return 0 if rep["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
