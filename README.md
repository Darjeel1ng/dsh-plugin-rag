# DSH Plugin README Assistant

A local retrieval-augmented assistant for discovering DSH plugins and answering documentation questions with citations to frozen README passages.

- [Final project report (PDF)](reports/final_project/final-report.pdf)
- [Frozen English test results](reports/PHASE4_TEST_EN_REPORT.md)

## Reproduce the reported generation scores

From the repository root with Python 3.12, run `python scripts/recompute_phase4_test_en.py`. This uses the checked-in questions, model outputs and judgments. It does not require model weights or a GPU.

This public copy uses relative paths and substitutes example addresses for contact emails in quoted documentation. Run commands from the repository root. For a different corpus location, pass `--source` to the preparation script.

## Run inference

Live inference additionally requires the frozen corpus, retrieval indexes and model weights. These large artifacts are stored separately. The dataset manifest in `datasets/FROZEN_DATASET_MANIFEST.json` identifies the snapshot and checksums. With those artifacts and the Phase 4 Python environment in place, run `python scripts/ask_readme.py --budget-preset phase4b --question "How do I install the Phone Bridge plugin?"`. The experiment notes below describe the build and evaluation commands.

Phase 1 froze the dataset. Phase 2 established the evaluation splits, passage chunking, repository-level evaluator and BM25 baseline. Phase 3 compared dense and hybrid retrieval. Phase 4 added local answer generation and evaluated whether citations supported each required fact.

On the frozen English test, the assistant answered **202 of 318 required facts** with supporting citations. Across 164 questions, macro F_ans was **0.6575**. The Phase 4B development comparison kept v1 as the default passage selector. The final audit scored v1 at 0.6551 and v2 at 0.6875, a gain of 3.24 percentage points against a 5-point adoption threshold. All generation experiments used the 4B model.

## Experiment workspace layout

The tree includes generated files from the full experiment workspace. A fresh checkout contains the code, configuration, reports and selected evaluation artifacts.

