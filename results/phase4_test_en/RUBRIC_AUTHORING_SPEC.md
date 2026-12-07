# Phase 4 test — answer-level rubric authoring spec (frozen BEFORE generation)

You are drafting the evaluation rubric for a question from the frozen English test
split of a README question-answering system. The system answers with numbered
README passages. Your rubric decides, for each question, **which answer-level
facts a correct answer must state and which frozen README passage supports each
of them**. It is the measuring instrument: it must be written from the question,
the gold annotations and the frozen README, **never** from a system answer.

There are no test answers yet, and there must not be when this rubric is frozen.

## Files

- Read: `results/phase4_test_en/RUBRIC_AUTHORING_SPEC.md` (this file)
- Read: `results/phase4_test_en/rubric_drafts/EXAMPLE_discovery_single.json`
- Read: `results/phase4_test_en/rubric_drafts/EXAMPLE_docqa.json`
- Read: `results/phase4_test_en/rubric_batches.json` (batch -> question ids)
- Write only: `results/phase4_test_en/rubric_drafts/batch_<NN>.json`
- Do not modify anything else. Do not look at `results/phase4_test_en/records/`.

## Commands (run from the project root `dsh-readme-rag/`)

Use this interpreter for every Python command (it has CUDA torch; the plain
`python` also works for these read-only helpers, but be consistent):

```powershell
$py = "C:\Users\Darjeel1ng\AppData\Local\Programs\Python\Python312\python.exe"
& $py -X utf8 scripts/phase4_test_en_digest.py --start 1 --count 12
& $py -X utf8 scripts/phase4_test_en_support.py --chunk md_cap512-...
& $py -X utf8 scripts/phase4_test_en_support.py --repo owner/name
& $py -X utf8 scripts/phase4_test_en_support.py --grep "needle" --repo owner/name
& $py -X utf8 scripts/phase4_test_en_support.py --one --validate results/phase4_test_en/rubric_drafts/batch_01.json
```

Set `$env:PYTHONIOENCODING="utf-8"` first so Chinese quotes print.

The digest prints, per question: the question, `seed=`, `relevant=`
(qrels positives), `partial=`, `ambiguous=`, the Phase 3D `object_scope` and
`matched=` repos for docQA, a `validation_notes` line (a human note about what
the question needs), and the distinct annotated evidence quotes with their exact
`chunk=` id and `heading=`. Those are the gold anchors. Read them all.

## Output schema

One JSON object per question, in a JSON array (or JSONL), in batch order:

```json
{
  "query_id": "q-...",
  "task_type": "plugin_discovery" | "documentation_qa",
  "subtype": "...",
  "question": "<copy the question verbatim>",
  "gold_repos": ["owner/repo", "..."],
  "object_scope": "identified" | "ambiguous" | null,
  "acceptable_repos": ["owner/repo", "..."],
  "facts": [
    {
      "fact_id": "F1",
      "kind": "fact" | "recommendation" | "condition",
      "asks": "one sentence naming the sub-question in user terms",
      "repo": "owner/repo" | "any_acceptable",
      "support": [
        {"repo": "owner/repo", "chunk_id": "md_cap512-...", "quote": "<verbatim passage text>"}
      ],
      "needles": ["lowercase", "content", "words"],
      "accept_note": "precise semantic acceptance rule: what counts (paraphrases) and what does not",
      "depends_on": null
    }
  ],
  "unknowns": [
    {"unknown_id": "U1", "asks": "...", "expected": "doc_gap", "note": "..."}
  ],
  "discovery": null | {
    "conditions": ["the necessary conditions the user stated"],
    "acceptable_candidates": [
      {"repo": "owner/repo", "label": "relevant" | "partially_relevant" | "unlisted",
       "chunk_id": "md_cap512-...", "quote": "<verbatim>", "satisfies": "which condition(s) it meets"}
    ],
    "candidate_verification": "concrete rule for accepting a candidate that qrels does not list"
  }
}
```

`discovery` is null for `documentation_qa`; `unknowns` is `[]` when nothing is
left open.

## Authoring rules

### General

1. **Only frozen-README content.** Every `support.quote` must be a literal
   substring of the named frozen chunk. Copy it from the digest line or from
   `--chunk`/`--grep` output. Never append the digest's ` …` marker, never
   paraphrase, never stitch two non-adjacent sentences. Whitespace is
   normalised, so line breaks may be collapsed to spaces.
2. **The rubric is not the answer.** Describe the required content in
   `accept_note`; do not write the model's answer and do not mention any system.
3. `needles` are 2–6 lowercase terms used only to *locate* candidate answer
   sentences. Use content words, identifiers and exact numbers that a correct
   answer would almost certainly contain (e.g. `["latest","next","tag"]`,
   `["4000","maxdiffchars"]`). Do not put negations or generic glue words there.
