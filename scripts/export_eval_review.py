#!/usr/bin/env python3
"""Export the complete 335-query evaluation set for human review.

Read-only over the frozen Phase 2 evaluation set. Produces

  reports/EVAL_FULL_REVIEW.md       human-readable, grouped by task type/subtype
  data/audit/EVAL_FULL_REVIEW.jsonl one record per query, original fields verbatim
  data/audit/EXPORT_INDEX.json      counts + the verification result

The original labels are never rewritten: every audit observation lives under an
``audit`` object, and the Phase 2 fields keep their exact values.

    python scripts/export_eval_review.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

DISCOVERY_ORDER = ["semantic", "technical_capability", "constrained", "lexical"]
GROUP_TITLES = {
    "plugin_discovery": "A. Plugin Discovery",
    "documentation_qa": "B. Documentation QA",
}


def load_json(path: str, default=None):
    if not os.path.isfile(path):
        return default
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--md-out", default=os.path.join(dsrlib.REPORTS, "EVAL_FULL_REVIEW.md"))
    ap.add_argument("--jsonl-out", default=os.path.join(dsrlib.DATA, "audit", "EVAL_FULL_REVIEW.jsonl"))
    ap.add_argument("--index-out", default=os.path.join(dsrlib.DATA, "audit", "EXPORT_INDEX.json"))
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()
    dev = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl")))
    test = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))
    queries = {q["query_id"]: q for q in dev + test}

    findings = load_json(os.path.join(dsrlib.RESULTS, "audit_findings.json"), {"per_query": {}})
    per_query_audit = findings.get("per_query", {})
    stats = load_json(os.path.join(dsrlib.RESULTS, "audit_stats.json"), {"per_query": []})
    signals = {r["query_id"]: r for r in stats.get("per_query", [])}

    # ---------------------------------------------------------------- assemble records
    records = []
    for qid in sorted(queries):
        q = queries[qid]
        audit = per_query_audit.get(qid, {})
        sig = signals.get(qid, {})

        assessment = {a.get("repo"): a for a in (audit.get("repo_assessment") or [])}
        amb_reconfirm = {a.get("repo"): a for a in (audit.get("ambiguous_reconfirm") or [])}

        rel = []
        for r in q["relevant_repos"]:
            ev = [e for e in (q.get("evidence") or []) if e.get("repo") == r]
            a = assessment.get(r, {})
            rel.append({
                "repo": r,
                "origin": "seed" if r in q["seed_repos"] else "expansion",
                "phase2_label": "relevant",
                "audit_satisfaction": a.get("satisfaction", "not_assessed"),
                "audit_note": a.get("note", ""),
                "evidence": ev,
            })
        amb = []
        for r in q.get("ambiguous_repos") or []:
            ev = [e for e in (q.get("evidence") or []) if e.get("repo") == r]
            a = amb_reconfirm.get(r, {})
            amb.append({
                "repo": r,
                "phase2_label": "ambiguous",
                "audit_suggestion": a.get("suggestion", "not_reviewed"),
                "audit_note": a.get("note", ""),
                "evidence": ev,
            })

        record = dict(q)  # original fields, verbatim
        record["audit"] = {
            "export_version": "dsh-readme-eval-audit/v1",
            "constraints_from_auditor": audit.get("constraints") or [],
            "constraints_detected_automatically": sig.get("constraints", []),
            "n_constraints": sig.get("n_constraints"),
            "relevant_repo_detail": rel,
            "ambiguous_repo_detail": amb,
            "flags": audit.get("flags_normalized", []),
            "needs_human": bool(audit.get("needs_human")),
            "auditor_verdict": audit.get("verdict"),
            "automated_signals": {
                "words": sig.get("words"),
                "n_identifiers": sig.get("n_identifiers"),
                "seed_cjk_ratio": sig.get("seed_cjk_ratio"),
                "evidence_only_on_seed": sig.get("evidence_on_seed_only"),
            },
            "note": ("audit fields are observations only; phase2 labels above are unchanged"),
        }
        records.append(record)

    # ---------------------------------------------------------------- verification
    orig_ids = set(queries)
    out_ids = [r["query_id"] for r in records]
    checks = {
        "count_is_335": len(records) == 335,
        "dev_count": sum(1 for r in records if r["split"] == "dev") == 171,
        "test_count": sum(1 for r in records if r["split"] == "test") == 164,
        "no_duplicate_ids": len(out_ids) == len(set(out_ids)),
        "ids_match_original_exactly": set(out_ids) == orig_ids,
        "no_missing": not (orig_ids - set(out_ids)),
        "no_extra": not (set(out_ids) - orig_ids),
        "query_text_verbatim": all(r["query"] == queries[r["query_id"]]["query"] for r in records),
        "relevant_labels_verbatim": all(
            r["relevant_repos"] == queries[r["query_id"]]["relevant_repos"] for r in records),
        "ambiguous_labels_verbatim": all(
            (r.get("ambiguous_repos") or []) == (queries[r["query_id"]].get("ambiguous_repos") or [])
            for r in records),
        "split_verbatim": all(r["split"] == queries[r["query_id"]]["split"] for r in records),
    }
    failed = [k for k, v in checks.items() if not v]

    dsrlib.write_jsonl(args.jsonl_out, records)

    # ---------------------------------------------------------------- index stats
    by_subtype = Counter(r["subtype"] for r in records)
    by_difficulty = Counter(r.get("difficulty") for r in records)
    flagged = [r for r in records if r["audit"]["flags"]]
    index = {
        "export_version": "dsh-readme-eval-audit/v1",
        "dataset_id": frozen["dataset_id"],
        "queries": len(records),
        "splits": dict(Counter(r["split"] for r in records)),
        "by_task_type": dict(Counter(r["task_type"] for r in records)),
        "by_subtype": dict(sorted(by_subtype.items())),
        "by_difficulty": dict(sorted(by_difficulty.items())),
        "multi_relevant_queries": sum(1 for r in records if len(r["relevant_repos"]) > 1),
        "queries_with_ambiguous": sum(1 for r in records if r["audit"]["ambiguous_repo_detail"]),
        "flagged_queries": len(flagged),
        "needs_human": sum(1 for r in records if r["audit"]["needs_human"]),
        "by_flag_category": dict(Counter(
            f["category"] for r in records for f in r["audit"]["flags"]).most_common()),
        "checks": checks,
        "checks_failed": failed,
        "files": {
            "jsonl": os.path.relpath(args.jsonl_out, dsrlib.ROOT).replace("\\", "/"),
            "jsonl_sha256": dsrlib.sha256_file(args.jsonl_out),
        },
    }
    dsrlib.write_json(args.index_out, index)

    # ---------------------------------------------------------------- markdown
    md: list[str] = []
    md.append("# Evaluation set — full human review export")
    md.append("")
    md.append(f"- dataset_id: `{frozen['dataset_id']}`")
    md.append(f"- queries: **{len(records)}** (dev "
              f"{index['splits'].get('dev')} / test {index['splits'].get('test')})")
    md.append("- 逐字保留 Phase 2 的 query 文本与 relevance 标签；审计观察放在独立字段，不改原始标签。")
    md.append("- 生成: `scripts/export_eval_review.py`；校验: "
              + ("全部通过" if not failed else f"**失败 {failed}**"))
    md.append("")
    md.append("## 索引")
    md.append("")
    md.append("| 项 | 数量 |")
    md.append("|---|---:|")
    md.append(f"| 总 query | {len(records)} |")
    md.append(f"| dev / test | {index['splits'].get('dev')} / {index['splits'].get('test')} |")
    md.append(f"| plugin_discovery | {index['by_task_type'].get('plugin_discovery', 0)} |")
    md.append(f"| documentation_qa | {index['by_task_type'].get('documentation_qa', 0)} |")
    md.append(f"| multi-relevant | {index['multi_relevant_queries']} |")
    md.append(f"| 含 ambiguous 判断 | {index['queries_with_ambiguous']} |")
    md.append(f"| 被审计标记 | {index['flagged_queries']} |")
    md.append(f"| 建议人工重点复核 | {index['needs_human']} |")
    md.append("")
    md.append("| subtype | 数量 |")
    md.append("|---|---:|")
    for k, v in index["by_subtype"].items():
        md.append(f"| {k} | {v} |")
    md.append("")
    md.append("| difficulty | 数量 |")
    md.append("|---|---:|")
    for k, v in index["by_difficulty"].items():
        md.append(f"| {k} | {v} |")
    md.append("")
    md.append("**标记类别分布**：" + (", ".join(
        f"{k} {v}" for k, v in index["by_flag_category"].items()) or "无"))
    md.append("")
    md.append("---")
    md.append("")

    grouped: dict[tuple, list[dict]] = defaultdict(list)
    for r in records:
        grouped[(r["task_type"], r["subtype"])].append(r)

    order_key = lambda r: r["query_id"]  # noqa: E731
    for task in ("plugin_discovery", "documentation_qa"):
        subs = [s for s in DISCOVERY_ORDER if (task, s) in grouped]
        if task == "documentation_qa":
            subs = sorted(s for (t, s) in grouped if t == task)
        if not subs:
            continue
        md.append(f"# {GROUP_TITLES[task]}")
        md.append("")
        for sub in subs:
            rows = sorted(grouped[(task, sub)], key=order_key)
            md.append(f"## {task} / {sub} — {len(rows)} queries")
            md.append("")
            for i, r in enumerate(rows, 1):
                a = r["audit"]
                md.append(f"### {i}. `{r['query_id']}` · {r['split']} · "
                          f"{r.get('difficulty')}/{r.get('specificity')}")
                md.append("")
                md.append(f"**Query（逐字）:** {r['query']}")
                md.append("")
                md.append(f"- persona: `{r.get('generation_role')}` · "
                          f"seed: `{', '.join(r['seed_repos'])}` · "
                          f"relevant {len(r['relevant_repos'])} / ambiguous {len(a['ambiguous_repo_detail'])}")
                if a["constraints_from_auditor"] or a["constraints_detected_automatically"]:
                    cons = a["constraints_from_auditor"] or a["constraints_detected_automatically"]
                    md.append(f"- 约束条件: {'; '.join(cons)}")
                md.append("")
                md.append("**Relevant repos**")
                md.append("")
                for rel in a["relevant_repo_detail"]:
                    mark = {"full": "✅ full", "partial": "⚠️ partial",
                            "insufficient": "❔ insufficient"}.get(
                                rel["audit_satisfaction"], "— not assessed")
                    note = f" — {rel['audit_note']}" if rel["audit_note"] else ""
                    md.append(f"- `{rel['repo']}` ({rel['origin']}) · {mark}{note}")
                if a["ambiguous_repo_detail"]:
                    md.append("")
                    md.append("**Ambiguous repos**")
                    md.append("")
                    for amb in a["ambiguous_repo_detail"]:
                        note = f" — {amb['audit_note']}" if amb["audit_note"] else ""
                        md.append(f"- `{amb['repo']}` · 审计建议: {amb['audit_suggestion']}{note}")
                md.append("")
                evs = r["evidence"] or []
                if evs:
                    md.append("**Evidence**")
                    md.append("")
                    for e in evs:
                        txt = (e.get("evidence_text") or "").replace("\n", " ")
                        md.append(f"- [{e.get('readme_section')}] \"{txt}\"")
                        md.append(f"  - source: {e.get('source_url')}")
                else:
                    md.append("**Evidence**: *（该 query 无 evidence 记录）*")
                md.append("")
                md.append(f"**Validator:** {r.get('validation_status')} — "
                          f"{r.get('validation_notes') or 'n/a'}")
                if a["flags"]:
                    md.append("")
                    md.append("**⚠️ Audit flags**")
                    for f in a["flags"]:
                        repo = f" `{f['repo']}`" if f.get("repo") else ""
                        md.append(f"- **{f['category']}** ({f['severity']}){repo}: {f['detail']}")
                if a["needs_human"]:
                    md.append("")
                    md.append("**→ 建议人工重点复核**")
                md.append("")
            md.append("---")
            md.append("")

    md.append("## 附录：被标记 query 一览")
    md.append("")
    md.append("| query_id | split | category | severity | repo | detail |")
    md.append("|---|---|---|---|---|---|")
    for r in records:
        for f in r["audit"]["flags"]:
            md.append(f"| `{r['query_id']}` | {r['split']} | {f['category']} | {f['severity']} | "
                      f"{f.get('repo') or ''} | {(f['detail'] or '').replace('|', '/')} |")
    md.append("")

    os.makedirs(os.path.dirname(args.md_out), exist_ok=True)
    with open(args.md_out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")

    print(f"wrote {args.md_out} ({len(records)} queries)")
    print(f"wrote {args.jsonl_out}")
    print(f"checks: {len(checks) - len(failed)}/{len(checks)} passed")
    if failed:
        print(f"FAILED: {failed}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
