#!/usr/bin/env python3
"""Probe one README for specific claims and print the matching sentences.

Used for targeted evidence checks: it searches the frozen README for a set of
patterns and prints the containing sentence plus its heading, or explicitly says
"no match" — which is what lets us distinguish "README does not say it" from
"we did not look".

    python scripts/evidence_probe.py --spec data/audit/evidence_probe_round1.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import mdparse  # noqa: E402

WS = re.compile(r"\s+")


def sentences(readme: str):
    for sec in mdparse.split_sections(readme):
        heading = sec.as_dict()["heading_path"] or "(preamble)"
        body = re.sub(r"```.*?```", " ", sec.text, flags=re.S)
        # list items are often one long paragraph; split them into their own
        # paragraphs first, otherwise a whole FAQ collapses into one >600 char
        # "sentence" and gets dropped (a false negative for keyword probes)
        body = re.sub(r"\n[ \t]*(?=[-*•]\s)", "\n\n", body)
        for para in re.split(r"\n\s*\n", body):
            para = WS.sub(" ", para).strip()
            if not para:
                continue
            for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])", para):
                s = s.strip(" -•\t")
                if 12 <= len(s) <= 600:
                    yield s, heading


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--max-per-pattern", type=int, default=6)
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args()

    dsrlib.load_frozen()
    offsets = json.load(open(os.path.join(dsrlib.WORK, "corpus_index.json"),
                             encoding="utf-8"))["offsets"]
    spec = json.load(open(args.spec, encoding="utf-8"))

    out = []
    for item in spec:
        repo = item["repo"]
        patterns = item["patterns"]
        off = offsets.get(repo)
        if off is None:
            print(f"!! repo not in frozen corpus: {repo}")
            continue
        with open(dsrlib.CORPUS, "rb") as fh:
            fh.seek(off)
            rec = json.loads(fh.readline())
        readme = rec["readme"]
        sents = list(sentences(readme))
        print(f"\n=== {repo}  ({len(readme):,} chars) ===")
        entry = {"repo": repo, "url": rec.get("readme_canonical_url") or rec.get("readme_url"),
                 "hits": {}}
        for pat in patterns:
            rx = re.compile(pat, re.I)
            hits = [(s, h) for s, h in sents if rx.search(s)]
            entry["hits"][pat] = [{"sentence": s, "heading": h} for s, h in hits[:args.max_per_pattern]]
            if hits:
                print(f"-- {pat}  ({len(hits)} hits)")
                for s, h in hits[:args.max_per_pattern]:
                    print(f"   [{h}] {s[:320]}")
            else:
                print(f"-- {pat}  NO MATCH")
        out.append(entry)

    if args.json_out:
        dsrlib.write_json(args.json_out, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
