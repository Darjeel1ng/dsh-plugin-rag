#!/usr/bin/env python3
"""Phase 3A core library: dense embedding, vector index, retrieval, aggregation.

Design constraints that shaped this file
----------------------------------------
* **Model-agnostic.** Everything a model needs (HF id, pinned revision, dim,
  context cap, pooling rule, query/document prefix, compute dtype) lives in
  ``configs/dense_models.json``. There is no ``if model == ...`` anywhere.
* **Resumable.** The corpus is embedded in fixed-size shards. Each shard is a
  ``.npy`` plus a sidecar JSON carrying its own hash, row count and dim. A rerun
  after a crash skips every shard that still verifies, so no work is ever
  recomputed from zero.
* **No silent truncation.** Every encode batch counts how many inputs exceeded
  ``max_seq_length``; totals are persisted in the shard sidecars and in the index
  manifest, and the truncated chunk ids are written to a reviewable file.
* **Exact search.** The index is a dense matrix of L2-normalized vectors and
  search is a full brute-force cosine scan. No ANN, so there is no recall loss to
  bound.

All artefacts embed ``dataset_id``, the chunk-stream hash and the model revision
so a later phase can prove it is reading the index it thinks it is reading.
"""

from __future__ import annotations

import ctypes
import gzip
import hashlib
import itertools
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

# --------------------------------------------------------------------- paths

ROOT = dsrlib.ROOT
DENSE_DIR = os.path.join(dsrlib.DATA, "dense")
EMB_DIR = os.path.join(DENSE_DIR, "embeddings")
INDEX_DIR = os.path.join(DENSE_DIR, "index")
RESULTS_DIR = os.path.join(dsrlib.RESULTS, "phase3a")
MODEL_REGISTRY = os.path.join(dsrlib.CONFIGS, "dense_models.json")
EXPERIMENTS = os.path.join(dsrlib.CONFIGS, "dense_experiments.json")

# The CUDA build of torch lives inside the workspace because the ambient
# environment only ships torch+cpu. See reports/PHASE3A_REPORT.md.
TORCH_DIR = os.path.join(ROOT, ".deps", "torch_cu130")

# Model weights are cached inside the workspace so that the experiment is
# self-contained and reproducible, instead of depending on $HOME state.
os.environ.setdefault("HF_HOME", os.path.join(ROOT, ".hf-cache"))
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


def _patch_hf_symlinks() -> None:
    """Let the HF cache work without Windows symlink privileges.

    ``huggingface_hub`` links cached blobs into ``snapshots/``; creating symlinks
    on Windows needs Developer Mode or admin rights, which this session does not
    have. Falling back to a plain copy keeps byte-identical weights on disk.
    """
    try:
        import shutil

        import huggingface_hub.file_download as fd
    except Exception:
        return
    if getattr(fd, "_dsh_symlink_patch", False):
        return
    original = fd._create_symlink

    def safe_create_symlink(src_rel_or_abs, abs_dst, new_blob=False):
        try:
            return original(src_rel_or_abs, abs_dst, new_blob)
        except OSError:
            src = str(src_rel_or_abs)
            if not os.path.isabs(src):
                src = os.path.normpath(os.path.join(os.path.dirname(str(abs_dst)), src))
            shutil.copyfile(src, str(abs_dst))
            return str(abs_dst)

    fd._create_symlink = safe_create_symlink
    fd._dsh_symlink_patch = True


_patch_hf_symlinks()


def _quiet_transformers() -> None:
    """Silence 'sequence longer than model_max_length' chatter.

    We cap every batch explicitly at ``spec['max_seq_length']`` and count what
    was cut, so this warning fires once per long chunk (hundreds of thousands of
    times) without adding information.
    """
    import logging

    for name in (
        "transformers.tokenization_utils_base",
        "transformers.tokenization_utils",
        "transformers.configuration_utils",
        "transformers.modeling_utils",
    ):
        logging.getLogger(name).setLevel(logging.ERROR)


_quiet_transformers()

DEFAULT_CHUNK_CONFIG = "md_cap512"

# ------------------------------------------------------------------- torch

_TORCH = None


