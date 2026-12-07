# Phase 3B — generated tables

Source: `results/phase3b/*.json`, qrels `dsh-readme-eval/v2` dev (171 queries), split **dev only**. Dataset `sha256:ef566c55ae1a…`.

## 1. Frozen configuration

Experiment config `configs/hybrid_experiments.json` sha256 `8c2ec6f9aaabde3f75d274bd3522c3a28d5751ab759d426a21c493112fcca0e6`, frozen at 2026-12-06T01:03:06Z **before** the grid was scored. Selection: `bm25_x1.5`, rrf_k=10, w_bm25=1.5, w_dense=1.0.

Rule (pre-registered): primary = repo-level strict nDCG@10; within 0.002 treated as a tie, then repo-level strict Recall@10 (higher), MRR strict (higher), span recall@10 (higher), smaller rrf_k (lower latency), smaller |log(w_bm25 / w_dense)| (closer to equal weight).

## 2. Headline comparison — all systems on the emitted top-10

Strict = `relevant_repos` only. `unjudged@10` uses the **corrected** judged set (743 dev pairs, see §4).

| system | R@1 | R@5 | R@10 | MRR | nDCG@5 | nDCG@10 | lenient R@10 | graded nDCG@10 | unjudged@10 |
|---|---|---|---|---|---|---|---|---|---|
| BM25 | 0.6265 | 0.8190 | 0.8659 | 0.8037 | 0.7816 | 0.7988 | 0.8659 | 0.8002 | 0.5988 |
| Qwen3-Embedding-0.6B + heading | 0.4213 | 0.6699 | 0.7473 | 0.5864 | 0.5691 | 0.5976 | 0.7442 | 0.5962 | 0.8801 |
| equal RRF (k=60, pre-registered baseline) | 0.6418 | 0.8341 | 0.8844 | 0.8094 | 0.7869 | 0.8052 | 0.8801 | 0.8039 | 0.7626 |
| equal RRF (k=10, best equal point) | 0.6672 | 0.8556 | 0.9022 | 0.8433 | 0.8195 | 0.8368 | 0.8999 | 0.8355 | 0.6854 |
| **frozen hybrid (k=10, w_bm25=1.5)** | 0.6618 | 0.8725 | 0.9138 | 0.8420 | 0.8254 | 0.8404 | 0.9144 | 0.8400 | 0.6228 |

Evidence level, same runs (budget 3 chunks per repository, identical to Phase 3A):

| system | evidence hit@10 | span recall@10 | full evidence@10 | multi-constraint coverage@10 |
|---|---|---|---|---|
| BM25 | 0.7485 | 0.7311 | 0.7076 | 0.4598 |
| Qwen3-Embedding-0.6B + heading | 0.6667 | 0.6560 | 0.6374 | 0.3966 |
| equal RRF (k=60, pre-registered baseline) | 0.8246 | 0.8013 | 0.7719 | 0.5460 |
| equal RRF (k=10, best equal point) | 0.8246 | 0.8013 | 0.7719 | 0.5460 |
| **frozen hybrid (k=10, w_bm25=1.5)** | 0.8246 | 0.8013 | 0.7719 | 0.5460 |

## 3. Grouped results

