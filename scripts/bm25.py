#!/usr/bin/env python3
"""A small, deterministic Okapi BM25 over chunk text.

Why hand-rolled instead of a library: the index has to be memory-bounded for
~200k chunks, the tokenizer has to preserve technical identifiers, and every
number in the report needs to be explainable. The scoring code below is the
textbook formula:

    idf(t)   = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))
    score(q,d) = sum_t idf(t) * tf(t,d) * (k1 + 1)
                          / (tf(t,d) + k1 * (1 - b + b * dl(d) / avgdl))

The index stores raw term frequencies only, so k1/b can be varied at query time
without rebuilding. Ties are broken by chunk order (which is corpus order), so
outputs are reproducible.
"""

from __future__ import annotations

import gzip
import json
import os
import sys
from array import array
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402


def iter_chunks(path: str):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def build_index(chunks_path: str, progress_every: int = 25000) -> dict:
    """Single pass over chunks; returns arrays ready for :func:`save`."""
    vocab: dict[str, int] = {}
    df = array("i")
    t_ids = array("i")
    c_ids = array("i")
    tfs = array("i")
    doc_len = array("i")
    repo_of_chunk = array("i")
    chunk_ids: list[str] = []
    repo_names: list[str] = []
    repo_lookup: dict[str, int] = {}

    n = 0
    for row in iter_chunks(chunks_path):
        toks = dsrlib.tokenize(row["text"])
        doc_len.append(len(toks))
        name = row["full_name"]
        rid = repo_lookup.get(name)
        if rid is None:
            rid = len(repo_names)
            repo_lookup[name] = rid
            repo_names.append(name)
        repo_of_chunk.append(rid)
        chunk_ids.append(row["chunk_id"])
        for term, c in Counter(toks).items():
            tid = vocab.get(term)
            if tid is None:
                tid = len(vocab)
                vocab[term] = tid
                df.append(0)
            df[tid] += 1
            t_ids.append(tid)
            c_ids.append(n)
            tfs.append(c)
        n += 1
        if n % progress_every == 0:
            print(f"  indexed {n:,} chunks, {len(vocab):,} terms, {len(t_ids):,} postings",
                  flush=True)

    t = np.frombuffer(t_ids, dtype=np.int32)
    c = np.frombuffer(c_ids, dtype=np.int32)
    f = np.frombuffer(tfs, dtype=np.int32)
    order = np.argsort(t, kind="stable")
    t_sorted = t[order]
    indices = c[order]
    data = f[order].astype(np.uint16)

    n_terms = len(vocab)
    counts = np.bincount(t_sorted.astype(np.int64), minlength=n_terms)
    indptr = np.zeros(n_terms + 1, dtype=np.int64)
    np.cumsum(counts, out=indptr[1:])

    dl = np.frombuffer(doc_len, dtype=np.int32)
    roc = np.frombuffer(repo_of_chunk, dtype=np.int32)
    return {
        "vocab": vocab,
        "df": np.frombuffer(df, dtype=np.int32),
        "indptr": indptr,
        "indices": indices.astype(np.int32),
        "tf": data,
        "doc_len": dl.astype(np.int32),
        "repo_of_chunk": roc.astype(np.int32),
        "chunk_ids": chunk_ids,
        "repo_names": repo_names,
        "n_docs": n,
        "avgdl": float(dl.mean()) if n else 0.0,
    }


