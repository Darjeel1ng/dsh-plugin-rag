#!/usr/bin/env python3
"""Deterministic chunking of the frozen Tier A corpus.

Two families:

  fixed_token   sliding window over tiktoken tokens, with overlap
  markdown      heading-delimited sections, paragraph-packed up to a token cap,
                never intentionally cutting inside a code fence

Output (per config):

    data/chunks/<config_id>.jsonl.gz     chunk records
    data/chunks/<config_id>.stats.json   diagnostics + hashes

Chunk ids are content-addressed and deterministic:
    chunk_id = "<config_id>-" + sha256(config|full_name|index|text)[:16]

    python scripts/build_chunks.py --config fixed_w512_o64
    python scripts/build_chunks.py --all

Every run re-verifies the frozen corpus hash before doing anything.
"""

from __future__ import annotations

import argparse
import bisect
import gzip
import hashlib
import json
import os
import re
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import mdparse  # noqa: E402

CONFIGS = {
    # fixed-token family: window sizes around the corpus median section length
    "fixed_w256_o64": {"strategy": "fixed_token", "window": 256, "overlap": 64},
    "fixed_w512_o64": {"strategy": "fixed_token", "window": 512, "overlap": 64},
    # markdown family: caps below / near the 90th percentile section size
    "md_cap512": {"strategy": "markdown", "cap": 512, "min_tokens": 48},
    "md_cap1024": {"strategy": "markdown", "cap": 1024, "min_tokens": 48},
}

FENCE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")


def heading_offsets(text: str) -> tuple[list[int], list[str]]:
    """(byte offset of each heading line, heading path) in one pass over the text."""
    offs: list[int] = []
    paths: list[str] = []
    stack: list[tuple[int, str]] = []
    fence = None
    boff = 0
    for line in text.splitlines(keepends=True):
        stripped = line.rstrip("\r\n")
        m = FENCE_RE.match(stripped)
        if m:
            marker = m.group(1)[0] * 3
            if fence is None:
                fence = marker
            elif stripped.strip().startswith(fence):
                fence = None
        elif fence is None:
            h = mdparse.HEADING_RE.match(stripped)
            if h:
                level = len(h.group(1))
                title = h.group(2).strip()[:200]
                while stack and stack[-1][0] >= level:
                    stack.pop()
                stack.append((level, title))
                offs.append(boff)
                paths.append(" > ".join(t for _, t in stack))
        boff += len(line.encode("utf-8"))
    return offs, paths


def chunk_id(config_id: str, full_name: str, index: int, text: str) -> str:
    return f"{config_id}-{dsrlib.stable_id(config_id, full_name, str(index), dsrlib.sha256_text(text))}"


def split_blocks(text: str) -> list[str]:
    """Paragraph-ish blocks that never split inside a fenced code block."""
    blocks: list[str] = []
    buf: list[str] = []
    fence = None
    for line in text.splitlines(keepends=True):
        stripped = line.rstrip("\r\n")
        m = FENCE_RE.match(stripped)
        if m:
            marker = m.group(1)[0] * 3
            if fence is None:
                fence = marker
            elif stripped.strip().startswith(fence):
                fence = None
        buf.append(line)
        if fence is None and not stripped.strip():
            block = "".join(buf)
            if block.strip():
                blocks.append(block)
            buf = []
    if buf:
        block = "".join(buf)
        if block.strip():
            blocks.append(block)
    return blocks


