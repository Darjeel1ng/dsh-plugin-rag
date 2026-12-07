# Phase 5 web pilot — answering after a repository hit

The local web demo now gives retrieved passages priority when a question names a candidate repository. It interleaves named repositories for comparisons, then fills remaining space from their READMEs. A separate documentation prompt asks for exact commands and direct support for affirmative and negative claims. The change recovered installation details in this pilot. Unsupported negatives, missing citations and incomplete multi-part answers remain known issues.

## Method

We sampled from the English Phase 4B revised dev questions with cached rankings. Eligibility required all target repos to match the existing named-repository detector in the top ten. We excluded the two documentation examples on the demo homepage. Python random.Random(6120).sample on the sorted 17 eligible IDs selected eight. The first four draws were inspected during diagnosis. All eight were tested through the local web API under three configurations. The final configuration was then tested on four additional questions sampled from the nine remaining IDs with seed 6121. Those four received no baseline run.

1. Baseline used README order and the existing web prompt.
2. The selection experiment changed only passage priority, keeping the prompt intact.
3. The final version kept that priority and substituted documentation guidance for discovery guidance on named-repository questions. Prompt length can also affect which passages fit.

All 28 generations used the same Qwen3.5-4B revision, greedy decode and 2600/280 prompt/output budgets. No question text, gold answer or repository-specific rule was added to the runtime. We compared answers and numbered passages against the revised rubric and the README text, including qualifications that the rubric omits. This is a qualitative dev pilot. It does not estimate system-wide accuracy or cover open-ended plugin discovery.

## Eight paired questions

- **Phone Bridge (docqa_07)** — Baseline found the account requirement but missed what to plug in. The final answer cited the target installer's requirement to connect the Android phone over USB and authorize debugging. The answer also discussed a same-name repository and mislabeled its Chinese preamble as English.
- **Two cron plugins (cmp_03)** — Baseline supplied npm commands and merged scheduling details. Both subsequent runs recovered the two different DSH installation commands. The selection-only answer still attributed the same schedule types to both projects. The final answer scoped the scheduling evidence better, missed part of the first project's scheduling answer and stopped mid-sentence at 280 tokens.
- **Plan review (part_03)** — All runs found the trigger. The selection-only run inferred that a UI workflow excluded headless/CI use. Baseline and final correctly left that property unspecified. The baseline and selection-only contexts contained the same six chunks in different orders.
- **Comment-policy CLI (part_04)** — All runs emphasized the broader write-enforcement workflow and missed that the standalone check reports findings without changing files. The final answer also asserted that IDE integration was unsupported. Its citation described harness integrations and did not establish that exclusion. This was a regression from the baseline's qualified answer.
- **Search-engine dropdown (docqa_04)** and **fallback routing (docqa_12)** — The requested engine count, SearXNG inclusion, three routing policies and ring fallback survived the changes with supporting evidence.
- **Selection comments (part_05)** and **mail protocols (part_01)** — The final answers identified the requested selection feature and IMAP/POP3, and acknowledged missing mobile or Node.js information. The selection-comments wording implies automatic expansion on submission, although the source describes expandable cards. The mail answer also reported an optional, documented inbound webhook.

Median server-side end-to-end time across the eight paired questions was 12.53 s for baseline, 9.88 s for selection only and 9.96 s for the final version. These are single observations per question per configuration. One final response reached the output cap, versus zero under baseline.

## Four additional questions

- **Obsidian Bridge (docqa_08)** — The GitHub command and vault configuration were in context and the answer reproduced them. It emitted no citation markers, so the web response exposed no clickable sources.
- **Prompt Sharpen (docqa_14)** — The answer cited the sample provider/model and the 8000-character cap. It presented the example route as a fixed default, missing the adjacent comment about the calling agent's route and composition default.
- **Mail tools (part_02)** — The answer identified eight mail tools and reported that Docker packaging was undocumented.
- **Inline comments (part_06)** — The answer described the UI locations. It inferred offline support from having no runtime dependencies, then acknowledged that offline operation was unspecified. Neither the inference nor the contradiction is resolved by a valid citation number.

## Audit trail

The [paired and additional records](../results/phase5_web/named_repo_pilot.jsonl) contain questions, expected facts, answers, model revision, timings, termination reasons and source links. Each run's context lists chunk IDs in citation order, with exact sent text stored once per question. Context was reconstructed with the frozen retrieval files and pinned tokenizer. Every citation returned by the live API was matched to its reconstructed number, repository, chunk ID and passage text. The additional sample uses the same dev corpus and provides a check on the final version only. The frozen Phase 4 CLI and its reported scores still use their original settings.
