# Phase 3D — test 结果表（qrels `dsh-readme-eval/v4-test`）

- 164 条 query；已判 pair 2461；strict relevant 358；partial 259；ambiguous 86
- 主口径：discovery@10、docQA@5；overall 主指标为每题按任务深度的 strict nDCG 宏平均
- bootstrap：10,000 次配对重采样，seed 20261205，95% 百分位 CI

## 表 1 主表（overall，按任务深度）

| 系统 | n | strict R@depth | MRR | strict nDCG@depth | graded nDCG@depth | lenient nDCG@10 | Evidence Hit@depth | Span Recall@depth | unjudged@depth |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 164 | 0.7709 | 0.7847 | 0.7302 | 0.7048 | 0.6657 | 0.8659 | 0.5615 | 0.0000 |
| Qwen3 dense | 164 | 0.6626 | 0.5845 | 0.5757 | 0.6269 | 0.6670 | 0.7927 | 0.5775 | 0.0000 |
| **frozen hybrid** | 164 | 0.8076 | 0.8026 | 0.7543 | 0.7421 | 0.7159 | 0.9146 | 0.6357 | 0.0000 |

## 表 2 分任务（overall 行按各任务主深度）

### discovery @10

| 系统 | n | strict Recall@depth | MRR | strict nDCG@depth | graded nDCG@depth | Evidence Hit@depth | Span Recall@depth | unjudged@depth |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 93 | 0.6640 | 0.7060 | 0.6143 | 0.5687 | 0.8710 | 0.4118 | 0.0000 |
| Qwen3 dense | 93 | 0.6212 | 0.5286 | 0.5094 | 0.5926 | 0.8710 | 0.5520 | 0.0000 |
| **frozen hybrid** | 93 | 0.7286 | 0.7496 | 0.6664 | 0.6431 | 0.9140 | 0.5006 | 0.0000 |

### docQA @5

| 系统 | n | strict Recall@depth | MRR | strict nDCG@depth | graded nDCG@depth | Evidence Hit@depth | Span Recall@depth | unjudged@depth |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 71 | 0.9108 | 0.8878 | 0.8819 | 0.8830 | 0.8592 | 0.7576 | 0.0000 |
| Qwen3 dense | 71 | 0.7169 | 0.6577 | 0.6626 | 0.6717 | 0.6901 | 0.6110 | 0.0000 |
| **frozen hybrid** | 71 | 0.9110 | 0.8721 | 0.8696 | 0.8716 | 0.9155 | 0.8126 | 0.0000 |

## 表 3 docQA 对象范围分层（主深度 @5）

| 系统 | 对象明确 n | nDCG | R@5 | 对象有歧义 n | nDCG | R@5 |
|---|---:|---:|---:|---:|---:|---:|
| BM25 | 48 | 0.9506 | 0.9792 | 23 | 0.7383 | 0.7681 |
| Qwen3 dense | 48 | 0.7699 | 0.8333 | 23 | 0.4387 | 0.4739 |
| **frozen hybrid** | 48 | 0.9532 | 1.0000 | 23 | 0.6949 | 0.7254 |

## 表 4 semantic discovery（25 条，@10）

| 系统 | n | strict nDCG@10 | R@10 | Evidence Hit@10 | Span Recall@10 |
|---|---:|---:|---:|---:|---:|
| BM25 | 25 | 0.3262 | 0.3762 | 0.72 | 0.2065 |
| Qwen3 dense | 25 | 0.5085 | 0.6907 | 0.96 | 0.6679 |
| **frozen hybrid** | 25 | 0.4422 | 0.4575 | 0.88 | 0.3665 |

## 表 5 hybrid − BM25（配对 bootstrap，主深度口径）

| 指标 | Δ | 95% CI low | 95% CI high | P(Δ>0) | n |
|---|---:|---:|---:|---:|---:|
| strict_ndcg_at_depth | +0.0242 | +0.0017 | +0.0467 | 0.9832 | 164 |
| strict_recall_at_depth | +0.0367 | +0.0081 | +0.0666 | 0.9936 | 164 |
| mrr | +0.0179 | -0.0153 | +0.0530 | 0.8482 | 164 |
| strict_ndcg@10 | +0.0235 | +0.0012 | +0.0460 | 0.9805 | 164 |
| evidence_hit_at_depth | +0.0488 | +0.0122 | +0.0854 | 0.9953 | 164 |
| span_recall_at_depth | +0.0741 | +0.0437 | +0.1061 | 1.0000 | 164 |
| plugin_discovery ndcg@10 | +0.0520 | +0.0219 | +0.0833 | 1.0000 | 93 |
| documentation_qa ndcg@5 | -0.0123 | -0.0434 | +0.0176 | 0.2049 | 71 |
| semantic discovery dense − hybrid nDCG@10 | +0.0663 | -0.0583 | +0.1839 | 0.8500 | 25 |

## 表 6 辅助：统一 @10（与旧报告衔接；docQA 6–10 名未成池）

| 系统 | n | strict R@10 | MRR | strict nDCG@10 | graded nDCG@10 | Evidence Hit@10 | Span Recall@10 | unjudged@10 | docQA 6–10 判定覆盖 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 164 | 0.7731 | 0.7853 | 0.7299 | 0.7035 | 0.872 | 0.5628 | 0.1988 | 29/355 = 0.0817 |
| Qwen3 dense | 164 | 0.6954 | 0.5887 | 0.5847 | 0.6351 | 0.811 | 0.5969 | 0.1945 | 36/355 = 0.1014 |
| **frozen hybrid** | 164 | 0.8309 | 0.8043 | 0.7613 | 0.7496 | 0.9207 | 0.6616 | 0.1372 | 130/355 = 0.3662 |

## 表 7 辅助：@10 的 hybrid − BM25

| 指标 | Δ | 95% CI | P(Δ>0) |
|---|---:|---|---:|
| strict_ndcg_at_depth | +0.0314 | [+0.0102, +0.0532] | 0.9990 |
| strict_recall_at_depth | +0.0578 | [+0.0310, +0.0878] | 1.0000 |
| mrr | +0.0190 | [-0.0139, +0.0531] | 0.8666 |
| strict_ndcg@10 | +0.0314 | [+0.0102, +0.0532] | 0.9990 |
| strict_recall@10 | +0.0578 | [+0.0310, +0.0878] | 1.0000 |
| evidence_hit_at_depth | +0.0488 | [+0.0183, +0.0854] | 0.9995 |
| span_recall_at_depth | +0.0987 | [+0.0697, +0.1300] | 1.0000 |

## 分母与样本

- strict relevant pair：**358**；partial：259；ambiguous（不进分母）：86
- unjudged 率按每题实际计分深度（discovery 10 / docQA 5）计算；`not_relevant` 视为已判，`ambiguous` 视为已判但不进相关性分母。
- evidence 指标按 query 的标注 span 计算；没有 span 的 query 被跳过（不记 0）；未召回仓库的 span 记 miss。