| group | system | n | nDCG@10 | R@10 | MRR | span recall@10 |
|---|---|---|---|---|---|---|
| plugin_discovery | BM25 | 95 | 0.7202 | 0.7902 | 0.7459 | 0.6282 |
| plugin_discovery | Qwen3-Embedding-0.6B + heading | 95 | 0.4903 | 0.6293 | 0.5124 | 0.5458 |
| plugin_discovery | equal RRF (k=60, pre-registered baseline) | 95 | 0.7197 | 0.8130 | 0.7426 | 0.7335 |
| plugin_discovery | equal RRF (k=10, best equal point) | 95 | 0.7684 | 0.8451 | 0.7938 | 0.7335 |
| plugin_discovery | **frozen hybrid (k=10, w_bm25=1.5)** | 95 | 0.7734 | 0.8554 | 0.7925 | 0.7230 |
| documentation_qa | BM25 | 76 | 0.8971 | 0.9605 | 0.8759 | 0.8596 |
| documentation_qa | Qwen3-Embedding-0.6B + heading | 76 | 0.7317 | 0.8947 | 0.6789 | 0.7939 |
| documentation_qa | equal RRF (k=60, pre-registered baseline) | 76 | 0.9121 | 0.9737 | 0.8929 | 0.8860 |
| documentation_qa | equal RRF (k=10, best equal point) | 76 | 0.9223 | 0.9737 | 0.9053 | 0.8860 |
| documentation_qa | **frozen hybrid (k=10, w_bm25=1.5)** | 76 | 0.9242 | 0.9868 | 0.9040 | 0.8991 |
| plugin_discovery:semantic | BM25 | 25 | 0.5362 | 0.6233 | 0.5730 | 0.4400 |
| plugin_discovery:semantic | Qwen3-Embedding-0.6B + heading | 25 | 0.3966 | 0.5167 | 0.4371 | 0.4800 |
| plugin_discovery:semantic | equal RRF (k=60, pre-registered baseline) | 25 | 0.6144 | 0.7533 | 0.6500 | 0.7000 |
| plugin_discovery:semantic | equal RRF (k=10, best equal point) | 25 | 0.6640 | 0.7867 | 0.6757 | 0.6600 |
| plugin_discovery:semantic | **frozen hybrid (k=10, w_bm25=1.5)** | 25 | 0.6624 | 0.7767 | 0.6667 | 0.6200 |
| multi_relevant | BM25 | 39 | 0.8005 | 0.8734 | 0.8932 | 0.6282 |
| multi_relevant | Qwen3-Embedding-0.6B + heading | 39 | 0.3619 | 0.4303 | 0.4994 | 0.4615 |
| multi_relevant | equal RRF (k=60, pre-registered baseline) | 39 | 0.6777 | 0.7753 | 0.7756 | 0.7692 |
| multi_relevant | equal RRF (k=10, best equal point) | 39 | 0.7624 | 0.8534 | 0.8552 | 0.7692 |
| multi_relevant | **frozen hybrid (k=10, w_bm25=1.5)** | 39 | 0.8198 | 0.9042 | 0.9038 | 0.7692 |

## 4. Paired bootstrap vs BM25 (10,000 resamples, 171 queries)