def torch_backend(require_cuda: bool = False):
    """Import the workspace CUDA torch build (falls back to the ambient one)."""
    global _TORCH
    if _TORCH is None:
        # torch imports _dynamo eagerly (transformers' generate path pulls it in)
        # and _dynamo creates its inductor cache under the process temp dir. On
        # this host that temp dir is the sandbox's own, so point the caches at
        # the workspace instead of failing to mkdir outside it.
        os.environ.setdefault("TORCHINDUCTOR_CACHE_DIR",
                              os.path.join(ROOT, "tmp", "torch_cache", "inductor"))
        os.environ.setdefault("TRITON_CACHE_DIR",
                              os.path.join(ROOT, "tmp", "torch_cache", "triton"))
        os.environ.setdefault("TORCH_HOME", os.path.join(ROOT, "tmp", "torch_cache", "home"))
        for var in ("TORCHINDUCTOR_CACHE_DIR", "TRITON_CACHE_DIR", "TORCH_HOME"):
            os.makedirs(os.environ[var], exist_ok=True)
        if os.path.isdir(TORCH_DIR) and TORCH_DIR not in sys.path:
            sys.path.insert(0, TORCH_DIR)
        import torch  # noqa: E402  (import after sys.path surgery, on purpose)
        _TORCH = torch
    if require_cuda and not _TORCH.cuda.is_available():
        raise RuntimeError(
            "torch has no CUDA support; expected the workspace build at "
            f"{TORCH_DIR} (torch.version.cuda={_TORCH.version.cuda!r})"
        )
    return _TORCH


def describe_device(torch=None) -> dict:
    torch = torch or torch_backend()
    info = {
        "torch": torch.__version__,
        "torch_cuda_build": torch.version.cuda,
        "cuda_available": bool(torch.cuda.is_available()),
        "torch_path": getattr(torch, "__file__", None),
    }
    if torch.cuda.is_available():
        p = torch.cuda.get_device_properties(0)
        info.update(
            device_name=p.name,
            capability=f"{p.major}.{p.minor}",
            total_memory_gb=round(p.total_memory / 1e9, 2),
            multi_processor_count=p.multi_processor_count,
        )
    return info


# ---------------------------------------------------------------- registry

def registry() -> dict:
    with open(MODEL_REGISTRY, "r", encoding="utf-8") as fh:
        return json.load(fh)


def experiments() -> dict:
    with open(EXPERIMENTS, "r", encoding="utf-8") as fh:
        return json.load(fh)


def registry_models() -> dict:
    """Primary candidates plus the documented representation variants."""
    reg = registry()
    out = dict(reg["models"])
    out.update(reg.get("variants") or {})
    return out


def model_spec(key: str) -> dict:
    models = registry_models()
    if key not in models:
        raise KeyError(f"unknown model key {key!r}; known: {sorted(models)}")
    spec = dict(models[key])
    spec["key"] = key
    return spec


def model_keys(include_variants: bool = False) -> list[str]:
    reg = registry()
    keys = list(reg["models"])
    if include_variants:
        keys += list((reg.get("variants") or {}).keys())
    return keys


# ------------------------------------------------------------- chunk corpus

def chunk_path(config: str = DEFAULT_CHUNK_CONFIG) -> str:
    return os.path.join(dsrlib.CHUNKS, f"{config}.jsonl.gz")


def chunk_stats(config: str = DEFAULT_CHUNK_CONFIG) -> dict:
    with open(os.path.join(dsrlib.CHUNKS, f"{config}.stats.json"), "r",
              encoding="utf-8") as fh:
        return json.load(fh)


def iter_chunks(config: str = DEFAULT_CHUNK_CONFIG):
    opener = gzip.open if chunk_path(config).endswith(".gz") else open
    with opener(chunk_path(config), "rt", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def chunk_ids_sha256(config: str = DEFAULT_CHUNK_CONFIG) -> str:
    """Hash of the chunk-id sequence: the join key between chunks and embeddings."""
    h = hashlib.sha256()
    first = True
    for row in iter_chunks(config):
        if not first:
            h.update(b"\n")
        h.update(row["chunk_id"].encode("utf-8"))
        first = False
    return h.hexdigest()


# --------------------------------------------------------------- resource

def ram_mb() -> dict | None:
    """Current/peak working set of this process (Win32 psapi, no psutil needed)."""
    try:
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
                ("PrivateUsage", ctypes.c_size_t),
            ]

        # GetCurrentProcess must keep its full 64-bit HANDLE: the default c_int
        # restype truncates it and every call then fails with an invalid handle.
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC),
                                               wintypes.DWORD]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL

        counters = PMC()
        counters.cb = ctypes.sizeof(PMC)
        if not psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(),
                                          ctypes.byref(counters), counters.cb):
            return None
        return {
            "current_mb": round(counters.WorkingSetSize / 1e6, 1),
            "peak_mb": round(counters.PeakWorkingSetSize / 1e6, 1),
        }
    except Exception:
        return None


