#!/usr/bin/env python3
"""Build ``dsh-readme-eval/v3.1`` (dev) from v3 + the docQA object-identity re-review.

What changes and what does not
------------------------------
* v3 is the parent and is never modified.
* Only the 197 re-reviewed docQA pairs can change label.
* A pair that leaves the positive set has its evidence **removed from the query's
  evidence array** (so it stops counting toward Evidence Hit / Span Recall /
  Full Evidence) but is kept verbatim in the audit file.
* Six evidence spans whose recorded ``readme_section`` disagreed with the frozen
  chunk's ``heading_path`` are corrected from the SQLite content store.

Outputs
-------
    data/eval_reviewed/v3_1/eval_dev.jsonl
    data/eval_reviewed/v3_1/judged_pairs_v31.jsonl
    data/eval_reviewed/v3_1/evidence_changes_v31.jsonl
    data/eval_reviewed/v3_1/label_transitions_v31.jsonl
    data/eval_reviewed/v3_1/EVAL_MANIFEST_V31.json
    data/eval_reviewed/v3_1/V31_CHANGES.md

    python scripts/phase3c1_build.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import phase3c_judging as J  # noqa: E402

V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
V31_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3_1")
BASE = os.path.join(dsrlib.DATA, "phase3c")
REV_OUT = os.path.join(BASE, "revision", "out")
PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
POS = ("relevant", "partially_relevant")


def load_revision() -> dict[str, dict]:
    fs = sorted(f for f in os.listdir(REV_OUT) if f.endswith(".jsonl")) \
        if os.path.isdir(REV_OUT) else []
    out: dict[str, dict] = {}
    for f in fs:
        for r in dsrlib.read_jsonl(os.path.join(REV_OUT, f)):
            out[r["pair_id"]] = r
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=V31_DIR)
    args = ap.parse_args()
    dsrlib.load_frozen()
    dsrlib.ensure_dir(args.out_dir)

    v3_queries = {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V3_DIR, "eval_dev.jsonl"))}
    v3_judged = list(dsrlib.read_jsonl(os.path.join(V3_DIR, "judged_pairs_v3.jsonl")))
    for r in v3_judged:
        r.setdefault("pair_id", f"{r['query_id']}__{r['repo'].replace('/', '_')}")
    rev = load_revision()
    con = cs.connect()

    # ---- 1. the exact target set ------------------------------------------
    target_ids = [r["pair_id"] for r in v3_judged
                  if r["source"] in ("phase3c_blind_judgment", "adjudication")
                  and r["label"] in POS
                  and v3_queries[r["query_id"]]["task_type"] == "documentation_qa"]
    target_ids = sorted(set(target_ids))
    missing = [p for p in target_ids if p not in rev]
    extra = [p for p in rev if p not in set(target_ids)]
    assert not missing, f"{len(missing)} pairs never re-reviewed: {missing[:5]}"
    assert not extra, f"{len(extra)} unexpected re-review records"

    # validate the re-review
    judged_map = {r["pair_id"]: r for r in v3_judged}
    invalid = []
    for pid, r in rev.items():
        if r.get("label") not in J.LABELS:
            invalid.append((pid, "label"))
            continue
        if r.get("object_match") not in ("same", "different", "unclear"):
            invalid.append((pid, "object_match"))
            continue
        if r.get("answers") not in ("full", "partial", "none"):
            invalid.append((pid, "answers"))
            continue
        if r["label"] in POS and not (r.get("evidence") or []):
            invalid.append((pid, "positive_without_evidence"))
    assert not invalid, invalid[:5]

    # ---- 2. verify quotes, resolve chunk/heading --------------------------
    pid2repo = {p: judged_map[p]["repo"] for p in target_ids}
    readme_cache: dict[str, str] = {}
    quote_ok = quote_bad = 0
    fixed_headings = []
    for pid, r in rev.items():
        repo = pid2repo[pid]
        if repo not in readme_cache:
            readme_cache[repo] = (cs.get_repo(repo, con) or {}).get("readme") or ""
        for ev in r.get("evidence") or []:
            chunk = cs.get_chunk(ev["chunk_id"], con) if ev.get("chunk_id") else None
            chk = J.verify_quote(ev.get("quote", ""), readme_cache[repo],
                                 chunk["text"] if chunk else None)
            if not chk.get("ok") and chk.get("why") == "not_in_claimed_chunk":
                chk2 = J.verify_quote(ev.get("quote", ""), readme_cache[repo], None)
                if chk2.get("ok"):
                    for sct in cs.repo_sections(repo, con):
                        body = cs.get_chunk(sct["chunk_id"], con)
                        if body and J.norm(ev["quote"]) in J.norm(body["text"]):
                            ev["chunk_id"] = sct["chunk_id"]
                            ev["heading_path"] = sct["heading_path"]
                            chk = chk2
                            break
            ev["quote_verified"] = bool(chk.get("ok"))
            if chk.get("ok"):
                quote_ok += 1
            else:
                quote_bad += 1

    # ---- 3. build v3.1 ----------------------------------------------------
    # First pin down the heading inconsistencies that acceptance found in v3, so
    # all of them are corrected even when their pair is later downgraded.
    v3_heading_issues = []
    for qid, q in v3_queries.items():
        for e in q.get("evidence") or []:
            if not (e.get("provenance") or {}).get("phase3c_evidence"):
                continue
            cid = e.get("chunk_id")
            row = cs.get_chunk(cid, con) if cid else None
            if row and (row["heading_path"] or "") != (e.get("readme_section") or ""):
                v3_heading_issues.append({
                    "query_id": qid, "repo": e.get("repo"), "chunk_id": cid,
                    "old_heading": e.get("readme_section"),
                    "new_heading": row["heading_path"],
                })
    heading_keys = {(h["query_id"], h["chunk_id"], h["repo"]) for h in v3_heading_issues}

    out_queries = {}
    for qid, q in v3_queries.items():
        q2 = json.loads(json.dumps(q))
        q2["qrels_version"] = "dsh-readme-eval/v3.1"
        q2["v31"] = {"parent": "dsh-readme-eval/v3", "docqa_reviewed": 0,
                     "evidence_removed": 0, "evidence_added": 0, "heading_fixed": 0}
        out_queries[qid] = q2

    transitions = []
    evidence_changes = []
    removed_pairs = set()
    for pid in target_ids:
        r = rev[pid]
        old = judged_map[pid]
        qid, repo = old["query_id"], old["repo"]
        q = out_queries[qid]
        new_label = r["label"]
        q["v31"]["docqa_reviewed"] += 1
        if new_label == old["label"]:
            transitions.append({
                "pair_id": pid, "query_id": qid, "repo": repo,
                "old_label": old["label"], "new_label": new_label, "changed": False,
                "object_match": r.get("object_match"), "answers": r.get("answers"),
                "rationale": r.get("rationale", "")[:400],
                "object_evidence": (r.get("object_evidence") or "")[:400],
            })
            continue
        # label changed: move the repo between lists
        for lst in ("relevant_repos", "partially_relevant_repos", "ambiguous_repos"):
            q[lst] = [x for x in q.get(lst) or [] if x != repo]
        if new_label == "relevant":
            q["relevant_repos"] = sorted(set(q["relevant_repos"] + [repo]))
        elif new_label == "partially_relevant":
            q["partially_relevant_repos"] = sorted(set(q["partially_relevant_repos"] + [repo]))
        elif new_label == "ambiguous":
            q["ambiguous_repos"] = sorted(set(q["ambiguous_repos"] + [repo]))
        # else not_relevant: recorded in judged table only

        # evidence: keep the old span in the audit, drop it from the metric set
        old_spans = [e for e in (q.get("evidence") or [])
                     if e.get("repo") == repo
                     and (e.get("provenance") or {}).get("phase3c_evidence")]
        if new_label not in POS and old_spans:
            q["evidence"] = [e for e in q["evidence"] if e not in old_spans]
            q["v31"]["evidence_removed"] += len(old_spans)
            for e in old_spans:
                fixed = (qid, e.get("chunk_id"), repo) in heading_keys
                evidence_changes.append({
                    "pair_id": pid, "query_id": qid, "repo": repo,
                    "action": "removed_from_positive_evidence_set",
                    "reason": f"label {old['label']} -> {new_label}",
                    "chunk_id": e.get("chunk_id"),
                    "heading_path": e.get("readme_section"),
                    "heading_corrected": fixed,
                    "heading_corrected_to": next(
                        (h["new_heading"] for h in v3_heading_issues
                         if (h["query_id"], h["chunk_id"], h["repo"]) == (qid, e.get("chunk_id"), repo)),
                        None),
                    "quote": (e.get("evidence_text") or "")[:400],
                    "kept_in_audit": True,
                })
        elif new_label in POS:
            for ev in r.get("evidence") or []:
                if not ev.get("quote_verified"):
                    continue
                span = {
                    "repo": repo,
                    "readme_section": ev.get("heading_path") or "",
                    "evidence_text": ev.get("quote", ""),
                    "source_url": None,
                    "chunk_id": ev.get("chunk_id"),
                    "provenance": {"source": "phase3c1_docqa_review", "pair_id": pid,
                                   "judge": r.get("judge"),
                                   "quote_verified": True,
                                   "phase3c_evidence": True},
                }
                have = {(e.get("repo"), (e.get("evidence_text") or "")[:80])
                        for e in q["evidence"]}
                if (repo, (span["evidence_text"] or "")[:80]) not in have:
                    q["evidence"].append(span)
                    q["v31"]["evidence_added"] += 1
                    evidence_changes.append({
                        "pair_id": pid, "query_id": qid, "repo": repo,
                        "action": "added_evidence", "chunk_id": span["chunk_id"],
                        "heading_path": span["readme_section"],
                        "quote": span["evidence_text"][:400], "kept_in_audit": True})
        if new_label not in POS:
            removed_pairs.add(pid)
        transitions.append({
            "pair_id": pid, "query_id": qid, "repo": repo,
            "old_label": old["label"], "new_label": new_label, "changed": True,
            "object_match": r.get("object_match"), "answers": r.get("answers"),
            "rationale": r.get("rationale", "")[:400],
            "object_evidence": (r.get("object_evidence") or "")[:400],
        })

    # ---- 4. make every evidence span locatable, then fix heading drift ----
    # Two different jobs, deliberately kept apart:
    #  * Phase 3C-authored spans must agree with the frozen chunk (6 were wrong);
    #    only these are *corrected*.
    #  * v2-era spans have their own human-authored short section names and no
    #    chunk_id. They only get a chunk_id so they are locatable; their
    #    readme_section is preserved verbatim and never rewritten.
    heading_fixed = []
    spans_resolved = 0
    for qid, q in out_queries.items():
        for e in q.get("evidence") or []:
            repo = e.get("repo")
            cid = e.get("chunk_id")
            phase3c_span = bool((e.get("provenance") or {}).get("phase3c_evidence"))
            if cid:
                row = cs.get_chunk(cid, con)
                if (phase3c_span and row
                        and (row["heading_path"] or "") != (e.get("readme_section") or "")):
                    heading_fixed.append({
                        "query_id": qid, "repo": repo, "chunk_id": cid,
                        "old_heading": e.get("readme_section"),
                        "new_heading": row["heading_path"],
                    })
                    e["readme_section"] = row["heading_path"]
                    e["provenance"] = dict(e.get("provenance") or {})
                    e["provenance"]["heading_corrected_in"] = "v3.1"
                    q["v31"]["heading_fixed"] += 1
                continue
            if not repo:
                continue
            probe = J.norm(e.get("evidence_text") or "")[:120]
            if len(probe) < 24:
                continue
            for sct in cs.repo_sections(repo, con):
                body = cs.get_chunk(sct["chunk_id"], con)
                if body and probe in J.norm(body["text"]):
                    e["chunk_id"] = sct["chunk_id"]
                    e["provenance"] = dict(e.get("provenance") or {})
                    e["provenance"]["chunk_id_resolved_in"] = "v3.1"
                    spans_resolved += 1
                    break

    # ---- 5. judged table -------------------------------------------------
    out_judged = []
    for r in v3_judged:
        pid = f"{r['query_id']}__{r['repo'].replace('/', '_')}"
        if pid in rev:
            r = dict(r)
            r["label"] = rev[pid]["label"]
            r["source"] = "phase3c1_docqa_review"
            r["rationale"] = rev[pid].get("rationale", "")[:300]
            r["v31"] = {"old_label": judged_map[pid]["label"],
                        "object_match": rev[pid].get("object_match"),
                        "answers": rev[pid].get("answers")}
        out_judged.append(r)

    # ---- 6. acceptance ---------------------------------------------------
    v3_rel = {(qid, r) for qid, q in v3_queries.items() for r in q.get("relevant_repos") or []}
    v31_rel = {(qid, r) for qid, q in out_queries.items() for r in q.get("relevant_repos") or []}
    checks = {
        "queries_171": len(out_queries) == 171,
        "v3_relevant_preserved_except_reviewed": (v3_rel - v31_rel) <= {
            (r["query_id"], r["repo"]) for r in rev.values() if False} | {
            (judged_map[p]["query_id"], judged_map[p]["repo"]) for p in target_ids
            if rev[p]["label"] != "relevant"},
        "target_pairs_197": len(target_ids) == 197,
        "every_target_has_final_verdict": all(p in rev for p in target_ids),
        "no_duplicate_verdicts": len(rev) == len(target_ids),
        "labels_valid": all(r["label"] in J.LABELS for r in rev.values()),
        "quotes_verified": quote_bad == 0,
    }
    # every positive in v3.1 must have a locatable evidence span
    ev_map = defaultdict(set)
    for qid, q in out_queries.items():
        for e in q.get("evidence") or []:
            if e.get("chunk_id"):
                ev_map[qid].add(e["repo"])
    pos_pairs = [(qid, r) for qid, q in out_queries.items()
                 for r in (q.get("relevant_repos") or []) + (q.get("partially_relevant_repos") or [])]
    without = [p for p in pos_pairs if p[1] not in ev_map[p[0]]]
    checks["positives_have_evidence"] = not without
    checks["headings_consistent"] = all(
        (cs.get_chunk(e["chunk_id"], con) or {}).get("heading_path", None) == (e.get("readme_section") or "")
        for q in out_queries.values() for e in (q.get("evidence") or [])
        if e.get("chunk_id") and (e.get("provenance") or {}).get("phase3c_evidence"))

    dev_path = os.path.join(args.out_dir, "eval_dev.jsonl")
    rows = [out_queries[qid] for qid in sorted(out_queries)]
    dsrlib.write_jsonl(dev_path, rows)
    dsrlib.write_jsonl(os.path.join(args.out_dir, "judged_pairs_v31.jsonl"),
                       sorted(out_judged, key=lambda r: (r["query_id"], r["repo"])))
    dsrlib.write_jsonl(os.path.join(args.out_dir, "evidence_changes_v31.jsonl"), evidence_changes)
    dsrlib.write_jsonl(os.path.join(args.out_dir, "label_transitions_v31.jsonl"),
                       sorted(transitions, key=lambda r: r["pair_id"]))
    con.close()

    changed = [t for t in transitions if t["changed"]]
    trans = Counter((t["old_label"], t["new_label"]) for t in changed)
    manifest = {
        "eval_version": "dsh-readme-eval/v3.1",
        "split": "dev",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "parent": {"eval_version": "dsh-readme-eval/v3",
                   "dev_sha256": dsrlib.sha256_file(os.path.join(V3_DIR, "eval_dev.jsonl"))},
        "dataset_id": dsrlib.dataset_id(),
        "review": {
            "scope": "197 docQA pairs newly judged relevant/partial in Phase 3C",
            "rule": "object identity first (same package / verifiable alias / official migration "
                    "/ doc explicitly recording target behaviour), then answer completeness",
            "batches": 12, "pairs": len(target_ids),
            "changed": len(changed), "unchanged": len(transitions) - len(changed),
            "transitions": {f"{a}->{b}": c for (a, b), c in sorted(trans.items())},
            "object_match": dict(Counter(r.get("object_match") for r in rev.values())),
            "answers": dict(Counter(r.get("answers") for r in rev.values())),
            "quotes_ok": quote_ok, "quotes_bad": quote_bad,
        },
        "heading_corrections": v3_heading_issues,
        "heading_corrections_retained": len(
            [h for h in v3_heading_issues
             if h["query_id"] in out_queries
             and any(e.get("chunk_id") == h["chunk_id"] and e.get("repo") == h["repo"]
                     and (e.get("provenance") or {}).get("heading_corrected_in") == "v3.1"
                     for e in out_queries[h["query_id"]].get("evidence") or [])]),
        "heading_corrections_audit_only": len(v3_heading_issues) - len(
            [h for h in v3_heading_issues
             if h["query_id"] in out_queries
             and any(e.get("chunk_id") == h["chunk_id"] and e.get("repo") == h["repo"]
                     and (e.get("provenance") or {}).get("heading_corrected_in") == "v3.1"
                     for e in out_queries[h["query_id"]].get("evidence") or [])]),
        "spans_resolved_to_chunk": spans_resolved,
        "evidence_changes": len(evidence_changes),
        "counts": {
            "queries": len(rows),
            "strict_relevant_pairs": len(v31_rel),
            "strict_relevant_pairs_v3": len(v3_rel),
            "partially_relevant_pairs": sum(len(q.get("partially_relevant_repos") or []) for q in rows),
            "ambiguous_pairs": sum(len(q.get("ambiguous_repos") or []) for q in rows),
            "judged_pairs": len(out_judged),
            "evidence_spans": sum(len(q.get("evidence") or []) for q in rows),
            "positives_without_evidence": len(without),
        },
        "acceptance_checks": checks,
        "all_checks_pass": all(checks.values()),
        "files": {
            "eval_dev.jsonl": {"records": len(rows),
                               "sha256": dsrlib.sha256_file(dev_path)},
            "judged_pairs_v31.jsonl": {"records": len(out_judged),
                                       "sha256": dsrlib.sha256_file(
                                           os.path.join(args.out_dir, "judged_pairs_v31.jsonl"))},
        },
    }
    dsrlib.write_json(os.path.join(args.out_dir, "EVAL_MANIFEST_V31.json"), manifest)
    write_changes_md(args.out_dir, manifest, changed, heading_fixed)
    print(json.dumps({k: manifest[k] for k in ("review", "counts", "acceptance_checks",
                                               "all_checks_pass")}, indent=2, ensure_ascii=False))
    print(f"wrote {args.out_dir}")
    return 0 if manifest["all_checks_pass"] else 1


def write_changes_md(out_dir: str, m: dict, changed: list[dict], fixed: list[dict]) -> None:
    r = m["review"]
    lines = [
        "# v3.1-dev 变更清单（docQA 对象身份修订）",
        "",
        f"- 版本 `{m['eval_version']}`，父版本 `dsh-readme-eval/v3`（未修改）",
        f"- 复核范围：{r['pairs']} 个 Phase 3C 新增 docQA 正例（85 relevant / 112 partial），"
        f"{r['batches']} 个批次",
        f"- 规则：先判对象身份（同一包 / 可验证别名 / 官方迁移 / 明确记录目标插件行为的文档），"
        f"再判答案完整度",
        f"- **改动 {r['changed']} 个，未改动 {r['unchanged']} 个**",
        "",
        "## 标签转移",
        "",
        "| 旧标签 | 新标签 | 数量 |",
        "|---|---|---:|",
    ]
    for k, v in r["transitions"].items():
        a, b = k.split("->")
        lines.append(f"| {a} | {b} | {v} |")
    lines += [
        "",
        f"对象判定分布：`{r['object_match']}`；答案完整度：`{r['answers']}`",
        f"引文校验：{r['quotes_ok']} 通过 / {r['quotes_bad']} 失败",
        "",
        "## 证据",
        "",
        f"- evidence 变更记录 {m['evidence_changes']} 条（降级 pair 的旧引文移出指标集合、留在审计记录）",
        f"- heading 修正 **{len(fixed)}** 处：",
        "",
        "| query | chunk_id | 原 heading | 修正后 |",
        "|---|---|---|---|",
    ]
    for f in fixed:
        lines.append(f"| {f['query_id']} | `{f['chunk_id']}` | {f['old_heading']} | {f['new_heading']} |")
    lines += [
        "",
        "## 验收",
        "",
        "| 检查 | 结果 |",
        "|---|---|",
    ]
    for k, v in m["acceptance_checks"].items():
        lines.append(f"| {k} | {'PASS' if v else '**FAIL**'} |")
    lines.append("")
    with open(os.path.join(out_dir, "V31_CHANGES.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
