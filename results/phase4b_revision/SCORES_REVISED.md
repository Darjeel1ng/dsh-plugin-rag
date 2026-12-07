# Phase 4B 修订评分结果

- 题数：**36**（缺失 []）
- 主指标：36 题等权的题内 F_ans 宏平均；微平均另列

| 指标 | v1 | v2 | Δ |
|---|---:|---:|---:|
| 宏平均 F_ans（主） | 0.5185 | 0.4815 | -0.037 |
| 微平均 F_ans | 0.4583 | 0.5 | 0.0417 |
| 宏平均 F_prompt | 0.6667 | 0.6875 | 0.0208 |
| 答对事实数 | 33 | 36 | 3 |
| 必答事实数 | 72 | 72 | 0 |
| 跨仓库错误 | 2 | 0 | -2 |
| 非法引用 | 0 | 0 | 0 |
| 未知条件保留 | 0 | 0 | 0 |
| “不支持”式断言 | 3 | 2 | -1 |
| 截断答案 | 12 | 14 | 2 |

| 类别 | 题数 | 事实 | v1 宏 | v2 宏 | Δ |
|---|---:|---:|---:|---:|---:|
| comparison | 5 | 20 | 0.3 | 0.4 | 0.1 |
| discovery | 11 | 15 | 0.5606 | 0.5455 | -0.0151 |
| docqa | 14 | 31 | 0.4286 | 0.5238 | 0.0952 |
| partial | 6 | 6 | 0.8333 | 0.3333 | -0.5 |

- 改善 **9** / 持平 **19** / 退步 **8**

## 逐题

| 题 | 类别 | v1 事实 | v2 事实 | v1 宏 | v2 宏 | v1 错误 | v2 错误 |
|---|---|---|---|---:|---:|---|---|
| d4b_disc_01 | discovery | 1/2 | 1/2 | 0.5 | 0.5 | passage_not_in_context | passage_not_in_context |
| d4b_disc_02 | discovery | 1/1 | 1/1 | 1.0 | 1.0 | - | - |
| d4b_disc_03 | discovery | 1/1 | 1/1 | 1.0 | 1.0 | - | - |
| d4b_disc_04 | discovery | 1/1 | 0/1 | 1.0 | 0.0 | - | output_truncated |
| d4b_disc_05 | discovery | 2/3 | 3/3 | 0.6667 | 1.0 | output_truncated | - |
| d4b_disc_06 | discovery | 1/1 | 1/1 | 1.0 | 1.0 | - | - |
| d4b_disc_07 | discovery | 0/1 | 0/1 | 0.0 | 0.0 | repo_not_retrieved | repo_not_retrieved |
| d4b_disc_08 | discovery | 0/1 | 0/1 | 0.0 | 0.0 | repo_not_retrieved | repo_not_retrieved |
| d4b_disc_09 | discovery | 1/1 | 1/1 | 1.0 | 1.0 | - | - |
| d4b_disc_10 | discovery | 0/2 | 1/2 | 0.0 | 0.5 | output_truncated,passage_not_in_context | passage_not_in_context |
| d4b_disc_11 | discovery | 0/1 | 0/1 | 0.0 | 0.0 | repo_not_retrieved | repo_not_retrieved |
| d4b_docqa_01 | docqa | 0/3 | 1/3 | 0.0 | 0.3333 | passage_not_in_context | output_truncated |
| d4b_docqa_02 | docqa | 0/2 | 0/2 | 0.0 | 0.0 | passage_not_in_context | passage_not_in_context |
| d4b_docqa_03 | docqa | 2/2 | 0/2 | 1.0 | 0.0 | - | passage_not_in_context |
| d4b_docqa_04 | docqa | 0/2 | 0/2 | 0.0 | 0.0 | generation_error | generation_error |
| d4b_docqa_05 | docqa | 0/2 | 0/2 | 0.0 | 0.0 | generation_error | generation_error |
| d4b_docqa_06 | docqa | 0/2 | 2/2 | 0.0 | 1.0 | passage_not_in_context | - |
| d4b_docqa_07 | docqa | 0/2 | 2/2 | 0.0 | 1.0 | passage_not_in_context | - |
| d4b_docqa_08 | docqa | 0/2 | 2/2 | 0.0 | 1.0 | passage_not_in_context | - |
| d4b_docqa_09 | docqa | 2/2 | 1/2 | 1.0 | 0.5 | - | generation_error |
| d4b_docqa_10 | docqa | 1/2 | 1/2 | 0.5 | 0.5 | generation_error | generation_error |
| d4b_docqa_11 | docqa | 2/2 | 2/2 | 1.0 | 1.0 | - | - |
| d4b_docqa_12 | docqa | 4/4 | 4/4 | 1.0 | 1.0 | - | - |
| d4b_docqa_13 | docqa | 1/2 | 0/2 | 0.5 | 0.0 | generation_error | passage_not_in_context |
| d4b_docqa_14 | docqa | 2/2 | 2/2 | 1.0 | 1.0 | - | - |
| d4b_cmp_01 | comparison | 1/4 | 2/4 | 0.25 | 0.5 | generation_error,passage_not_in_context | output_truncated,passage_not_in_context |
| d4b_cmp_02 | comparison | 2/4 | 1/4 | 0.5 | 0.25 | repo_not_retrieved | output_truncated,repo_not_retrieved |
| d4b_cmp_03 | comparison | 1/4 | 2/4 | 0.25 | 0.5 | generation_error,passage_not_in_context | passage_not_in_context |
| d4b_cmp_04 | comparison | 2/4 | 2/4 | 0.5 | 0.5 | repo_not_retrieved | repo_not_retrieved |
| d4b_cmp_05 | comparison | 0/4 | 1/4 | 0.0 | 0.25 | generation_error,passage_not_in_context | generation_error,passage_not_in_context |
| d4b_part_01 | partial | 1/1 | 0/1 | 1.0 | 0.0 | - | passage_not_in_context |
| d4b_part_02 | partial | 1/1 | 0/1 | 1.0 | 0.0 | - | generation_error |
| d4b_part_03 | partial | 1/1 | 1/1 | 1.0 | 1.0 | - | - |
| d4b_part_04 | partial | 0/1 | 0/1 | 0.0 | 0.0 | passage_not_in_context | passage_not_in_context |
| d4b_part_05 | partial | 1/1 | 1/1 | 1.0 | 1.0 | - | - |
| d4b_part_06 | partial | 1/1 | 0/1 | 1.0 | 0.0 | - | generation_error |
