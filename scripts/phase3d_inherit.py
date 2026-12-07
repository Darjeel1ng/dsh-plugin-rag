#!/usr/bin/env python3
"""Phase 3D — build the test judgment inheritance table with provenance.

Sources, in precedence order (highest first):

    1. qrels_v2_label      the v2 test qrels lists (relevant / partially_relevant / ambiguous)
    2. qrels_v2_revision   explicit v2 review decisions (incorrect_relevance, partially_relevant,
                           missing_relevant_repo)
    3. phase2_expansion_v1 the Phase 2 expansion verdicts, strictly filtered to test query ids

The task statement fixes the expected pre-merge reconciliation: exactly 558
expansion verdicts on test queries — 421 not_relevant, 73 relevant, 64 ambiguous.
The build fails if that does not hold, so a silent change in the inputs cannot
slip through.

    python scripts/phase3d_inherit.py --build
    python scripts/phase3d_inherit.py --verify
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

TEST = os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_test.jsonl")
V2_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v2")
CHANGESET = os.path.join(V2_DIR, "review_changeset_5ba0b5f58683.json")
EXPAND = os.path.join(dsrlib.EVAL_WORK, "expand", "verdicts_*.jsonl")
OUT_DIR = os.path.join(dsrlib.DATA, "phase3d_test", "inheritance")
OUT = os.path.join(OUT_DIR, "inherited_pairs.jsonl")
SUMMARY = os.path.join(OUT_DIR, "inheritance_summary.json")
TABLE = os.path.join(OUT_DIR, "inheritance_reconciliation.md")
EXPECTED_EXPANSION = {"not_relevant": 421, "relevant": 73, "ambiguous": 64}
POS = ("relevant", "partially_relevant")
LIST_OF = {"relevant": "relevant_repos", "partially_relevant": "partially_relevant_repos",
           "ambiguous": "ambiguous_repos"}


def pair_id(qid: str, repo: str) -> str:
    return f"{qid}__{repo.replace('/', '_')}"


def load_test():
    return list(dsrlib.read_jsonl(TEST))


def load_expansion() -> tuple[dict, dict]:
    rows, files = {}, Counter()
    duplicates = Counter()
    for path in sorted(glob.glob(EXPAND)):
        for r in dsrlib.read_jsonl(path):
            key = (r["query_id"], r["repo"])
            if key in rows:
                duplicates[key] += 1
            rows[key] = {"label": r["label"], "reason": r.get("reason", ""),
                         "source_file": os.path.basename(path)}
            files[os.path.basename(path)] += 1
    return rows, {"files": dict(files), "duplicates": len(duplicates)}


def load_revisions() -> dict:
    out = {}
    with open(CHANGESET, "r", encoding="utf-8") as fh:
        cs = json.load(fh)
    for row in cs.get("changes", []):
        repo, qid = row.get("repo"), row.get("query_id")
        if not repo or not qid:
            continue
        decision = row.get("decision")
        target = repo
        if decision == "incorrect_relevance":
            label = "not_relevant"
        elif decision == "partially_relevant":
            label = "partially_relevant"
        elif decision == "missing_relevant_repo":
            label = "relevant"
            target = row.get("suggested_repo") or repo
        else:
            continue
        out[(qid, target)] = {"label": label, "decision": decision,
                              "review_id": row.get("review_id"),
                              "rationale": (row.get("rationale") or "")[:300]}
    return out


def build() -> dict:
    dsrlib.ensure_dir(OUT_DIR)
    queries = load_test()
    qids = {q["query_id"] for q in queries}
    task = {q["query_id"]: q["task_type"] for q in queries}
    subtype = {q["query_id"]: q.get("subtype") for q in queries}
    seeds = {q["query_id"]: set(q.get("seed_repos") or []) for q in queries}

    v2_pairs: dict[tuple[str, str], str] = {}
    overlaps = []
    for q in queries:
        qid = q["query_id"]
        seen = {}
        for label, lst in LIST_OF.items():
            for repo in q.get(lst) or []:
                if repo in seen:
                    overlaps.append({"query_id": qid, "repo": repo,
                                     "lists": [seen[repo], lst]})
                seen[repo] = lst
                v2_pairs[(qid, repo)] = label

    expansion_all, expansion_meta = load_expansion()
    expansion = {k: v for k, v in expansion_all.items() if k[0] in qids}
    assert len(expansion) == 558, f"expected 558 test expansion verdicts, got {len(expansion)}"
    exp_dist = Counter(v["label"] for v in expansion.values())
    assert dict(exp_dist) == EXPECTED_EXPANSION, f"expansion distribution drifted: {dict(exp_dist)}"

    revisions_all = load_revisions()
    revisions = {k: v for k, v in revisions_all.items() if k[0] in qids}
    assert not overlaps, f"v2 lists overlap: {overlaps[:5]}"

    judged: dict[tuple[str, str], dict] = {}
    # precedence 3 -> 2 -> 1
    for key, rec in expansion.items():
        judged[key] = {"final_label": rec["label"], "final_source": "phase2_expansion_v1",
                       "expansion_label": rec["label"], "expansion_reason": rec["reason"],
                       "expansion_file": rec["source_file"],
                       "v2_label": None, "v2_revision": None}
    for key, rec in revisions.items():
        prev = judged.get(key) or {}
        judged[key] = {"final_label": rec["label"], "final_source": "qrels_v2_revision",
                       "expansion_label": prev.get("expansion_label"),
                       "expansion_reason": prev.get("expansion_reason"),
                       "expansion_file": prev.get("expansion_file"),
                       "v2_label": None,
                       "v2_revision": {k: rec[k] for k in ("decision", "review_id", "rationale")}}
    for key, label in v2_pairs.items():
        prev = judged.get(key) or {}
        judged[key] = {"final_label": label, "final_source": "qrels_v2_label",
                       "expansion_label": prev.get("expansion_label"),
                       "expansion_reason": prev.get("expansion_reason"),
                       "expansion_file": prev.get("expansion_file"),
                       "v2_label": label, "v2_revision": prev.get("v2_revision")}

    rows = []
    overrides = Counter()
    override_examples = []
    for (qid, repo), rec in sorted(judged.items()):
        pid = pair_id(qid, repo)
        row = {
            "schema": "phase3d-inheritance/v1",
            "pair_id": pid, "query_id": qid, "repo": repo,
            "task_type": task[qid], "subtype": subtype[qid],
            "is_seed": repo in seeds[qid],
            "final_label": rec["final_label"], "final_source": rec["final_source"],
            "v2_label": rec.get("v2_label"),
            "v2_list": LIST_OF.get(rec.get("v2_label")) if rec.get("v2_label") else None,
            "v2_revision": rec.get("v2_revision"),
            "expansion_label": rec.get("expansion_label"),
            "expansion_reason": (rec.get("expansion_reason") or "")[:300],
            "expansion_file": rec.get("expansion_file"),
        }
        if rec.get("expansion_label") and rec["expansion_label"] != rec["final_label"]:
            key = (rec["expansion_label"], rec["final_label"], rec["final_source"])
            overrides[key] += 1
            if len(override_examples) < 30:
                override_examples.append({"pair_id": pid,
                                          "from": rec["expansion_label"],
                                          "to": rec["final_label"],
                                          "source": rec["final_source"]})
        rows.append(row)
    dsrlib.write_jsonl(OUT, rows)

    by_source = Counter(r["final_source"] for r in rows)
    by_label = Counter(r["final_label"] for r in rows)
    source_label = Counter((r["final_source"], r["final_label"]) for r in rows)
    summary = {
        "schema": "phase3d-inheritance-summary/v1",
        "split": "test", "queries": len(queries),
        "inputs": {
            "v2_label_pairs": len(v2_pairs),
            "v2_label_by_label": dict(Counter(v2_pairs.values())),
            "v2_revision_records_test": len(revisions),
            "v2_revision_by_decision": dict(Counter(v["decision"] for v in revisions.values())),
            "expansion_records_test": len(expansion),
            "expansion_by_label": dict(exp_dist),
            "expansion_files": expansion_meta["files"],
            "expansion_duplicate_pairs": expansion_meta["duplicates"],
            "v2_list_overlaps": len(overlaps),
        },
        "final": {
            "pairs": len(rows),
            "by_label": dict(by_label),
            "by_source": dict(by_source),
            "source_x_label": {f"{s}|{l}": c for (s, l), c in sorted(source_label.items())},
            "positives": by_label.get("relevant", 0) + by_label.get("partially_relevant", 0),
            "negatives": by_label.get("not_relevant", 0),
            "ambiguous": by_label.get("ambiguous", 0),
        },
        "overrides": {
            "count": sum(overrides.values()),
            "by_transition": {f"{a}->{b}|{s}": c for (a, b, s), c in sorted(overrides.items())},
            "examples": override_examples,
        },
        "expectations": {
            "expansion_total_558": len(expansion) == 558,
            "expansion_distribution_matches": dict(exp_dist) == EXPECTED_EXPANSION,
            "no_v2_list_overlap": not overlaps,
        },
        "precedence": ["qrels_v2_label", "qrels_v2_revision", "phase2_expansion_v1"],
    }
    dsrlib.write_json(SUMMARY, summary)

    lines = [
        "# Phase 3D — test 标签继承对账",
        "",
        "## 输入",
        "",
        "| 来源 | 记录数 | 分布 |",
        "|---|---:|---|",
        f"| v2 test qrels 标签 | {len(v2_pairs)} | {dict(Counter(v2_pairs.values()))} |",
        f"| v2 显式修订（test） | {len(revisions)} | {dict(Counter(v['decision'] for v in revisions.values()))} |",
        f"| Phase 2 expansion（test） | {len(expansion)} | {dict(exp_dist)} |",
        "",
        "预期 expansion 分布：421 not_relevant / 73 relevant / 64 ambiguous —— "
        f"**{'对账通过' if dict(exp_dist) == EXPECTED_EXPANSION else '对账失败'}**。",
        "",
        "## 最终继承",
        "",
        "| 最终来源 | pairs |",
        "|---|---:|",
    ]
    for s, c in sorted(by_source.items()):
        lines.append(f"| {s} | {c} |")
    lines += ["", "| 最终标签 | pairs |", "|---|---:|"]
    for l, c in sorted(by_label.items()):
        lines.append(f"| {l} | {c} |")
    lines += ["", "## 覆盖（expansion 标签 → 最终标签）", "",
              "| 转移 | 来源 | 数量 |", "|---|---|---:|"]
    for (a, b, s), c in sorted(overrides.items()):
        lines.append(f"| {a} → {b} | {s} | {c} |")
    lines += ["", f"合计覆盖 **{sum(overrides.values())}** 个 pair。", ""]
    with open(TABLE, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))
    return {"rows": len(rows), "summary": summary}


def verify() -> dict:
    if not os.path.isfile(OUT) or not os.path.isfile(SUMMARY):
        raise SystemExit("run --build first")
    rows = list(dsrlib.read_jsonl(OUT))
    summary = json.load(open(SUMMARY, encoding="utf-8"))
    queries = load_test()
    qids = {q["query_id"] for q in queries}
    checks = {
        "queries_164": len(queries) == 164,
        "pairs_unique": len({r["pair_id"] for r in rows}) == len(rows),
        "all_query_ids_test": all(r["query_id"] in qids for r in rows),
        "labels_valid": all(r["final_label"] in ("relevant", "partially_relevant",
                                                 "not_relevant", "ambiguous") for r in rows),
        "sources_valid": all(r["final_source"] in ("qrels_v2_label", "qrels_v2_revision",
                                                   "phase2_expansion_v1") for r in rows),
        "expansion_558": summary["inputs"]["expansion_records_test"] == 558,
        "expansion_distribution": summary["inputs"]["expansion_by_label"] == EXPECTED_EXPANSION,
        "v2_label_pairs_301": summary["inputs"]["v2_label_pairs"] == 301,
        "no_overlap": summary["inputs"]["v2_list_overlaps"] == 0,
    }
    report = {"verified_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "checks": checks, "all_ok": all(checks.values()),
              "rows": len(rows), "summary": summary["final"]}
    dsrlib.write_json(os.path.join(OUT_DIR, "INHERITANCE_VERIFICATION.json"), report)
    print(json.dumps(report, indent=2, ensure_ascii=False)[:3000])
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.build:
        out = build()
        print(json.dumps({k: out[k] for k in ("rows",)}, indent=2))
        print(json.dumps(out["summary"], indent=2, ensure_ascii=False)[:4000])
    if args.verify:
        rep = verify()
        return 0 if rep["all_ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