4. **Only what the user asked.** Do not add facts that answer questions the user
   did not ask, even if the README states them. A fact must correspond to an
   explicit sub-question, or (discovery) to an explicit necessary condition.
5. **Facts must be answerable from the frozen README.** No outside knowledge,
   no inference from a different repository. If a sub-question is asked but the
   README does not answer it, use `unknowns` (see below) instead of a fact.
6. Allow semantic paraphrase in `accept_note` (synonyms, camelCase vs spaced,
   "does not" vs "never"), but require exact identifiers/keys/commands/numbers
   when the question asks for them. State the wrong answers that must fail.
7. Prefer 1–3 facts per question. Only a genuinely multi-part question gets 4.
   A single-requirement discovery question legitimately has exactly 1 fact.

### documentation_qa (71 questions)

- The user asks about one named plugin/package. `object_scope=identified` means
  one frozen repo; `ambiguous` means several same-named repos exist and any of
  the `matched=` repos is a legitimate object. Put the qrels `relevant=` repos
  in `gold_repos` and `acceptable_repos`; when `ambiguous`, also include the
  `matched=` repos that share the same package name in `acceptable_repos`.
- Break the question into its **actual sub-questions** and make one fact per
  sub-question. Example: "Do I need X globally, and should I use latest or
  next?" -> F1 = install-prerequisite question, F2 = tag question.
- Each fact is anchored to one repo (`repo`) with 1–2 supporting quotes from
  that repo. Prefer the annotated evidence quotes; if the annotated quote does
  not cover the sub-question, search the repo's chunks (`--grep`) and use the
  exact text.
- Sub-types matter: installation (prerequisite, command, tag/channel),
  configuration (key names, defaults, where the file is), commands (exact
  syntax and what each subcommand reports), capabilities (what it does and for
  which platform), limitations (limits, unsupported cases), usage (workflow
  steps), troubleshooting (the fix and its cause), options (choices/defaults).
  Judge commands, keys, limits and reasons separately when the question asks
  for them separately.
- If part of the question is not documented, add an `unknown` with
  `expected: "doc_gap"` and a note naming the missing piece, e.g.
  `{"unknown_id":"U1","asks":"whether a proxy is supported","expected":"doc_gap","note":"no passage in the frozen README mentions a proxy"}`.
  Do not invent a fact for it. Only add an unknown when the question genuinely
  asks that piece (not for every imaginable gap).

### plugin_discovery (93 questions)

- The user describes a need and wants a plugin recommendation. There is no
  single required answer: qrels lists several acceptable candidates. Therefore:
  - **F1 (kind `recommendation`, repo `any_acceptable`)** — the answer must name
    at least one acceptable candidate and state, attributed to it, the core
    capability the user asked for. Provide 2–4 support quotes from acceptable
    candidates (each quote from its own repo/chunk). `needles` = the capability
    words. `accept_note` = "names one of <acceptable repos> and says it does X";
    explicitly say that naming without the capability, or recommending a plugin
    that does something else, fails.
  - **Condition facts (kind `condition`)** — only for explicit necessary
    conditions in the question that the evidence documents and that a
    recommendation must satisfy (platform, auth/token, offline/no-API-key,
    rate limit, specific format/path, etc.). `repo` = the candidate repo whose
    passage states it (usually the seed). Do not duplicate the capability from
    F1.
  - Maximum 3 facts. A broad "find me a plugin that does X" question with no
    hard side conditions gets F1 only.
- `discovery.conditions` lists the necessary conditions in short form.
- `discovery.acceptable_candidates` lists every repo from `relevant=` and
  `partial=` (label accordingly) that genuinely satisfies the core need, each
  with a chunk_id + verbatim quote + `satisfies`. Include `unlisted` candidates
  only if you are confident from the frozen README evidence shown in the
  digest; otherwise omit them.
- `candidate_verification` must say concretely how an unlisted candidate would
  be accepted: which passage content must be present in the passage actually
  sent to the model, and that the repo name/label alone is not enough. This is
  the pre-declared rule the adjudicator will apply.
- If the question is really a "does plugin P do X?" question (a named plugin,
  yes/no), treat it like docQA: facts about what P does, and an acceptable
  candidate list containing P.

## Verification loop (mandatory)

After writing the batch file, run:

```powershell
& $py -X utf8 scripts/phase4_test_en_support.py --one --validate results/phase4_test_en/rubric_drafts/batch_<NN>.json
```

Fix every `errors` entry: the validator checks that every quote is a literal
substring of its frozen chunk, that `support.repo` matches the chunk's repo,
that every question in the batch is present exactly once with the verbatim
question text, and that required fields exist. Warnings about empty needles
must also be fixed. Repeat until `"ok": true`.

Then return: the batch number, question count, fact count, per-question fact
counts, and any question where you were unsure about the intended answer (with
one line why). Do not return the whole rubric in the reply — it is in the file.
