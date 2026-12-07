# Phase 3C — generated tables

Source `results/phase3c/*.json` and `data/eval_reviewed/v3/`. dev only, 171 queries. Dataset `sha256:ef566c55ae1a…`.

## 1. Evidence matcher fix (repo identity required)

| system | hit@10 (legacy) | hit@10 (fixed) | spanR@10 (legacy) | spanR@10 (fixed) |
|---|---|---|---|---|
| BM25 | 0.7485 | 0.7427 | 0.7311 | 0.7252 |
| Qwen3 + heading | 0.6667 | 0.6667 | 0.6560 | 0.6560 |
| frozen hybrid | 0.8246 | 0.8187 | 0.8013 | 0.7954 |

Queries whose evidence verdict changed: BM25 ['q-beginner-009'], hybrid ['q-beginner-009']. The single changed query is `q-beginner-009`, where a sibling `opencode` plugin's boilerplate matched the span without belonging to the same repository.

## 2. v3-dev construction

| quantity | value |
|---|---|
| queries | 171 |
| strict relevant pairs | 260 → 466 |
| partially relevant pairs | 489 |
| ambiguous pairs | 87 |
| judged pairs total (incl. negatives) | 2532 |
| evidence spans | 263 → 1788 |
| evidence spans added in v3 | 1525 |

| new judgment label | count |
|---|---|
| not_relevant | 1097 |
| partially_relevant | 483 |
| relevant | 206 |
| ambiguous | 3 |

| label source | judged pairs |
|---|---|
| phase2_expansion_v1 | 389 |
| qrels_v2_label | 350 |
| qrels_v2_revision | 4 |
| phase3c_blind_judgment | 1752 |
| adjudication | 37 |

Evidence completion: inherited positives **266/266** (1.0), new positives **689/689**.

| acceptance check | result |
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

## 3. Blind judging

1,789 new pairs judged in 75 batches of 24, one agent per batch, card contains only the question, repository and frozen README text. Quotes verified against the frozen README: **1440/1440** (1.0).

| judge consistency | value |
|---|---|
| pairs re-judged | 179 (10.01% of 1,789) |
| raw agreement | 0.7933 |
| Cohen's κ (4 classes) | 0.6225 |
| disagreements | 37 |
| verdict | acceptable |

| label | agreement of the second judge |
|---|---|
| relevant | 0.8095 |
| partially_relevant | 0.5957 |
| not_relevant | 0.8818 |
| ambiguous | 0.0 |

| divergence type | count |
|---|---|
| not_relevant->partially_relevant | 12 |
| partially_relevant->not_relevant | 10 |
| partially_relevant->relevant | 9 |
| relevant->partially_relevant | 4 |
| ambiguous->not_relevant | 1 |
| not_relevant->ambiguous | 1 |

## 4. v2(corrected) vs v3 — same frozen rankings

**v2_corrected** — judged pairs 743, strict relevant 260, partial 6

| system | R@10 | MRR | nDCG@10 | graded nDCG@10 | lenient R@10 | evidence hit@10 | span recall@10 | full evidence@10 | unjudged@10 |
|---|---|---|---|---|---|---|---|---|---|
| BM25 | 0.8659 | 0.8037 | 0.7988 | 0.8002 | 0.8659 | 0.7427 | 0.7252 | 0.7018 | 0.5988 |
| Qwen3 + heading | 0.7473 | 0.5864 | 0.5976 | 0.5962 | 0.7442 | 0.6667 | 0.6560 | 0.6374 | 0.8801 |
| frozen hybrid | 0.9138 | 0.8420 | 0.8404 | 0.8400 | 0.9144 | 0.8187 | 0.7954 | 0.7661 | 0.6228 |

**v3** — judged pairs 2532, strict relevant 466, partial 489

| system | R@10 | MRR | nDCG@10 | graded nDCG@10 | lenient R@10 | evidence hit@10 | span recall@10 | full evidence@10 | unjudged@10 |
|---|---|---|---|---|---|---|---|---|---|
| BM25 | 0.7502 | 0.8269 | 0.7247 | 0.6415 | 0.5339 | 0.9181 | 0.4519 | 0.1988 | 0.1994 |
| Qwen3 + heading | 0.7835 | 0.6924 | 0.6681 | 0.7184 | 0.8054 | 0.9532 | 0.6369 | 0.2398 | 0.2111 |
| frozen hybrid | 0.8307 | 0.8797 | 0.7964 | 0.7328 | 0.6618 | 0.9708 | 0.5794 | 0.2398 | 0.1415 |

