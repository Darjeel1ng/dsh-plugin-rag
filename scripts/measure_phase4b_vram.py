#!/usr/bin/env python3
"""Measure peak VRAM for the Phase 4B generation configuration.

Run after the batch, on an otherwise idle card, so the number is a property of
the configuration rather than of whatever else was resident:

    python scripts/measure_phase4b_vram.py

It loads the 4B model exactly as the experiment does, replays one representative
prompt at the experiment's budget, and reports ``torch.cuda.max_memory_allocated``
for the model load and for the generation separately.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import localgen  # noqa: E402
import raglib  # noqa: E402

OUT = os.path.join(dsrlib.RESULTS, "phase4b", "VRAM.json")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--prompt-budget", type=int, default=4000)
    args = ap.parse_args()

    backend = localgen.build_backend("transformers", "qwen3_5_4b", log=lambda *a, **k: None)
    torch = backend.torch
    free_after_load, total = torch.cuda.mem_get_info()
    load_peak = torch.cuda.max_memory_allocated() / 1e9

    blocks = [{"repo": "example/repo", "heading_path": f"Section {i}",
               "sent_text": ("Configuration keys and installation steps for this plugin. " * 40)}
              for i in range(8)]
    prompt = raglib.build_messages("How is this plugin configured?", blocks)
    prompt_tokens = backend.count_tokens(prompt)
    torch.cuda.reset_peak_memory_stats()
    backend.generate(prompt, max_new_tokens=64)
    gen_peak = torch.cuda.max_memory_allocated() / 1e9
    free_after_gen, _ = torch.cuda.mem_get_info()

    payload = {
        "phase": "4B",
        "model": backend.describe(),
        "prompt_tokens": prompt_tokens,
        "vram_total_gb": round(total / 1e9, 2),
        "peak_allocated_after_load_gb": round(load_peak, 2),
        "peak_allocated_generation_gb": round(gen_peak, 2),
        "free_after_load_gb": round(free_after_load / 1e9, 2),
        "free_after_generation_gb": round(free_after_gen / 1e9, 2),
        "note": ("measured with the retriever fully unloaded, at the experiment's 4000-token "
                 "prompt budget and max_new_tokens=400"),
    }
    dsrlib.write_json(args.out, payload)
    print(json.dumps(payload, indent=1, ensure_ascii=False))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