def gpu_mem_mb(torch=None) -> dict | None:
    torch = torch or torch_backend()
    if not torch.cuda.is_available():
        return None
    return {
        "peak_allocated_mb": round(torch.cuda.max_memory_allocated() / 1e6, 1),
        "peak_reserved_mb": round(torch.cuda.max_memory_reserved() / 1e6, 1),
    }


# ------------------------------------------------------------------ encoder

class Encoder:
    """A loaded embedding model plus its official input-format rules."""

    def __init__(self, spec: dict, tokenizer, model, device: str, torch, dtype):
        self.spec = spec
        self.tok = tokenizer
        self.model = model
        self.device = device
        self.torch = torch
        self.dtype = dtype
        self.max_length = int(spec["max_seq_length"])
        self._forward_keys = None
        try:
            import inspect

            sig = inspect.signature(model.forward)
            self._forward_keys = set(sig.parameters)
        except Exception:
            self._forward_keys = None

    # -- input formatting ------------------------------------------------
    def format_docs(self, texts, contexts=None) -> list[str]:
        pre, suf = self.spec.get("doc_prefix", ""), self.spec.get("doc_suffix", "")
        mode = self.spec.get("doc_context")
        out = []
        for i, t in enumerate(texts):
            ctx = ""
            if mode == "heading_path" and contexts is not None:
                c = (contexts[i] or "").strip()
                if c and c != "(preamble)":
                    ctx = c + "\n"
            out.append(pre + ctx + t + suf)
        return out

    def format_queries(self, texts) -> list[str]:
        pre, suf = self.spec.get("query_prefix", ""), self.spec.get("query_suffix", "")
        return [pre + t + suf for t in texts]

    # -- one forward pass ------------------------------------------------
    def _forward(self, texts: list[str], max_length: int, stats: dict) -> np.ndarray:
        torch = self.torch
        enc = self.tok(
            texts, padding=True, truncation=False, return_tensors="pt",
            add_special_tokens=True,
        )
        lens = enc["attention_mask"].sum(dim=1)
        stats["n_texts"] += len(texts)
        stats["n_tokens"] += int(lens.sum().item())
        over = int((lens > max_length).sum().item())
        if over:
            stats["n_truncated"] += over
        if int(lens.max().item()) > max_length:
            enc = {
                k: (v[:, :max_length] if v.dim() == 2 else v)
                for k, v in enc.items()
            }
            lens = enc["attention_mask"].sum(dim=1)

        if self._forward_keys is not None:
            enc = {k: v for k, v in enc.items() if k in self._forward_keys}
        elif "token_type_ids" in enc:
            # decoder-only models do not accept token_type_ids
            enc.pop("token_type_ids", None)
        enc = {k: v.to(self.device, non_blocking=True) for k, v in enc.items()}

        with torch.inference_mode():
            out = self.model(**enc)
        h = out.last_hidden_state

        pooling = self.spec.get("pooling", "cls")
        if pooling == "cls":
            v = h[:, 0]
        elif pooling == "lasttoken":
            idx = (lens - 1).clamp(min=0).to(h.device)
            v = h[torch.arange(h.size(0), device=h.device), idx]
        elif pooling == "mean":
            mask = enc["attention_mask"].unsqueeze(-1).to(h.dtype)
            v = (h * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-9)
        else:
            raise ValueError(f"unknown pooling {pooling!r}")

        v = v.float()
        if self.spec.get("normalize", True):
            v = torch.nn.functional.normalize(v, p=2, dim=1)
        return v.cpu().numpy().astype(np.float32, copy=False)

    # -- public ----------------------------------------------------------
    def encode_queries(self, texts, batch_size: int = 64) -> np.ndarray:
        """Queries are short; no bucketing needed, order is preserved."""
        stats = {"n_texts": 0, "n_tokens": 0, "n_truncated": 0}
        formatted = self.format_queries(list(texts))
        out = []
        for i in range(0, len(formatted), batch_size):
            out.append(self._forward(formatted[i:i + batch_size], self.max_length, stats))
        return np.concatenate(out, axis=0) if out else np.zeros((0, self.spec["embedding_dim"]), np.float32)

    def encode_docs(self, texts, batch_size: int = 64, bucket: bool = True,
                    contexts=None) -> tuple[np.ndarray, dict]:
        """Document side: length-bucketed batching to cut padding waste."""
        stats = {"n_texts": 0, "n_tokens": 0, "n_truncated": 0, "truncated_index": []}
        formatted = self.format_docs(list(texts), contexts)
        n = len(formatted)
        dim = int(self.spec["embedding_dim"])
        if n == 0:
            return np.zeros((0, dim), np.float32), stats

        lengths = [len(self.tok(t, add_special_tokens=True)["input_ids"]) for t in formatted]
        stats["n_tokens"] = int(sum(lengths))
        trunc_idx = [i for i, L in enumerate(lengths) if L > self.max_length]
        stats["n_truncated"] = len(trunc_idx)
        stats["truncated_index"] = trunc_idx

        order = np.argsort(np.asarray(lengths), kind="stable")
        out = np.empty((n, dim), np.float32)
        t0 = time.time()
        done = 0
        for i in range(0, n, batch_size):
            sel = order[i:i + batch_size]
            batch = [formatted[j] for j in sel]
            out[sel] = self._forward(batch, self.max_length, {"n_texts": 0, "n_tokens": 0, "n_truncated": 0})
            done += len(sel)
        stats["encode_seconds"] = round(time.time() - t0, 3)
        return out, stats


