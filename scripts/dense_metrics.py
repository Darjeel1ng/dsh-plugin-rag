#!/usr/bin/env python3
"""Phase 3A metrics: strict / lenient / graded repo metrics + evidence span metrics.

Everything here is deliberately explicit about what counts as relevant, because
the v2 qrels contain three different label states:

    relevant_repos            -> grade 2 (strict positive)
    partially_relevant_repos  -> grade 1 (lenient positive only)
    ambiguous_repos           -> judged, but excluded from every denominator
    pending_review pairs      -> keep their v1 label, flagged in ``review.pending``

The Phase-2 normalisation and the Phase-2 evidence probe are imported from
``evaluate_retrieval.py`` rather than re-implemented, so BM25 and dense numbers
in this phase are computed by literally the same code path.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evaluate_retrieval import norm_text  # noqa: E402  (identical normalisation)

K_LIST = (1, 5, 10)
GRADE_RELEVANT = 2
GRADE_PARTIAL = 1
MIN_PROBE_CHARS = 24


# ------------------------------------------------------------ label helpers

def label_sets(q: dict) -> dict:
    rel = set(q.get("relevant_repos") or [])
    part = set(q.get("partially_relevant_repos") or [])
    amb = set(q.get("ambiguous_repos") or [])
    pending_pairs = set()
    for p in ((q.get("review") or {}).get("pending") or []):
        if p.get("repo"):
            pending_pairs.add(p["repo"])
    return {
        "strict": rel,
        "partial": part,
        "lenient": rel | part,
        "ambiguous": amb - rel - part,
        "judged": rel | part | amb,
        "pending": pending_pairs,
    }


def grade_of(repo: str, sets: dict) -> int:
    if repo in sets["strict"]:
        return GRADE_RELEVANT
    if repo in sets["partial"]:
        return GRADE_PARTIAL
    return 0


# ------------------------------------------------------------- arithmetic

def dcg(gains: list[int], k: int) -> float:
    return sum(g / math.log2(i + 2) for i, g in enumerate(gains[:k]) if g)


def ndcg_binary(ranked: list[str], relevant: set[str], k: int) -> float:
    gains = [1 if r in relevant else 0 for r in ranked[:k]]
    ideal = [1] * min(len(relevant), k)
    idcg = dcg(ideal, k)
    return (dcg(gains, k) / idcg) if idcg else 0.0


def ndcg_graded(ranked: list[str], sets: dict, k: int) -> float:
    gains = [2 ** grade_of(r, sets) - 1 if grade_of(r, sets) else 0 for r in ranked[:k]]
    ideal_grades = sorted([2] * len(sets["strict"]) + [1] * len(sets["partial"]), reverse=True)
    ideal = [2 ** g - 1 for g in ideal_grades[:k]]
    idcg = dcg(ideal, k)
    return (dcg(gains, k) / idcg) if idcg else 0.0


def mrr(ranked: list[str], relevant: set[str]) -> float:
    for i, repo in enumerate(ranked, 1):
        if repo in relevant:
            return 1.0 / i
    return 0.0


def recall_at(ranked: list[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    return len(set(ranked[:k]) & relevant) / len(relevant)


def repo_metrics(ranked: list[str], sets: dict) -> dict:
    """All three relevance regimes for one query's repository ranking."""
    out = {}
    strict, lenient, graded_sets = sets["strict"], sets["lenient"], sets
    for k in K_LIST:
        out[f"recall@{k}"] = recall_at(ranked, strict, k)
        out[f"lenient_recall@{k}"] = recall_at(ranked, lenient, k)
    out["mrr"] = mrr(ranked, strict)
    out["lenient_mrr"] = mrr(ranked, lenient)
    for k in (5, 10):
        out[f"ndcg@{k}"] = ndcg_binary(ranked, strict, k)
        out[f"lenient_ndcg@{k}"] = ndcg_binary(ranked, lenient, k)
        out[f"graded_ndcg@{k}"] = ndcg_graded(ranked, graded_sets, k)
    return out


def unjudged_rate(ranked: list[str], judged: set[str], k: int) -> float:
    top = ranked[:k]
    if not top:
        return 0.0
    return sum(1 for r in top if r not in judged) / len(top)


# -------------------------------------------------------------- evidence

def evidence_probes(ev: dict) -> list[str]:
    """Substrings of the annotated quote that a chunk must contain to cover it.

    Long quotes are probed at both ends and in the middle so that a chunk which
    only holds the middle of a long quote still counts.
    """
    text = norm_text(ev.get("evidence_text") or "")
    if not text:
        return []
    if len(text) <= 240:
        return [text] if len(text) >= MIN_PROBE_CHARS else []
    mid = len(text) // 2
    probes = [text[:160], text[-160:], text[mid - 80:mid + 80]]
    return [p for p in probes if len(p) >= MIN_PROBE_CHARS]