```text
dsh-plugin-rag/
├── corpus/source/                  # Read-only pointer to the source snapshot
├── configs/                        # Model registry and experiment settings
│   ├── dense_models.json           # Hugging Face IDs, revisions, prefixes, pooling and maximum length
│   ├── dense_experiments.json      # Protocol, selection rules, retrieval settings and run list
│   └── generation_models.json      # Generator revision, decoding settings and evidence budget
├── data/
│   ├── processed/                  # Main corpus of 24,339 Tier A records
│   │   ├── tier_a_corpus.jsonl
│   │   ├── tier_a_manifest.jsonl
│   │   └── tier_a_stats.json
│   ├── holdout/                    # Records retained separately from the main experiment
│   │   ├── tier_b_corpus.jsonl     # 233 Tier B records
│   │   └── excluded_corpus.jsonl   # One oversized README truncated at acquisition
│   ├── eval/                       # Original read-only evaluation set (v1)
│   │   ├── eval_dev.jsonl          # 171 development queries for tuning
│   │   ├── eval_test.jsonl         # 164 locked test queries
│   │   ├── candidates.jsonl        # 350 candidates and their final status
│   │   ├── EVAL_DATASET_MANIFEST.json
│   │   └── work/                   # Digests, generation, validation and expansion artifacts
│   ├── eval_reviewed/v2/           # Reviewed relevance judgments (v2)
│   │   ├── eval_dev.jsonl          # 171 development queries, SHA prefix 1ba92e1d
│   │   ├── eval_test.jsonl         # 164 test queries, unused in Phase 3A
│   │   ├── EVAL_MANIFEST_V2.json
│   │   ├── CHANGELOG.jsonl / V2_CHANGES.md / decisions_v2.csv
│   │   └── review_changeset_5ba0b5f58683.json
│   ├── chunks/                     # Four chunk configurations with compressed JSONL and statistics
│   ├── work/index/                 # Four BM25 indexes with metadata and vocabulary
│   └── dense/                      # Phase 3A dense retrieval
│       ├── embeddings/<model>/     # Sharded fp16 embeddings, manifest and truncation records
│       ├── index/<model>.npy|.json # Exact cosine index and chunk-to-repository/heading map
│       └── query_features_dev_v2.jsonl
├── datasets/FROZEN_DATASET_MANIFEST.json
├── results/                        # Sweeps, test results, per-query metrics, error analyses and hashes
│   ├── phase3a/                    # Dense results, tables, manifest and Phase 3C candidates
│   ├── phase3b/                    # Fusion grid, frozen selection, four systems and judging pool
│   └── phase3c/                    # Blind judgments, agreement, reevaluation, tables and manifest
├── data/hybrid/                    # Rankings from both retrievers, 100 repositories and 300 chunks per query
├── data/index/content.sqlite       # Frozen passage text indexed by chunk ID and repository
├── data/phase3c/                   # Judgment batches, outputs, evidence backfill and second reviews
├── data/phase3d_test/              # Repository scope, inherited judgments, blind reviews and adjudication
├── results/phase3d_test/           # Test rankings, pool, revised judgments, tables and manifest
├── results/phase4a/                # Acceptance records, answers, link checks and manual review
├── results/phase4b_final_en/       # Blind review packets, fact-level scores and independent checks
├── results/phase4_test_en/         # Frozen inputs, 164 answers, judgments, scores and closeout
├── reports/
│   ├── INSPECTION_REPORT.md        # Corpus inspection and freeze
│   ├── PHASE2_REPORT.md            # BM25 baseline and evaluation
│   ├── PHASE3A_REPORT.md           # Dense implementation, model selection and results
│   ├── PHASE3B_REPORT.md           # Fusion, frozen settings and candidate pool
│   ├── PHASE3C_REPORT.md           # Blind evaluation and v3 development judgments
│   ├── PHASE3C_REVISION_REPORT.md  # Repository identity revision and v3.1 judgments
│   ├── PHASE3D_PROTOCOL.md         # Protocol frozen before retrieval
│   ├── PHASE3D_TEST_REPORT.md      # Final retrieval test results
│   ├── PHASE4A_REPORT.md           # Local RAG model, budgets, latency and four acceptance cases
│   ├── PHASE4A_ERRATA.md           # Audit corrections and regression cases
│   ├── PHASE4B_REPORT.md           # Original passage-selection report with superseded scores
│   ├── PHASE4B_REVISION_REPORT.md  # Revised labels for 72 facts and rescoring of 72 answers
│   ├── PHASE4B_FINAL_EN.md         # Final blind review, fact-level audit and selection decision
│   ├── PHASE4_TEST_EN_REPORT.md    # English generation test, error analysis and corrections
│   ├── DENSE_BENCHMARK.md          # Model comparisons, runtime and subgroup results
│   ├── DENSE_ERROR_ANALYSIS.md     # Complementary retrieval results and failure modes
│   ├── EVAL_FULL_REVIEW.md         # Review material for all 335 queries
│   ├── EVAL_AUDIT_REPORT.md        # Evaluation audit with 76 flags
│   ├── PHASE3_EVALUATION_PROTOCOL.md  # Pooled judging and evidence protocol
│   ├── EVAL_DECISION_LIST.md       # Per-plugin decisions for 62 priority questions
│   ├── RESULTS_TABLES.md           # Development and test metrics
│   ├── ERROR_ANALYSIS.md           # BM25 failure modes
│   └── eval_sample_for_human_review.md   # Stratified sample of 30 queries
├── data/audit/                     # Audit exports, review templates, judgments and manifest
├── scripts/
└── logs/
```

## Build and evaluation commands

These commands document the full experiment workflow, including historical one-time test runs. To verify scores from a fresh checkout, use the model-free command at the top of this README.

