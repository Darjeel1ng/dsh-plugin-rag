# Phase 3A — generated tables

Generated from `results/phase3a/*.json` by `scripts/make_phase3a_tables.py`. Dataset `sha256:ef566c55ae1a…`, qrels `dsh-readme-eval/v2`, split **dev** (171 queries). Test was never retrieved.

## 1. Model inventory

| label | key | HF id | params (M) | dim | native ctx | used ctx | pooling | doc context | query prefix | license |
|---|---|---|---|---|---|---|---|---|---|---|
| `bge-small` | `bge_small_en_v15` | BAAI/bge-small-en-v1.5 | 33 | 384 | 512 | 512 | cls | — | Represent this sentence for searching releva… | MIT |
| `bge-m3` | `bge_m3` | BAAI/bge-m3 | 568 | 1024 | 8192 | 1024 | cls | — | — | MIT |
| `qwen3-0.6b` | `qwen3_emb_06b` | Qwen/Qwen3-Embedding-0.6B | 595 | 1024 | 32768 | 2048 | lasttoken | — | Instruct: Given a plugin requirement or a do… | Apache-2.0 |
| `bge-small +hctx` | `bge_small_en_v15_hctx` | BAAI/bge-small-en-v1.5 | 33 | 384 | 512 | 512 | cls | heading_path | Represent this sentence for searching releva… | MIT |
| `bge-m3 +hctx` | `bge_m3_hctx` | BAAI/bge-m3 | 568 | 1024 | 8192 | 1024 | cls | heading_path | — | MIT |
| `qwen3-0.6b +hctx` | `qwen3_emb_06b_hctx` | Qwen/Qwen3-Embedding-0.6B | 595 | 1024 | 32768 | 2048 | lasttoken | heading_path | Instruct: Given a plugin requirement or a do… | Apache-2.0 |

## 2. Embedding throughput benchmark (RTX 5070, 2,048-chunk sample)

Device: NVIDIA GeForce RTX 5070 (sm 12.0), 12.79 GB, torch 2.13.0+cu130 / CUDA 13.0. Sample = deterministic even stride through the chunk stream, mean 800 chars/chunk. This is the only **single-job, uncontended** throughput measurement; the full-run wall times in §3 include shared-GPU interference.

| model | batch | chunks/s | tokens/s | peak GPU MB | model tok/chunk |
|---|---|---|---|---|---|
| `bge_small_en_v15` | 16 | 708.0 | 261.0k | 175 | 369 |
| `bge_small_en_v15` | 32 | 723.8 | 266.8k | 249 | 369 |
| `bge_small_en_v15` | 64 | 701.1 | 258.4k | 396 | 369 |
| `bge_small_en_v15` | 128 | 674.1 | 248.5k | 690 | 369 |
| `bge_m3` | 16 | 159.7 | 55.9k | 1456 | 350 |
| `bge_m3` | 32 | 159.3 | 55.7k | 1744 | 350 |
| `bge_m3` | 64 | 155.5 | 54.4k | 2320 | 350 |
| `bge_m3` | 128 | 151.6 | 53.0k | 3467 | 350 |
| `qwen3_emb_06b` | 16 | 81.1 | 24.9k | 2530 | 308 |
| `qwen3_emb_06b` | 32 | 75.0 | 23.1k | 3832 | 308 |
| `qwen3_emb_06b` | 64 | 71.1 | 21.9k | 6439 | 308 |
| `qwen3_emb_06b` | 128 | 5.5 | 1.7k | 11651 | 308 |

| model | best batch | chunks/s | projected full run (min) | peak GPU MB | index MB (fp16) |
|---|---|---|---|---|---|
| `bge-small` | 32 | 723.8 | 5.5 | 249 | 184 |
| `bge-m3` | 16 | 159.7 | 24.9 | 1456 | 490 |
| `qwen3-0.6b` | 16 | 81.1 | 49.1 | 2530 | 490 |

## 3. System performance — measured full-corpus runs

Cold = index load + model load, then the first query (includes CUDA context and kernel warm-up). Warm = steady state over 3 passes of all 171 dev queries, measured with all evaluation runs executed **sequentially on an otherwise idle GPU**.