def save(index: dict, path: str, meta: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp.npz"
    np.savez_compressed(
        tmp,
        indptr=index["indptr"],
        indices=index["indices"],
        tf=index["tf"],
        doc_len=index["doc_len"],
        repo_of_chunk=index["repo_of_chunk"],
        df=index["df"],
    )
    os.replace(tmp, path)

    # the vocabulary is too big for the meta JSON; keep it in its own file
    vocab_path = os.path.splitext(path)[0] + ".vocab.json"
    vocab_tmp = vocab_path + ".tmp"
    with open(vocab_tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(index["vocab"], fh, ensure_ascii=False)
    os.replace(vocab_tmp, vocab_path)

    meta = dict(meta)
    meta.update({
        "n_docs": index["n_docs"],
        "avgdl": index["avgdl"],
        "n_terms": len(index["vocab"]),
        "postings": int(index["indptr"][-1]),
        "index_file": os.path.basename(path),
        "index_sha256": dsrlib.sha256_file(path),
        "vocab_file": os.path.basename(vocab_path),
        "vocab_sha256": dsrlib.sha256_file(vocab_path),
        "chunk_ids_sha256": dsrlib.sha256_text("\n".join(index["chunk_ids"])),
        "repo_names_sha256": dsrlib.sha256_text("\n".join(index["repo_names"])),
        "chunk_ids": index["chunk_ids"],
        "repo_names": index["repo_names"],
    })
    meta["vocab"] = None  # kept out of the JSON; loaded from vocab_file
    dsrlib.write_json(os.path.splitext(path)[0] + ".meta.json", meta)


class BM25:
    def __init__(self, path: str, meta: dict):
        z = np.load(path)
        self.indptr = z["indptr"]
        self.indices = z["indices"]
        self.tf = z["tf"]
        self.doc_len = z["doc_len"]
        self.repo_of_chunk = z["repo_of_chunk"]
        self.df = z["df"]
        self.vocab = meta.get("vocab")
        self.chunk_ids = meta["chunk_ids"]
        self.repo_names = meta["repo_names"]
        self.n_docs = int(meta["n_docs"])
        self.avgdl = float(meta["avgdl"])
        self.index_sha256 = meta.get("index_sha256")
        self.idf_cache: dict[int, float] = {}

    @classmethod
    def load(cls, path: str) -> "BM25":
        meta_path = os.path.splitext(path)[0] + ".meta.json"
        with open(meta_path, "r", encoding="utf-8") as fh:
            meta = json.load(fh)
        vocab_path = os.path.join(os.path.dirname(meta_path), meta["vocab_file"])
        with open(vocab_path, "r", encoding="utf-8") as fh:
            meta["vocab"] = json.load(fh)
        return cls(path, meta)

    def idf(self, tid: int) -> float:
        v = self.idf_cache.get(tid)
        if v is None:
            df = float(self.df[tid])
            v = float(np.log(1.0 + (self.n_docs - df + 0.5) / (df + 0.5)))
            self.idf_cache[tid] = v
        return v

    def chunk_scores(self, query: str, k1: float = 1.2, b: float = 0.75) -> np.ndarray:
        toks = sorted(set(dsrlib.tokenize(query)))
        rows_parts = []
        vals_parts = []
        for tok in toks:
            tid = self.vocab.get(tok)
            if tid is None:
                continue
            s, e = int(self.indptr[tid]), int(self.indptr[tid + 1])
            if s == e:
                continue
            cidx = self.indices[s:e]
            tf = self.tf[s:e].astype(np.float32)
            K = k1 * (1.0 - b + b * self.doc_len[cidx] / self.avgdl)
            contrib = self.idf(tid) * tf * (k1 + 1.0) / (tf + K)
            rows_parts.append(cidx)
            vals_parts.append(contrib)
        if not rows_parts:
            return np.zeros(self.n_docs, dtype=np.float32)
        rows = np.concatenate(rows_parts)
        vals = np.concatenate(vals_parts)
        return np.bincount(rows, weights=vals, minlength=self.n_docs).astype(np.float32)

    def search_chunks(self, query: str, top_k: int = 300,
                      k1: float = 1.2, b: float = 0.75) -> tuple[np.ndarray, np.ndarray]:
        scores = self.chunk_scores(query, k1=k1, b=b)
        if top_k >= self.n_docs:
            idx = np.argsort(-scores, kind="stable")
        else:
            part = np.argpartition(-scores, top_k)[:top_k]
            idx = part[np.argsort(-scores[part], kind="stable")]
        return idx, scores[idx]

    def aggregate_repos(self, chunk_idx: np.ndarray, chunk_scores: np.ndarray,
                        agg: str = "max", topn: int = 3) -> list[dict]:
        """Aggregate chunk hits into a repo ranking (deterministic tie-break)."""
        buckets: dict[int, list[tuple[float, int]]] = {}
        for ci, sc in zip(chunk_idx.tolist(), chunk_scores.tolist()):
            if sc <= 0:
                continue
            rid = int(self.repo_of_chunk[ci])
            buckets.setdefault(rid, []).append((sc, ci))
        ranked = []
        for rid, hits in buckets.items():
            if agg == "max":
                score = hits[0][0]
                used = hits[:1]
            elif agg == "top3mean":
                top = hits[:topn]
                score = sum(s for s, _ in top) / len(top)
                used = top
            elif agg == "sum":
                score = sum(s for s, _ in hits)
                used = hits[:1]
            else:
                raise ValueError(f"unknown aggregation {agg!r}")
            best = max(used, key=lambda x: x[0])
            ranked.append({
                "repo": self.repo_names[rid],
                "score": round(float(score), 6),
                "top_chunk_id": self.chunk_ids[best[1]],
                "top_chunk_score": round(float(best[0]), 6),
                "n_hit_chunks": len(hits),
            })
        ranked.sort(key=lambda r: (-r["score"], r["repo"]))
        return ranked