| system | metric | Δ vs BM25 | 95% CI | P(Δ>0) |
|---|---|---|---|---|
| Qwen3-Embedding-0.6B + heading | ndcg@10 | -0.2012 | [-0.2644, -0.1389] | 0.0000 |
| Qwen3-Embedding-0.6B + heading | recall@10 | -0.1186 | [-0.1851, -0.0531] | 0.0000 |
| Qwen3-Embedding-0.6B + heading | mrr | -0.2172 | [-0.2893, -0.1455] | 0.0000 |
| Qwen3-Embedding-0.6B + heading | span_recall@10 | -0.0750 | [-0.1511, +0.0010] | 0.0257 |
| Qwen3-Embedding-0.6B + heading | evidence_hit@10 | -0.0819 | [-0.1579, -0.0058] | 0.0162 |
| equal RRF (k=60, pre-registered baseline) | ndcg@10 | +0.0064 | [-0.0323, +0.0438] | 0.6229 |
| equal RRF (k=60, pre-registered baseline) | recall@10 | +0.0186 | [-0.0219, +0.0599] | 0.8156 |
| equal RRF (k=60, pre-registered baseline) | mrr | +0.0058 | [-0.0409, +0.0507] | 0.5889 |
| equal RRF (k=60, pre-registered baseline) | span_recall@10 | +0.0702 | [+0.0175, +0.1228] | 0.9967 |
| equal RRF (k=60, pre-registered baseline) | evidence_hit@10 | +0.0760 | [+0.0234, +0.1287] | 0.9982 |
| equal RRF (k=10, best equal point) | ndcg@10 | +0.0380 | [+0.0041, +0.0732] | 0.9864 |
| equal RRF (k=10, best equal point) | recall@10 | +0.0364 | [+0.0008, +0.0749] | 0.9781 |
| equal RRF (k=10, best equal point) | mrr | +0.0397 | [-0.0026, +0.0813] | 0.9675 |
| equal RRF (k=10, best equal point) | span_recall@10 | +0.0702 | [+0.0205, +0.1228] | 0.9972 |
| equal RRF (k=10, best equal point) | evidence_hit@10 | +0.0760 | [+0.0292, +0.1287] | 0.9990 |
| **frozen hybrid (k=10, w_bm25=1.5)** | ndcg@10 | +0.0416 | [+0.0158, +0.0672] | 0.9993 |
| **frozen hybrid (k=10, w_bm25=1.5)** | recall@10 | +0.0480 | [+0.0175, +0.0813] | 0.9994 |
| **frozen hybrid (k=10, w_bm25=1.5)** | mrr | +0.0384 | [+0.0054, +0.0716] | 0.9892 |
| **frozen hybrid (k=10, w_bm25=1.5)** | span_recall@10 | +0.0702 | [+0.0234, +0.1199] | 0.9990 |
| **frozen hybrid (k=10, w_bm25=1.5)** | evidence_hit@10 | +0.0760 | [+0.0292, +0.1228] | 0.9996 |

## 5. Judgment fix (Phase 3A defect) — what changed and what did not

Judged (query, repo) pairs: **350 → 743** (+393, all `not_relevant`). Sources added: {'phase2_expansion_v1': 389, 'qrels_v2_revision': 4}.

| system | unjudged@10 (3A judged set) | unjudged@10 (corrected) | Δ | queries affected | relevance metrics |
|---|---|---|---|---|---|
| BM25 | 0.8164 | 0.5988 | -0.2175 | 90 | unchanged |
| Qwen3-Embedding-0.6B + heading | 0.8918 | 0.8801 | -0.0117 | 15 | unchanged |
| equal RRF (k=60, pre-registered baseline) | 0.8398 | 0.7626 | -0.0772 | 64 | unchanged |
| **frozen hybrid (k=10, w_bm25=1.5)** | 0.8129 | 0.6228 | -0.1901 | 87 | unchanged |

Candidate pool: Phase 3A exported 2052 cards of which **161** hit historical negatives (163 against the full corrected judged set). Phase 3B exports 2493 pairs with 1789 new and **0** overlapping the judged set.

## 6. RRF grid (all 24 points, dev nDCG@10)

Repository metrics only; evidence metrics were computed only inside the tie band.

