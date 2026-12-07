#!/usr/bin/env python3
"""Render every Phase 3C revision number the report quotes.

    python scripts/make_phase3c1_tables.py
"""

from __future__ import annotations

import glob
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402

PHASE3C = os.path.abspath(os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c"))
V3_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3")
V31_DIR = os.path.join(dsrlib.DATA, "eval_reviewed", "v3_1")
REV_OUT = os.path.join(dsrlib.DATA, "phase3c", "revision", "out")
OUT_MD = os.path.join(PHASE3C, "phase3c1_tables.md")
OUT_JSON = os.path.join(PHASE3C, "phase3c1_tables.json")
LINES: list[str] = []
SYS = ("bm25", "dense", "hybrid")
LABEL = {"bm25": "BM25", "dense": "Qwen3 + heading", "hybrid": "frozen hybrid"}


def w(s="") -> None:
    LINES.append(s)


def load(path):
    p = path if os.path.isabs(path) else os.path.join(PHASE3C, path)
    if not os.path.isfile(p):
        return None
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def f4(x):
    return "—" if x is None else f"{x:.4f}"


def table(headers, rows):
    w("| " + " | ".join(headers) + " |")
    w("|" + "|".join(["---"] * len(headers)) + "|")
    for r in rows:
        w("| " + " | ".join(str(c) for c in r) + " |")
    w()


def main() -> int:
    man = load(os.path.join(V31_DIR, "EVAL_MANIFEST_V31.json"))
    ev = load("evaluation_v31.json")
    if man is None or ev is None:
        raise SystemExit("run phase3c1_build.py and phase3c1_evaluate.py first")

    tables = {}
    w("# Phase 3C 定向修订 — 生成表")
    w()
    w(f"数据：`data/eval_reviewed/v3_1/`、`results/phase3c/*`。dev 171 条，冻结排名未重跑检索。")
    w()

    # ---------------------------------------------------------- 1. transitions
    w("## 1. 197 条 docQA 复核的标签转移")
    w()
    r = man["review"]
    rows = []
    for k, v in r["transitions"].items():
        a, b = k.split("->")
        rows.append([a, b, v])
    table(["旧标签（v3）", "新标签（v3.1）", "数量"], rows)
    w(f"合计改动 **{r['changed']}** / 未改动 **{r['unchanged']}**；"
      f"对象判定 {r['object_match']}；答案完整度 {r['answers']}；"
      f"引文 {r['quotes_ok']} 通过 / {r['quotes_bad']} 失败。")
    w()
    tables["review"] = r

    # ------------------------------------------------------------ 2. per-query
    w("## 2. 逐条复核记录（按 query 汇总）")
    w()
    recs = []
    for f in sorted(glob.glob(os.path.join(REV_OUT, "*.jsonl"))):
        recs += list(dsrlib.read_jsonl(f))
    by_q = Counter(x["query_id"] for x in recs)
    obj = Counter((x["query_id"], x["object_match"]) for x in recs)
    rows = [[q, by_q[q], obj[(q, "same")], obj[(q, "different")], obj[(q, "unclear")]]
            for q in sorted(by_q)]
    table(["query", "复核 pair 数", "object=same", "object=different", "object=unclear"], rows)
    w(f"{len(recs)} 条记录覆盖 {len(by_q)} 条 query。")
    w()
    tables["review_records"] = {"queries": len(by_q), "records": len(recs)}

    # ------------------------------------------------------- 3. regression cases
    w("## 3. 回归检查案例")
    w()
    v3q = {q["query_id"]: q for q in dsrlib.read_jsonl(os.path.join(V3_DIR, "eval_dev.jsonl"))}
    for qid in ("q-beginner-023", "q-advanced_dsh_user-021"):
        w(f"**{qid}** — {v3q[qid]['query'][:200]}")
        w()
        rows = []
        for x in recs:
            if x["query_id"] != qid:
                continue
            rows.append([x["pair_id"].split("__", 1)[1].replace("_", "/", 1),
                         x["object_match"], x["answers"], x["label"],
                         (x.get("object_evidence") or "")[:110]])
        table(["候选 repo", "object", "answers", "新标签", "对象证据（README 摘录）"], rows)
    w("目标插件分别是 `SiliconSailor/dsh-dual-browser` 与 "
      "`XiaoluoFoxington/dsh-theme-hacker-terminal`；两份期望证据分别是 "
      "`plugin-data/dsh-browser/settings.json` 与目标主题自身的安装/重载说明。")
    w()
    tables["regression"] = {x["pair_id"]: x for x in recs
                            if x["query_id"] in ("q-beginner-023", "q-advanced_dsh_user-021")}

    # ------------------------------------------------------------- 4. changes
    w("## 4. 证据与 heading 变更")
    w()
    w(f"- evidence 变更记录 **{man['evidence_changes']}** 条（降级 pair 的旧引文移出指标集合、保留在审计记录）")
    w(f"- heading 修正 **{len(man['heading_corrections'])}** 处：保留集内 {man['heading_corrections_retained']} 处、"
      f"仅审计记录 {man['heading_corrections_audit_only']} 处")
    w(f"- v2 时代无 chunk_id 的 evidence 通过正文索引补全 **{man['spans_resolved_to_chunk']}** 条，"
      f"其 `readme_section` 保持原样不改写")
    w()
    rows = [[h["query_id"], f"`{h['chunk_id']}`", h["old_heading"], h["new_heading"]]
            for h in man["heading_corrections"]]
    table(["query", "chunk_id", "原 heading（错误）", "修正后"], rows)
    tables["changes"] = {"evidence_changes": man["evidence_changes"],
                         "heading_corrections": man["heading_corrections"]}

    # ------------------------------------------------------------- 5. metrics
    w("## 5. v3 vs v3.1 复评（同一批冻结排名）")
    w()
    for bname, label in (("v3", "v3-dev"), ("v3_1", "v3.1-dev")):
        b = ev["bundles"][bname]
        w(f"**{label}** — strict relevant {b['label_totals']['strict_relevant_pairs']}, "
          f"partial {b['label_totals']['partially_relevant_pairs']}, "
          f"judged {b['judged_pairs']}")
        w()
        rows = []
        for s in SYS:
            o = b["at10"][s]["overall"]
            d5 = b["docqa_depth"][s]
            rows.append([LABEL[s], f4(o["recall@10"]), f4(o["mrr"]), f4(o["ndcg@10"]),
                         f4(o["graded_ndcg@10"]), f4(o["lenient_recall@10"]),
                         f4(o["evidence_hit@10"]), f4(o["span_recall@10"]),
                         f4(o["full_evidence@10"]), f4(o["unjudged@10"]),
                         f4(d5["ndcg@5"])])
        table(["system", "R@10", "MRR", "nDCG@10", "graded nDCG@10", "lenient R@10",
               "evidence hit@10", "span recall@10", "full evidence@10", "unjudged@10",
               "docQA nDCG@5"], rows)
    tables["bundles"] = ev["bundles"]

    # -------------------------------------------------------- 6. pool depth
    w("## 6. 两种口径：overall@10 与 overall@pool-depth")
    w()
    w("`overall@10` = 所有 query 都按实际输出的 top-10 计分（3A/3B/3C 原口径）；"
      "`overall@pool-depth` = discovery 按 10、docQA 按 5 计分（每条 query 用其成池深度）。"
      "两者定义不同，不可混用。")
    w()
    rows = []
    for bname in ("v3", "v3_1"):
        for dn, dlabel in (("at10", "@10"), ("pool_depth", "@pool-depth")):
            for s in SYS:
                o = ev["bundles"][bname][dn][s]["overall"]
                rows.append([bname, dlabel, LABEL[s], f4(o["recall@10"]), f4(o["ndcg@10"]),
                             f4(o["mrr"]), f4(o["span_recall@10"]), f4(o["unjudged@10"])])
    table(["qrels", "口径", "system", "R@10", "nDCG@10", "MRR", "spanR@10", "unjudged@10"], rows)
    w("注：`@pool-depth` 的 unjudged@10 恒为 0，因为池就是按这三个系统的输出深度建立的——"
      "这是定义使然，不是「判定完整」的证据。")
    w()

    # ------------------------------------------------------------ 7. grouped
    w("## 7. 分组结果（v3.1，按各任务主口径）")
    w()
    w("discovery 取 @10，docQA 取 @5（docQA 池深为 5）。")
    w()
    rows = []
    for s in SYS:
        b = ev["bundles"]["v3_1"]
        d = b["docqa_depth"][s]
        g = b["at10"][s]
        rows.append([LABEL[s],
                     f4(g["plugin_discovery"]["ndcg@10"]),
                     f4(g["plugin_discovery"]["recall@10"]),
                     f4(g["semantic_discovery"]["ndcg@10"]),
                     f4(d["ndcg@5"]), f4(d["recall@5"]),
                     f4(d["coverage_6_10"])])
    table(["system", "discovery nDCG@10", "discovery R@10", "semantic nDCG@10",
           "docQA nDCG@5", "docQA R@5", "docQA 6–10 判定覆盖"], rows)
    tables["grouped_v31"] = {s: {"docqa": ev["bundles"]["v3_1"]["docqa_depth"][s],
                                 "discovery": ev["bundles"]["v3_1"]["at10"][s]["plugin_discovery"],
                                 "semantic": ev["bundles"]["v3_1"]["at10"][s]["semantic_discovery"]}
                             for s in SYS}

    # ------------------------------------------------------------ 8. bootstrap
    w("## 8. hybrid − BM25 配对 bootstrap（10,000 次）")
    w()
    rows = []
    for k, v in ev["bootstrap_hybrid_minus_bm25"].items():
        for metric in ("ndcg@10", "recall@10", "mrr", "evidence_hit@10", "span_recall@10"):
            m = v[metric]
            rows.append([k, metric, f"{m['delta']:+.4f}",
                         f"[{m['ci95_low']:+.4f}, {m['ci95_high']:+.4f}]",
                         f4(m["p_positive"])])
    table(["qrels:口径", "metric", "Δ", "95% CI", "P(Δ>0)"], rows)
    tables["bootstrap"] = ev["bootstrap_hybrid_minus_bm25"]

    # ------------------------------------------------------------- 9. movement
    w("## 9. v3 → v3.1 得分变化最大的 query（hybrid @10）")
    w()
    rows = []
    for r in ev["biggest_hybrid_drops"][:6] + ev["biggest_hybrid_gains"][:6]:
        rows.append([r["query_id"], r["subtype"], f"{r['n_relevant_v3']}→{r['n_relevant_v31']}",
                     f"{r['n_partial_v3']}→{r['n_partial_v31']}",
                     f4(r["hybrid_ndcg_v3"]), f4(r["hybrid_ndcg_v31"]),
                     f"{r['delta_hybrid']:+.4f}"])
    table(["query", "subtype", "relevant 数", "partial 数", "nDCG v3", "nDCG v3.1", "Δ"], rows)
    tables["movement"] = ev["movement"]

    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(LINES) + "\n")
    dsrlib.write_json(OUT_JSON, tables)
    print("\n".join(LINES[:4]))
    print(f"... {len(LINES)} lines\nwrote {OUT_MD}\nwrote {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