```bash
# Dataset preparation (deterministic, approximately six seconds on the experiment machine)
python scripts/refreeze_dataset.py     # Rebuild 24,339 records and verify lineage with 11 checks
python scripts/smoke_test.py           # Run 21 integrity checks

# Phase 2: BM25 baseline
python scripts/build_chunks.py --all   # Build four passage configurations
python scripts/build_bm25.py --all     # Build four indexes
python scripts/run_sweep.py --stage chunking     # Tune on the development split
python scripts/evaluate_retrieval.py --config md_cap512 \
    --queries data/eval/eval_test.jsonl --split test \
    --agg max --k1 2.0 --b 0.75 --out results/bm25_test_results.json

# Phase 3A: resumable dense indexing with CUDA-enabled PyTorch
python scripts/benchmark_dense.py                      # Estimate throughput, GPU memory and full-run cost on a sample
python scripts/build_dense_index.py --all              # Embed, index and verify six configurations
python scripts/run_phase3a.py --stage all              # Evaluate one BM25 and six dense runs on development queries
python scripts/smoke_test_phase3a.py                   # Check integrity, equivalence and exact search

# Phase 3B: hybrid retrieval (run in order on development data)
python scripts/freeze_hybrid_config.py                 # Freeze settings and record their hash
python scripts/judgments.py                            # Build the corrected set of 743 judged pairs
python scripts/analyze_judgment_fix.py                 # Compare original and corrected judgments
python scripts/hybridlib.py --build-cache --verify     # Cache both rankings and check against Phase 3A
python scripts/sweep_hybrid.py                         # Search 24 settings and apply the preregistered rule
python scripts/evaluate_hybrid.py                      # Compare four systems with per-query scores and bootstrap intervals
python scripts/bench_hybrid_latency.py --mode serial   # Measure serial and parallel latency in separate processes
python scripts/build_phase3c_pool.py                   # Build provenance and blind-review views
python scripts/make_phase3b_tables.py
python scripts/smoke_test_phase3b.py                   # Run 15 integrity checks

# Phase 3D: historical one-time frozen test run; judgments in data/phase3d_test/out/
python scripts/phase3d_freeze.py --verify                  # Verify the protocol freeze
python scripts/phase3d_object_scope.py --build             # Resolve documentation query targets before retrieval
python scripts/phase3d_retrieve.py --build-cache           # Build BM25 and dense rankings for 164 questions
python scripts/phase3d_retrieve.py --rankings              # Rank candidates with all three systems
python scripts/phase3d_retrieve.py --verify                # Run 13 ranking checks
python scripts/phase3d_inherit.py --build                  # Reconcile 558 expansion records
python scripts/phase3d_pool.py --build                     # Build the pool of 2,424 pairs
python scripts/phase3d_batches.py --build                  # Create 96 blind-review batches
python scripts/phase3d_ingest.py --ingest                  # Validate quotes and merge judgments
python scripts/phase3d_recheck.py --build --ingest --agreement
python scripts/phase3d_build_qrels.py                      # Build v4-test judgments
python scripts/phase3d_evaluate.py                         # Produce the main table and bootstrap intervals
python scripts/phase3d_recompute.py                        # Recompute independently
python scripts/make_phase3d_manifest.py
python scripts/verify_manifest.py results/phase3d_test/PHASE3D_ARTIFACTS.json --out results/phase3d_test/PHASE3D_MANIFEST_VERIFICATION.json

# Ask a new question with the frozen hybrid retriever
python scripts/query_hybrid.py --query "A plugin crashed the web UI. How can I scan my installed plugins and isolate the broken one?"

# Phase 4A: local answers with verifiable citations
python scripts/ask_readme.py --question "Which DSH plugins support Gmail in a headless environment, and how do I configure them?"
python scripts/ask_readme.py --question "..." --json            # Return retrieval records, evidence, citation mapping and timings
python scripts/ask_readme.py --questions-file results/phase4a/questions_dev.jsonl --out-dir results/phase4a/runs
python scripts/run_phase4a_acceptance.py                        # Run four acceptance cases and link checks (about three minutes)
python scripts/run_phase4a_acceptance.py --only q2_repo_docqa   # Rerun one case

# One-time online download of pinned model weights to .hf-cache/
python scripts/fetch_generation_model.py

# Phase 4B: paired selectors, with shared top ten, prompt, decoding and budget
python scripts/build_phase4b_dev.py          # Stratify and annotate the development questions
python scripts/freeze_phase4b.py             # Freeze questions, metrics and configuration hashes
python scripts/run_phase4b_experiment.py --phase retrieve --prompt-budget 4000
python scripts/run_phase4b_experiment.py --phase generate --prompt-budget 4000 --max-new-tokens 400
python scripts/run_phase4b_experiment.py --only d4b_docqa_01   # Resume or rerun a single question
python scripts/score_phase4b.py              # Write paired scores to results/phase4b/SCORES.json
python scripts/run_phase4b_regressions.py    # Run four Phase 4A audit regressions
python scripts/measure_phase4b_vram.py       # Measure peak VRAM on an idle GPU

# Phase 4B retrospective audit using saved answers
python scripts/build_phase4b_revision.py     # Relabel 36 questions into 72 facts and record changes
python scripts/rescore_phase4b_revision.py   # Rescore 72 answers and cross-check historical scores
python scripts/make_phase4b_blind_packet.py  # Build the anonymous A/B packet

# Final English audit using 36 questions and 72 saved answers
python scripts/build_phase4b_final_en.py           # Generate fact-level judgments and final scores
python scripts/rescore_phase4b_final_en.py         # Compare corrected automatic rules with semantic judgments
python scripts/run_phase4b_final_en_acceptance.py  # Run 27 acceptance cases and check the blind packet
python scripts/recompute_phase4b_final_en.py       # Recompute and run acceptance checks from saved records
python scripts/build_phase4b_zh.py           # Build the separate five-question Chinese subset

# English generation test: 164 questions, 4B model, v1, 2600/280 token budgets
python scripts/freeze_phase4_test_en.py             # Freeze hashes for inputs, indexes, retrieval, model and budgets
python scripts/phase4_test_en_parity.py             # Verify CLI and batch parity on three development questions
python scripts/phase4_test_en_verify_retrieval.py   # Match all 164 rankings against frozen Phase 3D retrieval
python scripts/freeze_rubric_test_en.py             # Freeze 318 required facts before generation
python scripts/run_phase4_test_en.py --phase retrieve
python scripts/run_phase4_test_en.py --phase generate
python scripts/phase4_test_en_adjudicate_prepare.py # Prepare question-level review packets and mechanical checks
python scripts/build_adjudication.py                # Merge reviews into ADJUDICATION.jsonl
python scripts/recompute_phase4_test_en.py          # Recompute from saved records and run 36 checks without loading the model
python scripts/mark_phase4_test_en_closed.py        # Write CLOSEOUT.json and verify the final scores

# Use the experimental 2600/280 budget in the CLI (default 7228/900)
python scripts/ask_readme.py --question "..." --budget-preset phase4b --json
```

