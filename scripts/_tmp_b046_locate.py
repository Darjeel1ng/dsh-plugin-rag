#!/usr/bin/env python3
"""Batch-046: locate all candidate quotes in their chunks."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402

WS_JOBS = [
    ("drscrewdriver/dsh-union-search",
     "**Popup Switch Command** — Type `/union-search-engine` in the chat: a picker opens with all engines; click one to switch (equivalent to the settings page + save)"),
    ("DDDMUC/dsh-free-search",
     "**Popup Switch Command** — Type `/free-search-engine` in the chat: a picker opens with all engines; click one to switch (equivalent to the settings page + save)."),
    ("DarlingC/dsh-freesearch",
     "**Popup Switch Command** — Type `/free-search-engine` in the chat: a picker opens with all engines; click one to switch (equivalent to the settings page + save)"),
    ("liustack/modsearch",
     "Open **Plugins** in the dsh sidebar and pick `@liustack/modsearch`: pick the preferred engine, fill in an API key or a self-hosted endpoint, tick which engines join failover, hit save and it takes effect."),
    ("Gaozx1/dsh-web-search-engine",
     "- **设置页**：设置 → 搜索，勾选引擎、调顺序、填代理与凭据，保存即生效。"),
    ("MYCF711/dsh-websearch-direct",
     "**v0.4 起内置设置卡片**：dsh Web UI → 设置 → 插件 → 「联网搜索（直连优先）」，可配 API Key（可选）、全局代理、按入口开关代理、添加自定义网址、一键恢复默认，改动即时生效、无需重启。"),
    ("gausszhou/dsh-web-search-local",
     "The model can steer which engine a search uses, per call, two ways:"),
    ("dongsheng123132/dsh-surface-contract-proof",
     "Exit `0` means verified; exit `2` means failed or invalid evidence."),
    ("dongsheng123132/dsh-deployment-rollback-proof",
     "The DSH verifier writes only beneath an explicit workspace-relative `artifactDir`, rejects path escape/symlinks, creates a content-addressed report exclusively, and verifies it by read-back."),
    ("dongsheng123132/dsh-audit-bundle",
     "The CLI emits one JSON object. A failed audit verdict exits `2`; invalid usage exits `1`."),
    ("Gaozx1/dsh-web-search-engine",
     "用 Node ≥ 22 内置的 `WebSocket`"),
    ("skyhome000/dsh-free-web",
     "adds a per-session **Web off / Smart / Always** toggle next to the composer's permission control"),
]


def main() -> int:
    con = cs.connect()
    for repo, quote in WS_JOBS:
        readme = (cs.get_repo(repo, con) or {}).get("readme") or ""
        norm = " ".join(readme.split())
        q = " ".join(quote.split())
        print("=" * 90)
        print(repo)
        print(f"in_readme={q in norm} len={len(q)}")
        found = False
        for sec in cs.repo_sections(repo, con):
            body = cs.get_chunk(sec["chunk_id"], con)
            text = " ".join((body["text"] if body else "").split())
            if q in text:
                print(f"CHUNK {sec['chunk_id']}")
                print(f"HEADING {sec['heading_path']}")
                found = True
                break
        if not found:
            print("NOT FOUND IN CHUNKS")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
