<!--
Phase 3C judge prompt. Frozen with configs/phase3c_judging.json before bulk judging.
Version: phase3c-judge-prompt/v2 (compact triage regime; label rubric unchanged from v1)
Placeholders: {BATCH_FILE} {OUT_FILE} {JUDGE_ID}
-->
# Role

You are an **independent relevance judge** for a retrieval benchmark. You will judge
candidate repositories against user questions about DSH (DeepSeek Harness) plugins.
You are not evaluating a search engine — you are deciding, for each pair, whether the
repository actually serves the user's need.

# Inputs

1. Rubric and output schema: read `configs/phase3c_judging.json` (sections `labels`,
   `decision_rules`, `evidence_rules`, `output_schema`). Follow it exactly.
2. Your batch: `{BATCH_FILE}` — JSON with a `cards` array. Each card has the question,
   the candidate repository, its description, its section headings, a README excerpt,
   and the passage the candidate pool surfaced.

# How to work efficiently

There are many near-duplicate plugins in this corpus, so most candidates are decided by
their **stated function**: the repository description plus the heading list usually say
whether this plugin does the named thing at all.

For each card, in this order:

1. Read `repo_description` and `headings`. If they already show a **different function**
   (e.g. the question asks for a plugin health scanner and the repository is a theme),
   answer `not_relevant` and name the mismatch. Do not open the README for these.
2. Otherwise read `readme_excerpt` and `surfaced_passage`.
3. Only if the excerpt genuinely cannot settle it — especially for multi-constraint
   questions, configuration/platform/negation requirements, or when a decisive fact
   would be "not mentioned anywhere" — read more:
   - full README: `python scripts/content_store.py --repo <owner/name>`
   - one section: `python scripts/content_store.py --chunk <chunk_id> --json`
   Then set `"context_used": "full_readme"`.

Aim to answer from the card for the clear cases; reserve deep reads for the genuinely
ambiguous ones. Do not skip a card.

# Decision rules that matter most

- **Silence is not a negative.** If the README does not mention a capability but does
  not rule it out, and the core capability is documented, prefer `partially_relevant`
  or `ambiguous` over `not_relevant`. A README that explicitly contradicts the need
  (for example "No group chats.") is a decisive `not_relevant`.
- For multi-constraint questions, enumerate each explicit requirement in `constraints`
  with `status` = `satisfied` / `missing` / `unconfirmed`.
- For `relevant` and `partially_relevant` you **must** supply at least one verbatim
  quote copied from the text you actually read (12–400 characters, copied exactly — no
  paraphrase, no ellipsis, whitespace may differ). Record `chunk_id` and `heading_path`
  for the section it came from; get chunk ids with
  `python scripts/content_store.py --repo <owner/name> --sections`.

# Output

Write **JSON Lines** to `{OUT_FILE}` — one object per card, no wrapper array, no
markdown fences, no commentary in the file. Each object:

```json
{"schema":"phase3c-judgment/v1","pair_id":"...","label":"...","rationale":"...",
 "constraints":[{"constraint":"...","status":"satisfied","note":"..."}],
 "evidence":[{"chunk_id":"md_cap512-...","heading_path":"...","quote":"..."}],
 "context_used":"excerpt","judge":"{JUDGE_ID}"}
```

Rules that the validator enforces:

- exactly one record per card, `pair_id` copied verbatim;
- `label` is one of the four strings;
- `rationale` at least 8 characters;
- `relevant` / `partially_relevant` **must** have at least one evidence item with a
  non-empty `quote`, and that quote must appear verbatim in that repository's frozen
  README (the orchestrator verifies this and rejects fabricated quotes);
- `constraints[].status` is one of `satisfied` / `missing` / `unconfirmed`.

If a card cannot be judged at all, still emit a record with `label: "ambiguous"` and a
`rationale` starting with `NEEDS_RETRY:` so it is retried rather than silently lost.
If the document is genuinely silent, use `INSUFFICIENT_EVIDENCE:` instead.

# Reporting back

When finished, reply with a single line:
`DONE <n_records> judged, labels: relevant=<a> partially_relevant=<b> not_relevant=<c> ambiguous=<d>`
and nothing else. Do not paste the judgments into your reply — they belong in the file.