## 5. Grouped results (nDCG@10 / Recall@10)

| group | qrels | BM25 | Qwen3 + heading | frozen hybrid |
|---|---|---|---|---|
| overall | v2_corrected | 0.799 / 0.866 (n=171) | 0.598 / 0.747 (n=171) | 0.840 / 0.914 (n=171) |
| overall | v3 | 0.725 / 0.750 (n=171) | 0.668 / 0.783 (n=171) | 0.796 / 0.831 (n=171) |
| plugin_discovery | v2_corrected | 0.720 / 0.790 (n=95) | 0.490 / 0.629 (n=95) | 0.773 / 0.855 (n=95) |
| plugin_discovery | v3 | 0.632 / 0.663 (n=95) | 0.578 / 0.709 (n=95) | 0.706 / 0.745 (n=95) |
| documentation_qa | v2_corrected | 0.897 / 0.961 (n=76) | 0.732 / 0.895 (n=76) | 0.924 / 0.987 (n=76) |
| documentation_qa | v3 | 0.841 / 0.859 (n=76) | 0.781 / 0.877 (n=76) | 0.910 / 0.938 (n=76) |
| semantic_discovery | v2_corrected | 0.536 / 0.623 (n=25) | 0.397 / 0.517 (n=25) | 0.662 / 0.777 (n=25) |
| semantic_discovery | v3 | 0.368 / 0.379 (n=25) | 0.626 / 0.721 (n=25) | 0.535 / 0.552 (n=25) |
| constrained_discovery | v2_corrected | 0.645 / 0.691 (n=25) | 0.448 / 0.597 (n=25) | 0.673 / 0.739 (n=25) |
| constrained_discovery | v3 | 0.596 / 0.620 (n=25) | 0.496 / 0.644 (n=25) | 0.639 / 0.683 (n=25) |
| multi_relevant | v2_corrected | 0.800 / 0.873 (n=39) | 0.362 / 0.430 (n=39) | 0.820 / 0.904 (n=39) |
| multi_relevant | v3 | 0.611 / 0.608 (n=81) | 0.627 / 0.691 (n=81) | 0.705 / 0.729 (n=81) |

## 6. Paired bootstrap, hybrid − BM25 (10,000 resamples)

| qrels | metric | Δ hybrid−BM25 | 95% CI | P(Δ>0) |
|---|---|---|---|---|
| v2_corrected | ndcg@10 | +0.0416 | [+0.0158, +0.0672] | 0.9993 |
| v2_corrected | recall@10 | +0.0480 | [+0.0175, +0.0813] | 0.9994 |
| v2_corrected | mrr | +0.0384 | [+0.0054, +0.0716] | 0.9892 |
| v2_corrected | hit@10 | +0.0409 | [+0.0117, +0.0702] | 0.9986 |
| v2_corrected | evidence_hit@10 | +0.0760 | [+0.0292, +0.1228] | 0.9996 |
| v2_corrected | span_recall@10 | +0.0702 | [+0.0234, +0.1199] | 0.9990 |
| v3 | ndcg@10 | +0.0716 | [+0.0480, +0.0960] | 1.0000 |
| v3 | recall@10 | +0.0805 | [+0.0512, +0.1130] | 1.0000 |
| v3 | mrr | +0.0529 | [+0.0211, +0.0848] | 0.9994 |
| v3 | hit@10 | +0.0526 | [+0.0234, +0.0877] | 1.0000 |
| v3 | evidence_hit@10 | +0.0526 | [+0.0175, +0.0936] | 0.9987 |
| v3 | span_recall@10 | +0.1275 | [+0.1017, +0.1558] | 1.0000 |

## 7. docQA pool depth: @5 and judgment coverage of ranks 6–10

| qrels | system | R@5 | nDCG@5 | judged 6–10 | slots 6–10 | coverage 6–10 |
|---|---|---|---|---|---|---|
| v2_corrected | BM25 | 0.9474 | 0.8924 | 1 | 380 | 0.0026 |
| v2_corrected | Qwen3 + heading | 0.8684 | 0.7232 | 2 | 380 | 0.0053 |
| v2_corrected | frozen hybrid | 0.9605 | 0.9158 | 2 | 380 | 0.0053 |
| v3 | BM25 | 0.8250 | 0.8308 | 39 | 380 | 0.1026 |
| v3 | Qwen3 + heading | 0.8575 | 0.7825 | 19 | 380 | 0.0500 |
| v3 | frozen hybrid | 0.8536 | 0.8781 | 138 | 380 | 0.3632 |

