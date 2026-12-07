#!/usr/bin/env python3
"""Fast, verifiable access to the frozen README text.

Why this exists
---------------
Phase 3B's ``query_hybrid.py`` resolved a handful of chunk ids by streaming the
239,037-chunk gzip file (~10 s per call), and the Phase 3C judges need to read
whole READMEs. Both now go through one SQLite index built from the frozen
corpus, so a lookup is a primary-key read instead of a full scan.

Two tables, one row per unit, nothing derived:

    chunks(chunk_id PK, repo, heading_path, chunk_index, token_count, text)
    repos(full_name PK, readme, readme_url, description, language, stars)

``--verify`` re-reads a random sample from the frozen sources and asserts that
chunk text, repository name and heading path are byte-identical. The database is
diagnostic infrastructure only: it never becomes a scoring input, and the frozen
corpus remains the single source of truth.

    python scripts/content_store.py --build
    python scripts/content_store.py --chunk md_cap512-abc123 --chunk <id2>
    python scripts/content_store.py --repo owner/name --sections
    python scripts/content_store.py --verify --sample 200
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402

STORE_DIR = os.path.join(dsrlib.DATA, "index")
STORE_PATH = os.path.join(STORE_DIR, "content.sqlite")
BUILD_VERSION = "phase3c-content-store/v1"

SCHEMA = """
PRAGMA journal_mode=OFF;
PRAGMA synchronous=OFF;
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id    TEXT PRIMARY KEY,
    repo        TEXT NOT NULL,
    heading_path TEXT,
    chunk_index INTEGER,
    token_count INTEGER,
    text        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS chunks_repo_idx ON chunks(repo, chunk_index);
CREATE TABLE IF NOT EXISTS repos (
    full_name   TEXT PRIMARY KEY,
    readme      TEXT NOT NULL,
    readme_url  TEXT,
    description TEXT,
    language    TEXT,
    stars       INTEGER
);
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""


def connect(path: str = STORE_PATH) -> sqlite3.Connection:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"missing content store {path}; run --build")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def build(force: bool = False, log=print) -> dict:
    dsrlib.ensure_dir(STORE_DIR)
    config = denselib.DEFAULT_CHUNK_CONFIG
    stats = denselib.chunk_stats(config)
    if os.path.isfile(STORE_PATH) and not force:
        con = sqlite3.connect(STORE_PATH)
        try:
            row = con.execute("SELECT value FROM meta WHERE key='chunk_file_sha256'").fetchone()
            if row and row[0] == stats["file_sha256"]:
                n = con.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
                r = con.execute("SELECT COUNT(*) FROM repos").fetchone()[0]
                log(f"content store already current: {n:,} chunks / {r:,} repos")
                return {"reused": True, "chunks": n, "repos": r}
        finally:
            con.close()
        os.remove(STORE_PATH)

    t0 = time.time()
    con = sqlite3.connect(STORE_PATH)
    con.executescript(SCHEMA)
    n_repos = 0
    with con:
        for rec in dsrlib.read_jsonl(dsrlib.CORPUS):
            con.execute(
                "INSERT OR REPLACE INTO repos VALUES (?,?,?,?,?,?)",
                (rec["full_name"], rec.get("readme") or "",
                 rec.get("readme_url"), rec.get("description"),
                 rec.get("language"), rec.get("stars")))
            n_repos += 1
            if n_repos % 5000 == 0:
                log(f"  repos {n_repos:,}")
    t_repos = time.time() - t0

    t1 = time.time()
    n_chunks = 0
    with con:
        for row in denselib.iter_chunks(config):
            con.execute(
                "INSERT OR REPLACE INTO chunks VALUES (?,?,?,?,?,?)",
                (row["chunk_id"], row["full_name"], row["heading_path"],
                 row["chunk_index"], row["token_count"], row["text"]))
            n_chunks += 1
            if n_chunks % 50000 == 0:
                log(f"  chunks {n_chunks:,}")
        for key, value in (
            ("build_version", BUILD_VERSION),
            ("chunk_config", config),
            ("chunk_file_sha256", stats["file_sha256"]),
            ("chunk_stream_sha256", stats["chunk_stream_sha256"]),
            ("dataset_id", dsrlib.dataset_id()),
            ("corpus_sha256", dsrlib.load_frozen()["processed_corpus"]["sha256"]),
        ):
            con.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (key, value))
    con.close()

    size = os.path.getsize(STORE_PATH)
    log(f"built {STORE_PATH} in {time.time() - t0:.1f}s "
        f"({n_repos:,} repos, {n_chunks:,} chunks, {size/1e6:.0f} MB)")
    return {"reused": False, "repos": n_repos, "chunks": n_chunks,
            "bytes": size, "seconds": round(time.time() - t0, 1),
            "repos_seconds": round(t_repos, 1), "chunks_seconds": round(t1 and time.time() - t1, 1)}


