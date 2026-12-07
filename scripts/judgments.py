#!/usr/bin/env python3
"""Authoritative (query, repo) judgment table for the DSH README qrels.

Why this module exists
----------------------
Phase 3A computed the "unjudged" rate from the three v2 lists only
(``relevant_repos`` / ``partially_relevant_repos`` / ``ambiguous_repos``). That
set omits the **810 historical ``not_relevant`` verdicts** produced by the
Phase 2 ground-truth expansion (`data/eval/work/expand/verdicts_*.jsonl`).
A repository that a judge explicitly ruled irrelevant therefore counted as
"never judged", which both inflated the unjudged rate and let 161 already-judged
negatives back into the Phase 3C candidate list.

This module merges every judgment source with an explicit precedence order and
keeps the provenance of the winning label:

    precedence 1  v2 eval file labels            (relevant / partially_relevant / ambiguous)
    precedence 2  v2 explicit revision           (review_changeset: incorrect_relevance -> not_relevant)
    precedence 3  Phase 2 expansion verdict      (relevant / ambiguous / not_relevant)

The result is one row per (query_id, repo) with ``label`` and ``source``.
Nothing is deleted and no source file is modified.
"""

from __future__ import annotations

import glob
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

EXPAND_VERDICTS = os.path.join(dsrlib.EVAL_WORK, "expand", "verdicts_*.jsonl")
V2_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v2")
V2_DEV = os.path.join(V2_DIR, "eval_dev.jsonl")
V2_TEST = os.path.join(V2_DIR, "eval_test.jsonl")
V2_CHANGESET = os.path.join(V2_DIR, "review_changeset_5ba0b5f58683.json")

# grade semantics per Phase 3 protocol §5
GRADE = {"relevant": 2, "partially_relevant": 1, "ambiguous": None, "not_relevant": 0}
JUDGED_LABELS = set(GRADE)  # every one of these means "a human/agent decided something"


def load_v2(split: str = "dev") -> list[dict]:
    path = V2_DEV if split == "dev" else V2_TEST
    return [q for q in dsrlib.read_jsonl(path)]


def load_expansion_verdicts() -> dict[tuple[str, str], dict]:
    out: dict[tuple[str, str], dict] = {}
    for path in sorted(glob.glob(EXPAND_VERDICTS)):
        for row in dsrlib.read_jsonl(path):
            key = (row["query_id"], row["repo"])
            out[key] = {"label": row["label"], "reason": row.get("reason", ""),
                        "source_file": os.path.basename(path)}
    return out


def load_v2_revisions() -> dict[tuple[str, str], dict]:
    """Explicit v2 decisions that change a label, keyed by (query_id, repo)."""
    out: dict[tuple[str, str], dict] = {}
    if not os.path.isfile(V2_CHANGESET):
        return out
    with open(V2_CHANGESET, "r", encoding="utf-8") as fh:
        cs = json.load(fh)
    for row in cs.get("changes", []):
        repo, qid = row.get("repo"), row.get("query_id")
        if not repo or not qid:
            continue
        decision = row.get("decision")
        if decision == "incorrect_relevance":
            out[(qid, repo)] = {"label": "not_relevant", "decision": decision,
                                "review_id": row.get("review_id"),
                                "rationale": (row.get("rationale") or "")[:400]}
        elif decision == "partially_relevant":
            out[(qid, repo)] = {"label": "partially_relevant", "decision": decision,
                                "review_id": row.get("review_id"),
                                "rationale": (row.get("rationale") or "")[:400]}
        elif decision == "missing_relevant_repo":
            target = row.get("suggested_repo") or repo
            out[(qid, target)] = {"label": "relevant", "decision": decision,
                                  "review_id": row.get("review_id"),
                                  "rationale": (row.get("rationale") or "")[:400]}
    return out


