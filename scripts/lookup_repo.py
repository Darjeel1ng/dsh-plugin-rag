#!/usr/bin/env python3
"""Fast single-repo lookup against the frozen corpus.

Uses ``data/work/corpus_index.json`` (full_name -> byte offset) so validation
agents can read one README, or one section of it, without scanning 311 MB.

    python scripts/lookup_repo.py --name owner/repo
    python scripts/lookup_repo.py --name owner/repo --grep "install"
    python scripts/lookup_repo.py --name owner/repo --section "Configuration" --max-chars 3000
    python scripts/lookup_repo.py --list --limit 20
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import mdparse  # noqa: E402


def load_index() -> dict:
    path = os.path.join(dsrlib.WORK, "corpus_index.json")
    if not os.path.isfile(path):
        raise SystemExit("corpus_index.json missing; run scripts/make_digests.py first")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)["offsets"]


def get_record(offsets: dict, name: str) -> dict | None:
    off = offsets.get(name)
    if off is None:
        # allow case-insensitive fallback
        low = name.lower()
        for k, v in offsets.items():
            if k.lower() == low:
                off = v
                name = k
                break
    if off is None:
        return None
    with open(dsrlib.CORPUS, "rb") as fh:
        fh.seek(off)
        return json.loads(fh.readline())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name")
    ap.add_argument("--section")
    ap.add_argument("--grep")
    ap.add_argument("--max-chars", type=int, default=6000)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--json", action="store_true", help="emit metadata as JSON")
    args = ap.parse_args()

    offsets = load_index()

    if args.list:
        for name in sorted(offsets)[: args.limit]:
            print(name)
        print(f"... {len(offsets)} repos total")
        return 0

    if not args.name:
        raise SystemExit("--name is required (or use --list)")

    rec = get_record(offsets, args.name)
    if rec is None:
        print(f"repo not found: {args.name}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({k: v for k, v in rec.items() if k != "readme"},
                         ensure_ascii=False, indent=2))
        return 0

    text = rec["readme"]
    print(f"# {rec['full_name']}  ({rec.get('readme_chars')} chars, lang={rec.get('language')})")
    print(f"# {rec.get('repo_url')}")
    print(f"# readme: {rec.get('readme_url')}")
    print(f"# headings: {' | '.join(h['title'] for h in mdparse.heading_lines(text, 15))}")
    print()

    if args.section:
        wanted = args.section.lower()
        for s in mdparse.split_sections(text):
            if wanted in s.title.lower():
                body = s.text[: args.max_chars]
                print(f"--- section: {s.as_dict()['heading_path']} ---")
                print(body)
                return 0
        print(f"section not found: {args.section}", file=sys.stderr)
        print("available: " + ", ".join(s.title for s in mdparse.split_sections(text) if s.level))
        return 1

    if args.grep:
        pattern = args.grep.lower()
        shown = 0
        for s in mdparse.split_sections(text):
            if pattern in s.text.lower():
                print(f"--- {s.as_dict()['heading_path']} ---")
                print(s.text[:1200])
                print()
                shown += 1
                if shown >= 3:
                    break
        if not shown:
            print(f"no section contains {args.grep!r}", file=sys.stderr)
            return 1
        return 0

    print(text[: args.max_chars])
    return 0


if __name__ == "__main__":
    sys.exit(main())
