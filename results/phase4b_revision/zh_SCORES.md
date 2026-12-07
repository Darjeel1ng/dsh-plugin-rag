# Phase 4B 修订评分结果

- 题数：**5**（缺失 []）
- 主指标：36 题等权的题内 F_ans 宏平均；微平均另列

| 指标 | v1 | v2 | Δ |
|---|---:|---:|---:|
| 宏平均 F_ans（主） | 0.6167 | 0.4833 | -0.1334 |
| 微平均 F_ans | 0.4545 | 0.4545 | 0.0 |
| 宏平均 F_prompt | 0.85 | 0.6333 | -0.2167 |
| 答对事实数 | 5 | 5 | 0 |
| 必答事实数 | 11 | 11 | 0 |
| 跨仓库错误 | 0 | 1 | 1 |
| 非法引用 | 0 | 0 | 0 |
| 未知条件保留 | 0 | 0 | 0 |
| “不支持”式断言 | 0 | 1 | 1 |
| 截断答案 | 3 | 3 | 0 |

| 类别 | 题数 | 事实 | v1 宏 | v2 宏 | Δ |
|---|---:|---:|---:|---:|---:|
| comparison | 1 | 4 | 0.25 | 0.25 | 0.0 |
| discovery | 1 | 3 | 0.3333 | 0.6667 | 0.3334 |
| docqa | 1 | 2 | 0.5 | 0.5 | 0.0 |
| partial | 2 | 2 | 1.0 | 0.5 | -0.5 |

- 改善 **1** / 持平 **3** / 退步 **1**

## 逐题

| 题 | 类别 | v1 事实 | v2 事实 | v1 宏 | v2 宏 | v1 错误 | v2 错误 |
|---|---|---|---|---:|---:|---|---|
| zh_q1 | discovery | 1/3 | 2/3 | 0.3333 | 0.6667 | output_truncated | passage_not_in_context |
| zh_q2 | docqa | 1/2 | 1/2 | 0.5 | 0.5 | passage_not_in_context | output_truncated |
| zh_q3 | comparison | 1/4 | 1/4 | 0.25 | 0.25 | output_truncated,passage_not_in_context | output_truncated,passage_not_in_context |
| zh_q4 | partial | 1/1 | 0/1 | 1.0 | 0.0 | - | passage_not_in_context |
| zh_q5 | partial | 1/1 | 1/1 | 1.0 | 1.0 | - | - |