## Environment and offline use

The experiments ran on Python 3.12. Phase 2 uses NumPy, SciPy and tiktoken. Dense retrieval adds CUDA-enabled PyTorch, transformers and sentence-transformers. Generation requires transformers 5.14 or later with support for `Qwen3_5ForCausalLM`, plus about 9.3 GB for weights. The recorded setup ran without accelerate or bitsandbytes.

The experiment machine had a global CPU build of PyTorch. The official Windows CPython 3.12 wheel for `torch-2.13.0+cu130` was unpacked under `.deps/torch_cu130/`. During import, `scripts/denselib.py` prepends that directory to the Python search path. See section 2 of the [Phase 3A report](reports/PHASE3A_REPORT.md).

The query encoder and generator load pinned local snapshots from `.hf-cache/`. Once the weights are present, the CLI runs offline with the default environment. These checks exercise both the offline path and the missing-cache message:

```bash
python scripts/verify_offline_entry.py            # Block sockets and clear HF_* variables
python scripts/verify_offline_entry.py --negative # Verify recovery instructions for a missing cache
```

If the generator snapshot is missing, run `python scripts/fetch_generation_model.py` once with network access, or point `HF_HOME` at a cache containing `Qwen/Qwen3.5-4B` revision `851bf6e8...`.

## Frozen dataset and judgments

The processed corpus is `data/processed/tier_a_corpus.jsonl`. Its dataset ID is `sha256:ef566c55ae1a175a26b988ab50a790bad39807f77742da357118193ac858168c`. The dataset manifest records the checksum and expected record count. Corpus-dependent experiments call `dsrlib.load_frozen()` to verify both. A change to the processed content produces a new dataset ID and requires a new manifest and downstream runs.

Each report names its relevance judgment set (qrels). Compare systems within the same qrels version.

- **v1** — Original read-only Phase 2 evaluation set in `data/eval/`.
- **v2** — Development judgments for Phases 3A–3C, including 77 manual decisions and three confirmations, in `data/eval_reviewed/v2/`.
- **v3 and v3.1** — Pooled development judgments and the targeted revision in `data/eval_reviewed/v3/` and `v3_1/`.
- **v4-test** — Final Phase 3D judgments in `data/eval_reviewed/v4_test/`, covering 2,461 pairs, SHA `0a75d35f…f77fb`.

## Phase 2: BM25 baseline

The 335 queries comprise 171 development and 164 test queries. Each query has 1.50 relevant repositories on average, and 24.5% have multiple relevant repositories. Development experiments compared fixed 256- and 512-token chunks with Markdown chunks capped at 512 or 1,024 tokens. They selected `md_cap512`, maximum passage-score aggregation, BM25 k1=2.0 and b=0.75.

| Test subset | Recall@10 | MRR | nDCG@10 |
|---|---:|---:|---:|
| Overall | 0.865 | 0.796 | 0.787 |
| Plugin discovery | 0.817 | 0.747 | 0.721 |
| Documentation QA | 0.930 | 0.861 | 0.875 |

Evidence hit@10 was 0.561. Semantic discovery had recall@1 of 0.177 and recall@10 of 0.607, motivating a dense retriever for questions with little lexical overlap. [Phase 2 report](reports/PHASE2_REPORT.md)