docQA was pooled to depth 5, so ranks 6–10 were mostly never judged. Their coverage stays low, which is why docQA is reported at @5.

## 8. Who surfaced the newly judged positives

| pair set | system | surfaced in top-10 | rate | unique to this system |
|---|---|---|---|---|
| new relevant (206) | BM25 | 66/206 | 0.3204 | 8 |
| new relevant (206) | Qwen3 + heading | 164/206 | 0.7961 | 94 |
| new relevant (206) | frozen hybrid | 104/206 | 0.5049 | 3 |
| new relevant (206) | surfaced by nobody | 0 | — | — |
| new positive (689) | BM25 | 179/689 | 0.2598 | 29 |
| new positive (689) | Qwen3 + heading | 547/689 | 0.7939 | 356 |
| new positive (689) | frozen hybrid | 304/689 | 0.4412 | 22 |
| new positive (689) | surfaced by nobody | 0 | — | — |

Combination counts for the 206 new relevant pairs: `{'dense': 94, 'dense+hybrid': 43, 'bm25+dense+hybrid': 27, 'bm25+hybrid': 31, 'bm25': 8, 'hybrid': 3}`.

| task type | found_by combination counts (new positives) |
|---|---|
| plugin_discovery | {'hybrid': 22, 'dense': 299, 'dense+hybrid': 93, 'bm25': 29, 'bm25+hybrid': 33, 'bm25+dense+hybrid': 16} |
| documentation_qa | {'dense': 57, 'bm25+dense+hybrid': 43, 'dense+hybrid': 39, 'bm25+hybrid': 58} |

## 9. Queries that moved the most between v2 and v3 (hybrid)

| query | subtype | n_rel v2 | n_rel v3 | nDCG v2 | nDCG v3 | Δ | unjudged@10 v3 |
|---|---|---|---|---|---|---|---|
| q-plugin_developer-001 | semantic | 2 | 7 | 0.8772 | 0.3933 | -0.4840 | 0.0000 |
| q-web_profile-002 | semantic | 3 | 11 | 1.0000 | 0.5638 | -0.4362 | 0.0000 |
| q-troubleshooting-006 | technical_capability | 1 | 4 | 1.0000 | 0.5856 | -0.4144 | 0.0000 |
| q-beginner-002 | semantic | 2 | 6 | 1.0000 | 0.5944 | -0.4056 | 0.0000 |
| q-technical_power_user-006 | technical_capability | 1 | 2 | 1.0000 | 0.6131 | -0.3869 | 0.0000 |
| q-vague_requirement-022 | configuration | 1 | 2 | 0.3869 | 0.8503 | +0.4635 | 0.3000 |
| q-technical_power_user-029 | limitations | 1 | 5 | 0.4307 | 0.8841 | +0.4534 | 0.1000 |
| q-vague_requirement-004 | semantic | 1 | 2 | 0.0000 | 0.3869 | +0.3869 | 0.0000 |
| q-security_privacy-032 | troubleshooting | 1 | 2 | 0.6309 | 1.0000 | +0.3691 | 0.4000 |
| q-devops_infra-030 | commands | 1 | 3 | 0.0000 | 0.3172 | +0.3172 | 0.2000 |

Evidence denominator: 263 → 1788 spans (+1525); queries with at least one span 171 → 171, 0 still have none.

## 10. Query entry latency — question to citable evidence

| stage | P50 ms | P95 ms | P99 ms |
|---|---|---|---|
| search + fusion (no document text) | 103.5100 | 116.4010 | 123.4500 |
| evidence chunk text lookup | 1.5290 | 4.3920 | 5.5870 |
| **question → citable evidence** | 105.4040 | 118.8890 | 126.4580 |

n=513 warm queries, cold prepare 46.66 s, cold first query 16093 ms. Stage P50: `{"query_encode": 66.078, "bm25_search": 11.016, "dense_search": 23.128, "rrf_fusion": 0.478, "evidence_selection": 0.246}`.

