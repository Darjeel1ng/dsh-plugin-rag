#!/usr/bin/env python3
"""Per-query features used by the grouped analysis in Phase 3A.

Two families of feature:

**Surface cues** - does the query carry an exact string that a lexical system can
match but a semantic encoder may blur? Backticked code spans, CLI flags, file
names/extensions, identifiers, quoted literals, digits, and the subtype label.

**Corpus-side hardness** - how much lexical overlap the query actually shares
with its gold README, and how much CJK that README contains. This is the direct
measure of "vocabulary mismatch" that the phase is meant to probe, and it also
quantifies the known English-query / mixed-language-corpus gap.

    python scripts/enrich_queries.py --queries data/eval_reviewed/v2/eval_dev.jsonl \
        --out data/dense/query_features_dev_v2.jsonl
"""

from __future__ import annotations

import argparse
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

CODE_SPAN_RE = re.compile(r"`[^`]+`")
CLI_FLAG_RE = re.compile(r"(?<![\w-])--[a-zA-Z][\w-]*")
FILE_RE = re.compile(r"\b[\w.-]+\.(?:json|jsonc|toml|ya?ml|md|ts|tsx|js|jsx|py|rs|go|sh|ps1|bat|ini|cfg|lock)\b",
                     re.IGNORECASE)
IDENT_RE = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b|\b[a-z]+[A-Z][A-Za-z0-9]*\b")
QUOTED_RE = re.compile(r"\"[^\"]{2,}\"|'[^']{2,}'|\u201c[^\u201d]{2,}\u201d")
CASED_NAME_RE = re.compile(r"\b[A-Z][A-Za-z0-9]+(?:[A-Z][a-z0-9]+)+\b")
HTTP_RE = re.compile(r"https?://|localhost|127\.0\.0\.1|LSP|MCP|OAuth|WebSocket|SSE", re.IGNORECASE)

STOPWORDS = set("""
a an the and or but if then than that this these those i me my we our you your it its
is are was were be been being do does did doing have has had having to of in on at by for
with about into over after before from up down out off again further once here there when
where why how all any both each few more most other some such no nor not only own same so
too very can will just should would could may might must shall want need like get make let
also really instead without while what which who whom whose am
""".split())

WORD_RE = re.compile(r"[A-Za-z0-9_]+")


def content_tokens(text: str) -> set[str]:
    return {w for w in (m.group(0).lower() for m in WORD_RE.finditer(text or ""))
            if len(w) >= 3 and w not in STOPWORDS}


def cjk_ratio(text: str) -> float:
    if not text:
        return 0.0
    cjk = sum(1 for ch in text if "\u3400" <= ch <= "\u9fff")
    return cjk / len(text)


def load_gold_readmes(gold_repos: set[str]) -> dict[str, dict]:
    """One pass over the frozen corpus, keeping only the READMEs we need."""
    out: dict[str, dict] = {}
    for rec in dsrlib.read_jsonl(dsrlib.CORPUS):
        name = rec["full_name"]
        if name in gold_repos:
            readme = rec.get("readme") or ""
            out[name] = {
                "readme_chars": len(readme),
                "cjk_ratio": round(cjk_ratio(readme), 4),
                "tokens": content_tokens(readme),
            }
    return out


def features_for(q: dict, gold: dict[str, dict]) -> dict:
    text = q["query"]
    q_tok = content_tokens(text)
    overlaps, cjks, lens = [], [], []
    for repo in (q.get("relevant_repos") or []) + (q.get("partially_relevant_repos") or []):
        g = gold.get(repo)
        if not g:
            continue
        overlaps.append(len(q_tok & g["tokens"]) / len(q_tok) if q_tok else 0.0)
        cjks.append(g["cjk_ratio"])
        lens.append(g["readme_chars"])

    feat = {
        "query_id": q["query_id"],
        "split": q.get("split"),
        "task_type": q.get("task_type"),
        "subtype": q.get("subtype"),
        "difficulty": q.get("difficulty"),
        "specificity": q.get("specificity"),
        "query_words": len(text.split()),
        "content_tokens": len(q_tok),
        # surface cues
        "has_code_span": bool(CODE_SPAN_RE.search(text)),
        "has_cli_flag": bool(CLI_FLAG_RE.search(text)),
        "has_file_ext": bool(FILE_RE.search(text)),
        "has_identifier": bool(IDENT_RE.search(text)),
        "has_quoted": bool(QUOTED_RE.search(text)),
        "has_cased_name": bool(CASED_NAME_RE.search(text)),
        "has_tech_acronym": bool(HTTP_RE.search(text)),
        "has_digit": bool(re.search(r"\d", text)),
        # corpus-side hardness
        "lexical_overlap_max": round(max(overlaps), 4) if overlaps else None,
        "lexical_overlap_mean": round(float(np.mean(overlaps)), 4) if overlaps else None,
        "gold_cjk_ratio_max": round(max(cjks), 4) if cjks else None,
        "gold_readme_chars_max": max(lens) if lens else None,
    }
    feat["exact_string_query"] = bool(
        feat["has_code_span"] or feat["has_cli_flag"] or feat["has_file_ext"]
        or feat["has_identifier"] or feat["has_quoted"])
    feat["multi_constraint"] = q.get("subtype") == "constrained" or len(
        q.get("partially_relevant_repos") or []) > 0
    lo = feat["lexical_overlap_max"]
    feat["lexical_band"] = None if lo is None else (
        "low_lt_0.35" if lo < 0.35 else ("mid_0.35_0.55" if lo < 0.55 else "high_ge_0.55"))
    cj = feat["gold_cjk_ratio_max"]
    feat["language_band"] = None if cj is None else (
        "english_dominant_lt_0.05" if cj < 0.05 else (
            "mixed_0.05_0.30" if cj < 0.30 else "cjk_heavy_ge_0.30"))
    return feat


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--queries", default=os.path.join(dsrlib.ROOT, "data", "eval_reviewed", "v2",
                                                      "eval_dev.jsonl"))
    ap.add_argument("--out", default=os.path.join(dsrlib.DATA, "dense",
                                                  "query_features_dev_v2.jsonl"))
    args = ap.parse_args()

    dsrlib.load_frozen()
    queries = list(dsrlib.read_jsonl(args.queries))
    gold_repos = set()
    for q in queries:
        gold_repos.update(q.get("relevant_repos") or [])
        gold_repos.update(q.get("partially_relevant_repos") or [])
    print(f"{len(queries)} queries, {len(gold_repos)} distinct gold repos")

    gold = load_gold_readmes(gold_repos)
    missing = gold_repos - set(gold)
    if missing:
        print(f"WARNING: {len(missing)} gold repos not found in the frozen corpus: "
              f"{sorted(missing)[:5]}")

    rows = [features_for(q, gold) for q in queries]
    dsrlib.write_jsonl(args.out, rows)

    def dist(key):
        vals = {}
        for r in rows:
            vals[r[key]] = vals.get(r[key], 0) + 1
        return dict(sorted(vals.items(), key=lambda kv: str(kv[0])))

    print(f"wrote {args.out}")
    for k in ("exact_string_query", "has_code_span", "has_cli_flag", "has_file_ext",
              "has_identifier", "has_quoted", "multi_constraint", "lexical_band",
              "language_band"):
        print(f"  {k:<22} {dist(k)}")
    lo = [r["lexical_overlap_max"] for r in rows if r["lexical_overlap_max"] is not None]
    print(f"  lexical_overlap_max: mean={np.mean(lo):.3f} median={np.median(lo):.3f} "
          f"min={min(lo):.3f} max={max(lo):.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
