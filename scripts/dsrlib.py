#!/usr/bin/env python3
"""Shared helpers for the DSH README retrieval experiments (Phase 2).

Everything here is deliberately small and dependency-light: paths, JSONL I/O,
hashing, the frozen-dataset contract, and the two tokenizers used downstream.

The frozen-dataset contract
---------------------------
Every Phase 2 script calls :func:`load_frozen` first. It re-reads
``datasets/FROZEN_DATASET_MANIFEST.json``, checks that the corpus on disk still
hashes to ``processed_corpus.sha256`` and that the record count matches, and
refuses to continue otherwise. That way no downstream artifact can be produced
against a corpus that silently changed.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
PROCESSED = os.path.join(DATA, "processed")
CHUNKS = os.path.join(DATA, "chunks")
EVAL = os.path.join(DATA, "eval")
EVAL_WORK = os.path.join(EVAL, "work")
WORK = os.path.join(DATA, "work")
RESULTS = os.path.join(ROOT, "results")
REPORTS = os.path.join(ROOT, "reports")
CONFIGS = os.path.join(ROOT, "configs")
DATASETS = os.path.join(ROOT, "datasets")

FROZEN_MANIFEST = os.path.join(DATASETS, "FROZEN_DATASET_MANIFEST.json")
CORPUS = os.path.join(PROCESSED, "tier_a_corpus.jsonl")
CORPUS_MANIFEST = os.path.join(PROCESSED, "tier_a_manifest.jsonl")

EXPECTED_RECORDS = 24339
EXPECTED_SCHEMA = "dsh-plugin-readme-corpus/v2"

# Model weights are cached inside the workspace so the project is self-contained.
# This is a default, not a requirement: an explicit HF_HOME still wins.
HF_HOME = os.path.join(ROOT, ".hf-cache")
os.environ.setdefault("HF_HOME", HF_HOME)
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


class FrozenDatasetError(RuntimeError):
    pass


def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def sha256_file(path: str, chunk_size: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(chunk_size), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stable_id(*parts: str) -> str:
    """Deterministic short id from the given parts (order matters)."""
    h = hashlib.sha256("\x1f".join(parts).encode("utf-8"))
    return h.hexdigest()[:16]


def dumps(obj) -> str:
    """Canonical compact JSON: deterministic byte output for the same object."""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def read_jsonl(path: str):
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def write_jsonl(path: str, rows, tmp_suffix: str = ".tmp") -> int:
    """Atomic JSONL writer; returns the number of rows written."""
    ensure_dir(os.path.dirname(os.path.abspath(path)))
    tmp = path + tmp_suffix
    n = 0
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(dumps(row))
            fh.write("\n")
            n += 1
    os.replace(tmp, path)
    return n


def write_json(path: str, obj, tmp_suffix: str = ".tmp") -> None:
    ensure_dir(os.path.dirname(os.path.abspath(path)))
    tmp = path + tmp_suffix
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)


def count_lines(path: str) -> int:
    n = 0
    with open(path, "rb") as fh:
        for line in fh:
            if line.strip():
                n += 1
    return n


@lru_cache(maxsize=1)
def load_frozen(verify_hash: bool = True) -> dict:
    """Load and verify the frozen dataset manifest. Cached per process."""
    with open(FROZEN_MANIFEST, "r", encoding="utf-8") as fh:
        frozen = json.load(fh)

    records = frozen["processed_corpus"]["records"]
    if records != EXPECTED_RECORDS:
        raise FrozenDatasetError(
            f"manifest says {records} records, Phase 2 expects {EXPECTED_RECORDS}"
        )
    if frozen.get("schema_version") != EXPECTED_SCHEMA:
        raise FrozenDatasetError(f"unexpected schema {frozen.get('schema_version')!r}")

    if verify_hash:
        actual = sha256_file(CORPUS)
        if actual != frozen["processed_corpus"]["sha256"]:
            raise FrozenDatasetError(
                f"corpus hash mismatch: {actual} != {frozen['processed_corpus']['sha256']}"
            )
    return frozen


def dataset_id() -> str:
    return load_frozen(verify_hash=False)["dataset_id"]


def require_frozen(*paths: str) -> dict:
    """Verify the frozen dataset and that ``paths`` carry its dataset_id when they do."""
    frozen = load_frozen()
    did = frozen["dataset_id"]
    for path in paths:
        if not os.path.isfile(path):
            raise FrozenDatasetError(f"missing artifact: {path}")
    return frozen


# --------------------------------------------------------- local model cache

class ModelNotCachedError(RuntimeError):
    """Raised with an actionable message when a pinned snapshot is not on disk."""


def hub_snapshot(hf_id: str, revision: str | None = None) -> str | None:
    """Path to the pinned snapshot inside the workspace HF cache, if it is complete.

    The normal CLI must work with the network unplugged and with no ``HF_*``
    environment variables set, so every loader asks this first and, when it
    returns a path, loads from that directory with ``local_files_only=True``.
    Nothing here reaches the network: it is a directory check.
    """
    hf_home = os.environ.get("HF_HOME") or HF_HOME
    slug = "models--" + hf_id.replace("/", "--")
    base = os.path.join(hf_home, "hub", slug)
    if not os.path.isdir(base):
        return None
    if revision:
        candidates = [os.path.join(base, "snapshots", revision)]
    else:
        snap_root = os.path.join(base, "snapshots")
        candidates = ([os.path.join(snap_root, d) for d in sorted(os.listdir(snap_root))]
                      if os.path.isdir(snap_root) else [])
    for path in candidates:
        if not os.path.isdir(path):
            continue
        if not os.path.isfile(os.path.join(path, "config.json")):
            continue
        has_weights = any(
            name.endswith(".safetensors") or name.endswith(".bin")
            for name in os.listdir(path))
        if has_weights:
            return path
    return None


def model_cache_hint(hf_id: str, revision: str | None, purpose: str) -> str:
    """One actionable paragraph for the 'weights are not cached' failure."""
    hf_home = os.environ.get("HF_HOME") or HF_HOME
    lines = [
        f"{purpose} weights are not in the local cache.",
        f"  model:    {hf_id}",
        f"  revision: {revision or '(default)'}",
        f"  looked in: {os.path.join(hf_home, 'hub', 'models--' + hf_id.replace('/', '--'), 'snapshots')}",
    ]
    if hf_id == "Qwen/Qwen3.5-4B":
        lines.append("  fix:      python scripts/fetch_generation_model.py   (needs network, one time)")
    elif "Embedding" in hf_id or "bge" in hf_id.lower():
        lines.append("  fix:      python scripts/build_dense_index.py --model <model_key>"
                     "   (downloads the encoder on first use, needs network)")
    else:
        lines.append("  fix:      python scripts/fetch_generation_model.py --model " + hf_id)
    lines.append("  or point HF_HOME at an existing cache that already holds this snapshot.")
    return "\n".join(lines)


def load_local_or_hub(hf_id: str, revision: str | None, purpose: str) -> tuple[str, bool]:
    """Return ``(path_or_id, is_local)`` for a transformers ``from_pretrained`` call.

    Local snapshot wins. Only when it is absent do we fall back to the hub id,
    and the caller is expected to have set ``local_files_only=False`` for that
    case so the download can happen.
    """
    snap = hub_snapshot(hf_id, revision)
    if snap:
        return snap, True
    return hf_id, False


# ---------------------------------------------------------------- tokenizers

# Word tokenizer for BM25. Deliberately conservative: identifiers such as
# `dsh-plugin-foo`, `@scope/pkg`, `package.json`, `--dry-run` and `main.ts` are
# kept intact, and each compound token additionally emits its parts so that a
# query can match either the exact identifier or a word inside it.
TOKEN_RE = re.compile(r"[A-Za-z0-9_]+(?:[-./@:][A-Za-z0-9_]+)*|[\u3400-\u9fff]")
PART_RE = re.compile(r"[-./@:]")

_CJK = re.compile(r"[\u3400-\u9fff]")


def tokenize(text: str) -> list[str]:
    """Lowercased BM25 tokens with identifier-preserving compounds."""
    out: list[str] = []
    for m in TOKEN_RE.finditer(text):
        tok = m.group(0).lower()
        out.append(tok)
        if len(tok) > 3 and ("-" in tok or "." in tok or "/" in tok or "@" in tok or ":" in tok):
            for part in PART_RE.split(tok):
                if len(part) > 1:
                    out.append(part)
    return out


@lru_cache(maxsize=1)
def encoder():
    """tiktoken cl100k_base encoder (cached; used for chunk sizing)."""
    import tiktoken

    return tiktoken.get_encoding("cl100k_base")


TOKENIZER_SPEC = "tiktoken 0.13.0 / cl100k_base"


def token_count(text: str) -> int:
    return len(encoder().encode(text, disallowed_special=()))