| system | tokens embedded | embed wall | index build | index MB (fp16) | cold prepare s | warm P50 ms | warm P95 ms | peak RAM MB |
|---|---|---|---|---|---|---|---|---|
| BM25 | — | — | 0.0 s (pre-built, Phase 2) | 66 | 0.79 | 9.00 | 12.00 | 470.8 |
| `bge-small` | 87.9 M | 6.6 min | 5.8 s | 184 | 9.41 | 14.00 | 16.00 | 2032.4 |
| `bge-m3` | 83.3 M | 25.0 min | 6.3 s | 490 | 12.06 | 31.00 | 33.00 | 5644.3 |
| `qwen3-0.6b` | 73.3 M | 53.1 min | 5.7 s | 490 | 10.68 | 60.00 | 63.00 | 3268.6 |
| `bge-small +hctx` | 91.9 M | 9.9 min | 4.9 s | 184 | 9.41 | 14.00 | 15.00 | 2035.6 |
| `bge-m3 +hctx` | 87.3 M | 26.4 min | 5.5 s | 490 | 11.70 | 31.00 | 33.00 | 5643.5 |
| `qwen3-0.6b +hctx` | 77.1 M | 47.4 min | 5.0 s | 490 | 10.50 | 61.00 | 64.00 | 3270.3 |

Latency decomposition (warm, ms):

| system | query encode P50 | vector search P50 | aggregation P50 | end-to-end P50 | end-to-end P95 | peak GPU MB |
|---|---|---|---|---|---|---|
| BM25 | 0.00 | 8.00 | 0.99 | 9.00 | 12.00 | — |
| `bge-small` | 6.00 | 7.00 | 1.00 | 14.00 | 16.00 | 102.5 |
| `bge-m3` | 11.00 | 19.00 | 1.00 | 31.00 | 33.00 | 1170.9 |
| `qwen3-0.6b` | 39.00 | 20.00 | 1.00 | 60.00 | 63.00 | 1240.5 |
| `bge-small +hctx` | 6.00 | 7.00 | 1.00 | 14.00 | 15.00 | 102.5 |
| `bge-m3 +hctx` | 11.00 | 19.00 | 1.00 | 31.00 | 33.00 | 1170.9 |
| `qwen3-0.6b +hctx` | 40.00 | 20.00 | 1.00 | 61.00 | 64.00 | 1240.5 |

## 4. Repository-level metrics (dev, qrels v2) — strict / lenient / graded

Strict = `relevant_repos` only. Lenient = adds `partially_relevant_repos`. Graded gain = 2^grade−1 where grade 2 = relevant, 1 = partial. `unjudged@10` = fraction of the top-10 repositories that no qrel has ever judged.

| system | R@1 | R@5 | R@10 | MRR | nDCG@5 | nDCG@10 | lenient R@10 | lenient MRR | graded nDCG@10 | unjudged@10 |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | 0.626 | 0.819 | 0.866 | 0.806 | 0.782 | 0.799 | 0.866 | 0.811 | 0.800 | 0.816 |
| `bge-small` | 0.294 | 0.497 | 0.592 | 0.446 | 0.417 | 0.451 | 0.585 | 0.446 | 0.450 | 0.912 |
| `bge-m3` | 0.364 | 0.494 | 0.590 | 0.491 | 0.450 | 0.483 | 0.582 | 0.491 | 0.482 | 0.914 |
| `qwen3-0.6b` | 0.423 | 0.620 | 0.702 | 0.587 | 0.553 | 0.583 | 0.697 | 0.587 | 0.582 | 0.901 |
| `bge-small +hctx` | 0.332 | 0.543 | 0.621 | 0.490 | 0.464 | 0.494 | 0.617 | 0.490 | 0.493 | 0.907 |
| `bge-m3 +hctx` | 0.374 | 0.541 | 0.613 | 0.511 | 0.477 | 0.502 | 0.608 | 0.512 | 0.501 | 0.912 |
| `qwen3-0.6b +hctx` | 0.421 | 0.670 | 0.747 | 0.592 | 0.569 | 0.598 | 0.744 | 0.592 | 0.596 | 0.892 |

## 5. By task type

