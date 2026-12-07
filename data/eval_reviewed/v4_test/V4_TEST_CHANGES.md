# v4-test 变更清单（Phase 3D 最终 test qrels）

- 版本 `dsh-readme-eval/v4-test`；父版本 `dsh-readme-eval/v2`（test，未修改）
- 164 条 query；已判 pair **2461**（继承 723 + 新增 1738）
- 标签：{'not_relevant': 1758, 'relevant': 358, 'ambiguous': 86, 'partially_relevant': 259}
- 来源：{'phase2_expansion_v1': 421, 'qrels_v2_label': 301, 'qrels_v2_revision': 1, 'phase3d_blind_judgment': 1722, 'adjudication': 12, 'docqa_object_audit': 4}
- evidence span：1054；正例缺证据：0
- v2 span 解析出 chunk_id：265，未解析 1
- 补证据记录：75；docQA 对象范围：{'identified': 48, 'ambiguous': 23}

## 证据变更

| action | 数量 |
|---|---:|
| added_evidence_backfill | 172 |
| added_evidence_blind_judgment | 608 |
| added_evidence_phase3d_adjudication | 9 |
| chunk_id_unresolved | 1 |
| removed_from_positive_evidence_set | 4 |
| resolved_chunk_id | 265 |

## 验收

| 检查 | 结果 |
|---|---|
| queries_164 | PASS |
| query_ids_match_v2 | PASS |
| query_text_unchanged | PASS |
| seed_repos_unchanged | PASS |
| pool_pairs_all_judged | PASS |
| pairs_unique | PASS |
| labels_valid | PASS |
| inherited_pairs_723 | PASS |
| new_pairs_1738 | PASS |
| adjudication_applied | PASS |
| object_audit_applied | PASS |
| out_of_pool_positives_retained | PASS |
| positives_with_evidence_or_recorded_backfill | PASS |
| backfill_completion_recorded | PASS |
| qrels_hash_saved | PASS |