## Phase 3A: dense retrieval

The development benchmark compared bge-small-en-v1.5 (33M parameters, 384 dimensions), bge-m3 (568M, 1,024) and Qwen3-Embedding-0.6B (595M, 1,024). Each model encoded either the passage body alone or the body prefixed with its Markdown heading path. Scores use 171 queries and v2 judgments.

| Retriever | Recall@10 | MRR | nDCG@10 | Evidence hit@10 |
|---|---:|---:|---:|---:|
| BM25 | 0.866 | 0.806 | 0.799 | 0.749 |
| Qwen, passage body | 0.702 | 0.587 | 0.583 | 0.626 |
| Qwen, body and heading | 0.747 | 0.592 | 0.598 | 0.667 |

Qwen with headings also achieved span recall@10 of 0.656 and became the dense retriever. The lighter alternative was bge-small with headings. An earlier summary attributed the body-only scores to the best dense run. The corrected rows above use the final `dense_qwen3_emb_06b_dev_v2.json` and heading-context results under `results/phase3a/`.

Taking the union of BM25 and dense top-ten lists yielded recall of 0.942, a gain of 0.076 over BM25. This measures the combined candidate lists before fusion. BM25 supplied the original judging pool, leaving many dense hits unjudged. Phase 3B corrected dense unjudged@10 from 0.892 to 0.880. [Phase 3A report](reports/PHASE3A_REPORT.md)

## Phase 3B: hybrid retrieval

Repository-level weighted reciprocal rank fusion used a 24-point grid with rank constants of 10, 60 and 100 and eight weight combinations. The preregistered rule selected **rrf_k=10, w_bm25=1.5, w_dense=1.0**.

- On development queries, hybrid recall@10 was 0.914, MRR 0.842, nDCG@10 0.840, evidence hit@10 0.825 and span recall@10 0.801.
- Gains over BM25 were 0.042 nDCG@10 (95% CI 0.016 to 0.067), 0.048 recall@10 and 0.070 span recall@10. For semantic discovery, nDCG@10 rose from 0.536 to 0.662 and recall@10 from 0.623 to 0.777.
- Warm serial latency on an RTX 5070 was 68.4 ms at P50 and 71.6 ms at P95, including query encoding, both searches, fusion and evidence selection.
- The Phase 3C pool contained 2,493 pairs, including 704 inherited judgments and 1,789 pairs sent for blind review. [Phase 3B report](reports/PHASE3B_REPORT.md)

## Phase 3C: pooled development judgments

An evidence hit now requires both the correct repository and matching text. This changed the conclusion for one development query, `q-beginner-009`. Under corrected v2 scoring, hybrid evidence hit@10 and span recall@10 were 0.8187 and 0.7954. BM25 scored 0.7427 and 0.7252.

The SQLite content store matched the frozen source byte for byte on 300 passages and 300 repositories. Passage lookup fell from about 10 seconds to 1.5 ms. End-to-end retrieval of citable text took 105.4 ms at P50 and 118.9 ms at P95, or 71.3 and 78.3 ms on an idle machine.

Review covered 1,789 pairs in 75 batches. All 1,440 quotations passed validation, and evidence was added to all 95 inherited positives needing it. A second review of 179 pairs yielded raw agreement of 0.7933 and Cohen's kappa of 0.6225. All 37 disagreements were adjudicated.

- v3 expanded strict positives from 260 to 466, judged pairs from 743 to 2,532 and evidence spans from 263 to 1,788. New judgments comprised 206 relevant, 483 partial, 1,097 irrelevant and three ambiguous pairs.
- Hybrid gained 0.0716 nDCG@10 over BM25 (95% CI 0.0480 to 0.0960), 0.0805 recall@10 and 0.1275 span recall@10. Of the 206 new positives, BM25 retrieved 66, dense 164 and hybrid 104.
- Semantic discovery reversed order under the expanded pool. On v2, BM25 scored 0.536 and dense 0.397. On v3, dense scored 0.626, hybrid 0.535 and BM25 0.368. The dense advantage over hybrid was 0.0907 across 25 queries, with a confidence interval crossing zero. Hybrid remained the default based on overall performance and judgment coverage. [Phase 3C report](reports/PHASE3C_REPORT.md)

### Targeted v3.1 revision

Reviewers downgraded 197 documentation pairs (85 relevant and 112 partial) after checking repository identity. None was the requested repository. Only two mentioned its full name, in a derivative project and a comparison table respectively. Another 21 shared its name under different owners. All three open-ended control questions retained at least two positives.