| system | task type | n | R@1 | R@10 | MRR | nDCG@10 | spanR@10 | unjudged@10 |
|---|---|---|---|---|---|---|---|---|
| BM25 | plugin_discovery | 95 | 0.475 | 0.790 | 0.749 | 0.720 | 0.628 | 0.746 |
| BM25 | documentation_qa | 76 | 0.816 | 0.961 | 0.877 | 0.897 | 0.860 | 0.904 |
| `bge-small` | plugin_discovery | 95 | 0.181 | 0.465 | 0.378 | 0.350 | 0.381 | 0.902 |
| `bge-small` | documentation_qa | 76 | 0.434 | 0.750 | 0.529 | 0.577 | 0.590 | 0.925 |
| `bge-m3` | plugin_discovery | 95 | 0.266 | 0.462 | 0.435 | 0.390 | 0.423 | 0.905 |
| `bge-m3` | documentation_qa | 76 | 0.487 | 0.750 | 0.561 | 0.601 | 0.656 | 0.925 |
| `qwen3-0.6b` | plugin_discovery | 95 | 0.298 | 0.579 | 0.505 | 0.468 | 0.530 | 0.889 |
| `qwen3-0.6b` | documentation_qa | 76 | 0.579 | 0.855 | 0.689 | 0.727 | 0.715 | 0.914 |
| `bge-small +hctx` | plugin_discovery | 95 | 0.209 | 0.476 | 0.404 | 0.374 | 0.398 | 0.897 |
| `bge-small +hctx` | documentation_qa | 76 | 0.487 | 0.803 | 0.597 | 0.643 | 0.735 | 0.920 |
| `bge-m3 +hctx` | plugin_discovery | 95 | 0.232 | 0.462 | 0.410 | 0.366 | 0.412 | 0.905 |
| `bge-m3 +hctx` | documentation_qa | 76 | 0.553 | 0.803 | 0.637 | 0.671 | 0.728 | 0.920 |
| `qwen3-0.6b +hctx` | plugin_discovery | 95 | 0.306 | 0.629 | 0.519 | 0.490 | 0.546 | 0.877 |
| `qwen3-0.6b +hctx` | documentation_qa | 76 | 0.566 | 0.895 | 0.682 | 0.732 | 0.794 | 0.910 |

## 6. By subtype (nDCG@10 / R@10)