def chunk_fixed(rec: dict, cfg: dict, enc) -> tuple[list[dict], dict]:
    text = rec["readme"]
    toks = enc.encode(text, disallowed_special=())
    if not toks:
        return [], {"empty": 1}
    win, ov = cfg["window"], cfg["overlap"]
    step = max(1, win - ov)
    min_tail = max(32, win // 8)

    ranges: list[list[int]] = []
    start = 0
    n = len(toks)
    while start < n:
        end = min(start + win, n)
        ranges.append([start, end])
        if end >= n:
            break
        start += step
    if len(ranges) > 1 and (ranges[-1][1] - ranges[-1][0]) < min_tail:
        ranges[-2][1] = ranges[-1][1]
        ranges.pop()

    byte_lens = [len(b) for b in enc.decode_tokens_bytes(toks)]
    boff = np.concatenate(([0], np.cumsum(byte_lens)))
    data = text.encode("utf-8")
    h_offs, h_paths = heading_offsets(text)

    out = []
    fence_splits = 0
    for idx, (s, e) in enumerate(ranges):
        b0, b1 = int(boff[s]), int(boff[e])
        piece = data[b0:b1].decode("utf-8", errors="replace")
        pos = bisect.bisect_right(h_offs, b0) - 1
        path = h_paths[pos] if pos >= 0 else ""
        if "```" in piece and piece.count("```") % 2 == 1:
            fence_splits += 1
        out.append({"text": piece, "heading_path": path, "tokens": e - s, "index": idx})
    return out, {"fence_splits": fence_splits}


def chunk_markdown(rec: dict, cfg: dict, enc) -> tuple[list[dict], dict]:
    text = rec["readme"]
    cap = cfg["cap"]
    min_tokens = cfg.get("min_tokens", 48)
    sections = mdparse.split_sections(text)

    pieces: list[dict] = []
    fence_splits = 0
    for s in sections:
        body = s.text
        if not body.strip():
            continue
        path = " > ".join(s.path) if s.path else "(preamble)"
        toks = enc.encode(body, disallowed_special=())
        if len(toks) <= cap:
            pieces.append({"text": body, "heading_path": path, "tokens": len(toks)})
            continue
        blocks = split_blocks(body)
        buf: list[str] = []
        buf_tok = 0
        for block in blocks:
            bt = len(enc.encode(block, disallowed_special=()))
            if bt > cap:
                # a single oversized block (usually one long code fence): token split
                if buf:
                    pieces.append({"text": "".join(buf), "heading_path": path, "tokens": buf_tok})
                    buf, buf_tok = [], 0
                btk = enc.encode(block, disallowed_special=())
                is_fence = block.lstrip().startswith("```")
                sub_count = 0
                for i in range(0, len(btk), cap):
                    sub = btk[i:i + cap]
                    stext = enc.decode(sub)
                    pieces.append({"text": stext, "heading_path": path, "tokens": len(sub)})
                    sub_count += 1
                if is_fence and sub_count > 1:
                    fence_splits += 1
                continue
            if buf_tok + bt > cap and buf:
                pieces.append({"text": "".join(buf), "heading_path": path, "tokens": buf_tok})
                buf, buf_tok = [], 0
            buf.append(block)
            buf_tok += bt
        if buf:
            pieces.append({"text": "".join(buf), "heading_path": path, "tokens": buf_tok})

    # Pack neighbouring fragments: a section smaller than a third of the cap is
    # merged forward/backward as long as the result still fits. This keeps logical
    # sections mostly intact while avoiding hundreds of 40-token chunks.
    merged: list[dict] = []
    small = max(1, cap // 3)
    for p in pieces:
        if merged and merged[-1]["tokens"] + p["tokens"] <= cap and (
                p["tokens"] < small or merged[-1]["tokens"] < small):
            merged[-1]["text"] += p["text"]
            merged[-1]["tokens"] += p["tokens"]
        else:
            merged.append(p)

    out = []
    for idx, p in enumerate(merged):
        if not p["text"].strip():
            continue
        out.append({"text": p["text"], "heading_path": p["heading_path"],
                    "tokens": p["tokens"], "index": idx})
    for i, p in enumerate(out):
        p["index"] = i
    return out, {"fence_splits": fence_splits}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", choices=sorted(CONFIGS))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="debug: only the first N repos")
    args = ap.parse_args()
    if not args.all and not args.config:
        ap.error("pass --config <id> or --all")

    frozen = dsrlib.load_frozen()
    did = frozen["dataset_id"]
    enc = dsrlib.encoder()
    dsrlib.ensure_dir(dsrlib.CHUNKS)

    todo = list(CONFIGS) if args.all else [args.config]
    summary = {}
    for config_id in todo:
        cfg = CONFIGS[config_id]
        path = os.path.join(dsrlib.CHUNKS, f"{config_id}.jsonl.gz")
        stats_path = os.path.join(dsrlib.CHUNKS, f"{config_id}.stats.json")
        tmp = path + ".tmp"

        h = hashlib.sha256()
        n_chunks = 0
        per_repo: list[int] = []
        tok_counts: list[int] = []
        text_hashes: Counter = Counter()
        repos_without_chunks = 0
        empty = 0
        oversized = 0
        fence_splits = 0
        cap = cfg.get("cap") or cfg.get("window") or 0
        limit = int(cap * 1.05) if cap else 0

        with open(tmp, "wb") as raw_fh:
            with gzip.GzipFile(fileobj=raw_fh, mode="wb", compresslevel=6, mtime=0) as gz:
                for i, rec in enumerate(dsrlib.read_jsonl(dsrlib.CORPUS)):
                    if args.limit and i >= args.limit:
                        break
                    if cfg["strategy"] == "fixed_token":
                        pieces, diag = chunk_fixed(rec, cfg, enc)
                    else:
                        pieces, diag = chunk_markdown(rec, cfg, enc)
                    fence_splits += diag.get("fence_splits", 0)
                    if not pieces:
                        repos_without_chunks += 1
                    per_repo.append(len(pieces))
                    for p in pieces:
                        txt = p["text"]
                        if not txt.strip():
                            empty += 1
                            continue
                        tok = p["tokens"]
                        tok_counts.append(tok)
                        if limit and tok > limit:
                            oversized += 1
                        th = dsrlib.sha256_text(txt)
                        text_hashes[th] += 1
                        cid = chunk_id(config_id, rec["full_name"], p["index"], txt)
                        row = {
                            "chunk_id": cid,
                            "repo_id": rec["repo_id"],
                            "full_name": rec["full_name"],
                            "repo_url": rec["repo_url"],
                            "content_sha256": rec["content_sha256"],
                            "readme_sha256": rec["readme_sha256"],
                            "chunk_index": p["index"],
                            "heading_path": p["heading_path"],
                            "text": txt,
                            "token_count": tok,
                            "char_count": len(txt),
                            "readme_url": rec.get("readme_url"),
                            "readme_canonical_url": rec.get("readme_canonical_url"),
                            "chunking_strategy": cfg["strategy"],
                            "chunking_params": {k: v for k, v in cfg.items() if k != "strategy"},
                            "config_id": config_id,
                            "dataset_id": did,
                        }
                        line = (dsrlib.dumps(row) + "\n").encode("utf-8")
                        h.update(line)
                        gz.write(line)
                        n_chunks += 1
                    if (i + 1) % 2000 == 0:
                        print(f"  {config_id}: {i + 1} repos, {n_chunks} chunks", flush=True)
        os.replace(tmp, path)

        per_repo_arr = np.array(per_repo or [0])
        tok_arr = np.array(sorted(tok_counts or [0]))
        dup = sum(c - 1 for c in text_hashes.values() if c > 1)
        stats = {
            "config_id": config_id,
            "strategy": cfg["strategy"],
            "params": {k: v for k, v in cfg.items() if k != "strategy"},
            "dataset_id": did,
            "tokenizer": dsrlib.TOKENIZER_SPEC,
            "repos": len(per_repo),
            "total_chunks": n_chunks,
            "chunks_per_repo": {
                "mean": round(float(per_repo_arr.mean()), 2),
                "median": float(np.median(per_repo_arr)),
                "p90": float(np.percentile(per_repo_arr, 90)),
                "max": int(per_repo_arr.max()),
            },
            "tokens": {
                "median": float(np.median(tok_arr)),
                "p90": float(np.percentile(tok_arr, 90)),
                "max": int(tok_arr.max()),
                "mean": round(float(tok_arr.mean()), 1),
                "total": int(tok_arr.sum()),
            },
            "empty_chunks": empty,
            "repos_without_chunks": repos_without_chunks,
            "oversized_chunks": oversized,
            "duplicate_chunks": dup,
            "code_fence_splits": fence_splits,
            "chunk_stream_sha256": h.hexdigest(),
            "file_sha256": dsrlib.sha256_file(path),
            "file_bytes": os.path.getsize(path),
        }
        dsrlib.write_json(stats_path, stats)
        summary[config_id] = stats
        print(f"{config_id:<16} chunks={n_chunks:>8,}  repo_med={stats['chunks_per_repo']['median']:.0f}"
              f"  tok_med={stats['tokens']['median']:.0f}  dup={dup}  fence_split={fence_splits}"
              f"  sha={stats['chunk_stream_sha256'][:12]}")

    dsrlib.write_json(os.path.join(dsrlib.CHUNKS, "CHUNKS_SUMMARY.json"), summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
