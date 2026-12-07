#!/usr/bin/env python3
"""Build ``dsh-readme-eval/v3`` (dev) from v2 + historical judgments + Phase 3C.

Inputs (all read-only)
----------------------
* ``data/eval_reviewed/v2/eval_dev.jsonl``            the complete v2 dev qrels
* ``scripts/judgments.py``                            v2 labels + v2 revisions + Phase 2 expansion
* ``results/phase3c/judgments_new.jsonl``             1,789 blind judgments
* ``results/phase3c/adjudication.jsonl``              disagreements resolved by a third judge
* ``results/phase3c/evidence_backfill.jsonl``         evidence added to inherited positives

Outputs
-------
* ``data/eval_reviewed/v3/eval_dev.jsonl``     v3 qrels, same schema as v2 plus v3 provenance
* ``data/eval_reviewed/v3/judged_pairs_v3.jsonl`` every judged (query, repo) incl. negatives
* ``data/eval_reviewed/v3/evidence_v3_added.jsonl`` evidence spans added in v3
* ``data/eval_reviewed/v3/EVAL_MANIFEST_V3.json``  counts + acceptance checks
* ``data/eval_reviewed/v3/CHANGELOG.jsonl`` / ``V3_CHANGES.md``

v2 is never modified.

    python scripts/phase3c_build_v3.py
    python scripts/phase3c_build_v3.py --check     # acceptance checks only
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import judgments  # noqa: E402

V2_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v2")
V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
POOL = os.path.join(hybridlib.RESULTS_DIR, "phase3c_pool_dev_v1.jsonl")

POSITIVE = ("relevant", "partially_relevant")
ALL_LABELS = ("relevant", "partially_relevant", "not_relevant", "ambiguous")


def load_jsonl(path: str) -> list[dict]:
    return list(dsrlib.read_jsonl(path)) if os.path.isfile(path) else []


def collect_judgments() -> tuple[dict, dict]:
    """Final verdict per new pair, with source (single judge / adjudicated)."""
    merged: dict[str, dict] = {}
    for rec in load_jsonl(os.path.join(PHASE3C, "judgments_new.jsonl")):
        merged[rec["pair_id"]] = dict(rec, final_source="phase3c_blind_judgment")
    n_single = len(merged)
    n_adj = 0
    for rec in load_jsonl(os.path.join(PHASE3C, "adjudication.jsonl")):
        pid = rec["pair_id"]
        base = merged.get(pid, {})
        merged[pid] = dict(base, **{
            "pair_id": pid, "query_id": rec["query_id"], "repo": rec["repo"],
            "label": rec["label"], "rationale": rec.get("rationale", ""),
            "constraints": rec.get("constraints") or [],
            "evidence": rec.get("evidence") or [],
            "final_source": "adjudication",
            "adjudicator": rec.get("judge"),
        })
        n_adj += 1
    return merged, {"single": n_single, "adjudicated": n_adj,
                    "total": len(merged)}


def build() -> dict:
    dsrlib.load_frozen()
    dsrlib.ensure_dir(V3_DIR)

    v2_queries = {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V2_DIR, "eval_dev.jsonl"))}
    historical = judgments.build_judged("dev")
    new, new_stats = collect_judgments()
    backfill = {r["pair_id"]: r for r in load_jsonl(os.path.join(PHASE3C, "evidence_backfill.jsonl"))}
    pool = {r["pair_id"]: r for r in dsrlib.read_jsonl(POOL)}

    out_queries = {}
    added_evidence: list[dict] = []
    judged_rows: list[dict] = []
    ev_by_query_repo: dict[tuple[str, str], list[dict]] = defaultdict(list)

    # ---- 1. every v2 label survives verbatim -----------------------------
    for qid, q in v2_queries.items():
        out_queries[qid] = json.loads(json.dumps(q))  # deep copy
        out_queries[qid]["relevant_repos"] = sorted(set(q.get("relevant_repos") or []))
        out_queries[qid]["partially_relevant_repos"] = sorted(
            set(q.get("partially_relevant_repos") or []))
        out_queries[qid]["ambiguous_repos"] = sorted(set(q.get("ambiguous_repos") or []))
        out_queries[qid]["v3"] = {"added_pairs": [], "evidence_added": []}

    # ---- 2. historical judged pairs (incl. negatives) --------------------
    for (qid, repo), rec in historical["pairs"].items():
        if qid not in out_queries:
            continue
        judged_rows.append({
            "query_id": qid, "repo": repo, "label": rec["label"],
            "source": rec["source"], "evidence_supplied": False,
            "detail": (rec.get("detail") or "")[:300],
        })

    # ---- 3. Phase 3C verdicts -------------------------------------------
    for pid, rec in sorted(new.items()):
        qid, repo = rec["query_id"], rec["repo"]
        if qid not in out_queries:
            continue
        q = out_queries[qid]
        label = rec["label"]
        q["v3"]["added_pairs"].append({"repo": repo, "label": label,
                                       "source": rec["final_source"],
                                       "pair_id": pid})
        if label == "relevant":
            if repo not in q["relevant_repos"]:
                q["relevant_repos"].append(repo)
            q["relevant_repos"] = sorted(set(q["relevant_repos"]))
            q["partially_relevant_repos"] = [r for r in q["partially_relevant_repos"] if r != repo]
            q["ambiguous_repos"] = [r for r in q["ambiguous_repos"] if r != repo]
        elif label == "partially_relevant":
            if repo not in q["partially_relevant_repos"]:
                q["partially_relevant_repos"].append(repo)
            q["partially_relevant_repos"] = sorted(set(q["partially_relevant_repos"]))
            q["ambiguous_repos"] = [r for r in q["ambiguous_repos"] if r != repo]
        elif label == "ambiguous":
            if repo not in q["ambiguous_repos"]:
                q["ambiguous_repos"].append(repo)
            q["ambiguous_repos"] = sorted(set(q["ambiguous_repos"]))
        # not_relevant: recorded in judged_rows only
        for ev in rec.get("evidence") or []:
            if not ev.get("quote_verified") or label not in POSITIVE:
                continue
            span = {
                "repo": repo,
                "readme_section": ev.get("heading_path") or "",
                "evidence_text": ev.get("quote", ""),
                "source_url": pool.get(pid, {}).get("readme_url"),
                "chunk_id": ev.get("chunk_id"),
                "provenance": {"source": rec["final_source"], "pair_id": pid,
                               "judge": rec.get("judge"),
                               "quote_verified": True,
                               "phase3c_evidence": True},
            }
            ev_by_query_repo[(qid, repo)].append(span)
            added_evidence.append(dict(span, query_id=qid, pair_id=pid))
            q["v3"]["evidence_added"].append(ev.get("chunk_id"))
        judged_rows.append({
            "query_id": qid, "repo": repo, "label": label,
            "source": rec["final_source"], "evidence_supplied": bool(rec.get("evidence")),
            "rationale": (rec.get("rationale") or "")[:300],
        })

    # ---- 4. evidence backfill for inherited positives --------------------
    for pid, rec in sorted(backfill.items()):
        qid, repo = rec["query_id"], rec["repo"]
        if qid not in out_queries:
            continue
        q = out_queries[qid]
        for ev in rec.get("evidence") or []:
            if not ev.get("quote_verified"):
                continue
            span = {
                "repo": repo,
                "readme_section": ev.get("heading_path") or "",
                "evidence_text": ev.get("quote", ""),
                "source_url": pool.get(pid, {}).get("readme_url"),
                "chunk_id": ev.get("chunk_id"),
                "provenance": {"source": "phase3c_evidence_backfill", "pair_id": pid,
                               "judge": rec.get("judge"),
                               "quote_verified": True,
                               "phase3c_evidence": True},
            }
            ev_by_query_repo[(qid, repo)].append(span)
            added_evidence.append(dict(span, query_id=qid, pair_id=pid))
            q["v3"]["evidence_added"].append(ev.get("chunk_id"))
        for row in judged_rows:
            if row["query_id"] == qid and row["repo"] == repo and row["evidence_supplied"] is False:
                row["evidence_supplied"] = bool(rec.get("evidence"))
                break

    # ---- 5. attach new evidence to the query records --------------------
    for (qid, repo), spans in ev_by_query_repo.items():
        q = out_queries[qid]
        existing = q.get("evidence") or []
        have = {(e.get("repo"), (e.get("evidence_text") or "")[:80]) for e in existing}
        for span in spans:
            key = (span["repo"], (span["evidence_text"] or "")[:80])
            if key not in have:
                existing.append(span)
                have.add(key)
        q["evidence"] = existing

    # ---- 6. version stamping -------------------------------------------
    for qid, q in out_queries.items():
        q["qrels_version"] = "dsh-readme-eval/v3"
        q["v3"]["n_added_pairs"] = len(q["v3"]["added_pairs"])
        q["review"] = dict(q.get("review") or {})
        q["review"]["v3"] = {
            "parent": "dsh-readme-eval/v2",
            "added_pairs": len(q["v3"]["added_pairs"]),
            "evidence_added": len(q["v3"]["evidence_added"]),
        }

    # ---- 7. write -------------------------------------------------------
    dev_path = os.path.join(V3_DIR, "eval_dev.jsonl")
    rows = [out_queries[qid] for qid in sorted(out_queries)]
    dsrlib.write_jsonl(dev_path, rows)
    dsrlib.write_jsonl(os.path.join(V3_DIR, "judged_pairs_v3.jsonl"),
                       sorted(judged_rows, key=lambda r: (r["query_id"], r["repo"])))
    dsrlib.write_jsonl(os.path.join(V3_DIR, "evidence_v3_added.jsonl"), added_evidence)

    # ---- 8. acceptance checks ------------------------------------------
    checks = {}
    checks["queries_171"] = len(rows) == 171
    v2_rel = {(qid, r) for qid, q in v2_queries.items() for r in q.get("relevant_repos") or []}
    v3_rel = {(qid, r) for qid, q in out_queries.items() for r in q.get("relevant_repos") or []}
    checks["v2_relevant_pairs_preserved"] = v2_rel <= v3_rel
    checks["v2_relevant_pair_count_260"] = len(v2_rel) == 260
    not_in_pool = [(qid, r) for (qid, r) in v2_rel
                   if (qid, r) not in {(p["query_id"], p["repo"]) for p in pool.values()}]
    checks["not_in_pool_relevant_16"] = len(not_in_pool) == 16
    checks["not_in_pool_seed_14"] = sum(
        1 for (qid, r) in not_in_pool if r in set(out_queries[qid].get("seed_repos") or [])) == 14
    checks["not_in_pool_still_relevant"] = all((q, r) in v3_rel for (q, r) in not_in_pool)

    new_ids = {pid for pid, r in new.items()}
    pool_new = {pid for pid, r in pool.items() if r["pool_status"] == "new_to_judge"}
    checks["new_pairs_all_judged"] = pool_new <= new_ids
    checks["new_pairs_no_extra"] = new_ids <= pool_new
    judged_pids = Counter(pid for pid in new_ids)
    checks["no_duplicate_judgments"] = all(v == 1 for v in judged_pids.values())
    labeled = Counter(r["label"] for r in new.values())
    checks["labels_valid"] = all(k in ALL_LABELS for k in labeled)
    pos_without_evidence = [pid for pid, r in new.items()
                            if r["label"] in POSITIVE and not (r.get("evidence") or [])]
    checks["positives_have_evidence"] = not pos_without_evidence
    bad_quotes = [pid for pid, r in new.items()
                  for ev in (r.get("evidence") or []) if not ev.get("quote_verified")]
    checks["quotes_verified"] = not bad_quotes

    # evidence completion rate for inherited positives
    inherited_pos = {(r["query_id"], r["repo"]) for r in judged_rows
                     if r["source"].startswith(("qrels_v2", "phase2")) and r["label"] in POSITIVE}
    v3_ev = {(qid, e.get("repo")) for qid, q in out_queries.items() for e in q.get("evidence") or []}
    with_ev = sum(1 for p in inherited_pos if p in v3_ev)
    evidence_completion = {
        "inherited_positive_pairs": len(inherited_pos),
        "with_evidence": with_ev,
        "rate": round(with_ev / len(inherited_pos), 4) if inherited_pos else None,
        "new_positive_pairs": len([1 for r in new.values() if r["label"] in POSITIVE]),
        "new_positive_with_evidence": len([1 for r in new.values()
                                           if r["label"] in POSITIVE and (r.get("evidence") or [])]),
    }

    manifest = {
        "eval_version": "dsh-readme-eval/v3",
        "split": "dev",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "parent": {
            "eval_version": "dsh-readme-eval/v2",
            "dev_sha256": dsrlib.sha256_file(os.path.join(V2_DIR, "eval_dev.jsonl")),
        },
        "dataset_id": dsrlib.dataset_id(),
        "files": {
            "eval_dev.jsonl": {"records": len(rows), "sha256": dsrlib.sha256_file(dev_path)},
            "judged_pairs_v3.jsonl": {"records": len(judged_rows),
                                       "sha256": dsrlib.sha256_file(
                                           os.path.join(V3_DIR, "judged_pairs_v3.jsonl"))},
            "evidence_v3_added.jsonl": {"records": len(added_evidence),
                                         "sha256": dsrlib.sha256_file(
                                             os.path.join(V3_DIR, "evidence_v3_added.jsonl"))},
        },
        "counts": {
            "queries": len(rows),
            "strict_relevant_pairs": len(v3_rel),
            "strict_relevant_pairs_v2": len(v2_rel),
            "partially_relevant_pairs": sum(len(q.get("partially_relevant_repos") or [])
                                            for q in rows),
            "ambiguous_pairs": sum(len(q.get("ambiguous_repos") or []) for q in rows),
            "judged_pairs_total": len(judged_rows),
            "judged_by_label": dict(Counter(r["label"] for r in judged_rows)),
            "judged_by_source": dict(Counter(r["source"] for r in judged_rows)),
            "new_judgments": new_stats,
            "new_judgments_by_label": dict(labeled),
            "evidence_spans_total": sum(len(q.get("evidence") or []) for q in rows),
            "evidence_spans_added": len(added_evidence),
        },
        "evidence_completion": evidence_completion,
        "acceptance_checks": checks,
        "all_checks_pass": all(checks.values()),
        "provenance": {
            "judging_config": "configs/phase3c_judging.json",
            "judge_prompt": "configs/phase3c_judge_prompt.md",
            "pool": "results/phase3b/phase3c_pool_dev_v1.jsonl",
            "blind_view": "results/phase3b/phase3c_pool_dev_v1_blind.jsonl",
        },
        "note": "v2 files are untouched. Every v3 label points back to one of: qrels_v2_label, "
                "qrels_v2_revision, phase2_expansion_v1, phase3c_blind_judgment, adjudication.",
    }
    dsrlib.write_json(os.path.join(V3_DIR, "EVAL_MANIFEST_V3.json"), manifest)

    changelog = {
        "version": "v3",
        "created_at": manifest["created_at"],
        "parent": "dsh-readme-eval/v2",
        "new_judgments": new_stats["total"],
        "new_labels": dict(labeled),
        "evidence_added": len(added_evidence),
        "strict_relevant_pairs": {"v2": len(v2_rel), "v3": len(v3_rel)},
        "checks_passed": sum(1 for v in checks.values() if v),
        "checks_total": len(checks),
    }
    with open(os.path.join(V3_DIR, "CHANGELOG.jsonl"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write(dsrlib.dumps(changelog) + "\n")

    write_changes_md(manifest, labeled, evidence_completion, checks)
    return manifest


def write_changes_md(manifest: dict, labeled: Counter, ev: dict, checks: dict) -> None:
    c = manifest["counts"]
    lines = [
        "# v3-dev 变更清单（Phase 3C）",
        "",
        f"- 版本：`{manifest['eval_version']}`，父版本 `dsh-readme-eval/v2`（未修改）",
        f"- 生成时间：{manifest['created_at']}",
        f"- dataset：`{manifest['dataset_id']}`",
        f"- {c['queries']} 条 query；strict relevant pair **{c['strict_relevant_pairs_v2']} → "
        f"{c['strict_relevant_pairs']}**；partial {c['partially_relevant_pairs']}；"
        f"ambiguous {c['ambiguous_pairs']}",
        f"- 已判定 pair 合计 **{c['judged_pairs_total']}**（含负例）",
        "",
        "## 新增盲判",
        "",
        f"- 判定 pair 数：**{manifest['counts']['new_judgments']['total']}**"
        f"（单判 {c['new_judgments']['single']}，裁决 {c['new_judgments']['adjudicated']}）",
        "",
        "| 标签 | 数量 |",
        "|---|---:|",
    ]
    for k in ALL_LABELS:
        lines.append(f"| {k} | {labeled.get(k, 0)} |")
    lines += [
        "",
        "## 证据补全",
        "",
        f"- 继承正例 {ev['inherited_positive_pairs']} 个，其中有 evidence **{ev['with_evidence']}**"
        f"（完成率 **{ev['rate']}**）",
        f"- 新增正例 {ev['new_positive_pairs']} 个，其中带 evidence "
        f"**{ev['new_positive_with_evidence']}**",
        f"- 新增 evidence span 总数：{c['evidence_spans_added']}，"
        f"query evidence 总数 {c['evidence_spans_total']}",
        "",
        "## 验收",
        "",
        "| 检查 | 结果 |",
        "|---|---|",
    ]
    for k, v in checks.items():
        lines.append(f"| {k} | {'PASS' if v else 'FAIL'} |")
    lines.append("")
    with open(os.path.join(V3_DIR, "V3_CHANGES.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    manifest = build()
    print(json.dumps({k: manifest[k] for k in ("counts", "evidence_completion",
                                               "acceptance_checks", "all_checks_pass")},
                     indent=2, ensure_ascii=False))
    print(f"wrote {V3_DIR}")
    return 0 if manifest["all_checks_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