| subtype | BM25 | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` | n |
|---|---|---|---|---|---|---|---|---|
| capabilities | 0.789 / 0.900 | 0.416 / 0.900 | 0.377 / 0.700 | 0.553 / 0.800 | 0.428 / 0.800 | 0.520 / 0.800 | 0.483 / 0.800 | 10 |
| commands | 0.863 / 0.900 | 0.735 / 0.900 | 0.886 / 1.000 | 0.826 / 0.900 | 0.724 / 1.000 | 0.886 / 1.000 | 0.892 / 1.000 | 10 |
| configuration | 0.891 / 1.000 | 0.570 / 0.667 | 0.599 / 0.667 | 0.785 / 0.889 | 0.776 / 0.889 | 0.646 / 0.778 | 0.848 / 0.889 | 9 |
| constrained | 0.645 / 0.691 | 0.270 / 0.425 | 0.354 / 0.421 | 0.415 / 0.523 | 0.325 / 0.404 | 0.304 / 0.423 | 0.448 / 0.597 | 25 |
| installation | 0.932 / 1.000 | 0.638 / 0.778 | 0.585 / 0.667 | 0.737 / 0.778 | 0.737 / 0.778 | 0.667 / 0.667 | 0.762 / 0.889 | 9 |
| lexical | 0.963 / 1.000 | 0.517 / 0.613 | 0.553 / 0.600 | 0.597 / 0.775 | 0.512 / 0.562 | 0.479 / 0.525 | 0.612 / 0.787 | 20 |
| limitations | 0.900 / 0.900 | 0.601 / 0.800 | 0.522 / 0.700 | 0.726 / 0.800 | 0.602 / 0.700 | 0.613 / 0.800 | 0.689 / 0.800 | 10 |
| options | 0.959 / 1.000 | 0.340 / 0.444 | 0.377 / 0.667 | 0.638 / 1.000 | 0.402 / 0.556 | 0.585 / 0.667 | 0.604 / 0.889 | 9 |
| semantic | 0.536 / 0.623 | 0.222 / 0.260 | 0.165 / 0.277 | 0.367 / 0.477 | 0.281 / 0.433 | 0.205 / 0.337 | 0.397 / 0.517 | 25 |
| technical_capability | 0.786 / 0.889 | 0.426 / 0.591 | 0.519 / 0.576 | 0.518 / 0.580 | 0.408 / 0.520 | 0.499 / 0.575 | 0.529 / 0.647 | 25 |
| troubleshooting | 0.926 / 1.000 | 0.586 / 0.700 | 0.739 / 0.800 | 0.850 / 0.900 | 0.813 / 0.900 | 0.783 / 0.900 | 0.827 / 1.000 | 10 |
| usage | 0.928 / 1.000 | 0.722 / 0.778 | 0.710 / 0.778 | 0.696 / 0.778 | 0.667 / 0.778 | 0.659 / 0.778 | 0.751 / 0.889 | 9 |

## 7. By difficulty / specificity / multi-relevant (nDCG@10)

**by_difficulty**

| bucket | BM25 | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|---|
| easy | 0.833 (n=43) | 0.394 (n=43) | 0.434 (n=43) | 0.523 (n=43) | 0.398 (n=43) | 0.464 (n=43) | 0.518 (n=43) |
| hard | 0.804 (n=40) | 0.426 (n=40) | 0.524 (n=40) | 0.531 (n=40) | 0.441 (n=40) | 0.512 (n=40) | 0.566 (n=40) |
| medium | 0.780 (n=88) | 0.490 (n=88) | 0.489 (n=88) | 0.636 (n=88) | 0.565 (n=88) | 0.516 (n=88) | 0.651 (n=88) |

**by_specificity**

| bucket | BM25 | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|---|
| broad | 0.581 (n=26) | 0.194 (n=26) | 0.147 (n=26) | 0.328 (n=26) | 0.270 (n=26) | 0.211 (n=26) | 0.343 (n=26) |
| specific | 0.838 (n=145) | 0.497 (n=145) | 0.544 (n=145) | 0.628 (n=145) | 0.534 (n=145) | 0.554 (n=145) | 0.643 (n=145) |

**by_multi_relevant**

| bucket | BM25 | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|---|
| multi_relevant | 0.800 (n=39) | 0.312 (n=39) | 0.290 (n=39) | 0.328 (n=39) | 0.296 (n=39) | 0.280 (n=39) | 0.362 (n=39) |
| single_relevant | 0.798 (n=132) | 0.492 (n=132) | 0.541 (n=132) | 0.658 (n=132) | 0.552 (n=132) | 0.567 (n=132) | 0.667 (n=132) |

## 8. Evidence-level metrics

`phase2 probe` is the Phase-2 diagnostic (single best chunk per repo, first 160 chars of the quote). The other columns use up to 3 chunks per retrieved repository and multi-probe quote matching. Evidence is annotated for the seed repo only, so these are coverage-of-annotated-spans numbers, not complete evidence coverage.

| system | evidence hit@10 | hit@20 | phase2 probe@10 | spanR@10 | spanR@20 | full@10 | full@20 | annotated gold repos |
|---|---|---|---|---|---|---|---|---|
| BM25 | 0.749 | 0.784 | 0.608 | 0.731 | 0.766 | 0.708 | 0.743 | 171/260 |
| `bge-small` | 0.485 | 0.515 | 0.368 | 0.474 | 0.503 | 0.456 | 0.485 | 171/260 |
| `bge-m3` | 0.556 | 0.614 | 0.444 | 0.526 | 0.585 | 0.491 | 0.550 | 171/260 |
| `qwen3-0.6b` | 0.626 | 0.708 | 0.462 | 0.612 | 0.690 | 0.591 | 0.667 | 171/260 |
| `bge-small +hctx` | 0.561 | 0.597 | 0.404 | 0.548 | 0.583 | 0.526 | 0.561 | 171/260 |
| `bge-m3 +hctx` | 0.579 | 0.661 | 0.474 | 0.553 | 0.635 | 0.520 | 0.602 | 171/260 |
| `qwen3-0.6b +hctx` | 0.667 | 0.743 | 0.520 | 0.656 | 0.729 | 0.637 | 0.708 | 171/260 |

**Constraint coverage** — v2 has no per-constraint annotation, so this is span recall over queries whose answer needs several annotated spans, and over the multi-constraint subset (constrained subtype or a partially_relevant gold repo):

| system | multi-span cov@10 | all met@10 | multi-constraint cov@10 | all met@10 |
|---|---|---|---|---|
| BM25 | 0.760 (n=75) | 0.707 | 0.460 (n=29) | 0.414 |
| `bge-small` | 0.520 (n=75) | 0.480 | 0.236 (n=29) | 0.207 |
| `bge-m3` | 0.627 (n=75) | 0.547 | 0.322 (n=29) | 0.241 |
| `qwen3-0.6b` | 0.649 (n=75) | 0.600 | 0.379 (n=29) | 0.345 |
| `bge-small +hctx` | 0.542 (n=75) | 0.493 | 0.259 (n=29) | 0.207 |
| `bge-m3 +hctx` | 0.634 (n=75) | 0.560 | 0.287 (n=29) | 0.207 |
| `qwen3-0.6b +hctx` | 0.669 (n=75) | 0.627 | 0.397 (n=29) | 0.379 |

## 9. BM25 vs dense — complementarity and paired significance

Paired bootstrap over the 171 dev queries, 10,000 resamples. `union R@10` = recall if the two systems' top-10 lists were merged, i.e. the ceiling a perfect fusion could reach.

| dense system | both hit | dense only | BM25 only | both miss | union R@10 | union gain | ΔnDCG@10 | 95% CI | P(Δ>0) | ΔR@10 | ΔspanR@10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `bge-small` | 110 | 5 | 43 | 13 | 0.8959 | +0.0301 | -0.3479 | [-0.4092, -0.2869] | 0.000 | -0.2743 | -0.2573 |
| `bge-m3` | 109 | 5 | 44 | 13 | 0.8980 | +0.0321 | -0.3153 | [-0.3797, -0.2500] | 0.000 | -0.2761 | -0.2047 |
| `qwen3-0.6b` | 125 | 9 | 28 | 9 | 0.9304 | +0.0645 | -0.2159 | [-0.2821, -0.1497] | 0.000 | -0.1642 | -0.1189 |
| `bge-small +hctx` | 111 | 8 | 42 | 10 | 0.9135 | +0.0476 | -0.3049 | [-0.3679, -0.2420] | 0.000 | -0.2449 | -0.1832 |
| `bge-m3 +hctx` | 115 | 6 | 38 | 12 | 0.9030 | +0.0371 | -0.2971 | [-0.3593, -0.2346] | 0.000 | -0.2526 | -0.1784 |
| `qwen3-0.6b +hctx` | 129 | 11 | 24 | 7 | 0.9421 | +0.0762 | -0.2012 | [-0.2661, -0.1360] | 0.000 | -0.1186 | -0.0750 |

## 10. Where each model wins and loses — stratified ΔnDCG@10 vs BM25

Positive = dense better. Small subgroups are kept because they are the informative tails, but their intervals are wide.

**task_type**

| bucket | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|
| documentation_qa | -0.321 (n=76) | -0.296 (n=76) | -0.170 (n=76) | -0.254 (n=76) | -0.226 (n=76) | -0.165 (n=76) |
| plugin_discovery | -0.370 (n=95) | -0.331 (n=95) | -0.253 (n=95) | -0.346 (n=95) | -0.354 (n=95) | -0.230 (n=95) |

**subtype**

| bucket | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|
| capabilities | -0.373 (n=10) | -0.412 (n=10) | -0.237 (n=10) | -0.361 (n=10) | -0.270 (n=10) | -0.306 (n=10) |
| commands | -0.128 (n=10) | +0.022 (n=10) | -0.037 (n=10) | -0.140 (n=10) | +0.023 (n=10) | +0.029 (n=10) |
| configuration | -0.321 (n=9) | -0.292 (n=9) | -0.106 (n=9) | -0.115 (n=9) | -0.244 (n=9) | -0.043 (n=9) |
| constrained | -0.374 (n=25) | -0.290 (n=25) | -0.230 (n=25) | -0.320 (n=25) | -0.341 (n=25) | -0.196 (n=25) |
| installation | -0.294 (n=9) | -0.347 (n=9) | -0.195 (n=9) | -0.195 (n=9) | -0.265 (n=9) | -0.170 (n=9) |
| lexical | -0.446 (n=20) | -0.410 (n=20) | -0.366 (n=20) | -0.451 (n=20) | -0.484 (n=20) | -0.351 (n=20) |
| limitations | -0.299 (n=10) | -0.378 (n=10) | -0.174 (n=10) | -0.298 (n=10) | -0.287 (n=10) | -0.211 (n=10) |
| options | -0.619 (n=9) | -0.582 (n=9) | -0.321 (n=9) | -0.557 (n=9) | -0.374 (n=9) | -0.355 (n=9) |
| semantic | -0.314 (n=25) | -0.371 (n=25) | -0.170 (n=25) | -0.255 (n=25) | -0.331 (n=25) | -0.140 (n=25) |
| technical_capability | -0.359 (n=25) | -0.266 (n=25) | -0.268 (n=25) | -0.378 (n=25) | -0.287 (n=25) | -0.257 (n=25) |
| troubleshooting | -0.341 (n=10) | -0.188 (n=10) | -0.076 (n=10) | -0.113 (n=10) | -0.143 (n=10) | -0.099 (n=10) |
| usage | -0.206 (n=9) | -0.219 (n=9) | -0.233 (n=9) | -0.262 (n=9) | -0.269 (n=9) | -0.177 (n=9) |

**difficulty**

| bucket | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|
| easy | -0.438 (n=43) | -0.398 (n=43) | -0.310 (n=43) | -0.435 (n=43) | -0.369 (n=43) | -0.315 (n=43) |
| hard | -0.378 (n=40) | -0.280 (n=40) | -0.273 (n=40) | -0.363 (n=40) | -0.292 (n=40) | -0.238 (n=40) |
| medium | -0.290 (n=88) | -0.291 (n=88) | -0.144 (n=88) | -0.215 (n=88) | -0.264 (n=88) | -0.129 (n=88) |

**exact_string_query**

| bucket | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|
| false | -0.341 (n=138) | -0.311 (n=138) | -0.212 (n=138) | -0.310 (n=138) | -0.278 (n=138) | -0.189 (n=138) |
| true | -0.376 (n=33) | -0.333 (n=33) | -0.231 (n=33) | -0.284 (n=33) | -0.377 (n=33) | -0.254 (n=33) |

**has_code_span**

| bucket | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|
| false | -0.350 (n=146) | -0.314 (n=146) | -0.211 (n=146) | -0.309 (n=146) | -0.283 (n=146) | -0.191 (n=146) |
| true | -0.337 (n=25) | -0.321 (n=25) | -0.242 (n=25) | -0.283 (n=25) | -0.380 (n=25) | -0.263 (n=25) |

**has_cli_flag**

| bucket | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|
| false | -0.340 (n=166) | -0.316 (n=166) | -0.214 (n=166) | -0.296 (n=166) | -0.297 (n=166) | -0.199 (n=166) |
| true | -0.600 (n=5) | -0.286 (n=5) | -0.286 (n=5) | -0.600 (n=5) | -0.286 (n=5) | -0.286 (n=5) |

**has_file_ext**

| bucket | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|
| false | -0.359 (n=164) | -0.320 (n=164) | -0.217 (n=164) | -0.312 (n=164) | -0.298 (n=164) | -0.202 (n=164) |
| true | -0.088 (n=7) | -0.198 (n=7) | -0.198 (n=7) | -0.143 (n=7) | -0.280 (n=7) | -0.173 (n=7) |

**has_identifier**

| bucket | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|
| false | -0.343 (n=153) | -0.317 (n=153) | -0.212 (n=153) | -0.302 (n=153) | -0.291 (n=153) | -0.196 (n=153) |
| true | -0.393 (n=18) | -0.302 (n=18) | -0.249 (n=18) | -0.327 (n=18) | -0.350 (n=18) | -0.243 (n=18) |

**lexical_band**

| bucket | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|
| high_ge_0.55 | -0.364 (n=140) | -0.343 (n=140) | -0.255 (n=140) | -0.331 (n=140) | -0.326 (n=140) | -0.244 (n=140) |
| low_lt_0.35 | -0.210 (n=3) | +0.000 (n=3) | +0.456 (n=3) | -0.210 (n=3) | +0.123 (n=3) | +0.290 (n=3) |
| mid_0.35_0.55 | -0.280 (n=28) | -0.213 (n=28) | -0.091 (n=28) | -0.185 (n=28) | -0.195 (n=28) | -0.038 (n=28) |

**language_band**

| bucket | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|
| cjk_heavy_ge_0.30 | -0.613 (n=1) | -0.613 (n=1) | -0.226 (n=1) | -0.613 (n=1) | -0.613 (n=1) | +0.000 (n=1) |
| english_dominant_lt_0.05 | -0.347 (n=163) | -0.310 (n=163) | -0.211 (n=163) | -0.305 (n=163) | -0.292 (n=163) | -0.197 (n=163) |
| mixed_0.05_0.30 | -0.333 (n=7) | -0.398 (n=7) | -0.323 (n=7) | -0.257 (n=7) | -0.359 (n=7) | -0.332 (n=7) |

**multi_constraint**

| bucket | `bge-small` | `bge-m3` | `qwen3-0.6b` | `bge-small +hctx` | `bge-m3 +hctx` | `qwen3-0.6b +hctx` |
|---|---|---|---|---|---|---|
| false | -0.338 (n=142) | -0.320 (n=142) | -0.205 (n=142) | -0.295 (n=142) | -0.288 (n=142) | -0.195 (n=142) |
| true | -0.397 (n=29) | -0.291 (n=29) | -0.270 (n=29) | -0.355 (n=29) | -0.342 (n=29) | -0.233 (n=29) |

## 11. Unjudged candidates for Phase 3C

| dense system | new unjudged (query, repo) cards added |
|---|---|
| `bge-m3` | 2849 |
| `bge-m3 +hctx` | 699 |
| `bge-small` | 1178 |
| `bge-small +hctx` | 663 |
| `qwen3-0.6b` | 1047 |
| `qwen3-0.6b +hctx` | 395 |

Pooled total 6831 pairs; exported 2052 after capping at 12 per query across 171 queries.

## 12. Near-duplicate plugin confusability

Sibling = a repository sharing at least one distinctive name token with a gold repository for the same query. Over 24,339 repos: mean **243.92** siblings per query (median 126, p90 639, max 1526); 136/171 queries have ≥10 and 112/171 have ≥50.

| system | non-gold siblings in top-10 | rank-1 is a non-gold sibling |
|---|---|---|
| BM25 | 0.139 | 0.076 |
| `bge-m3` | 0.194 | 0.135 |
| `bge-m3 +hctx` | 0.229 | 0.170 |
| `bge-small` | 0.208 | 0.181 |
| `bge-small +hctx` | 0.246 | 0.175 |
| `qwen3-0.6b` | 0.299 | 0.210 |
| `qwen3-0.6b +hctx` | 0.327 | 0.199 |

## 13. Chunk-level vs repo-level diagnostics

Answers the question 'is dense failing to retrieve, or failing to rank?' `gold chunk in top-K` = a chunk from any gold repository appears in the global top-K chunk list, before any repo aggregation.

| model | top-10 | top-50 | top-100 | top-300 | top-1000 | distinct repos in top-300 |
|---|---|---|---|---|---|---|
| `bge-m3` | 0.661 | 0.784 | 0.836 | 0.895 | 0.947 | 252.8 |
| `qwen3-0.6b +hctx` | 0.807 | 0.895 | 0.924 | 0.977 | 0.982 | 203.3 |

| model | best aggregation (nDCG@10) | hub share of retrieved chunks | evidence covered by rank-1 chunk | evidence covered by top-50 |
|---|---|---|---|---|
| `bge-m3` | 0.483 (max) | 0.037 | 0.281 | 0.620 |
| `qwen3-0.6b +hctx` | 0.596 (max) | 0.071 | 0.304 | 0.766 |