Strict positives fell from 466 to 381, partial judgments from 489 to 377 and spans from 1,788 to 1,401 (SHA prefix `c86b4151`). All nine checks passed. Six headings were corrected, four in retained evidence and two in audit records. Every positive had locatable evidence.

| Metric | BM25 | Dense | Hybrid |
|---|---:|---:|---:|
| Overall recall@10 | 0.7955 | 0.7915 | 0.8525 |
| Overall nDCG@10 | 0.7498 | 0.6462 | 0.8028 |
| Documentation nDCG@5 | 0.8924 | 0.7232 | 0.9158 |

Hybrid gained 0.0531 nDCG@10 over BM25 (95% CI 0.0279 to 0.0785) and 0.0570 recall@10. For `q-technical_power_user-029`, chr003 was already positive in v2. Its positive count went from one to five and back to one after revision. The semantic-routing hypothesis remained unconfirmed. Section 6 records the draft protocol for the subsequent test. [Revision report](reports/PHASE3C_REVISION_REPORT.md)

## Phase 3D: frozen retrieval test

The protocol and `configs/phase3d_test.json` were hashed before retrieval. Each system ran once on 164 queries, including 93 discovery and 71 documentation questions. The discovery set included 25 semantic queries. Phase 2 had already used this split for BM25. Phase 3D compared all three systems on the same expanded judgments for the first time.

- Documentation scope included 48 identified targets and 23 ambiguous ones. Development calibration matched 19/19. A post-judgment audit reviewed four positives and downgraded two.
- The 2,424-pair pool comprised 686 inherited and 1,738 new pairs. All 19 out-of-pool positives were retained. Across 96 batches, 664/664 quotations passed, all batches completed, 19 pairs lacked sufficient evidence and 75/75 backfills were completed.
- Double review of 174 pairs yielded raw agreement of 0.9310 and kappa of 0.8048. All 12 disagreements were adjudicated. The 2,461 final judgments included 358 relevant, 259 partial, 86 ambiguous and 1,758 irrelevant pairs. Test judgments were machine-generated, with no human review.

| Strict nDCG | BM25 | Dense | Hybrid |
|---|---:|---:|---:|
| Overall at task depth | 0.7302 | 0.5757 | 0.7543 |
| Discovery @10 | 0.6143 | 0.5094 | 0.6664 |
| Documentation @5 | 0.8819 | 0.6626 | 0.8696 |
| Semantic discovery | 0.3262 | 0.5085 | 0.4422 |

Hybrid gained 0.0242 overall nDCG over BM25 (95% CI 0.0017 to 0.0467), 0.0367 recall, 0.0488 evidence hit and 0.0741 span recall. The discovery nDCG gain was 0.0520 (0.0219 to 0.0833). The documentation difference of −0.0123 and the semantic dense-over-hybrid difference of 0.0663 both had intervals crossing zero. The development advantage on documentation did not replicate. Phase 4 kept the frozen hybrid retriever, exposed through `query_hybrid.py`, and read evidence with `content_store.py`. [Test report](reports/PHASE3D_TEST_REPORT.md)

## Phase 4A: local answers and citations

Run `python scripts/ask_readme.py --question "How do I configure this plugin?"`. Add `--json` for retrieval, evidence, citations and timings.

The retriever uses the frozen weights, returns ten repositories and keeps up to three retrieved chunks per repository. The generator is `Qwen/Qwen3.5-4B` revision `851bf6e8`, using bf16, greedy decoding, thinking disabled and PyTorch 2.13.0+cu130. The original 8,192-token context allocated 7,228 tokens to the prompt, 900 to output and 64 to reserve. Each passage was capped at 900 tokens, with up to 12 evidence blocks or 16 for a named repository.

The selector fetches complete passages by chunk ID, deduplicates their text, fits whole passages into the budget and then assigns citation numbers. The 400-character retrieval previews are for inspection only. Source metadata supports `pinned_commit` (7,009 repositories, 28.8%), `head_only` (17,330, 71.2%) and `missing_source`. Cleaned text uses heading anchors because line numbers can differ from the source. All 12 sampled links matched their frozen README hashes and covered the quoted lines. All four sampled pinned links passed.

The named-repository and insufficient-evidence cases passed acceptance. Multi-constraint discovery and cross-repository comparison partially passed. The four cases produced zero invalid citation numbers or cross-repository citation mapping conflicts. Two answers still misread visible evidence: a comparison merged account lists under “Both,” and a discovery answer incorrectly ruled out an extra service process. The audit found no retrieval misses in these four cases, but the selector omitted headless-operation evidence for two questions. [Manual review](results/phase4a/MANUAL_REVIEW.md)

