# Phase 4B final English scores

- Questions: **36**; answers: **72**; unique facts: **72**; per-arm fact judgments: **144**
- Reviewer: deepseek-flash (DSH model review), 2026-12-06
- Scope: 36 English dev questions, v1/v2 original answers, 2600 prompt budget / 280 output cap

| metric | v1 | v2 | Δ |
|---|---:|---:|---:|
| macro F_ans (primary) | 0.6551 | 0.6875 | 0.0324 |
| micro F_ans | 0.6389 | 0.7083 | 0.0694 |
| macro F_prompt | 0.7824 | 0.7708 | -0.0116 |
| facts answered | 46 | 51 | 5 |
| facts required | 72 | 72 | 0 |
| unknown conditions kept | 2 | 4 | 2 |
| unfounded 'does not support' claims | 3 | 2 | -1 |
| truncated answers | 12 | 14 | 2 |

| category | questions | facts | v1 macro | v2 macro | Δ |
|---|---:|---:|---:|---:|---:|
| comparison | 5 | 20 | 0.45 | 0.55 | 0.1 |
| discovery | 11 | 15 | 0.5606 | 0.5455 | -0.0151 |
| docqa | 14 | 31 | 0.7976 | 0.8571 | 0.0595 |
| partial | 6 | 6 | 0.6667 | 0.6667 | 0.0 |

- improved **9** / tied **23** / regressed **4**

- Default strategy: **v1** (rule: adopt v2 iff macro delta >= +0.05 and no category loses > 0.05)

| question | category | v1 facts | v2 facts | v1 macro | v2 macro |
|---|---|---|---|---:|---:|
| d4b_disc_01 | discovery | 1/2 | 1/2 | 0.5 | 0.5 |
| d4b_disc_02 | discovery | 1/1 | 1/1 | 1.0 | 1.0 |
| d4b_disc_03 | discovery | 1/1 | 1/1 | 1.0 | 1.0 |
| d4b_disc_04 | discovery | 1/1 | 0/1 | 1.0 | 0.0 |
| d4b_disc_05 | discovery | 2/3 | 3/3 | 0.666667 | 1.0 |
| d4b_disc_06 | discovery | 1/1 | 1/1 | 1.0 | 1.0 |
| d4b_disc_07 | discovery | 0/1 | 0/1 | 0.0 | 0.0 |
| d4b_disc_08 | discovery | 0/1 | 0/1 | 0.0 | 0.0 |
| d4b_disc_09 | discovery | 1/1 | 1/1 | 1.0 | 1.0 |
| d4b_disc_10 | discovery | 0/2 | 1/2 | 0.0 | 0.5 |
| d4b_disc_11 | discovery | 0/1 | 0/1 | 0.0 | 0.0 |
| d4b_docqa_01 | docqa | 2/3 | 3/3 | 0.666667 | 1.0 |
| d4b_docqa_02 | docqa | 2/2 | 2/2 | 1.0 | 1.0 |
| d4b_docqa_03 | docqa | 2/2 | 0/2 | 1.0 | 0.0 |
| d4b_docqa_04 | docqa | 2/2 | 2/2 | 1.0 | 1.0 |
| d4b_docqa_05 | docqa | 2/2 | 2/2 | 1.0 | 1.0 |
| d4b_docqa_06 | docqa | 0/2 | 2/2 | 0.0 | 1.0 |
| d4b_docqa_07 | docqa | 1/2 | 2/2 | 0.5 | 1.0 |
| d4b_docqa_08 | docqa | 0/2 | 2/2 | 0.0 | 1.0 |
| d4b_docqa_09 | docqa | 2/2 | 2/2 | 1.0 | 1.0 |
| d4b_docqa_10 | docqa | 2/2 | 2/2 | 1.0 | 1.0 |
| d4b_docqa_11 | docqa | 2/2 | 2/2 | 1.0 | 1.0 |
| d4b_docqa_12 | docqa | 4/4 | 4/4 | 1.0 | 1.0 |
| d4b_docqa_13 | docqa | 2/2 | 0/2 | 1.0 | 0.0 |
| d4b_docqa_14 | docqa | 2/2 | 2/2 | 1.0 | 1.0 |
| d4b_cmp_01 | comparison | 2/4 | 2/4 | 0.5 | 0.5 |
| d4b_cmp_02 | comparison | 2/4 | 2/4 | 0.5 | 0.5 |
| d4b_cmp_03 | comparison | 2/4 | 3/4 | 0.5 | 0.75 |
| d4b_cmp_04 | comparison | 2/4 | 2/4 | 0.5 | 0.5 |
| d4b_cmp_05 | comparison | 1/4 | 2/4 | 0.25 | 0.5 |
| d4b_part_01 | partial | 1/1 | 0/1 | 1.0 | 0.0 |
| d4b_part_02 | partial | 1/1 | 1/1 | 1.0 | 1.0 |
| d4b_part_03 | partial | 0/1 | 1/1 | 0.0 | 1.0 |
| d4b_part_04 | partial | 0/1 | 0/1 | 0.0 | 0.0 |
| d4b_part_05 | partial | 1/1 | 1/1 | 1.0 | 1.0 |
| d4b_part_06 | partial | 1/1 | 1/1 | 1.0 | 1.0 |