def load_encoder(key: str, device: str | None = None, dtype: str | None = None,
                 require_cuda: bool = False) -> Encoder:
    spec = model_spec(key)
    torch = torch_backend(require_cuda=require_cuda)
    from transformers import AutoTokenizer, AutoModel

    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    dt_name = dtype or spec.get("dtype", "bfloat16")
    dt = {"bfloat16": torch.bfloat16, "float16": torch.float16, "float32": torch.float32}[dt_name]

    # Offline first: load the pinned snapshot inside the workspace cache when it
    # is complete, so a normal run never touches the network.
    src, is_local = dsrlib.load_local_or_hub(
        spec["hf_id"], spec.get("revision"), purpose=f"embedding model {key}")
    if not is_local:
        try:
            AutoTokenizer.from_pretrained(spec["hf_id"], revision=spec["revision"])
        except Exception as exc:  # noqa: BLE001
            raise dsrlib.ModelNotCachedError(
                dsrlib.model_cache_hint(spec["hf_id"], spec.get("revision"),
                                        purpose=f"embedding model {key}")
                + f"\n  underlying error: {type(exc).__name__}: {exc}") from exc
        src = spec["hf_id"]

    tok = AutoTokenizer.from_pretrained(
        src, revision=(None if is_local else spec["revision"]),
        trust_remote_code=spec.get("trust_remote_code", False),
        local_files_only=is_local,
    )
    tok.padding_side = spec.get("padding_side", "right")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token or tok.sep_token

    model = AutoModel.from_pretrained(
        src, revision=(None if is_local else spec["revision"]), dtype=dt,
        trust_remote_code=spec.get("trust_remote_code", False),
        local_files_only=is_local,
    )
    model.eval()
    model.to(device)
    enc = Encoder(spec, tok, model, device, torch, dt)
    enc.loaded_from = src
    enc.loaded_offline = is_local
    return enc


# ------------------------------------------------------- sharded embedding

def emb_dir(key: str) -> str:
    return os.path.join(EMB_DIR, key)


def index_paths(key: str) -> tuple[str, str]:
    base = os.path.join(INDEX_DIR, key)
    return base + ".npy", base + ".meta.json"


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def _write_atomic_bytes(path: str, writer) -> None:
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        writer(fh)
    os.replace(tmp, path)