Warm retrieval took 72–198 ms, time to first token 4.7–17.7 s, decoding 15–20 tokens/s and end-to-end generation 18–45 s. Cold start added 15.1 s for retrieval initialization, 9.2 s for generator loading and 16.4 s for CUDA warm-up. Fixes addressed missing README URLs, GPU contention (1.1 to 15 tokens/s), inadequate named-repository context and same-owner repositories leaking into comparisons. [Phase 4A report](reports/PHASE4A_REPORT.md)

## Phase 4B: paired passage-selection experiment

The two strategies shared frozen top-ten retrieval results, prompts, decoding and budgets (2,600 prompt tokens and 280 output tokens). The experiment compared the original v1 selector against the section-based v2 selector on 36 held-out development questions.

**Final English audit, December 6, 2026.** After correcting an A/B label swap and literal-match false negatives, reviewers reassessed 72 answers fact by fact. Macro F_ans was **0.6551 for v1 and 0.6875 for v2**. The 3.24-point gain fell below the 5-point adoption threshold, so v1 remained the default. Acceptance passed 28/28 and independent recomputation passed 17/17. [Final English audit](reports/PHASE4B_FINAL_EN.md)

**Scoring history.** Some original labels rewarded installation commands or version numbers that the questions did not ask for. An intermediate revision defined 72 independently scorable facts and rescored the saved answers. The table records that intermediate audit so readers can interpret the earlier reports.

| Intermediate measure | v1 | v2 |
|---|---:|---:|
| Macro F_ans, equal weight per question | 0.5185 | 0.4815 |
| Correct facts | 33/72 | 36/72 |
| Required facts present in the prompt | 47/72 | 50/72 |
| Cross-repository attribution errors | 2 | 0 |
| Unspecified conditions handled correctly | 0/6 | 0/6 |
| End-to-end P50 / P95 | 12.29 / 18.39 s | 13.13 / 17.75 s |

Under intermediate scoring, v2 improved nine questions, tied on 19 and regressed on eight. Documentation scores rose from 0.4286 to 0.5238 and comparisons from 0.30 to 0.40. Discovery fell from 0.5606 to 0.5455 and partially answerable capability questions from 0.8333 to 0.3333. The intermediate audit also retained v1. Recomputing the original scoring reproduced macro values of 0.5139 and 0.5278 and micro counts of 28/58 and 30/58. The separate five-question Chinese subset scored 0.6167 and 0.4833 under revised scoring. [Revision report](reports/PHASE4B_REVISION_REPORT.md)

The 4A regressions cover offline startup and four audit corrections. Peak VRAM reached 10.89 of 12.79 GB. Three pre-run budget amendments are recorded under `results/phase4b/PROTOCOL_AMENDMENT_*.json`. The corrected output budget is documented in `results/phase4b_revision/PROTOCOL_ERRATUM_BUDGET.json`. [Phase 4A errata](reports/PHASE4A_ERRATA.md)

## Phase 4: frozen English generation test

The frozen hybrid retriever, v1 selector and 4B model answered 164 English questions with greedy bf16 decoding, thinking disabled and 2,600/280 token budgets. Before generation, the rubric froze 318 required items: 87 recommendations, 65 conditions and 166 facts, with zero unknown conditions. Generation received only the question ID and text.

| Measure | Result |
|---|---:|
| Completed | 164/164, zero failures or retries |
| Macro F_ans | 0.6575 |
| Micro F_ans | 202/318 (63.52%) |
| Discovery | Macro 0.6398, 100/168 facts (59.52%) |
| Constrained discovery | 22/61 facts (36.07%) |
| Documentation QA | Macro 0.6808, 102/150 facts (68.00%) |
| Citation support among expressed facts | 202/219 (92.24%) |
| Invalid citation numbers | 0 |
| Unsupported or incorrect extra assertions | 24 |
| Answers reaching the 280-token limit | 73/164 (44.5%) |
| Warm generation P50 / P95 | 22.3 / 28.0 s |
| Retrieval / passage selection | 0.091 / 0.061 s |
| Independent checks from saved records | 36/36 |

Of 116 missed facts, 87 (75%) traced to a missing repository or a passage omitted from the prompt. Generation accounted for 12 (10.3%) and unsupported citations for 17. Typical failures included claims that information was absent, missing citation markers and references to sibling repositories. Answers frequently reached the token cap after stating their main facts.

