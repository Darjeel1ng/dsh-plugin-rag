#!/usr/bin/env python3
"""Build per-role repository digests for evaluation-query generation.

Each generation agent gets its own digest file describing ~30 repos with real
README content (headings, a few sections, command lines). Slices are disjoint
and deterministic, so the ten agents work from different repos and cannot copy
each other's queries.

Also writes ``data/work/corpus_index.json`` mapping full_name -> byte offset in
the corpus, which makes ``lookup_repo.py`` instant for later stages.

    python scripts/make_digests.py
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import mdparse  # noqa: E402

CJK_RE = re.compile(r"[\u3400-\u9fff]")

# Evaluation queries are written in English, so seed repositories must have
# English-dominant READMEs (the corpus is ~63% Chinese-mixed; see the report).
MAX_CJK_RATIO = 0.10

ROLES = [
    "beginner",
    "advanced_dsh_user",
    "plugin_developer",
    "security_privacy",
    "devops_infra",
    "windows_desktop",
    "web_profile",
    "troubleshooting",
    "vague_requirement",
    "technical_power_user",
]

REPOS_PER_ROLE = 30

# Section headings that tend to carry answerable documentation.
QA_HEADING_HINTS = (
    "install", "setup", "quick start", "quickstart", "usage", "config", "option",
    "settings", "feature", "capabilit", "limit", "known issue", "faq", "troubleshoot",
    "command", "cli", "api", "permission", "security", "privacy", "requirement",
    "environment", "windows", "browser", "profile", "auth", "token", "example",
)


def pick_sections(sections: list[mdparse.Section], limit: int = 3) -> list[dict]:
    """Prefer documentation-looking sections; keep the document order."""
    scored = []
    for i, s in enumerate(sections):
        if s.level == 0 and not s.text.strip():
            continue
        body = s.text.strip()
        if len(body) < 120:
            continue
        title = s.title.lower()
        score = sum(1 for h in QA_HEADING_HINTS if h in title)
        # very long sections still useful, but prefer ones with some prose
        scored.append((score, i, s, body))
    scored.sort(key=lambda x: (-x[0], x[1]))
    chosen = sorted(scored[:limit], key=lambda x: x[1])
    return [
        {
            "heading_path": s.as_dict()["heading_path"] or "(preamble)",
            "level": s.level,
            "chars": len(body),
            "text": body[:650],
        }
        for _, _, s, body in chosen
    ]


def build_digest_record(rec: dict, sections: list[mdparse.Section]) -> dict:
    text = rec["readme"]
    return {
        "full_name": rec["full_name"],
        "repo_id": rec["repo_id"],
        "repo_url": rec["repo_url"],
        "readme_url": rec.get("readme_url"),
        "readme_canonical_url": rec.get("readme_canonical_url"),
        "language": rec.get("language"),
        "readme_chars": rec.get("readme_chars"),
        "has_dsh_manifest": rec.get("has_dsh_manifest"),
        "headings": [f"{'#' * h['level']} {h['title']}" for h in mdparse.heading_lines(text, 20)],
        "preamble": text[:400],
        "sections": pick_sections(sections, 3),
        "commands": mdparse.command_lines(text, 10),
    }


def main() -> int:
    frozen = dsrlib.load_frozen()
    dsrlib.ensure_dir(dsrlib.EVAL_WORK)
    digest_dir = dsrlib.ensure_dir(os.path.join(dsrlib.EVAL_WORK, "digests"))

    # ---- pass over the corpus: offset index + candidate pool
    offsets: dict[str, int] = {}
    candidates: list[dict] = []
    pos = 0
    with open(dsrlib.CORPUS, "rb") as fh:
        for raw in fh:
            if raw.strip():
                name = json.loads(raw)["full_name"]
                offsets[name] = pos
            pos += len(raw)

    for rec in dsrlib.read_jsonl(dsrlib.CORPUS):
        n = rec.get("readme_chars") or 0
        text = rec["readme"]
        if n < 1500 or n > 80000:
            continue
        if len(CJK_RE.findall(text)) / max(1, len(text)) > MAX_CJK_RATIO:
            continue
        sections = mdparse.split_sections(text)
        real_sections = [s for s in sections if s.level > 0 and len(s.text.strip()) > 150]
        if len(real_sections) >= 2:
            candidates.append({"name": rec["full_name"], "chars": n,
                               "h": hashlib.sha256(rec["full_name"].encode()).hexdigest()})

    candidates.sort(key=lambda c: c["h"])
    needed = REPOS_PER_ROLE * len(ROLES)
    if len(candidates) < needed:
        raise SystemExit(f"only {len(candidates)} digest-eligible repos, need {needed}")
    pool = candidates[:needed]

    # consecutive slices of a hash-ordered list = disjoint uniform samples
    index = {"dataset_id": frozen["dataset_id"], "repo_count": len(offsets),
             "offsets": offsets}
    dsrlib.write_json(os.path.join(dsrlib.WORK, "corpus_index.json"), index)

    by_name = {}
    manifest = {"dataset_id": frozen["dataset_id"], "roles": {}}
    for i, role in enumerate(ROLES):
        slice_names = [c["name"] for c in pool[i * REPOS_PER_ROLE:(i + 1) * REPOS_PER_ROLE]]
        rows = []
        for name in slice_names:
            if name not in by_name:
                with open(dsrlib.CORPUS, "rb") as fh:
                    fh.seek(offsets[name])
                    by_name[name] = json.loads(fh.readline())
            rec = by_name[name]
            sections = mdparse.split_sections(rec["readme"])
            rows.append(build_digest_record(rec, sections))
        path = os.path.join(digest_dir, f"digest_{role}.jsonl")
        n = dsrlib.write_jsonl(path, rows)
        sha = dsrlib.sha256_file(path)
        manifest["roles"][role] = {"path": os.path.relpath(path, dsrlib.ROOT).replace("\\", "/"),
                                   "repos": n, "sha256": sha}
        print(f"{role:<22} {n} repos  {sha[:12]}")

    manifest["total_repos"] = needed
    dsrlib.write_json(os.path.join(digest_dir, "DIGESTS_MANIFEST.json"), manifest)
    print(f"\ndigest pool : {len(candidates)} eligible, {needed} used")
    print(f"dataset_id  : {frozen['dataset_id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
