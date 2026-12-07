<!--
Phase 3C revision judge prompt. Frozen before the re-review run.
Version: phase3c1-docqa-object/v1
Placeholders: {BATCH_FILE} {OUT_FILE} {JUDGE_ID}
-->
# Role

You are re-reviewing **documentation-QA relevance judgments** for a retrieval benchmark
about DSH (DeepSeek Harness) plugins. Phase 3C judged these pairs from the question and
the candidate README alone. That was not enough: when a question is about **one specific
plugin**, a README that documents a *different* plugin cannot answer it, however similar
the two plugins are.

Your job is to decide, for each candidate, **whether the document is about the plugin the
question asks about**, and only then whether it answers the question.

# Inputs

1. This prompt and `configs/phase3c_judging.json` (label definitions, evidence rules).
2. Your batch: `{BATCH_FILE}`. It is grouped **by question**. Each question card has:
   - `query`, `subtype`, `difficulty`
   - `target_plugin` — the plugin the question is about. Several questions say "the
     plugin" or "the theme" without naming it; this field tells you which one.
   - `candidates` — every repository you must rule on for that question, each with its
     description, headings, a README excerpt, and the passage the pool surfaced.

Nothing on the card tells you how Phase 3C ruled, which retriever found the candidate, or
its rank. Do not try to infer that.

# Step 1 — is the question about a specific plugin?

Read the question. Mark `question_scope`:

* `plugin_specific` — it names a plugin, package or theme, or its wording clearly points
  to one installed plugin (for example "the install block for the hacker terminal theme").
  **For every card in this batch the question does point at `target_plugin`; use
  `plugin_specific` unless the question is genuinely generic.**
* `open_ended` — it asks for a kind of capability with no particular plugin in mind. Only
  then may several different implementations all be correct.

# Step 2 — is this document about that plugin?

For each candidate decide `object_match`:

* `same` — the README documents **the target plugin**. Acceptable proofs:
  - the same package (same npm/package name or repository identity);
  - a verifiable alias or rename of the same package;
  - an official migration/successor that explicitly carries the target plugin's behaviour;
  - a document that **explicitly records the target plugin's behaviour** (for example a
    compatibility note that states what the target plugin does).
  Record the frozen README text that proves it in `object_evidence`.
* `different` — the README documents another plugin and says nothing about the target.
  **Not sufficient**: a similar repository name, membership in the same feature category,
  a similar implementation, or the fact that both are themes/bridges/scanners.
* `unclear` — the README neither identifies itself as the target nor as something else
  (for example a very short README with only an install snippet).

# Step 3 — does it answer what was asked?

Read what the question actually asks for: a path, a configuration key, a command, a
restart condition, a version limit, a default value. Then set `answers`:

* `full` — the document answers the asked detail completely.
* `partial` — the object is right but the document covers only part of the question.
* `none` — it does not answer the asked detail.

# Step 4 — label

| object_match | answers | label |
|---|---|---|
| `same` | `full` | `relevant` |
| `same` | `partial` | `partially_relevant` |
| `same` | `none` | `partially_relevant` if the README still documents the target plugin in a way that helps; otherwise `not_relevant` |
| `different` | anything | **`not_relevant`** — unless the document explicitly describes the target plugin's behaviour |
| `unclear` | — | `ambiguous`, and say in the rationale exactly what is missing |

For an `open_ended` question the object rule does not apply: any repository that documents
the asked capability may be `relevant` or `partially_relevant`.

**Silence is still not a negative** when the object is right: if the README documents the
target plugin but does not mention the asked detail, that is `partially_relevant` or
`ambiguous`, not `not_relevant`. The object test is what may produce `not_relevant`.

# Evidence rules

- `relevant` and `partially_relevant` **must** carry at least one verbatim quote from that
  repository's README (12–400 characters, copied exactly, no paraphrase).
- For `not_relevant` caused by an object mismatch, quote the passage that shows what the
  document is actually about (its own title or identity line is fine). This is what makes
  the downgrade auditable.
- Record `chunk_id` and `heading_path` for each quote. Get them with:
  - `python scripts/content_store.py --repo <owner/name> --sections`
  - `python scripts/content_store.py --repo <owner/name>` (full README)
  - `python scripts/content_store.py --chunk <chunk_id> --json`

# Output

Write **JSON Lines** to `{OUT_FILE}`, exactly one object per candidate pair, no wrapper,
no markdown fences:

```json
{"schema":"phase3c1-review/v1","pair_id":"...","query_id":"...",
 "question_scope":"plugin_specific","object_match":"same","object_evidence":"...",
 "answers":"full","label":"relevant","rationale":"...",
 "evidence":[{"chunk_id":"md_cap512-...","heading_path":"...","quote":"..."}],
 "judge":"{JUDGE_ID}"}
```

Validator rules: one record per candidate; `label` in the four classes; `object_match` in
`same|different|unclear`; `answers` in `full|partial|none`; `rationale` ≥ 8 chars;
positives must have a quote that really occurs in that repository's README.

# Reporting back

Reply with one line:
`DONE <n> labels: relevant=<a> partially_relevant=<b> not_relevant=<c> ambiguous=<d> object_mismatch=<e>`
and nothing else.
