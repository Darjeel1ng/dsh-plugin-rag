# Phase 4B paired scores

- questions scored: **36** (missing: [])

| metric | v1 (4A) | v2 (section-aware) | Δ |
|---|---:|---:|---:|
| F_prompt | 0.6552 | 0.7414 | 0.08619999999999994 |
| F_ans | 0.4828 | 0.5172 | 0.034399999999999986 |
| facts | 58 | 58 | 0 |
| cross-repo errors | 2 | 0 | -2 |
| uncited assertions | 86 | 84 | -2 |
| invalid citations | 0 | 0 | 0 |
| unknown retained | 2 | 2 | 0 |

| category | v1 F_ans | v2 F_ans | Δ |
|---|---:|---:|---:|
| comparison | 0.3 | 0.5 | 0.2 |
| discovery | 0.5714 | 0.5714 | 0.0 |
| docqa | 0.4643 | 0.4643 | 0.0 |
| partial | 0.6667 | 0.6667 | 0.0 |

- improved: **7**, regressed: **6**, tied: **23**

## Per question

| question | cat | v1 facts | v2 facts | v1 F | v2 F | v1 prompt tok | v2 prompt tok |
|---|---|---|---|---:|---:|---:|---:|
| d4b_disc_01 | discovery | 1/2 | 1/2 | 0.5 | 0.5 | 2464 | 2580 |
| d4b_disc_02 | discovery | 1/1 | 1/1 | 1.0 | 1.0 | 2448 | 2546 |
| d4b_disc_03 | discovery | 1/1 | 1/1 | 1.0 | 1.0 | 2524 | 2376 |
| d4b_disc_04 | discovery | 1/1 | 0/1 | 1.0 | 0.0 | 2403 | 2520 |
| d4b_disc_05 | discovery | 1/2 | 2/2 | 0.5 | 1.0 | 2466 | 2590 |
| d4b_disc_06 | discovery | 1/1 | 1/1 | 1.0 | 1.0 | 2599 | 2576 |
| d4b_disc_07 | discovery | 0/1 | 0/1 | 0.0 | 0.0 | 2375 | 2564 |
| d4b_disc_08 | discovery | 0/1 | 0/1 | 0.0 | 0.0 | 2532 | 2410 |
| d4b_disc_09 | discovery | 1/1 | 1/1 | 1.0 | 1.0 | 2486 | 2550 |
| d4b_disc_10 | discovery | 1/2 | 1/2 | 0.5 | 0.5 | 2411 | 2562 |
| d4b_disc_11 | discovery | 0/1 | 0/1 | 0.0 | 0.0 | 2471 | 2567 |
| d4b_docqa_01 | docqa | 0/2 | 1/2 | 0.0 | 0.5 | 2474 | 2551 |
| d4b_docqa_02 | docqa | 0/2 | 0/2 | 0.0 | 0.0 | 2354 | 2546 |
| d4b_docqa_03 | docqa | 1/2 | 1/2 | 0.5 | 0.5 | 2578 | 2477 |
| d4b_docqa_04 | docqa | 1/2 | 0/2 | 0.5 | 0.0 | 1856 | 1856 |
| d4b_docqa_05 | docqa | 1/2 | 1/2 | 0.5 | 0.5 | 2545 | 2360 |
| d4b_docqa_06 | docqa | 0/2 | 2/2 | 0.0 | 1.0 | 2483 | 2365 |
| d4b_docqa_07 | docqa | 1/2 | 0/2 | 0.5 | 0.0 | 2548 | 2555 |
| d4b_docqa_08 | docqa | 0/2 | 1/2 | 0.0 | 0.5 | 2596 | 2594 |
| d4b_docqa_09 | docqa | 2/2 | 2/2 | 1.0 | 1.0 | 2390 | 2390 |
| d4b_docqa_10 | docqa | 1/2 | 1/2 | 0.5 | 0.5 | 2541 | 2541 |
| d4b_docqa_11 | docqa | 2/2 | 2/2 | 1.0 | 1.0 | 2514 | 2410 |
| d4b_docqa_12 | docqa | 2/2 | 2/2 | 1.0 | 1.0 | 2576 | 2490 |
| d4b_docqa_13 | docqa | 2/2 | 0/2 | 1.0 | 0.0 | 2392 | 2597 |
| d4b_docqa_14 | docqa | 0/2 | 0/2 | 0.0 | 0.0 | 1433 | 1433 |
| d4b_cmp_01 | comparison | 0/2 | 2/2 | 0.0 | 1.0 | 2580 | 2413 |
| d4b_cmp_02 | comparison | 1/2 | 0/2 | 0.5 | 0.0 | 2552 | 2586 |
| d4b_cmp_03 | comparison | 1/2 | 1/2 | 0.5 | 0.5 | 2535 | 2491 |
| d4b_cmp_04 | comparison | 1/2 | 1/2 | 0.5 | 0.5 | 2595 | 2523 |
| d4b_cmp_05 | comparison | 0/2 | 1/2 | 0.0 | 0.5 | 2435 | 2552 |
| d4b_part_01 | partial | 1/1 | 0/1 | 1.0 | 0.0 | 2444 | 2453 |
| d4b_part_02 | partial | 0/1 | 0/1 | 0.0 | 0.0 | 2554 | 2406 |
| d4b_part_03 | partial | 1/1 | 1/1 | 1.0 | 1.0 | 2465 | 2380 |
| d4b_part_04 | partial | 0/1 | 1/1 | 0.0 | 1.0 | 2583 | 2595 |
| d4b_part_05 | partial | 1/1 | 1/1 | 1.0 | 1.0 | 1340 | 1340 |
| d4b_part_06 | partial | 1/1 | 1/1 | 1.0 | 1.0 | 2324 | 2324 |