| config | w_bm25 | w_dense | rrf_k | nDCG@10 | R@10 | MRR | semantic nDCG@10 | unjudged@10 |
|---|---|---|---|---|---|---|---|---|
| rrf_k10__bm25_x1.5 | 1.5 | 1.0 | 10 | 0.8404 | 0.9138 | 0.8420 | 0.6624 | 0.6228 |
| rrf_k10__bm25_x2 | 2.0 | 1.0 | 10 | 0.8382 | 0.9148 | 0.8358 | 0.6123 | 0.6018 |
| rrf_k10__bm25_x1.25 | 1.25 | 1.0 | 10 | 0.8371 | 0.9109 | 0.8364 | 0.6643 | 0.6380 |
| rrf_k10__equal | 1.0 | 1.0 | 10 | 0.8368 | 0.9022 | 0.8433 | 0.6640 | 0.6854 |
| rrf_k10__bm25_x3 | 3.0 | 1.0 | 10 | 0.8321 | 0.8882 | 0.8392 | 0.5854 | 0.6012 |
| rrf_k100__bm25_x3 | 3.0 | 1.0 | 100 | 0.8265 | 0.9089 | 0.8257 | 0.6275 | 0.6614 |
| rrf_k60__bm25_x2 | 2.0 | 1.0 | 60 | 0.8252 | 0.9069 | 0.8249 | 0.6429 | 0.6643 |
| rrf_k60__bm25_x3 | 3.0 | 1.0 | 60 | 0.8233 | 0.9059 | 0.8216 | 0.6125 | 0.6363 |
| rrf_k100__bm25_x2 | 2.0 | 1.0 | 100 | 0.8224 | 0.9107 | 0.8238 | 0.6279 | 0.6977 |
| rrf_k60__bm25_x1.5 | 1.5 | 1.0 | 60 | 0.8221 | 0.9110 | 0.8225 | 0.6366 | 0.6895 |
| rrf_k60__bm25_x1.25 | 1.25 | 1.0 | 60 | 0.8139 | 0.9050 | 0.8130 | 0.6214 | 0.7041 |
| rrf_k10__dense_x1.25 | 1.0 | 1.25 | 10 | 0.8133 | 0.8925 | 0.8128 | 0.6277 | 0.7386 |
| rrf_k100__bm25_x1.5 | 1.5 | 1.0 | 100 | 0.8133 | 0.8991 | 0.8151 | 0.6216 | 0.7246 |
| rrf_k100__bm25_x1.25 | 1.25 | 1.0 | 100 | 0.8074 | 0.8942 | 0.8098 | 0.6132 | 0.7351 |
| rrf_k60__equal | 1.0 | 1.0 | 60 | 0.8052 | 0.8844 | 0.8094 | 0.6144 | 0.7626 |
| rrf_k10__dense_x1.5 | 1.0 | 1.5 | 10 | 0.8017 | 0.8916 | 0.7996 | 0.6064 | 0.7789 |
| rrf_k100__equal | 1.0 | 1.0 | 100 | 0.8015 | 0.8800 | 0.8065 | 0.6048 | 0.7713 |
| rrf_k60__dense_x1.25 | 1.0 | 1.25 | 60 | 0.7926 | 0.8615 | 0.8016 | 0.5895 | 0.8023 |
| rrf_k60__dense_x1.5 | 1.0 | 1.5 | 60 | 0.7917 | 0.8615 | 0.8007 | 0.5869 | 0.8053 |
| rrf_k100__dense_x1.25 | 1.0 | 1.25 | 100 | 0.7917 | 0.8615 | 0.8011 | 0.5830 | 0.8035 |
| rrf_k100__dense_x1.5 | 1.0 | 1.5 | 100 | 0.7878 | 0.8557 | 0.7981 | 0.5792 | 0.8064 |
| rrf_k100__dense_x2 | 1.0 | 2.0 | 100 | 0.7806 | 0.8586 | 0.7856 | 0.5836 | 0.8082 |
| rrf_k60__dense_x2 | 1.0 | 2.0 | 60 | 0.7774 | 0.8654 | 0.7799 | 0.5827 | 0.8123 |
| rrf_k10__dense_x2 | 1.0 | 2.0 | 10 | 0.7630 | 0.8483 | 0.7680 | 0.5496 | 0.8287 |

References: BM25 nDCG@10 0.7988, dense 0.5976. Tie band at selection: 1 point(s) within 0.002 of 0.8404.

## 7. Phase 3A case tracking through fusion

Phase 3A isolated **11 dense-only** and **24 BM25-only** dev hits. Through the frozen hybrid: dense-only kept **7/11**, BM25-only kept **24/24**.

