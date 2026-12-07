#!/usr/bin/env python3
"""Fetch the Phase 4A generation model into the workspace HF cache.

Pinned revision so the weights are byte-identical on a rerun, mirroring how
Phase 3 pinned the embedding model.
"""
from __future__ import annotations

import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("HF_HOME", os.path.join(ROOT, ".hf-cache"))
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

REPO_ID = "Qwen/Qwen3.5-4B"
REVISION = "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"


def main() -> int:
    from huggingface_hub import snapshot_download

    # Same symlink fallback denselib installs: the Windows session has no
    # symlink privilege, and a copy keeps the bytes identical.
    try:
        import shutil

        import huggingface_hub.file_download as fd

        original = fd._create_symlink

        def safe(src_rel_or_abs, abs_dst, new_blob=False):
            try:
                return original(src_rel_or_abs, abs_dst, new_blob)
            except OSError:
                src = str(src_rel_or_abs)
                if not os.path.isabs(src):
                    src = os.path.normpath(os.path.join(os.path.dirname(str(abs_dst)), src))
                shutil.copyfile(src, str(abs_dst))
                return str(abs_dst)

        fd._create_symlink = safe
    except Exception:
        pass

    t0 = time.time()
    path = snapshot_download(
        repo_id=REPO_ID,
        revision=REVISION,
        allow_patterns=["*.json", "*.safetensors", "*.safetensors.index.json",
                        "*.txt", "*.jinja", "LICENSE", "*.md"],
    )
    print(f"snapshot {REPO_ID}@{REVISION[:8]} -> {path}")
    print(f"took {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
