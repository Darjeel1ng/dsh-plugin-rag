#!/usr/bin/env python3
"""Build the human decision list for the audit-flagged queries.

Every row is one thing a reviewer can decide: a repository whose label may be
wrong, a repository that may be missing, or a query-level problem.

Rows are ordered so the most consequential decisions come first:
  1. multi-constraint queries where a labelled repo does not satisfy every requirement
  2. queries that may be missing a correct plugin
  3. queries whose quoted evidence does not answer the question
  4. everything else (leakage / synthetic / language / duplicate / ambiguity)

Quote selection: if agent-selected quotes are present under ``--quotes-dir`` they
win (they are constrained to verbatim README candidates); otherwise a heuristic
sentence scorer is used. When no sentence fits, the row says "证据不足" instead of
inventing one.

    python scripts/build_decision_list.py [--quotes-dir data/audit/quote_out]
    -> reports/EVAL_DECISION_LIST.md
    -> data/audit/EVAL_DECISION_LIST.csv
    -> data/audit/EVAL_DECISION_LIST.json
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import mdparse  # noqa: E402

WS = re.compile(r"\s+")
# quoted fragments can use "..." , '...', “...”, `...`; the lookbehind stops
# "clawbot's" from being parsed as an opening quote
QUOTED = re.compile(r"(?<![\w])['\"“`]([^'\"”`]{4,140})['\"”`]")
NEGATION = re.compile(r"\b(no|not|never|only|cannot|can't|unsupported|doesn't|does not|"
                      r"without|limited|limit|missing|ignore[sd]?|exclude[sd]?)\b", re.I)
LIMIT_HINT = re.compile(r"limitation|limit|faq|note|caveat|known issue|not supported|"
                        r"require|限制|说明|注意|已知", re.I)

PRIORITY_LABEL = {
    1: "多项要求未全部满足",
    2: "可能漏掉正确插件",
    3: "引用段落答不全问题",
    4: "其它（泄露 / 合成 / 语言 / 重复 / 歧义）",
}


def load_dir(path: str, prefix: str) -> list[dict]:
    out = []
    if not os.path.isdir(path):
        return out
    for name in sorted(os.listdir(path)):
        if name.startswith(prefix) and name.endswith(".jsonl"):
            out.extend(dsrlib.read_jsonl(os.path.join(path, name)))
    return out


def sentences_of(readme: str):
    """(sentence, heading_path) pairs, skipping fenced code."""
    out = []
    for sec in mdparse.split_sections(readme):
        heading = sec.as_dict()["heading_path"] or "(preamble)"
        body = re.sub(r"```.*?```", " ", sec.text, flags=re.S)
        for para in re.split(r"\n\s*\n", body):
            para = WS.sub(" ", para).strip()
            if not para:
                continue
            for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])", para):
                s = s.strip(" -•\t")
                # limitation bullets are often very short ("No group chats.")
                floor = 10 if NEGATION.search(s) else 25
                if floor <= len(s) <= 600:
                    out.append((s, heading))
    return out


def pick_quote(readme: str, observation: str, query: str, evidence_text: str):
    """Best verbatim sentence for this row, or None when nothing fits."""
    sents = sentences_of(readme)
    if not sents:
        return ({"text": evidence_text.strip(), "section": None, "kind": "evidence",
                 "verdict": None, "note": "Phase 2 记录的 evidence 原文"}
                if evidence_text else None)

    # 1) fragments the auditor quoted, searched verbatim in the README
    hints = [h.strip() for h in QUOTED.findall(observation or "") if len(h.strip()) >= 4]
    norm_readme = WS.sub(" ", readme).lower()
    for h in hints:
        h_norm = WS.sub(" ", h).strip().lower()
        if h_norm and h_norm in norm_readme:
            for s, heading in sents:
                if h_norm in s.lower():
                    return {"text": s, "section": heading, "kind": "quoted_fragment",
                            "verdict": None, "note": f"审计引用片段 {h!r}"}

    # 2) sentence scoring: observation words matter most, limitation sections get
    #    a bonus because that is where "does not support X" usually lives
    obs_t = {t for t in dsrlib.tokenize(observation or "") if len(t) > 3}
    q_t = {t for t in dsrlib.tokenize(query) if len(t) > 3}
    best, best_score = None, 0.0
    for s, heading in sents:
        st = {t for t in dsrlib.tokenize(s) if len(t) > 3}
        if not st:
            continue
        score = 3.0 * len(st & obs_t) + 1.0 * len(st & q_t)
        if LIMIT_HINT.search(heading) and NEGATION.search(s):
            score += 3.0
        if LIMIT_HINT.search(observation or "") and NEGATION.search(s):
            score += 1.0
        score = score / (len(st) ** 0.5)
        if score > best_score:
            best, best_score = (s, heading), score
    if best and best_score >= 1.6:
        return {"text": best[0], "section": best[1], "kind": "auto_selected",
                "verdict": None, "note": "按与审计说明的词面匹配自动选取，请人工核对"}
    if evidence_text:
        return {"text": evidence_text.strip(), "section": None, "kind": "evidence",
                "verdict": None, "note": "Phase 2 记录的 evidence 原文"}
    return None


def direction(quote: dict | None) -> str:
    if not quote:
        return "证据不足"
    v = quote.get("verdict")
    if v == "shows_gap":
        return "限制 / 反驳"
    if v == "supports_full":
        return "支持"
    if quote.get("kind") == "agent_selected":
        return "相关原文（方向需人工判断）"
    if quote.get("kind") == "evidence":
        return "支持（Phase 2 evidence）"
    if NEGATION.search(quote["text"]):
        return "限制 / 反驳"
    return "相关原文（方向需人工判断）"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--md-out", default=os.path.join(dsrlib.REPORTS, "EVAL_DECISION_LIST.md"))
    ap.add_argument("--csv-out", default=os.path.join(dsrlib.DATA, "audit", "EVAL_DECISION_LIST.csv"))
    ap.add_argument("--json-out", default=os.path.join(dsrlib.DATA, "audit", "EVAL_DECISION_LIST.json"))
    ap.add_argument("--quotes-dir", default=os.path.join(dsrlib.DATA, "audit", "quote_out"),
                    help="agent-selected quotes (optional)")
    ap.add_argument("--quote-input-dir", default=os.path.join(dsrlib.DATA, "audit", "quote_input"),
                    help="row_id -> (query_id, repo) mapping produced by build_quote_candidates.py")
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()
    eval_manifest = json.load(open(os.path.join(dsrlib.EVAL, "EVAL_DATASET_MANIFEST.json"),
                                   encoding="utf-8"))
    findings = json.load(open(os.path.join(dsrlib.RESULTS, "audit_findings.json"), encoding="utf-8"))
    per_query_audit = findings["per_query"]

    dev = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_dev.jsonl")))
    test = list(dsrlib.read_jsonl(os.path.join(dsrlib.EVAL, "eval_test.jsonl")))
    queries = {q["query_id"]: q for q in dev + test}

    offsets = json.load(open(os.path.join(dsrlib.WORK, "corpus_index.json"),
                             encoding="utf-8"))["offsets"]
    repo_cache: dict[str, dict] = {}

    def repo_record(name: str) -> dict:
        if name not in repo_cache:
            off = offsets.get(name)
            if off is None:
                repo_cache[name] = {}
            else:
                with open(dsrlib.CORPUS, "rb") as fh:
                    fh.seek(off)
                    repo_cache[name] = json.loads(fh.readline())
        return repo_cache[name]

    def readme_of(name: str) -> str:
        return repo_record(name).get("readme") or ""

    def url_of(name: str) -> str:
        rec = repo_record(name)
        return rec.get("readme_canonical_url") or rec.get("readme_url") or ""

    # agent-selected quotes, keyed by (query_id, repo); the agent may only pick a
    # verbatim candidate from the README or answer "insufficient". The agent output
    # only carries row_id, so resolve it through the quote-input batches.
    agent_quotes: dict[tuple, dict] = {}
    id_to_pair = {}
    for row in load_dir(args.quote_input_dir, "batch_"):
        if row.get("row_id"):
            id_to_pair[row["row_id"]] = (row.get("query_id"), row.get("repo"))
    for row in load_dir(args.quotes_dir, "batch_"):
        pair = id_to_pair.get(row.get("row_id"))
        if pair:
            agent_quotes[pair] = row

    def quote_for(qid: str, repo: str, obs: str, qtext: str, evidence: str):
        a = agent_quotes.get((qid, repo))
        if a and a.get("verdict") != "insufficient" and a.get("quote"):
            return {"text": a["quote"], "section": a.get("heading"),
                    "kind": "agent_selected", "verdict": a.get("verdict"),
                    "note": a.get("note", "")}
        if a and a.get("verdict") == "insufficient":
            return None
        return pick_quote(readme_of(repo), obs, qtext, evidence)

    rows: list[dict] = []
    for qid, info in sorted(per_query_audit.items()):
        if not info.get("needs_human"):
            continue
        q = queries[qid]
        obs_by_repo = defaultdict(list)
        query_level = []
        missing = []
        for f in info.get("flags_normalized", []):
            if f["category"] == "missing_relevant" and f.get("repo"):
                missing.append(f)
            elif f["category"] == "multi_constraint_mismatch" and f.get("repo"):
                obs_by_repo[f["repo"]].append(f)
            elif f["category"] in ("query_evidence_mismatch", "synthetic_bias", "answer_leakage",
                                   "language_sampling_bias", "duplicate_intent",
                                   "evaluation_dependency", "ambiguous_reconfirm"):
                query_level.append(f)

        assessment = {a.get("repo"): a for a in (info.get("repo_assessment") or [])}
        amb_rec = {a.get("repo"): a for a in (info.get("ambiguous_reconfirm") or [])}
        constraints = info.get("constraints") or []

        # (1) labelled repos that do not satisfy every requirement
        for repo, a in assessment.items():
            sat = a.get("satisfaction")
            if sat not in ("partial", "insufficient"):
                continue
            obs = "; ".join(f["detail"] for f in obs_by_repo.get(repo, [])) or a.get("note", "")
            quote = quote_for(qid, repo, obs, q["query"],
                              next((e.get("evidence_text") for e in (q.get("evidence") or [])
                                    if e.get("repo") == repo), ""))
            verdict = (quote or {}).get("verdict")
            if verdict == "supports_full":
                action = "keep_relevant"
                reason = (f"审计判 {sat}，但选出的原文显示该仓库满足要求；"
                          f"建议人工确认维持 relevant（{a.get('note', '').strip()[:200]}）")
                conf = "low"
            else:
                action = "partially_relevant" if sat == "partial" else "incomplete_evidence"
                reason = f"审计判定 {sat}：{a.get('note', '').strip()[:300]}"
                conf = "medium" if sat == "partial" else "low"
            rows.append({
                "priority": 1,
                "priority_label": PRIORITY_LABEL[1],
                "query_id": qid, "split": q["split"], "task_type": q["task_type"],
                "subtype": q["subtype"], "query": q["query"], "requirements": constraints,
                "item_type": "repo",
                "repo": repo,
                "current_label": "relevant",
                "current_origin": "seed" if repo in q["seed_repos"] else "expansion",
                "auditor_observation": obs,
                "readme_quote": quote["text"] if quote else None,
                "quote_section": quote["section"] if quote else None,
                "quote_url": url_of(repo),
                "quote_kind": quote["kind"] if quote else "none",
                "quote_verdict": verdict or "",
                "quote_direction": direction(quote),
                "recommended_action": action,
                "recommendation_reason": reason,
                "confidence": conf,
                "source_url": url_of(repo),
            })

        # (2) possibly missing repositories
        for f in missing:
            repo = f["repo"]
            quote = quote_for(qid, repo, f["detail"], q["query"], "")
            rows.append({
                "priority": 2,
                "priority_label": PRIORITY_LABEL[2],
                "query_id": qid, "split": q["split"], "task_type": q["task_type"],
                "subtype": q["subtype"], "query": q["query"], "requirements": constraints,
                "item_type": "missing_repo",
                "repo": repo,
                "current_label": "(未标注)",
                "current_origin": "not_in_qrels",
                "auditor_observation": f["detail"],
                "readme_quote": quote["text"] if quote else None,
                "quote_section": quote["section"] if quote else None,
                "quote_url": url_of(repo),
                "quote_kind": quote["kind"] if quote else "none",
                "quote_verdict": (quote or {}).get("verdict") or "",
                "quote_direction": direction(quote),
                "recommended_action": "add_relevant",
                "recommendation_reason": "该仓库满足 query 的约束，但不在 relevant_repos 中",
                "confidence": "medium",
                "source_url": url_of(repo),
            })

        # (3) ambiguous repos with an auditor suggestion -> lowest priority
        for repo, a in amb_rec.items():
            if a.get("suggestion") == "keep_ambiguous":
                continue
            qd = quote_for(qid, repo, a.get("note", ""), q["query"], "")
            rows.append({
                "priority": 4,
                "priority_label": PRIORITY_LABEL[4],
                "query_id": qid, "split": q["split"], "task_type": q["task_type"],
                "subtype": q["subtype"], "query": q["query"], "requirements": constraints,
                "item_type": "ambiguous_repo",
                "repo": repo,
                "current_label": "ambiguous",
                "current_origin": "expansion",
                "auditor_observation": a.get("note", ""),
                "readme_quote": qd["text"] if qd else None,
                "quote_section": qd["section"] if qd else None,
                "quote_url": url_of(repo),
                "quote_kind": qd["kind"] if qd else "none",
                "quote_verdict": (qd or {}).get("verdict") or "",
                "quote_direction": direction(qd),
                "recommended_action": ("remove_relevant" if a.get("suggestion") == "not_relevant"
                                       else "add_relevant"),
                "recommendation_reason": f"审计建议 {a.get('suggestion')}：{a.get('note', '')[:240]}",
                "confidence": "medium",
                "source_url": url_of(repo),
            })

        # (4) query-level issues: a query whose evidence does not answer it is
        # ranked above leakage / synthesis / language / duplication problems
        for f in query_level:
            if f["category"] == "ambiguous_reconfirm" and f.get("repo"):
                continue
            lvl = 3 if f["category"] == "query_evidence_mismatch" else 4
            qd = quote_for(qid, q["seed_repos"][0], f["detail"], q["query"],
                           (q.get("evidence") or [{}])[0].get("evidence_text", ""))
            rows.append({
                "priority": lvl,
                "priority_label": PRIORITY_LABEL[lvl],
                "query_id": qid, "split": q["split"], "task_type": q["task_type"],
                "subtype": q["subtype"], "query": q["query"], "requirements": constraints,
                "item_type": "query",
                "repo": q["seed_repos"][0],
                "current_label": "relevant",
                "current_origin": "seed",
                "auditor_observation": f["detail"],
                "readme_quote": qd["text"] if qd else None,
                "quote_section": qd["section"] if qd else None,
                "quote_url": url_of(q["seed_repos"][0]),
                "quote_kind": qd["kind"] if qd else "none",
                "quote_verdict": (qd or {}).get("verdict") or "",
                "quote_direction": direction(qd),
                "recommended_action": {
                    "query_evidence_mismatch": "incomplete_evidence",
                    "synthetic_bias": "query_formulation_problem",
                    "answer_leakage": "query_formulation_problem",
                    "language_sampling_bias": "query_formulation_problem",
                    "duplicate_intent": "query_formulation_problem",
                    "evaluation_dependency": "incorrect_relevance",
                }.get(f["category"], "suggested_correction"),
                "recommendation_reason": f"{f['category']}：{f['detail'][:260]}",
                "confidence": {"high": "high", "medium": "medium", "low": "low"}.get(
                    f["severity"], "medium"),
                "source_url": url_of(q["seed_repos"][0]),
            })

    rows.sort(key=lambda r: (r["priority"], r["query_id"], r["repo"] or ""))

    # ---------------------------------------------------------------- outputs
    os.makedirs(os.path.dirname(args.csv_out), exist_ok=True)
    cols = ["row_id", "review_id", "priority", "priority_label", "query_id", "split",
            "task_type", "subtype", "query", "requirements", "item_type", "repo", "repo_id",
            "current_label", "current_origin", "auditor_observation", "readme_quote",
            "quote_section", "quote_direction", "quote_verdict", "recommended_action",
            "recommendation_reason", "confidence", "source_url", "suggested_repo",
            "decision", "rationale"]
    with open(args.csv_out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for i, r in enumerate(rows, 1):
            out = {c: r.get(c, "") for c in cols}
            out["row_id"] = f"D{i:03d}"
            # aliases so apply_review_decisions.py can consume this file directly
            out["review_id"] = out["row_id"]
            out["repo_id"] = r.get("repo") or ""
            out["suggested_repo"] = r.get("repo") if r["item_type"] == "missing_repo" else ""
            out["requirements"] = " | ".join(r["requirements"])
            out["decision"] = ""
            out["rationale"] = ""
            w.writerow(out)

    dsrlib.write_json(args.json_out, {"dataset_id": frozen["dataset_id"],
                                      "eval_version": eval_manifest.get("eval_version"),
                                      "quotes_dir": os.path.relpath(args.quotes_dir, dsrlib.ROOT),
                                      "rows": rows})

    # ---------------------------------------------------------------- markdown
    by_priority = defaultdict(list)
    for r in rows:
        by_priority[r["priority"]].append(r)
    md = ["# 待裁决清单（62 道重点题）", "",
          f"- dataset_id: `{frozen['dataset_id']}`",
          f"- eval: `{eval_manifest.get('eval_version')}`，"
          f"335 条中 {len({r['query_id'] for r in rows})} 条需要裁决",
          f"- 共 **{len(rows)} 行**；每行一个可裁决对象（一个插件或一个 query 级问题）",
          "- 排序：① 多要求未全部满足 → ② 可能漏判插件 → ③ 引用段落答不全 → ④ 其它",
          "- 证据不足的行写“证据不足”，不做推测；原文引用附 GitHub blob 链接", ""]
    for p in sorted(by_priority):
        md.append(f"## {p}. {PRIORITY_LABEL[p]}（{len(by_priority[p])} 行）")
        md.append("")
        cur_q = None
        for r in by_priority[p]:
            if r["query_id"] != cur_q:
                cur_q = r["query_id"]
                md.append(f"### `{r['query_id']}` · {r['split']} · {r['task_type']}/{r['subtype']}")
                md.append("")
                md.append(f"**题目：** {r['query']}")
                md.append("")
                if r["requirements"]:
                    md.append(f"**要求：** {'; '.join(r['requirements'])}")
                    md.append("")
            md.append(f"- **`{r['repo']}`**（当前：{r['current_label']}，{r['current_origin']}）")
            md.append(f"  - 审计观察：{r['auditor_observation'][:400]}")
            if r["readme_quote"]:
                md.append(f"  - README 原文[{r['quote_section'] or '—'}]"
                          f"（{r['quote_direction']}）: \"{r['readme_quote'][:400]}\"")
                md.append(f"  - 链接: {r['quote_url']}")
            else:
                md.append("  - README 原文：**证据不足**"
                          "（未能在该仓库 README 中定位到直接支持或反驳的句子）")
            md.append(f"  - 建议：`{r['recommended_action']}` — {r['recommendation_reason'][:300]}")
            md.append("")
        md.append("")
    with open(args.md_out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")

    print(f"rows            : {len(rows)}")
    print(f"queries covered : {len({r['query_id'] for r in rows})}")
    for p in sorted(by_priority):
        print(f"  priority {p} ({PRIORITY_LABEL[p]}): {len(by_priority[p])}")
    print("  by action     : " + json.dumps(
        {k: sum(1 for r in rows if r["recommended_action"] == k)
         for k in sorted({r["recommended_action"] for r in rows})}, ensure_ascii=False))
    print(f"  no quote      : {sum(1 for r in rows if not r['readme_quote'])}")
    print(f"  agent quotes  : {sum(1 for r in rows if r['quote_kind'] == 'agent_selected')}")
    print(f"wrote {args.md_out}")
    print(f"wrote {args.csv_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
