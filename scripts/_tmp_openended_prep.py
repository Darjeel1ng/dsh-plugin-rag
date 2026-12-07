#!/usr/bin/env python3
"""Dump READMEs + section maps for the open-ended control candidates."""
import json
import os
import re
import sys

BASE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(BASE, "scripts"))
import content_store as cs  # noqa: E402

BATCH = os.path.join(BASE, "data", "phase3c", "revision", "control", "open_ended.json")
OUT = os.path.join(BASE, "tmp", "open_ended")
os.makedirs(OUT, exist_ok=True)

with open(BATCH, encoding="utf-8") as fh:
    batch = json.load(fh)

con = cs.connect()
slug_re = re.compile(r"[^A-Za-z0-9._-]+")
index = {}
for card in batch["cards"]:
    for cand in card["candidates"]:
        repo = cand["repo"]
        slug = slug_re.sub("__", repo)
        row = cs.get_repo(repo, con)
        readme = (row or {}).get("readme") or ""
        with open(os.path.join(OUT, slug + ".md"), "w", encoding="utf-8", newline="") as fh:
            fh.write(readme)
        sections = []
        for s in cs.repo_sections(repo, con):
            chunk = cs.get_chunk(s["chunk_id"], con)
            text = chunk["text"] if chunk else ""
            sections.append({
                "chunk_id": s["chunk_id"],
                "heading_path": s["heading_path"],
                "chars": len(text),
                "head": text[:160],
            })
        index[cand["pair_id"]] = {
            "query_id": card["query_id"],
            "repo": repo,
            "slug": slug,
            "readme_chars": len(readme),
            "description": (row or {}).get("description"),
            "sections": sections,
        }
        print(f"{cand['pair_id']} :: {repo} :: readme={len(readme)} sections={len(sections)}")

with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as fh:
    json.dump(index, fh, ensure_ascii=False, indent=1)
con.close()
print("wrote", OUT)
