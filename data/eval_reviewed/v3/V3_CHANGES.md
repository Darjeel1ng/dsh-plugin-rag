# v3-dev 变更清单（Phase 3C）

- 版本：`dsh-readme-eval/v3`，父版本 `dsh-readme-eval/v2`（未修改）
- 生成时间：2026-12-06T03:23:34Z
- dataset：`sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`
- 171 条 query；strict relevant pair **260 → 466**；partial 489；ambiguous 87
- 已判定 pair 合计 **2532**（含负例）

## 新增盲判

- 判定 pair 数：**1789**（单判 1789，裁决 37）

| 标签 | 数量 |
|---|---:|
| relevant | 206 |
| partially_relevant | 483 |
| not_relevant | 1097 |
| ambiguous | 3 |

## 证据补全

- 继承正例 266 个，其中有 evidence **266**（完成率 **1.0**）
- 新增正例 689 个，其中带 evidence **689**
- 新增 evidence span 总数：1525，query evidence 总数 1788

## 验收

| 检查 | 结果 |
|---|---|
| queries_171 | PASS |
| v2_relevant_pairs_preserved | PASS |
| v2_relevant_pair_count_260 | PASS |
| not_in_pool_relevant_16 | PASS |
| not_in_pool_seed_14 | PASS |
| not_in_pool_still_relevant | PASS |
| new_pairs_all_judged | PASS |
| new_pairs_no_extra | PASS |
| no_duplicate_judgments | PASS |
| labels_valid | PASS |
| positives_have_evidence | PASS |
| quotes_verified | PASS |
