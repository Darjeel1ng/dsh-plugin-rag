#!/usr/bin/env python3
"""Temp: keyword scan over the batch_074 repos' frozen READMEs."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402

REPOS = [
    "paulalesius/dsh-openai-api",
    "DDDMUC/dsh-provider-hub",
    "bojansandhaus/jev-lcm-dsh-compaction",
    "JerryLiu369/agent-web-search",
    "antonio-mastropaolo/dsh-model-hub",
    "wangzhongyang/dsh-endpoint",
    "439436269-ctrl/dsh-media-preview",
    "439436269-ctrl/dsh-preview-media",
    "Crosery/dsh-viewer",
    "chiphoton/DeepSeek-Harness-Video-Director",
    "wilsonchengassistant/dsh-media-web-preview",
    "Aisland-SJL/dsh-usage",
    "lvxianchao/dsh-video-preview",
]

PATTERNS = ["retry", "missing", "not found", "404", "chat/completions",
            "/v1", "MediaError", "unsupported", "prefix", "basePath",
            "routePath", "prefix path", "path prefix"]

con = cs.connect()
for repo in REPOS:
    row = cs.get_repo(repo, con)
    if not row:
        print(repo, "MISSING")
        continue
    text = row.get("readme") or ""
    low = text.lower()
    hits = []
    for p in PATTERNS:
        n = low.count(p.lower())
        if n:
            hits.append(f"{p}={n}")
    print(f"{repo}  chars={len(text)}")
    print("   ", ", ".join(hits))
con.close()