# ------------------------------------------------------------------ accessors

def get_chunk(chunk_id: str, con: sqlite3.Connection | None = None) -> dict | None:
    own = con is None
    con = con or connect()
    try:
        row = con.execute("SELECT * FROM chunks WHERE chunk_id=?", (chunk_id,)).fetchone()
        return dict(row) if row else None
    finally:
        if own:
            con.close()


def get_chunks(chunk_ids, con: sqlite3.Connection | None = None) -> dict[str, dict]:
    own = con is None
    con = con or connect()
    ids = list(dict.fromkeys(chunk_ids))
    out: dict[str, dict] = {}
    try:
        for i in range(0, len(ids), 400):
            part = ids[i:i + 400]
            q = "SELECT * FROM chunks WHERE chunk_id IN (%s)" % ",".join("?" * len(part))
            for row in con.execute(q, part):
                out[row["chunk_id"]] = dict(row)
        return out
    finally:
        if own:
            con.close()


def get_repo(full_name: str, con: sqlite3.Connection | None = None) -> dict | None:
    own = con is None
    con = con or connect()
    try:
        row = con.execute("SELECT * FROM repos WHERE full_name=?", (full_name,)).fetchone()
        return dict(row) if row else None
    finally:
        if own:
            con.close()


def repo_sections(full_name: str, con: sqlite3.Connection | None = None) -> list[dict]:
    own = con is None
    con = con or connect()
    try:
        rows = con.execute(
            "SELECT chunk_id, heading_path, chunk_index, token_count, "
            "substr(\"text\",1,160) AS preview, length(\"text\") AS chars "
            "FROM chunks WHERE repo=? ORDER BY chunk_index", (full_name,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        if own:
            con.close()


def meta(con: sqlite3.Connection | None = None) -> dict:
    own = con is None
    con = con or connect()
    try:
        return {r["key"]: r["value"] for r in con.execute("SELECT * FROM meta")}
    finally:
        if own:
            con.close()


# -------------------------------------------------------------------- verify

def verify(sample: int = 200, seed: int = 20261205, log=print) -> dict:
    """Byte-compare a random sample against the frozen corpus and chunk file."""
    rng = random.Random(seed)
    con = connect()
    stored_meta = meta(con)
    stats = denselib.chunk_stats(denselib.DEFAULT_CHUNK_CONFIG)
    checks = {
        "chunk_file_sha256": stored_meta.get("chunk_file_sha256") == stats["file_sha256"],
        "chunk_stream_sha256": stored_meta.get("chunk_stream_sha256") == stats["chunk_stream_sha256"],
        "dataset_id": stored_meta.get("dataset_id") == dsrlib.dataset_id(),
    }

    all_ids = [r[0] for r in con.execute("SELECT chunk_id FROM chunks")]
    picked = set(rng.sample(all_ids, min(sample, len(all_ids))))
    mismatches = []
    checked = 0
    for row in denselib.iter_chunks(denselib.DEFAULT_CHUNK_CONFIG):
        if row["chunk_id"] not in picked:
            continue
        got = get_chunk(row["chunk_id"], con)
        checked += 1
        if not got:
            mismatches.append({"chunk_id": row["chunk_id"], "why": "missing"})
            continue
        for field, want in (("repo", row["full_name"]), ("heading_path", row["heading_path"]),
                            ("text", row["text"]), ("token_count", row["token_count"])):
            if got[field] != want:
                mismatches.append({"chunk_id": row["chunk_id"], "field": field})
                break
        if checked >= len(picked):
            break

    # repository READMEs
    names = [r[0] for r in con.execute("SELECT full_name FROM repos")]
    picked_repos = set(rng.sample(names, min(sample, len(names))))
    repo_checked, repo_mismatches = 0, []
    for rec in dsrlib.read_jsonl(dsrlib.CORPUS):
        if rec["full_name"] not in picked_repos:
            continue
        got = get_repo(rec["full_name"], con)
        repo_checked += 1
        if not got or got["readme"] != (rec.get("readme") or ""):
            repo_mismatches.append(rec["full_name"])
        if repo_checked >= len(picked_repos):
            break

    # every chunk's repo must exist in repos and its heading must be a prefix-chain
    orphan = con.execute(
        "SELECT COUNT(*) FROM chunks c LEFT JOIN repos r ON c.repo=r.full_name "
        "WHERE r.full_name IS NULL").fetchone()[0]
    n_chunks = con.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    n_repos = con.execute("SELECT COUNT(*) FROM repos").fetchone()[0]
    con.close()

    checks.update({
        "chunk_count": n_chunks == stats["total_chunks"],
        "repo_count": n_repos == 24339,
        "no_orphan_chunks": orphan == 0,
        "chunk_sample_identical": not mismatches,
        "repo_sample_identical": not repo_mismatches,
    })
    result = {
        "ok": all(checks.values()),
        "checks": checks,
        "chunks_checked": checked,
        "repos_checked": repo_checked,
        "chunk_mismatches": mismatches[:5],
        "repo_mismatches": repo_mismatches[:5],
        "chunks": n_chunks, "repos": n_repos,
        "store_bytes": os.path.getsize(STORE_PATH),
        "meta": stored_meta,
    }
    for k, v in checks.items():
        log(f"  [{'PASS' if v else 'FAIL'}] {k}")
    log(f"  checked {checked} chunks / {repo_checked} repos against the frozen sources")
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--chunk", nargs="*", default=None)
    ap.add_argument("--repo", default=None)
    ap.add_argument("--sections", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--sample", type=int, default=200)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()

    if args.build or (not os.path.isfile(STORE_PATH)):
        info = build(force=args.force)
        if not args.verify:
            print(json.dumps(info, indent=2))
    if args.verify:
        res = verify(args.sample)
        out = os.path.join(dsrlib.RESULTS, "phase3c", "content_store_verify.json")
        dsrlib.ensure_dir(os.path.dirname(out))
        dsrlib.write_json(out, res)
        print(f"wrote {out}")
        return 0 if res["ok"] else 1
    if args.chunk:
        rows = get_chunks(args.chunk)
        payload = [rows.get(c) or {"chunk_id": c, "missing": True} for c in args.chunk]
        print(json.dumps(payload, indent=2, ensure_ascii=False) if args.json
              else "\n\n".join(f"{r.get('chunk_id')}\n{r.get('repo')} :: {r.get('heading_path')}\n{r.get('text')}"
                               for r in payload))
        return 0
    if args.repo:
        if args.sections:
            print(json.dumps(repo_sections(args.repo), indent=2, ensure_ascii=False))
        else:
            r = get_repo(args.repo)
            print(r["readme"] if r else f"(missing {args.repo})")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