def build_judged(split: str = "dev", include_expansion: bool = True) -> dict:
    """Merge every source into one judged table with provenance."""
    queries = load_v2(split)
    qids = {q["query_id"] for q in queries}
    v2_pairs: dict[tuple[str, str], str] = {}
    for q in queries:
        qid = q["query_id"]
        for r in q.get("relevant_repos") or []:
            v2_pairs[(qid, r)] = "relevant"
        for r in q.get("partially_relevant_repos") or []:
            v2_pairs[(qid, r)] = "partially_relevant"
        for r in q.get("ambiguous_repos") or []:
            v2_pairs[(qid, r)] = "ambiguous"

    revisions = load_v2_revisions()
    history_all = load_expansion_verdicts() if include_expansion else {}
    history = {k: v for k, v in history_all.items() if k[0] in qids}

    judged: dict[tuple[str, str], dict] = {}
    # precedence 3 first, then overwrite with higher-precedence sources
    for key, rec in history.items():
        judged[key] = {"label": rec["label"], "source": "phase2_expansion_v1",
                       "detail": rec.get("reason", ""), "source_file": rec.get("source_file")}
    for key, rec in revisions.items():
        if key[0] not in qids:
            continue
        judged[key] = {"label": rec["label"], "source": "qrels_v2_revision",
                       "detail": rec.get("rationale", ""),
                       "review_id": rec.get("review_id"), "decision": rec.get("decision")}
    for key, label in v2_pairs.items():
        judged[key] = {"label": label, "source": "qrels_v2_label", "detail": ""}

    by_label = Counter(rec["label"] for rec in judged.values())
    by_source = Counter(rec["source"] for rec in judged.values())
    return {
        "split": split,
        "queries": len(queries),
        "judged_pairs": len(judged),
        "by_label": dict(by_label),
        "by_source": dict(by_source),
        "pairs": judged,
        "queries_index": {q["query_id"]: q for q in queries},
        "inputs": {
            "v2_labels": len(v2_pairs),
            "v2_revisions": len([k for k in revisions if k[0] in qids]),
            "expansion_verdicts_all": len(history_all),
            "expansion_verdicts_in_split": len(history),
        },
        "precedence": ["qrels_v2_label", "qrels_v2_revision", "phase2_expansion_v1"],
        "note": "ambiguous means judged-but-excluded-from-denominators, NOT unjudged. "
                "not_relevant means judged and negative, NOT unjudged.",
    }


def judged_repo_set(split: str = "dev") -> set[tuple[str, str]]:
    return set(build_judged(split)["pairs"])


def label_sets_for_query(judged: dict, qid: str) -> dict:
    """Per-query label buckets derived from the merged table."""
    strict, partial, ambiguous, negative = set(), set(), set(), set()
    for (q, repo), rec in judged["pairs"].items():
        if q != qid:
            continue
        label = rec["label"]
        if label == "relevant":
            strict.add(repo)
        elif label == "partially_relevant":
            partial.add(repo)
        elif label == "ambiguous":
            ambiguous.add(repo)
        elif label == "not_relevant":
            negative.add(repo)
    return {
        "strict": strict,
        "partial": partial,
        "lenient": strict | partial,
        "ambiguous": ambiguous,
        "negative": negative,
        "judged": strict | partial | ambiguous | negative,
    }


def compare_with_phase3a(split: str = "dev") -> dict:
    """Quantify what the Phase 3A bug changed (used in PHASE3B_REPORT)."""
    merged = build_judged(split)
    qids = set(merged["queries_index"])
    # Phase 3A's effective judged set
    old = set()
    for q in load_v2(split):
        for r in q.get("relevant_repos") or []:
            old.add((q["query_id"], r))
        for r in q.get("partially_relevant_repos") or []:
            old.add((q["query_id"], r))
        for r in q.get("ambiguous_repos") or []:
            old.add((q["query_id"], r))
    new = set(merged["pairs"])
    return {
        "phase3a_judged_pairs": len(old),
        "phase3b_judged_pairs": len(new),
        "added_pairs": len(new - old),
        "removed_pairs": len(old - new),
        "added_by_label": dict(Counter(merged["pairs"][k]["label"] for k in new - old)),
        "removed_by_label": dict(Counter(
            ("not_relevant" if True else "") for _ in (old - new))),
        "added_by_source": dict(Counter(merged["pairs"][k]["source"] for k in new - old)),
        "queries": len(qids),
    }


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--out", default=os.path.join(dsrlib.RESULTS, "phase3b",
                                                  "judged_pairs_dev_v2.json"))
    args = ap.parse_args()
    dsrlib.load_frozen()

    merged = build_judged(args.split)
    cmp = compare_with_phase3a(args.split)
    payload = {
        "table_version": "phase3b-judged-pairs/v1",
        "split": merged["split"],
        "queries": merged["queries"],
        "judged_pairs": merged["judged_pairs"],
        "by_label": merged["by_label"],
        "by_source": merged["by_source"],
        "inputs": merged["inputs"],
        "precedence": merged["precedence"],
        "note": merged["note"],
        "versus_phase3a": cmp,
        "pairs": [
            {"query_id": q, "repo": r, "label": rec["label"], "source": rec["source"],
             "detail": rec.get("detail", "")[:300]}
            for (q, r), rec in sorted(merged["pairs"].items())
        ],
    }
    dsrlib.write_json(args.out, payload)

    print(f"split={merged['split']}  queries={merged['queries']}  judged_pairs={merged['judged_pairs']}")
    print(f"  by label : {merged['by_label']}")
    print(f"  by source: {merged['by_source']}")
    print(f"  inputs   : {merged['inputs']}")
    print(f"\nversus Phase 3A:")
    print(f"  judged pairs {cmp['phase3a_judged_pairs']} -> {cmp['phase3b_judged_pairs']} "
          f"(+{cmp['added_pairs']})")
    print(f"  added by label {cmp['added_by_label']}")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
