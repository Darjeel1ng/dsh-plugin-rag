#!/usr/bin/env python3
"""Phase 3D — render the final tables from phase3d_evaluation.json.

    python scripts/phase3d_tables.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

OUT_DIR = os.path.join(dsrlib.RESULTS, "phase3d_test")
EVAL = os.path.join(OUT_DIR, "phase3d_evaluation.json")
MD = os.path.join(OUT_DIR, "phase3d_tables.md")
JS = os.path.join(OUT_DIR, "phase3d_tables.json")
SYS = ("bm25", "dense", "hybrid")
NAME = {"bm25": "BM25", "dense": "Qwen3 dense", "hybrid": "**frozen hybrid**"}


def row(system: str, m: dict) -> str:
    def f(v, d=4):
        return "—" if v is None else f"{v:.{d}f}"
    return (f"| {NAME[system]} | {m['n']} | {f(m['strict_recall_at_depth'])} | "
            f"{f(m['mrr'])} | {f(m['strict_ndcg_at_depth'])} | "
            f"{f(m['graded_ndcg_at_depth'])} | {f(m['evidence_hit_at_depth'])} | "
            f"{f(m['span_recall_at_depth'])} | {f(m['unjudged_at_depth'])} |")


HEAD = ("| 系统 | n | strict Recall@depth | MRR | strict nDCG@depth | graded nDCG@depth | "
        "Evidence Hit@depth | Span Recall@depth | unjudged@depth |\n"
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", default=EVAL)
    args = ap.parse_args()
    with open(args.eval, "r", encoding="utf-8") as fh:
        ev = json.load(fh)
    lt = ev["label_totals"]
    lines = [
        "# Phase 3D — test 结果表（qrels `dsh-readme-eval/v4-test`）",
        "",
        f"- 164 条 query；已判 pair {lt['judged_pairs']}；strict relevant {lt['strict_relevant_pairs']}；"
        f"partial {lt['partially_relevant_pairs']}；ambiguous {lt['ambiguous_pairs']}",
        "- 主口径：discovery@10、docQA@5；overall 主指标为每题按任务深度的 strict nDCG 宏平均",
        "- bootstrap：10,000 次配对重采样，seed 20261205，95% 百分位 CI",
        "",
        "## 表 1 主表（overall，按任务深度）",
        "",
        "| 系统 | n | strict R@depth | MRR | strict nDCG@depth | graded nDCG@depth | lenient nDCG@10 | Evidence Hit@depth | Span Recall@depth | unjudged@depth |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in SYS:
        m = ev["pool_depth"][s]["overall"]
        def f(v, d=4):
            return "—" if v is None else f"{v:.{d}f}"
        lines.append(
            f"| {NAME[s]} | {m['n']} | {f(m['strict_recall_at_depth'])} | {f(m['mrr'])} | "
            f"{f(m['strict_ndcg_at_depth'])} | {f(m['graded_ndcg_at_depth'])} | "
            f"{f(m['lenient_ndcg@10'])} | {f(m['evidence_hit_at_depth'])} | "
            f"{f(m['span_recall_at_depth'])} | {f(m['unjudged_at_depth'])} |")
    lines += ["", "## 表 2 分任务（overall 行按各任务主深度）", ""]
    for task, label in (("plugin_discovery", "discovery @10"), ("documentation_qa", "docQA @5")):
        lines += [f"### {label}", "", HEAD]
        for s in SYS:
            lines.append(row(s, ev["pool_depth"][s][task]))
        lines.append("")
    lines += ["## 表 3 docQA 对象范围分层（主深度 @5）", "",
              "| 系统 | 对象明确 n | nDCG | R@5 | 对象有歧义 n | nDCG | R@5 |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for s in SYS:
        a = ev["pool_depth"][s]["docqa_object_identified"]
        b = ev["pool_depth"][s]["docqa_object_ambiguous"]
        lines.append(f"| {NAME[s]} | {a['n']} | {a['strict_ndcg_at_depth']:.4f} | "
                     f"{a['strict_recall_at_depth']:.4f} | {b['n']} | "
                     f"{b['strict_ndcg_at_depth']:.4f} | {b['strict_recall_at_depth']:.4f} |")
    lines += ["", "## 表 4 semantic discovery（25 条，@10）", "",
              "| 系统 | n | strict nDCG@10 | R@10 | Evidence Hit@10 | Span Recall@10 |",
              "|---|---:|---:|---:|---:|---:|"]
    for s in SYS:
        m = ev["at10_depth"][s]["semantic_discovery"]
        lines.append(f"| {NAME[s]} | {m['n']} | {m['strict_ndcg@10']:.4f} | "
                     f"{m['recall@10']:.4f} | {m['evidence_hit@10']} | {m['span_recall@10']} |")
    lines += ["", "## 表 5 hybrid − BM25（配对 bootstrap，主深度口径）", "",
              "| 指标 | Δ | 95% CI low | 95% CI high | P(Δ>0) | n |",
              "|---|---:|---:|---:|---:|---:|"]
    b = ev["bootstrap"]["hybrid_minus_bm25:pool"]
    for k in ("strict_ndcg_at_depth", "strict_recall_at_depth", "mrr",
              "strict_ndcg@10", "evidence_hit_at_depth", "span_recall_at_depth"):
        v = b[k]
        lines.append(f"| {k} | {v['delta']:+.4f} | {v['ci95_low']:+.4f} | "
                     f"{v['ci95_high']:+.4f} | {v['p_positive']:.4f} | {v['n_queries']} |")
    for task, metric in (("plugin_discovery", "ndcg@10"), ("documentation_qa", "ndcg@5")):
        v = ev["bootstrap"][f"hybrid_minus_bm25:{task}"][metric]
        lines.append(f"| {task} {metric} | {v['delta']:+.4f} | {v['ci95_low']:+.4f} | "
                     f"{v['ci95_high']:+.4f} | {v['p_positive']:.4f} | {v['n_queries']} |")
    v = ev["bootstrap"]["dense_minus_hybrid:semantic_discovery"]["strict_ndcg@10"]
    lines.append(f"| semantic discovery dense − hybrid nDCG@10 | {v['delta']:+.4f} | "
                 f"{v['ci95_low']:+.4f} | {v['ci95_high']:+.4f} | {v['p_positive']:.4f} | "
                 f"{v['n_queries']} |")
    lines += ["", "## 表 6 辅助：统一 @10（与旧报告衔接；docQA 6–10 名未成池）", "",
              "| 系统 | n | strict R@10 | MRR | strict nDCG@10 | graded nDCG@10 | Evidence Hit@10 | Span Recall@10 | unjudged@10 | docQA 6–10 判定覆盖 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for s in SYS:
        m = ev["at10_depth"][s]["overall"]
        cov = ev["docqa_6_10_coverage"][s]
        lines.append(f"| {NAME[s]} | {m['n']} | {m['strict_recall_at_depth']:.4f} | "
                     f"{m['mrr']:.4f} | {m['strict_ndcg@10']:.4f} | "
                     f"{m['graded_ndcg@10']:.4f} | {m['evidence_hit@10']} | "
                     f"{m['span_recall@10']} | {m['unjudged_at_depth']:.4f} | "
                     f"{cov['judged']}/{cov['slots']} = {cov['coverage']:.4f} |")
    lines += ["", "## 表 7 辅助：@10 的 hybrid − BM25", "",
              "| 指标 | Δ | 95% CI | P(Δ>0) |", "|---|---:|---|---:|"]
    for k, v in ev["bootstrap"]["hybrid_minus_bm25:at10"].items():
        lines.append(f"| {k} | {v['delta']:+.4f} | "
                     f"[{v['ci95_low']:+.4f}, {v['ci95_high']:+.4f}] | {v['p_positive']:.4f} |")
    lines += ["", "## 分母与样本", "",
              f"- strict relevant pair：**{lt['strict_relevant_pairs']}**；"
              f"partial：{lt['partially_relevant_pairs']}；ambiguous（不进分母）：{lt['ambiguous_pairs']}",
              "- unjudged 率按每题实际计分深度（discovery 10 / docQA 5）计算；"
              "`not_relevant` 视为已判，`ambiguous` 视为已判但不进相关性分母。",
              "- evidence 指标按 query 的标注 span 计算；没有 span 的 query 被跳过（不记 0）；"
              "未召回仓库的 span 记 miss。",
              ""]
    with open(MD, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))
    dsrlib.write_json(JS, {"eval_version": ev["eval_version"], "label_totals": lt,
                           "pool_depth": ev["pool_depth"], "at10_depth": ev["at10_depth"],
                           "bootstrap": ev["bootstrap"],
                           "docqa_6_10_coverage": ev["docqa_6_10_coverage"]})
    print(f"wrote {MD}")
    print(f"wrote {JS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
