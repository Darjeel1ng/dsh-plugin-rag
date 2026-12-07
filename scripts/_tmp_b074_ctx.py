#!/usr/bin/env python3
"""Temp: print keyword contexts in batch_074 READMEs."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402

LOOK = {
    "bojansandhaus/jev-lcm-dsh-compaction": ["basePath", "missing", "not found", "404"],
    "JerryLiu369/agent-web-search": ["retry", "chat/completions", "/v1"],
    "antonio-mastropaolo/dsh-model-hub": ["retry", "chat/completions", "prefix", "/v1"],
    "DDDMUC/dsh-provider-hub": ["chat/completions"],
    "chiphoton/DeepSeek-Harness-Video-Director": ["unsupported"],
    "Aisland-SJL/dsh-usage": ["unsupported", "prefix", "/v1"],
    "439436269-ctrl/dsh-media-preview": ["404", "unsupported"],
    "Crosery/dsh-viewer": ["missing", "404"],
    "wilsonchengassistant/dsh-media-web-preview": ["unsupported"],
    "lvxianchao/dsh-video-preview": ["404", "unsupported"],
}

con = cs.connect()
for repo, terms in LOOK.items():
    row = cs.get_repo(repo, con)
    text = row.get("readme") or ""
    lines = text.splitlines()
    print("=" * 30, repo)
    for term in terms:
        print(f"-- {term}")
        for i, line in enumerate(lines):
            if term.lower() in line.lower():
                print(f"   L{i}: {line.strip()[:260]}")
con.close()