def _shard_ok(prefix: str, expect_n: int, dim: int, key: str,
              chunk_slice_sha: str) -> dict | None:
    npy, meta = prefix + ".npy", prefix + ".json"
    if not (os.path.isfile(npy) and os.path.isfile(meta)):
        return None
    try:
        with open(meta, "r", encoding="utf-8") as fh:
            m = json.load(fh)
        if m.get("model_key") != key or m.get("dim") != dim or m.get("n") != expect_n:
            return None
        if m.get("chunk_ids_sha256") != chunk_slice_sha:
            return None
        if os.path.getsize(npy) != expect_n * dim * 2:
            return None
        if _sha256_file(npy) != m.get("npy_sha256"):
            return None
    except Exception:
        return None
    return m


def embed_corpus(key: str, out_key: str | None = None, config: str = DEFAULT_CHUNK_CONFIG,
                 shard_size: int = 5000, batch_size: int = 64,
                 device: str | None = None, dtype: str | None = None,
                 limit: int = 0, resume: bool = True, log=print) -> dict:
    """Embed every chunk of ``config`` with model ``key``; resumable per shard."""
    torch = torch_backend(require_cuda=(device or "").startswith("cuda") or device is None)
    spec = model_spec(key)
    dim = int(spec["embedding_dim"])
    target = emb_dir(out_key or key)
    dsrlib.ensure_dir(target)

    stats = chunk_stats(config)
    total = int(stats["total_chunks"])
    if limit:
        total = min(total, limit)
    n_shards = (total + shard_size - 1) // shard_size

    # Stream chunks once, block by block; verify + write only the shards that are
    # missing or no longer match. A fully cached run therefore never loads the
    # model at all.
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    enc = None
    written, skipped = [], []
    trunc_records: list[dict] = []
    gpu_peak = None
    n_done = 0
    buf, buf_meta = [], []

    def flush(s, s0, prefix):
        nonlocal enc, gpu_peak, buf, buf_meta
        if not buf:
            return
        if enc is None:
            log(f"  loading {spec['hf_id']} @ {spec['revision'][:8]} on "
                f"{device or ('cuda' if torch.cuda.is_available() else 'cpu')}")
            enc = load_encoder(key, device=device, dtype=dtype)
        texts = [r["text"] for r in buf]
        ids = [r["chunk_id"] for r in buf]
        contexts = ([r["heading_path"] for r in buf]
                    if spec.get("doc_context") else None)
        vecs, st = enc.encode_docs(texts, batch_size=batch_size, contexts=contexts)
        assert vecs.shape == (len(buf), dim), (vecs.shape, len(buf), dim)

        bad = ~np.isfinite(vecs)
        if bad.any():
            raise RuntimeError(f"non-finite embedding in shard {s} at rows {np.where(bad.any(1))[0][:10]}")
        norms = np.linalg.norm(vecs, axis=1)
        if spec.get("normalize", True) and (abs(norms - 1.0) > 1e-3).any():
            raise RuntimeError(f"shard {s}: unnormalised vectors (max dev {abs(norms-1).max():.2e})")

        npy = prefix + ".npy"
        arr16 = vecs.astype(np.float16)
        _write_atomic_bytes(npy, lambda fh: np.save(fh, arr16, allow_pickle=False))
        for local_idx in st["truncated_index"]:
            trunc_records.append({
                "chunk_id": ids[local_idx],
                "model_tokens": None,
                "max_length": enc.max_length,
            })
        meta = {
            "model_key": key,
            "hf_id": spec["hf_id"],
            "revision": spec["revision"],
            "dim": dim,
            "n": len(buf),
            "dtype": "float16",
            "max_length": enc.max_length,
            "pooling": spec.get("pooling"),
            "normalize": spec.get("normalize", True),
            "query_prefix": spec.get("query_prefix", ""),
            "doc_prefix": spec.get("doc_prefix", ""),
            "doc_context": spec.get("doc_context"),
            "config": config,
            "dataset_id": dsrlib.dataset_id(),
            "chunk_ids_sha256": dsrlib.sha256_text("\n".join(ids)),
            "npy_sha256": _sha256_file(npy),
            "n_truncated": int(st["n_truncated"]),
            "n_tokens": int(st["n_tokens"]),
            "encode_seconds": st.get("encode_seconds"),
            "first_chunk_id": ids[0],
            "last_chunk_id": ids[-1],
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        dsrlib.write_json(prefix + ".json", meta)
        if torch.cuda.is_available():
            g = gpu_mem_mb(torch)
            if g and g["peak_allocated_mb"] > (gpu_peak["peak_allocated_mb"] if gpu_peak else 0):
                gpu_peak = g
        written.append(meta)
        buf, buf_meta = [], []

    it = iter_chunks(config)
    for s in range(n_shards):
        expect = min(shard_size, total - s * shard_size)
        buf = list(itertools.islice(it, expect))
        if len(buf) != expect:
            raise RuntimeError(f"shard {s}: expected {expect} chunks, streamed {len(buf)}")
        prefix = os.path.join(target, f"shard_{s:05d}")
        ids_sha = dsrlib.sha256_text("\n".join(r["chunk_id"] for r in buf))
        cached = _shard_ok(prefix, expect, dim, key, ids_sha) if resume else None
        if cached is not None:
            skipped.append(cached)
            buf = []
        else:
            flush(s, s * shard_size, prefix)
            done = len(written) + len(skipped)
            if done % 5 == 0 or done == n_shards:
                log(f"  shard {done}/{n_shards} written={len(written)} reused={len(skipped)} "
                    f"elapsed={time.time() - t0:.1f}s")
    del it

    elapsed = time.time() - t0
    all_metas = []
    for s in range(n_shards):
        p = os.path.join(target, f"shard_{s:05d}")
        with open(p + ".json", "r", encoding="utf-8") as fh:
            all_metas.append(json.load(fh))

    n_embedded = sum(m["n"] for m in all_metas)
    n_tokens_total = sum(m["n_tokens"] for m in all_metas)
    n_trunc_total = sum(m["n_truncated"] for m in all_metas)
    manifest = {
        "manifest_version": "phase3a-embedding/v1",
        "model_key": key,
        "hf_id": spec["hf_id"],
        "revision": spec["revision"],
        "dim": dim,
        "dtype": "float16",
        "max_length": spec["max_seq_length"],
        "native_max_seq_length": spec["native_max_seq_length"],
        "pooling": spec.get("pooling"),
        "normalize": spec.get("normalize", True),
        "query_prefix": spec.get("query_prefix", ""),
        "doc_prefix": spec.get("doc_prefix", ""),
        "doc_context": spec.get("doc_context"),
        "chunk_config": config,
        "dataset_id": dsrlib.dataset_id(),
        "chunk_file_sha256": stats["file_sha256"],
        "chunk_stream_sha256": stats["chunk_stream_sha256"],
        "chunks": n_embedded,
        "shards": n_shards,
        "shard_size": shard_size,
        "n_tokens": int(n_tokens_total),
        "truncation": {
            "max_length": spec["max_seq_length"],
            "truncated_chunks": int(n_trunc_total),
            "truncated_rate": round(n_trunc_total / n_embedded, 6) if n_embedded else 0.0,
            "record_file": "truncated_chunks.jsonl" if trunc_records else None,
            "note": "a truncated chunk is encoded from its first max_length model tokens; "
                    "chunks beyond the window are recorded, never silently dropped",
        },
        "shard_records": [
            {"shard": i, "n": m["n"], "npy_sha256": m["npy_sha256"],
             "chunk_ids_sha256": m["chunk_ids_sha256"], "first_chunk_id": m["first_chunk_id"],
             "last_chunk_id": m["last_chunk_id"], "n_truncated": m["n_truncated"]}
            for i, m in enumerate(all_metas)
        ],
        "env": {"device": describe_device(torch), "compute_dtype": spec.get("dtype")},
        "gpu_peak": gpu_peak,
        "ram": ram_mb(),
        "timing": {
            "wall_seconds_this_run": round(elapsed, 2),
            "shards_written": len(written),
            "shards_reused": len(skipped),
        },
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    dsrlib.write_json(os.path.join(target, "manifest.json"), manifest)

    if trunc_records:
        dsrlib.write_jsonl(os.path.join(target, "truncated_chunks.jsonl"), trunc_records)
    log(f"  embedded {n_embedded:,} chunks  tokens={n_tokens_total:,}  "
        f"truncated={n_trunc_total} ({manifest['truncation']['truncated_rate']:.3%})  "
        f"in {elapsed:.1f}s")
    return manifest


def load_shards(key: str, manifest: dict | None = None) -> np.ndarray:
    """Concatenate every shard back into one (N, dim) float32 matrix."""
    target = emb_dir(key)
    if manifest is None:
        with open(os.path.join(target, "manifest.json"), "r", encoding="utf-8") as fh:
            manifest = json.load(fh)
    parts = []
    for i in range(manifest["shards"]):
        p = os.path.join(target, f"shard_{i:05d}.npy")
        parts.append(np.load(p))
    mat = np.concatenate(parts, axis=0) if parts else np.zeros((0, manifest["dim"]), np.float16)
    return mat


# -------------------------------------------------------------------- index

def build_index(key: str, config: str = DEFAULT_CHUNK_CONFIG, log=print) -> dict:
    """Materialise the persistent vector index for one model key."""
    torch = torch_backend()
    emb = emb_dir(key)
    with open(os.path.join(emb, "manifest.json"), "r", encoding="utf-8") as fh:
        em = json.load(fh)
    dsrlib.ensure_dir(INDEX_DIR)

    t0 = time.time()
    mat16 = load_shards(key, em)
    load_s = time.time() - t0
    if mat16.shape[0] != em["chunks"]:
        raise RuntimeError(f"{key}: shard matrix has {mat16.shape[0]} rows, manifest says {em['chunks']}")

    # Metadata that maps every row back to its chunk and repository.
    chunk_ids, repos, repo_of_chunk, repo_lookup = [], [], [], {}
    headings, repo_urls, readme_urls = [], [], []
    for row in iter_chunks(config):
        name = row["full_name"]
        rid = repo_lookup.get(name)
        if rid is None:
            rid = len(repo_lookup)
            repo_lookup[name] = rid
            repos.append(name)
        repo_of_chunk.append(rid)
        chunk_ids.append(row["chunk_id"])
        headings.append(row["heading_path"])
        repo_urls.append(row["repo_url"])
        readme_urls.append(row.get("readme_url"))
    if len(chunk_ids) != mat16.shape[0]:
        raise RuntimeError(f"{key}: {len(chunk_ids)} chunks vs {mat16.shape[0]} vectors")

    did = dsrlib.dataset_id()
    stats = chunk_stats(config)
    if em["chunk_stream_sha256"] != stats["chunk_stream_sha256"]:
        raise RuntimeError(f"{key}: embedding manifest was built from a different chunk stream")

    npy, metap = index_paths(key)
    t1 = time.time()
    _write_atomic_bytes(npy, lambda fh: np.save(fh, mat16, allow_pickle=False))
    write_s = time.time() - t1

    meta = {
        "index_version": "phase3a-dense-index/v1",
        "model_key": key,
        "hf_id": em["hf_id"],
        "revision": em["revision"],
        "dim": em["dim"],
        "n_docs": int(mat16.shape[0]),
        "dtype": "float16",
        "metric": "cosine (vectors L2-normalized at encode time)",
        "index_type": "exact brute-force (no ANN)",
        "pooling": em["pooling"],
        "normalize": em["normalize"],
        "max_length": em["max_length"],
        "query_prefix": em["query_prefix"],
        "doc_prefix": em["doc_prefix"],
        "doc_context": em.get("doc_context"),
        "chunk_config": config,
        "dataset_id": did,
        "chunk_stream_sha256": em["chunk_stream_sha256"],
        "chunk_ids_sha256": dsrlib.sha256_text("\n".join(chunk_ids)),
        "repo_names_sha256": dsrlib.sha256_text("\n".join(repos)),
        "npy_sha256": _sha256_file(npy),
        "npy_bytes": os.path.getsize(npy),
        "truncation": em["truncation"],
        "chunk_ids": chunk_ids,
        "repo_names": repos,
        "repo_of_chunk": repo_of_chunk,
        "heading_path": headings,
        "repo_url": repo_urls,
        "readme_url": readme_urls,
        "build": {
            "load_shards_seconds": round(load_s, 2),
            "write_index_seconds": round(write_s, 2),
            "total_seconds": round(time.time() - t0, 2),
        },
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    dsrlib.write_json(metap, meta)
    log(f"  index {key}: {meta['n_docs']:,} x {meta['dim']}  "
        f"{meta['npy_bytes']/1e6:.1f} MB  built in {meta['build']['total_seconds']}s")
    return meta


class DenseIndex:
    """Brute-force cosine index over chunk vectors."""

    def __init__(self, npy_path: str, meta: dict, mat: np.ndarray | None = None):
        self.npy_path = npy_path
        self.meta = meta
        self.chunk_ids = meta["chunk_ids"]
        self.repo_names = meta["repo_names"]
        self.repo_of_chunk = np.asarray(meta["repo_of_chunk"], dtype=np.int32)
        self.n_docs = int(meta["n_docs"])
        self.dim = int(meta["dim"])
        self.index_sha256 = meta.get("npy_sha256")
        self._mat = mat
        self.load_seconds = 0.0

    @classmethod
    def load(cls, key: str) -> "DenseIndex":
        npy, metap = index_paths(key)
        if not os.path.isfile(npy) or not os.path.isfile(metap):
            raise FileNotFoundError(f"missing dense index for {key!r}: {npy}")
        with open(metap, "r", encoding="utf-8") as fh:
            meta = json.load(fh)
        t0 = time.time()
        mat16 = np.load(npy, mmap_mode=None)
        mat = np.ascontiguousarray(mat16, dtype=np.float32)
        idx = cls(npy, meta, mat)
        idx.load_seconds = time.time() - t0
        return idx

    @property
    def mat(self) -> np.ndarray:
        if self._mat is None:
            self._mat = np.ascontiguousarray(np.load(self.npy_path), dtype=np.float32)
        return self._mat

    def search(self, qvec: np.ndarray, top_k: int = 300) -> tuple[np.ndarray, np.ndarray]:
        """Top-k chunks by cosine. Ties resolve by ascending chunk index."""
        q = np.asarray(qvec, dtype=np.float32).reshape(-1)
        scores = self.mat @ q
        k = min(top_k, scores.shape[0])
        if k < scores.shape[0]:
            part = np.argpartition(-scores, k - 1)[:k]
            order = part[np.argsort(-scores[part], kind="stable")]
        else:
            order = np.argsort(-scores, kind="stable")
        return order, scores[order]

    def search_batch(self, Q: np.ndarray, top_k: int = 300) -> tuple[np.ndarray, np.ndarray]:
        Q = np.asarray(Q, dtype=np.float32)
        S = Q @ self.mat.T
        k = min(top_k, S.shape[1])
        part = np.argpartition(-S, k - 1, axis=1)[:, :k]
        rows = np.arange(S.shape[0])[:, None]
        order = np.take_along_axis(part, np.argsort(-S[rows, part], axis=1, kind="stable"), axis=1)
        return order, np.take_along_axis(S, order, axis=1)


# -------------------------------------------------------------- aggregation

def aggregate_repos(repo_of_chunk: np.ndarray, repo_names: list[str], chunk_ids: list[str],
                    chunk_idx, chunk_scores, agg: str = "max", topn: int = 3,
                    min_score: float | None = 0.0) -> list[dict]:
    """Aggregate chunk hits into a repository ranking.

    Identical semantics to ``bm25.BM25.aggregate_repos`` for BM25 input when
    ``min_score=0.0`` (BM25 drops non-positive scores); dense retrieval passes
    ``min_score=None`` because a cosine score is legitimately negative.
    """
    buckets: dict[int, list[tuple[float, int]]] = {}
    for ci, sc in zip(np.asarray(chunk_idx).tolist(), np.asarray(chunk_scores).tolist()):
        if min_score is not None and sc <= min_score:
            continue
        rid = int(repo_of_chunk[ci])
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
            "repo": repo_names[rid],
            "score": round(float(score), 6),
            "top_chunk_id": chunk_ids[best[1]],
            "top_chunk_score": round(float(best[0]), 6),
            "n_hit_chunks": len(hits),
        })
    ranked.sort(key=lambda r: (-r["score"], r["repo"]))
    return ranked


# ------------------------------------------------------------- latency math

def percentile(values, p: float) -> float:
    if not len(values):
        return 0.0
    return float(np.percentile(np.asarray(values, dtype=np.float64), p))


def latency_summary(values_ms) -> dict:
    if not len(values_ms):
        return {}
    v = np.asarray(values_ms, dtype=np.float64)
    return {
        "n": int(v.size),
        "mean_ms": round(float(v.mean()), 3),
        "p50_ms": round(percentile(v, 50), 3),
        "p90_ms": round(percentile(v, 90), 3),
        "p95_ms": round(percentile(v, 95), 3),
        "p99_ms": round(percentile(v, 99), 3),
        "max_ms": round(float(v.max()), 3),
    }