| 3A bucket | query | subtype | dense rank | BM25 rank | hybrid rank | outcome |
|---|---|---|---|---|---|---|
| dense-only | q-advanced_dsh_user-001 | semantic | 5 | None | 4 | kept |
| dense-only | q-advanced_dsh_user-012 | constrained | 1 | None | 5 | kept |
| dense-only | q-beginner-006 | technical_capability | 2 | None | 4 | kept |
| dense-only | q-devops_infra-030 | commands | 10 | None | None | **lost** |
| dense-only | q-technical_power_user-029 | limitations | 1 | None | 4 | kept |
| dense-only | q-troubleshooting-001 | semantic | 1 | None | 4 | kept |
| dense-only | q-troubleshooting-027 | capabilities | 4 | None | 7 | kept |
| dense-only | q-vague_requirement-004 | semantic | 3 | None | None | **lost** |
| dense-only | q-vague_requirement-007 | technical_capability | 1 | None | 3 | kept |
| dense-only | q-vague_requirement-011 | constrained | 6 | None | None | **lost** |
| dense-only | q-windows_desktop-013 | constrained | 8 | None | None | **lost** |

| BM25-only query (all kept) | subtype | BM25 rank | dense rank | hybrid rank |
|---|---|---|---|---|
| q-advanced_dsh_user-014 | constrained | 2 | None | 3 |
| q-beginner-002 | semantic | 1 | None | 1 |
| q-devops_infra-021 | installation | 1 | None | 2 |
| q-devops_infra-028 | capabilities | 2 | None | 2 |
| q-devops_infra-029 | limitations | 1 | None | 1 |
| q-plugin_developer-011 | constrained | 1 | None | 1 |
| q-plugin_developer-013 | constrained | 1 | None | 2 |
| q-security_privacy-003 | semantic | 1 | None | 2 |
| q-security_privacy-008 | technical_capability | 1 | None | 1 |
| q-security_privacy-009 | technical_capability | 1 | None | 1 |
| q-security_privacy-014 | constrained | 1 | None | 1 |
| q-security_privacy-016 | lexical | 1 | None | 2 |

## 8. End-to-end latency

Hardware: NVIDIA GeForce RTX 5070 sm 12.0, 12.79 GB, torch 2.13.0+cu130; 16 CPU cores. Each mode measured in its own process, so cold numbers are real cold starts.

| mode | warm P50 ms | warm P95 ms | warm P99 ms | cold prepare s | cold first query ms | peak GPU MB |
|---|---|---|---|---|---|---|
| serial | 68.3700 | 71.5630 | 74.7560 | 9.55 | 15508 | 1240.5 |
| parallel | 66.7440 | 69.6480 | 71.6890 | 9.52 | 15456 | 1240.5 |

Serial stage breakdown (P50, ms):

| stage | P50 ms |
|---|---|
| bm25_aggregate_ms | 0.5860 |
| bm25_encode_ms | 0.0000 |
| bm25_retrieve_ms | 7.4270 |
| bm25_search_ms | 7.5060 |
| dense_aggregate_ms | 0.6720 |
| dense_encode_ms | 38.8150 |
| dense_retrieve_ms | 58.7000 |
| dense_search_ms | 20.0710 |
| evidence_ms | 0.2210 |
| fusion_ms | 0.4240 |
| total_ms | 68.3700 |

Cached-ranking fusion + evidence selection alone: P50 0.457 ms, P95 0.545 ms — parameter sweeps therefore cost almost nothing.

## 9. Phase 3C candidate pool

| quantity | value |
|---|---|
| pooled pairs | 2493 |
| inheritable judgments | 704 |
| new to judge | 1789 |
| distinct repositories | 2017 |
| seed pairs | 157 |
| extra new pairs at depth 10 everywhere | 907 |

| found_by | pairs |
|---|---|
| bm25+hybrid | 814 |
| dense+hybrid | 207 |
| bm25+dense+hybrid | 238 |
| dense | 885 |
| bm25 | 278 |
| hybrid | 71 |

| task type (new pairs only) | pairs |
|---|---|
| plugin_discovery | 1169 |
| documentation_qa | 620 |

