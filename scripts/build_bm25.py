#!/usr/bin/env python3
"""Build a BM25 index over one chunk configuration.

    python scripts/build_bm25.py --config fixed_w512_o64
    python scripts/build_bm25.py --all

Writes ``data/work/index/<config_id>.npz`` plus ``.meta.json`` / ``.vocab.json``.
The index stores raw term frequencies, so k1/b are chosen at query time.
"""

from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm25  # noqa: E402
import dsrlib  # noqa: E402
from build_chunks import CONFIGS  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", choices=sorted(CONFIGS))
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    if not args.all and not args.config:
        ap.error("pass --config <id> or --all")

    frozen = dsrlib.load_frozen()
    index_dir = dsrlib.ensure_dir(os.path.join(dsrlib.WORK, "index"))
    todo = list(CONFIGS) if args.all else [args.config]

    for config_id in todo:
        chunks_path = os.path.join(dsrlib.CHUNKS, f"{config_id}.jsonl.gz")
        stats_path = os.path.join(dsrlib.CHUNKS, f"{config_id}.stats.json")
        if not os.path.isfile(chunks_path):
            print(f"missing chunks: {chunks_path}", file=sys.stderr)
            return 2
        with open(stats_path, "r", encoding="utf-8") as fh:
            stats = __import__("json").load(fh)

        t0 = time.time()
        print(f"== {config_id} ==", flush=True)
        index = bm25.build_index(chunks_path)
        out = os.path.join(index_dir, f"{config_id}.npz")
        meta = {
            "config_id": config_id,
            "dataset_id": frozen["dataset_id"],
            "chunks_file": os.path.relpath(chunks_path, dsrlib.ROOT).replace("\\", "/"),
            "chunk_stream_sha256": stats["chunk_stream_sha256"],
            "tokenizer": "dsrlib.tokenize (identifier-preserving regex, lowercased)",
            "bm25_formula": "Okapi BM25 (idf = ln(1+(N-df+0.5)/(df+0.5)))",
            "k1_default": 1.2,
            "b_default": 0.75,
            "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "build_seconds": 0,
        }
        bm25.save(index, out, meta)
        dt = time.time() - t0
        print(f"  docs={index['n_docs']:,} terms={len(index['vocab']):,} "
              f"postings={int(index['indptr'][-1]):,} avgdl={index['avgdl']:.1f} "
              f"({dt:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
