#!/usr/bin/env python3
"""Local generation backends for the Phase 4A answer entry point.

One model, one backend, one prompt path. The backend boundary exists so that the
RAG half (evidence selection, citation numbering, validation) can be exercised
without a GPU, and so that swapping the model later is a constructor change
rather than a rewrite.

Primary backend: ``transformers`` on the RTX 5070, bf16, no quantization.
The candidate is ``Qwen/Qwen3.5-4B`` at the revision pinned in
``configs/generation_models.json``. Measured on this machine: 4.21 B params,
9.3 GB of weights, 18.4 tok/s warm decode once CUDA kernels are warm (the first
call pays ~15 s of warm-up, which is why cold start is reported separately).

The model is a hybrid-attention checkpoint (linear attention every 4th layer).
``flash-linear-attention``/``causal-conv1d`` are not installed on Windows, so
transformers falls back to a pure-PyTorch implementation; that is the speed
measured above, and it is fast enough for a CLI acceptance run.

Thinking is disabled through the chat template (``enable_thinking=False``).
``<think>`` blocks are stripped if a future revision emits one anyway, and the
raw text is kept in the record so the strip can be audited.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

CONFIG_PATH = os.path.join(dsrlib.CONFIGS, "generation_models.json")


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def spec(key: str = "qwen3_5_4b") -> dict:
    cfg = load_config()
    models = cfg["models"]
    if key not in models:
        raise KeyError(f"unknown generation model {key!r}; known {sorted(models)}")
    out = dict(models[key])
    out["key"] = key
    out["decode_params"] = cfg.get("decode", {})
    return out


# --------------------------------------------------------------------- base

class Backend:
    name = "base"
    model_id = None
    revision = None

    def describe(self) -> dict:
        raise NotImplementedError

    def count_tokens(self, messages: list[dict]) -> int:
        raise NotImplementedError

    def count_text(self, text: str) -> int:
        raise NotImplementedError

    def generate(self, messages: list[dict], max_new_tokens: int = 900,
                 do_sample: bool = False) -> dict:
        raise NotImplementedError

    def close(self) -> None:
        pass


# ------------------------------------------------------------------ dummy

class DummyBackend(Backend):
    """No-GPU backend for pipeline tests. Never used for acceptance numbers."""

    name = "dummy"
    model_id = "dummy/extractive"
    revision = "0"
    system_note = ("This is a pipeline-test backend: it echoes the first evidence block "
                   "instead of calling a model.")

    def describe(self) -> dict:
        return {"backend": self.name, "model": self.model_id, "revision": self.revision,
                "warning": "NOT a real model; citations are mechanically valid but not generated"}

    def count_tokens(self, messages: list[dict]) -> int:
        text = "\n".join(m.get("content") or "" for m in messages)
        return len(dsrlib.tokenize(text))

    def count_text(self, text: str) -> int:
        return len(dsrlib.tokenize(text))

    def generate(self, messages: list[dict], max_new_tokens: int = 900,
                 do_sample: bool = False) -> dict:
        t0 = time.perf_counter()
        user = messages[-1]["content"]
        anchor = user.split("Question:", 1)[0]
        blocks = [ln for ln in anchor.splitlines() if ln.startswith("[")]
        numbered = sorted({int(ln[1:ln.index("]")]) for ln in blocks if ln[1:ln.index("]")].isdigit()})
        used = numbered[:1] or [1]
        text = "（pipeline test）The first evidence block is cited here " + \
               "".join(f"[{n}]" for n in used) + "."
        return {"text": text, "raw_text": text, "thinking": "",
                "prompt_tokens": self.count_tokens(messages), "completion_tokens": 18,
                "ttft_ms": round((time.perf_counter() - t0) * 1000, 2),
                "generation_ms": round((time.perf_counter() - t0) * 1000, 2),
                "tokens_per_sec": 0.0, "finish_reason": "dummy"}


# ------------------------------------------------------------ transformers

class TransformersBackend(Backend):
    """Qwen3.5 (or any causal LM) in bf16 on CUDA via transformers."""

    name = "transformers"

    def __init__(self, key: str = "qwen3_5_4b", device: str | None = None,
                 dtype: str | None = None, enable_thinking: bool | None = None,
                 log=print):
        import denselib

        self.spec = spec(key)
        self.model_id = self.spec["hf_id"]
        self.revision = self.spec["revision"]
        self.enable_thinking = (self.spec.get("enable_thinking", False)
                                if enable_thinking is None else enable_thinking)
        self.torch = denselib.torch_backend(require_cuda=True)
        self.device = device or "cuda"
        self.dtype = {"bfloat16": self.torch.bfloat16, "float16": self.torch.float16,
                      "float32": self.torch.float32}[dtype or self.spec.get("dtype", "bfloat16")]

        os.environ.setdefault("HF_HOME", os.path.join(dsrlib.ROOT, ".hf-cache"))
        from transformers import AutoModelForCausalLM, AutoTokenizer

        # Offline first: the pinned revision is already in the workspace cache,
        # so a normal CLI run must not contact the hub. No HF_* variable needs to
        # be set by the user; only a cache miss falls back to a (clearly hinted)
        # download path.
        src, is_local = dsrlib.load_local_or_hub(
            self.model_id, self.revision, purpose="generation model")
        self.loaded_from = src
        self.loaded_offline = is_local

        t0 = time.perf_counter()
        try:
            self.tok = AutoTokenizer.from_pretrained(
                src, revision=(None if is_local else self.revision), local_files_only=is_local)
        except Exception as exc:  # noqa: BLE001
            raise dsrlib.ModelNotCachedError(
                dsrlib.model_cache_hint(self.model_id, self.revision, purpose="generation model")
                + f"\n  underlying error: {type(exc).__name__}: {exc}") from exc
        self.load_tokenizer_s = time.perf_counter() - t0

        t0 = time.perf_counter()
        try:
            self.model = AutoModelForCausalLM.from_pretrained(
                src, revision=(None if is_local else self.revision), dtype=self.dtype,
                low_cpu_mem_usage=True, local_files_only=is_local)
        except Exception as exc:  # noqa: BLE001
            raise dsrlib.ModelNotCachedError(
                dsrlib.model_cache_hint(self.model_id, self.revision, purpose="generation model")
                + f"\n  underlying error: {type(exc).__name__}: {exc}") from exc
        self.model.eval()
        self.model.to(self.device)
        self.load_model_s = time.perf_counter() - t0
        self.params_b = sum(p.numel() for p in self.model.parameters()) / 1e9
        log(f"  loaded {self.model_id}@{self.revision[:8]} "
            f"({self.params_b:.2f}B, {self.dtype}) in "
            f"{self.load_tokenizer_s + self.load_model_s:.1f}s on {self.device}")

    # -- prompt ---------------------------------------------------------
    def render(self, messages: list[dict]) -> str:
        kwargs = {"tokenize": False, "add_generation_prompt": True}
        try:
            return self.tok.apply_chat_template(
                messages, enable_thinking=self.enable_thinking, **kwargs)
        except TypeError:
            return self.tok.apply_chat_template(messages, **kwargs)

    def count_tokens(self, messages: list[dict]) -> int:
        return len(self.tok(self.render(messages), add_special_tokens=False)["input_ids"])

    def count_text(self, text: str) -> int:
        return len(self.tok(text, add_special_tokens=False)["input_ids"])

    # -- generate -------------------------------------------------------
    def generate(self, messages: list[dict], max_new_tokens: int = 900,
                 do_sample: bool = False) -> dict:
        from transformers import TextIteratorStreamer

        prompt = self.render(messages)
        enc = self.tok(prompt, return_tensors="pt", add_special_tokens=False)
        prompt_tokens = int(enc["input_ids"].shape[1])
        enc = {k: v.to(self.device) for k, v in enc.items()}
        streamer = TextIteratorStreamer(self.tok, skip_prompt=True, skip_special_tokens=True,
                                        timeout=600.0)
        kwargs = dict(**enc, streamer=streamer, max_new_tokens=max_new_tokens,
                      do_sample=do_sample, pad_token_id=self.tok.pad_token_id or self.tok.eos_token_id)
        if not do_sample:
            kwargs["temperature"] = None
            kwargs["top_p"] = None
            kwargs["top_k"] = None

        torch = self.torch
        errors: list[BaseException] = []

        def run():
            try:
                with torch.inference_mode():
                    self.model.generate(**kwargs)
            except BaseException as exc:  # surfaced below, never swallowed
                errors.append(exc)
                streamer.end()

        t0 = time.perf_counter()
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        chunks: list[str] = []
        ttft_ms = None
        for piece in streamer:
            if ttft_ms is None and piece.strip():
                ttft_ms = (time.perf_counter() - t0) * 1000
            chunks.append(piece)
        thread.join()
        generation_ms = (time.perf_counter() - t0) * 1000
        if errors:
            raise RuntimeError(f"generation failed: {errors[0]}") from errors[0]

        raw = "".join(chunks)
        thinking, answer = split_thinking(raw)
        completion_tokens = len(self.tok(raw, add_special_tokens=False)["input_ids"])
        decode_ms = generation_ms - (ttft_ms or 0.0)
        return {
            "text": answer.strip(),
            "raw_text": raw.strip(),
            "thinking": thinking.strip(),
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "ttft_ms": round(ttft_ms, 2) if ttft_ms is not None else None,
            "generation_ms": round(generation_ms, 2),
            "decode_ms": round(max(decode_ms, 1e-6), 2),
            # decode-only throughput: prefill is already counted in ttft_ms
            "tokens_per_sec": (round(completion_tokens / (decode_ms / 1000), 2)
                               if decode_ms > 0 and completion_tokens else None),
            "tokens_per_sec_incl_prefill": (round(completion_tokens / (generation_ms / 1000), 2)
                                            if generation_ms > 0 and completion_tokens else None),
            "finish_reason": "length" if completion_tokens >= max_new_tokens else "stop",
        }

    def describe(self) -> dict:
        torch = self.torch
        free, total = torch.cuda.mem_get_info()
        return {
            "backend": self.name,
            "model": self.model_id,
            "revision": self.revision,
            "params_b": round(self.params_b, 3),
            "dtype": str(self.dtype).replace("torch.", ""),
            "quantization": "none (bf16)",
            "device": torch.cuda.get_device_name(0),
            "capability": f"{torch.cuda.get_device_capability(0)[0]}.{torch.cuda.get_device_capability(0)[1]}",
            "torch": torch.__version__,
            "torch_cuda": torch.version.cuda,
            "vram_free_gb_after_load": round(free / 1e9, 2),
            "vram_total_gb": round(total / 1e9, 2),
            "enable_thinking": self.enable_thinking,
            "loaded_from": self.loaded_from,
            "loaded_offline": self.loaded_offline,
            "load_tokenizer_s": round(self.load_tokenizer_s, 2),
            "load_model_s": round(self.load_model_s, 2),
            "attn_fastpath": "torch fallback (flash-linear-attention/causal-conv1d absent)",
        }

    def close(self) -> None:
        try:
            self.model.to("cpu")
            del self.model
            self.torch.cuda.empty_cache()
        except Exception:
            pass


def split_thinking(raw: str) -> tuple[str, str]:
    """Separate a ``<think>...</think>`` block from the answer text."""
    if "<think>" not in raw:
        return "", raw
    head, _, rest = raw.partition("<think>")
    inner, _, tail = rest.partition("</think>")
    return (head + inner).strip(), (tail if tail else "").strip()


def build_backend(name: str = "transformers", key: str | None = None, log=print) -> Backend:
    if name == "dummy":
        return DummyBackend()
    if name == "transformers":
        return TransformersBackend(key=key or "qwen3_5_4b", log=log)
    raise ValueError(f"unknown backend {name!r} (known: transformers, dummy)")
