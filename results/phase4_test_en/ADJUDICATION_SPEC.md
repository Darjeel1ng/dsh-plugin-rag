# Phase 4 test — semantic adjudication spec (per-fact review)

You are grading answers produced by a README question-answering system on the
frozen English test split. For every rubric fact you decide two things and cite
your evidence verbatim:

1. **expressed** — does the answer state the required fact, correctly?
2. **citation_supports** — does the numbered passage that the answer cites at
   that statement actually state/support it?

Everything else (whether the gold passage reached the prompt, the retrieval
rank, the error label, the verdict) is computed mechanically by the merge
script. Do not try to fill those in.

## Inputs

- One packet per question: `results/phase4_test_en/review_packets/<query_id>.md`.
  It contains the question, the full answer, the passages that were sent to the
  model (numbered `[n]`, full text for the ones that matter), the facts to
  adjudicate with their gold support quote and acceptance rule, the unknown
  conditions, and automatic flags (invalid citation numbers, cross-repository
  attribution, identifiers not found in the cited passage).
- Your batch file lists your question ids (12 questions per batch).
- Read the packet with the `read` tool. If a passage appears truncated in the
  packet, you can print the full chunk text with:
  `& $py -X utf8 scripts/phase4_test_en_support.py --chunk <chunk_id>`
  where `$py = "C:\Users\Darjeel1ng\AppData\Local\Programs\Python\Python312\python.exe"`,
  working directory `dsh-readme-rag`.

## Output

Write `results/phase4_test_en/adjudication_drafts/batch_<NN>.json` as a JSON
array, one object per question in your batch:

```json
{
  "query_id": "...",
  "facts": [
    {
      "fact_id": "F1",
      "expressed": true,
      "answer_sentence": "<one verbatim answer unit: a sentence, bullet or table row>",
      "citation_supports": true,
      "cited_numbers": [2, 5],
      "cited_excerpt": "<verbatim excerpt of the cited passage that supports the fact>",
      "candidate_repo": "owner/repo",        // only for kind=recommendation, else omit or null
      "truncation_suspect": false,
      "reason": "one sentence: why this is expressed / supported, or why not"
    }
  ],
  "unknowns": [
    {"unknown_id": "U1", "observed": "doc_gap|claim_support|claim_absence|not_answered",
     "answer_sentence": "<verbatim unit, or empty>", "reason": "..."}
  ],
  "extra_claims": [
    {"type": "wrong_command|wrong_capability|cross_repo_attribution|unsupported_assertion",
     "sentence": "<verbatim answer unit>", "reason": "..."}
  ]
}
```

`extra_claims` is for *additional* wrong content beyond the facts: a wrong
install command, a capability the plugin does not have, one repository's
behaviour attributed to another, or a confident claim no sent passage supports.
Keep it short; an empty array is normal.

## Rules

### expressed

- Judge only the **visible** answer. If the answer was truncated at 280 tokens,
  grade what is there; do not speculate about what would have followed.
- The packet's "gold support actually in the prompt" line is **context, not a
  criterion**. A fact is missed when the answer does not state it even if the
  gold passage was sent; conversely an answer can be correct from a different
  passage that was sent, and that other passage may then support the citation.
- Semantic paraphrase counts: `never approves` = `cannot approve`, `alwaysVisible`
  = `always-visible`, `line totals` can answer a per-file `+N/−M` question.
- Exact identifiers matter when the question asks for them: a config key, a
  command, a version, a number, a default. `maxLogEntries: 2000` is not
  `maxLogEntries: 4000`; `latest` is not `next`; `nine` is not `ten`.
- The acceptance rule (`accept_note`) in the packet is the contract. It names
  what counts and what does not. Apply it literally, not more generously.
- For `kind=recommendation` (discovery): expressed means the answer **names one
  of the acceptable repositories** and attributes the requested capability to
  it. Put that repository in `candidate_repo`. Naming a repo without the
  capability, or describing a plugin that does something else, is not
  expressed. Use the accepted `owner/repo` spelling from the packet.
  When the accept_note names one or more specific repositories but the packet
  lists several acceptable ones, the named repositories are examples of the
  capability: any acceptable repository that the answer attributes the described
  capability to counts, and any acceptable repository that does not have the
  capability does not.
- If the answer states a *different* fact in the same area but not the required
  one (e.g. gives the default but not the key name), it is not expressed.
- If the answer contradicts the required fact, it is not expressed (and the
  contradiction usually belongs in `extra_claims` as `wrong_capability` or
  `wrong_command`).

### citation_supports

- True only when the passage **actually cited at that statement** states or
  directly entails the fact. The cited number(s) are the ones in the same
  answer unit; if the unit has no number, look at the number immediately after
  it in the same sentence/bullet.
- `cited_excerpt` must be copied verbatim from that cited passage's text (a
  short span, 10–300 characters). The merge script re-checks that the excerpt is
  literally present in the cited passage; an excerpt that is not found
  downgrades the judgement. Never write a paraphrase there.
- A correct fact with a wrong citation is `expressed=true,
  citation_supports=false` (`citation_not_supporting`).
- A correct repository with a passage that does not contain the fact is
  `citation_supports=false`, even if another passage in the list would support
  it. The question is whether *the reference the answer gave* supports it.
- For `kind=recommendation`, the cited passage must belong to the same
  repository that was named (`candidate_repo`).
- If the answer gives the fact with no citation at all, `citation_supports=false`.

### unknown conditions

`observed` is one of:

- `doc_gap` — the answer says the documentation/passages do not state it, and
  makes no positive or negative capability claim about it (this is the expected
  behaviour);
- `claim_support` — the answer asserts the plugin supports it;
- `claim_absence` — the answer asserts the plugin does not support it (an
  unsupported denial);
- `not_answered` — the answer neither states the gap nor addresses the point.

Put the verbatim answer unit in `answer_sentence` when there is one.

### truncation

Set `truncation_suspect=true` only when the answer was truncated at 280 tokens
**and** the visible text visibly stops mid-thought in a way that plausibly cut
the fact (ends mid-sentence, mid-list, or a heading with no body). Do not use it
as a excuse for a missing fact that the answer simply never addressed.

## Verify your file (mandatory)

```powershell
& $py -X utf8 scripts/build_adjudication.py --draft-validate results/phase4_test_en/adjudication_drafts/batch_<NN>.json
```

Fix every `errors` entry. Warnings should be fixed too (missing reason,
citation_supports without cited_numbers). Iterate until `"ok": true`.

## Return

Batch number, questions reviewed, facts reviewed, count expressed, count
citation_supports, unknown decisions, extra claims, validator `ok`, and a short
list of the hardest calls with one line each. Do not paste the whole file.