The final audit reconciled the discovery counts and reclassified OpenPencil F1 as a content error. See section 9.1 and `results/phase4_test_en/LEAD_AUDIT.json`. Final numbers and hashes are in `results/phase4_test_en/CLOSEOUT.json`. [English test report](reports/PHASE4_TEST_EN_REPORT.md)

## Phase 2: evaluation-set audit

```bash
python scripts/audit_stats.py              # Compute statistics and simulate pooling
python scripts/build_audit_inputs.py       # Build 14 audit batches
python scripts/merge_audit.py              # Merge judgments for all 335 queries
python scripts/export_eval_review.py       # Export Markdown and JSONL
python scripts/make_review_template.py     # Generate the human-review CSV
python scripts/verify_audit_exports.py     # Run 19 independent checks
python scripts/make_audit_manifest.py      # Build the delivery manifest
```

The audit exported all 335 queries (171 development, 164 test) and passed 19 independent checks. It flagged 73 queries (21.8%) with 76 issues and recommended 62 for human review. Frequent flags included 20 query/evidence mismatches, 18 answer leaks (all lexical) and 13 multi-constraint mismatches.

Of 502 relevant repositories, 446 fully satisfied the query, 55 partially satisfied it and one had insufficient evidence. The union of four BM25 pools covered only 21 repositories per query. A single configuration missed 11.6%–20.1% of gold repositories. Evidence initially covered only seed repositories, leaving 167 relevant additions without spans.

Reviewers treated flags as proposals. Approved decisions were applied with `apply_review_decisions.py` to create v2 under `data/eval_reviewed/v2/`. Phase 3A used its development split. The original judgments, corpus and BM25 results were preserved.

## Experiment conventions

1. Treat the source snapshot as read-only. The files in `corpus/source/` point to it.
2. Preserve source fields and classifications. The one explicitly excluded record is retained for audit.
3. Use canonical serialization and content-addressed IDs for repeatable corpus and chunk builds.
4. Freeze configurations before the test run. Phase 3D completed its single protocol run. Tuning uses development data.
5. Stream README processing and bound memory use during BM25 indexing.
6. Write each phase to its own directory to preserve historical rankings and judgments.

## Known limitations

- **Retrieval judgments.** The test pool used 1,738 machine judgments and 174 double reviews (kappa 0.8048). The 23 ambiguous documentation questions allowed multiple same-name implementations. All three retrievers missed the gold seed for three documentation questions. Judgment coverage at ranks 6–10 was only 8%–37%, so documentation metrics use depth five. A deeper pool with additional judgments would support a stronger recall analysis.
- **Source links.** Only 28.8% of repositories had a commit SHA at acquisition. The other 17,330 use HEAD links and a frozen content hash. Cleaning removed images, badge lines and HTML comments. For example, the frozen `0-0-user/dsh-plan-note` README contains 6,843 bytes against 8,771 in the original. Section anchors and exact excerpts identify the evidence.
- **Answer attribution.** Long comparisons sometimes merge repository-specific capabilities under “Both.” Stronger prompts reduced this problem but did not eliminate it.
- **Chinese queries.** BM25 tokenizes CJK text by individual character. This can move many Chinese-language documents up the ranking and use up evidence slots in round-robin selection.
- **Latency.** At 6,000–7,000 prompt tokens, time to first token reached 12–18 s and end-to-end latency 18–45 s. The Windows setup used the PyTorch fallback for unavailable flash-linear-attention and causal-conv1d kernels. A possible acceleration experiment is llama.cpp with 4-bit GGUF weights.
- **GPU memory.** Transformers materialized logits at every prompt position (tokens × 248,320 × 2 bytes). At 3,500 tokens, peak usage was 10.89 of 12.79 GB. Across longer prompts of 4,700–7,200 tokens, time to first token rose from 9 to 71 s and decoding fell from 17 to 3 tokens/s. The 2,600-token experimental budget left four to six passages per arm. Phase 4A used up to 6,900 prompt tokens.
- **Model and sample scope.** Passage selection was evaluated on the 4B model. The 9B model and other candidates were outside the final evaluation. The English development set contained 36 evaluation questions and four debug cases. Comparison and partially answerable questions were constructed manually. The paired differences are descriptive, without significance tests.
- **Scoring.** Earlier literal-match scoring penalized paraphrases and depressed absolute scores in both arms. The final English audit reviewed the answers fact by fact to correct those false negatives.