def chunk_covers_span(chunk_text: str, heading_path: str, ev: dict,
                      chunk_repo: str | None = None,
                      allow_section: bool = False) -> bool:
    """Does this chunk contain the annotated span?

    A hit requires **both**:

    1. repository identity — ``chunk_repo == ev["repo"]`` when ``chunk_repo`` is
       supplied. A chunk from a different repository must never satisfy a span,
       even if the text happens to match (near-duplicate plugin READMEs make this
       a real failure mode, see ``q-beginner-009``);
    2. body-text containment of one of the span probes.

    ``allow_section`` keeps the old Phase-2 heading-only fallback available, but it
    is off by default: a matching heading with no matching text is not evidence.
    """
    if chunk_repo is not None and ev.get("repo") and chunk_repo != ev["repo"]:
        return False
    nt = norm_text(chunk_text)
    for probe in evidence_probes(ev):
        if probe in nt:
            return True
    if allow_section:
        section = norm_text(ev.get("readme_section") or "")
        if section and section in norm_text(heading_path):
            return True
    return False


def phase2_evidence_hit(evidence: list[dict], chunk_meta: dict, ranked: list[str],
                        repo_best_chunk: dict, k_repos: int) -> int:
    """Bit-for-bit the Phase-2 diagnostic, kept so the numbers stay comparable."""
    top_repos = set(ranked[:k_repos])
    for ev in evidence or []:
        repo = ev.get("repo")
        if repo not in top_repos:
            continue
        needle = norm_text(ev.get("evidence_text") or "")[:160]
        section = norm_text(ev.get("readme_section") or "")
        cid = repo_best_chunk.get(repo)
        if not cid:
            continue
        cm = chunk_meta.get(cid)
        if not cm:
            continue
        if needle and needle in norm_text(cm["text"]):
            return 1
        if section and section in norm_text(cm["heading_path"]):
            return 1
    return 0


def evidence_metrics(evidence: list[dict], ranked: list[str], repo_chunks: dict[str, list[str]],
                     chunk_meta: dict, k_values=(1, 5, 10, 20), max_chunks_per_repo: int = 3,
                     require_repo_match: bool = True,
                     allow_section: bool = False) -> dict:
    """Span-level evidence metrics at several rep-depth cut-offs.

    ``repo_chunks`` maps repo -> its top-``max_chunks_per_repo`` chunk ids in
    chunk-score order. A span is only credited to a chunk of **its own
    repository** when ``require_repo_match`` is on (the default and the only
    setting used for reported numbers since Phase 3C).
    """
    spans = [ev for ev in (evidence or []) if ev.get("repo")]
    out = {"n_spans": len(spans), "n_span_repos": len({ev["repo"] for ev in spans})}
    if not spans:
        return out

    # rank of the first candidate chunk that covers each span, per K
    for k in k_values:
        top_repos = ranked[:k]
        cand: list[tuple[str, int, str]] = []  # (chunk_id, depth-order, chunk repo)
        for repo in top_repos:
            for cid in (repo_chunks.get(repo) or [])[:max_chunks_per_repo]:
                cand.append((cid, len(cand), repo))
        covered = 0
        first_hit_depth = None
        for ev in spans:
            hit_depth = None
            for cid, depth, repo in cand:
                cm = chunk_meta.get(cid)
                if not cm:
                    continue
                if require_repo_match and repo != ev["repo"]:
                    continue
                if chunk_covers_span(cm["text"], cm["heading_path"], ev,
                                     chunk_repo=repo if require_repo_match else None,
                                     allow_section=allow_section):
                    hit_depth = depth
                    break
            if hit_depth is not None:
                covered += 1
                if first_hit_depth is None or hit_depth < first_hit_depth:
                    first_hit_depth = hit_depth
        out[f"evidence_hit@{k}"] = 1.0 if covered else 0.0
        out[f"span_recall@{k}"] = covered / len(spans)
        out[f"full_evidence@{k}"] = 1.0 if covered == len(spans) else 0.0
        out[f"first_evidence_chunk_depth@{k}"] = first_hit_depth
    return out


# ---------------------------------------------------------------- grouping

def mean_of(rows: list[dict], keys: list[str]) -> dict:
    if not rows:
        return {}
    out = {}
    for k in keys:
        vals = [r[k] for r in rows if k in r and r[k] is not None]
        out[k] = round(sum(vals) / len(vals), 4) if vals else None
    return out


METRIC_KEYS = (
    [f"recall@{k}" for k in K_LIST]
    + [f"lenient_recall@{k}" for k in K_LIST]
    + ["mrr", "lenient_mrr"]
    + [f"ndcg@{k}" for k in (5, 10)]
    + [f"lenient_ndcg@{k}" for k in (5, 10)]
    + [f"graded_ndcg@{k}" for k in (5, 10)]
    + [f"evidence_hit@{k}" for k in (5, 10, 20)]
    + [f"span_recall@{k}" for k in (5, 10, 20)]
    + [f"full_evidence@{k}" for k in (5, 10, 20)]
    + ["unjudged@10"]
)


def summarize(rows: list[dict]) -> dict:
    return mean_of(rows, METRIC_KEYS)
