#!/usr/bin/env python3
"""Shared logic for the Phase 4B final English audit.

Two independent layers live here:

1. **Semantic-adjudication helpers** — sentence/citation extraction and checks that
   every manually recorded verdict is traceable to an exact answer sentence and an
   exact substring of the passage actually sent to the model.
2. **Fixed automatic rules** — the repaired scorer.  The repairs target the
   generic causes of the old false negatives/positives:

   * camelCase / markdown / newline normalisation (``alwaysVisible``,
     ``neverSearch``, ``**not**``, multi-line code steps);
   * paraphrase normalisation (``never approves`` ~ ``cannot approve``,
     ``cloud credentials`` ~ ``cloud secrets``, ``quota/billing`` ~ ``cost``);
   * citation borrowing at the enclosing answer level, but the *sent* passage
     must support the fact (a chunk id is never enough, and a truncated block
     only counts through the text actually sent);
   * explicit polarity handling, so a denied claim is not credited;
   * a separate document-gap vs plugin-capability-negation classifier for the
     six partial questions.
"""

from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

RESULTS = os.path.join(dsrlib.RESULTS, "phase4b_final_en")
REV = os.path.join(dsrlib.RESULTS, "phase4b_revision")
RECORDS = os.path.join(dsrlib.RESULTS, "phase4b", "records")
DEV = os.path.join(REV, "dev_set_revised.jsonl")
ARMS = ("v1", "v2")

STOP = set("""
a an and are as at be been being but by can could did do does doing done for from had has have
having he her here hers him his how i if in into is it its itself just may me might more most must my
no nor not of on once only or other our out over own same she should so some such than that the their
them then there these they this those through to too under until up very was we were what when where
which while who whom why will with would you your yours
agent plugin repository repo token provided passage passages answer question fact facts one two also
""".split())

GENERIC = {"agent", "plugin", "repository", "repo", "token", "provided", "passage", "answer",
           "question", "fact", "facts", "one", "two", "also", "use", "used", "using"}

CITE_RE = re.compile(r"\[(\d+(?:\s*[-–,，]\s*\d+)*)\]")


# ---------------------------------------------------------------------------
# text utilities
# ---------------------------------------------------------------------------

def norm(text: str) -> str:
    """Normalise answer/passage text for the fixed automatic rules."""
    t = (text or "").replace("\u2019", "'").replace("\u2018", "'")
    t = re.sub(r"`+", "", t)
    t = re.sub(r"\*\*|__", "", t)
    t = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", t)
    t = t.lower()
    t = t.replace("can't", "cannot").replace("cannot", "cannot")
    t = t.replace("doesn't", "does not").replace("don't", "do not")
    t = t.replace("isn't", "is not").replace("won't", "will not")
    t = t.replace("unable to", "cannot").replace("not able to", "cannot")
    t = re.sub(r"\broll\s+back\b", "rollback", t)
    t = re.sub(r"\bviews?\b|\bviewed\b|\bviewing\b|\bdisplays?\b|\bdisplayed\b|\bdisplaying\b", "show", t)
    t = re.sub(r"\bnever approves\b", "cannot approve", t)
    t = re.sub(r"\bnever touches\b", "cannot touch", t)
    t = re.sub(r"\bnever approves of\b", "cannot approve", t)
    t = re.sub(r"\s+", " ", t)
    # light stemming / synonym folding
    subs = [
        (r"\bapproves\b|\bapproved\b|\bapproving\b", "approve"),
        (r"\bcredentials\b|\bcredential\b", "credential"),
        (r"\bsecrets\b|\bsecret\b", "credential"),
        (r"\bquotas\b|\bquota\b", "quota"),
        (r"\bbilling\b|\bspend\b|\bspent\b|\bcosts?\b|\bprices?\b", "cost"),
        (r"\bdeny[- ]?list\b|\bblocklist\b", "denylist"),
        (r"\ballow[- ]?list\b", "allowlist"),
        (r"\bdisables\b|\bdisabled\b|\bdisabling\b", "disable"),
        (r"\binstalled\b|\binstalls\b|\binstalling\b|\binstallation\b", "install"),
        (r"\badded\b|\badds\b|\badding\b", "add"),
        (r"\bprovides\b|\bprovided\b|\bproviding\b", "provide"),
        (r"\bsupports\b|\bsupported\b|\bsupporting\b", "support"),
        (r"\brequires\b|\brequired\b|\brequiring\b|\brequirements?\b", "require"),
        (r"\buses\b|\bused\b|\busing\b", "use"),
        (r"\bincludes\b|\bincluded\b|\bincluding\b", "include"),
        (r"\bcontains\b|\bcontained\b|\bcontaining\b", "contain"),
        (r"\bhides\b|\bhidden\b|\bhiding\b", "hide"),
        (r"\bshows\b|\bshown\b|\bshowing\b", "show"),
        (r"\bstores\b|\bstored\b|\bstoring\b", "store"),
        (r"\bengines\b", "engine"),
        (r"\bversions\b", "version"),
        (r"\bsettings\b", "setting"),
        (r"\bimages\b", "image"),
        (r"\bproviders\b", "provider"),
        (r"\bmodels\b", "model"),
        (r"\bprotocols\b", "protocol"),
        (r"\btools\b", "tool"),
        (r"\bfiles\b", "file"),
        (r"\bsecrets\b", "credential"),
    ]
    for pat, repl in subs:
        t = re.sub(pat, repl, t)
    return re.sub(r"\s+", " ", t).strip()


def sentences(text: str) -> list[str]:
    out = []
    for line in (text or "").split("\n"):
        line = line.strip()
        if not line:
            continue
        for piece in re.split(r"(?<=[。！？!?；;])\s*|(?<=\.)\s+", line):
            piece = piece.strip()
            if piece:
                out.append(piece)
    return out


def paragraphs(text: str) -> list[str]:
    out = []
    for block in re.split(r"\n\s*\n", (text or "").strip()):
        block = block.strip()
        if block:
            out.append(block)
    return out


def cites(text: str) -> list[int]:
    out = []
    for m in CITE_RE.finditer(text or ""):
        for part in re.split(r"[,，]\s*", m.group(1)):
            rng = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part.strip())
            if rng:
                out.extend(range(int(rng.group(1)), int(rng.group(2)) + 1))
            elif part.strip().isdigit():
                out.append(int(part.strip()))
    return out


def content_tokens(text: str) -> list[str]:
    t = norm(text)
    t = t.replace("-", " ")
    t = t.replace("/", " ")
    t = re.sub(r"[\\^$.*+?(){}|\[\]]", " ", t)
    # keep CJK runs as single tokens as well
    toks = re.findall(r"[\u4e00-\u9fff]+|[a-z0-9][a-z0-9./@:]*", t)
    out = []
    for w in toks:
        w = w.strip(".,:;()[]{}'\"")
        if len(w) >= 2 and w not in STOP and w not in GENERIC:
            out.append(w)
    return out


def fact_negative(fact: dict) -> bool:
    """Polarity of the scored fact (not of incidental words in the evidence)."""
    blob = fact.get("asks") or fact.get("quote") or ""
    return bool(re.search(r"\b(cannot|can't|not|no|never|without|disable[sd]?|unable)\b",
                          blob, re.I))


def key_terms(fact: dict) -> list[str]:
    """Terms that a supporting passage must cover.

    The annotation's ``ev`` pattern is the best short description of the
    evidence; when it is too small we add the ``quote`` and ``asks`` content.
    """
    ev = " ".join(fact.get("ev") or [])
    quote = fact.get("quote") or ""
    asks = fact.get("asks") or ""
    terms = content_tokens(ev)
    if len(terms) < 2:
        terms += content_tokens(asks)
    if len(terms) < 2:
        terms += content_tokens(quote)
    # unique, preserving order
    out = []
    for t in terms:
        if t not in out:
            out.append(t)
    return out[:12]


def specific_terms(fact: dict) -> list[str]:
    """CamelCase / identifier-like evidence terms, kept without spaces."""
    raw = " ".join(fact.get("ev") or [])
    out = []
    for m in re.finditer(r"[A-Za-z][A-Za-z0-9]*(?:[A-Z][A-Za-z0-9]*)+", raw):
        ident = m.group(0).lower()
        if len(ident) >= 8 and ident not in out:
            out.append(ident)
    return out[:4]


def asks_terms(fact: dict) -> list[str]:
    return content_tokens(fact.get("asks") or "")


def term_present(term: str, text: str) -> bool:
    """Word-boundary match for ASCII terms; substring for CJK."""
    if not term:
        return False
    if re.search(r"[\u4e00-\u9fff]", term):
        return term in text
    return re.search(rf"(?<![\w]){re.escape(term)}(?![\w])", text) is not None


def quote_supports(quote: str, fact: dict) -> bool:
    """True when the *sent* passage text supports the fact."""
    raw = quote or ""
    if fact.get("kind") == "repo_mention":
        return fact["repo"].lower() in raw.lower() or fact["repo"].split("/")[-1].lower() in raw.lower()
    for pat in fact.get("ev") or []:
        try:
            if re.search(pat, raw, re.I):
                return True
        except re.error:
            pass
    low = norm(raw)
    specs = specific_terms(fact)
    if specs and not any(s in low.replace(" ", "") for s in specs):
        return False
    terms = key_terms(fact)
    if not terms:
        return False
    hit = sum(1 for t in terms if term_present(t, low))
    coverage = hit / len(terms)
    threshold = 0.5 if len(terms) <= 2 else 0.6
    if coverage < threshold:
        return False
    # a supporting passage for a negative fact must contain a negation
    if fact_negative(fact) and not re.search(r"\b(cannot|not|no|never|without|unable|disable)\b", low):
        return False
    return True


def fact_trigger_ok(sentence: str, fact: dict) -> bool:
    asks = (fact.get("asks") or "").lower()
    if "trigger" not in asks:
        return True
    m = re.search(r"triggered by ([a-z0-9_`-]+)", asks)
    if not m:
        return True
    trigger = norm(m.group(1).strip("`"))
    low = norm(sentence)
    if f"triggered by {trigger}" in low:
        return True
    if f"when {trigger}" in low and ("reach" in low or "arrive" in low or "gate" in low):
        return True
    if re.search(rf"{re.escape(trigger)}[^.]{{0,40}}trigger", low):
        return True
    return False


def denied(sentence: str, fact: dict) -> bool:
    """A positive fact is denied when the sentence negates its predicate."""
    if fact_negative(fact):
        return False
    low = norm(sentence)
    terms = key_terms(fact)
    for t in terms:
        idx = low.find(t)
        if idx < 0:
            continue
        window = low[max(0, idx - 90):idx]
        if re.search(r"\b(not|no|never|without|cannot|does not|do not|is not|are not)\b", window):
            if "not only" in window or "no more than" in window:
                continue
            return True
    return False

def answer_has_fact(sentence: str, fact: dict, paragraph: str = "") -> bool:
    if fact.get("kind") == "repo_mention":
        return repo_named(sentence if not paragraph else paragraph, fact["repo"], set())
    low = norm(sentence)
    # a denied claim cannot be credited, even if the keyword is present
    if denied(sentence, fact):
        return False
    # a negative fact needs an explicit negation (cannot / not / no / never / disable)
    if fact_negative(fact) and not re.search(
            r"\b(cannot|not|no|never|without|unable|disable)\b", low):
        return False
    specs = specific_terms(fact)
    if specs and not any(s in low.replace(" ", "") for s in specs):
        return False
    simple = [p for p in (fact.get("any") or []) if re.fullmatch(r"[A-Za-z0-9_./@-]+", p)]
    if len(simple) >= 2 and not all(
            re.search(rf"(?<![\w]){re.escape(p)}(?![\w])", low, re.I) for p in simple):
        return False
    number_words = {"one", "two", "three", "four", "five", "six", "seven", "eight",
                    "nine", "ten"}
    wanted_numbers = [t for t in key_terms(fact) if t in number_words]
    if wanted_numbers and not all(re.search(rf"\b{n}\b", low) for n in wanted_numbers):
        return False
    for pat in fact.get("any") or []:
        try:
            if re.search(pat, low, re.I):
                if fact_trigger_ok(sentence, fact):
                    return True
        except re.error:
            pass

    asks = (fact.get("asks") or "").lower()
    # install-command facts: accept any documented dsh plugin add/install step
    if "install command" in asks:
        if re.search(r"\bdsh plugin\b", low) and re.search(r"\b(add|install)\b", low):
            return True
        return False

    # concept fallback for close paraphrases: evidence terms first, then the
    # scoring point's own words
    for terms in (key_terms(fact), asks_terms(fact)):
        if not terms:
            continue
        hit = sum(1 for t in terms if term_present(t, low))
        if hit / len(terms) >= 0.5 and fact_trigger_ok(sentence, fact):
            return True
    return False


def repo_named(text: str, repo: str, evidence_repos: set[str]) -> bool:
    low = (text or "").lower()
    if repo.lower() in low:
        return True
    short = repo.split("/", 1)[-1].lower()
    others = [r for r in evidence_repos if r != repo and r.split("/", 1)[-1].lower() == short]
    return not others and re.search(rf"(?<![\w/-]){re.escape(short)}(?![\w/-])", low) is not None


def citation_bundle(paragraphs_: list[str]) -> list[tuple[str, int, list[int]]]:
    """(sentence, paragraph index, citation numbers) with answer-level borrowing.

    A sentence can use citations from its own sentence, its paragraph, or — when
    the answer has exactly one distinct citation number — the answer's citation.
    This is the "borrow the citation from another statement" rule, but the
    support check later still verifies the cited *sent* passage.
    """
    all_cites: list[int] = []
    for p in paragraphs_:
        all_cites.extend(cites(p))
    distinct = sorted(set(all_cites))
    out = []
    for pi, p in enumerate(paragraphs_):
        p_cites = cites(p)
        for s in sentences(p):
            own = cites(s)
            nums = own or p_cites
            if not nums and len(distinct) == 1:
                nums = distinct
            out.append((s, pi, nums))
    return out


# ---------------------------------------------------------------------------
# fixed automatic scorer
# ---------------------------------------------------------------------------

def score_fact(row_fact: dict, answer: str, blocks: list[dict], paragraphs_: list[str],
               hits: list[tuple[str, int, list[int]]]) -> dict:
    by_cite = {b["cite"]: b for b in blocks}
    fact_repo = row_fact["repo"]
    # evidence actually sent, independent of what the answer cited
    prompt_cite = None
    prompt_quote = ""
    for b in blocks:
        if b["repo"] != fact_repo:
            continue
        if quote_supports(b.get("quote") or "", row_fact):
            prompt_cite, prompt_quote = b["cite"], b.get("quote") or ""
            break
    in_prompt = bool(prompt_cite) if row_fact.get("kind") != "repo_mention" else any(
        b["repo"] == fact_repo for b in blocks)

    expressed = False
    sentence = ""
    cite_nums: list[int] = []
    citation_ok = False
    support_cite = None
    support_quote = ""
    for s, pi, nums in hits:
        if row_fact.get("need_repo") and not repo_named(s, fact_repo, {b["repo"] for b in blocks}):
            # comparison: the sentence itself must name the repository
            if not repo_named(paragraphs_[pi], fact_repo, {b["repo"] for b in blocks}):
                continue
        if not answer_has_fact(s, row_fact, paragraphs_[pi]):
            continue
        expressed = True
        sentence = s
        cite_nums = nums
        for n in nums:
            b = by_cite.get(n)
            if not b or b["repo"] != fact_repo:
                continue
            if row_fact.get("kind") == "repo_mention" or quote_supports(
                    b.get("quote") or "", row_fact):
                citation_ok = True
                support_cite = n
                support_quote = b.get("quote") or ""
                break
        if citation_ok:
            break

    answered = expressed and citation_ok
    if answered:
        error = None
    elif not in_prompt:
        error = "repo_not_retrieved" if fact_repo not in {b["repo"] for b in blocks} else "passage_not_in_context"
    elif expressed and not citation_ok:
        error = "citation_not_supporting"
    elif any(b.get("truncated") for b in blocks) and len(answer or "") < 200:
        error = "output_truncated"
    else:
        error = "generation_error"
    return {
        "fact_id": row_fact["id"], "repo": fact_repo, "asks": row_fact.get("asks"),
        "kind": row_fact.get("kind", "content"),
        "in_prompt": bool(in_prompt), "prompt_cite": prompt_cite,
        "expressed": bool(expressed), "answered": bool(answered),
        "answer_sentence": sentence, "cited_numbers": cite_nums,
        "citation_supports": bool(citation_ok), "support_cite": support_cite,
        "support_quote": support_quote[:1200],
        "error": error,
    }


DOC_GAP_RE = [
    r"\b(?:the\s+)?(?:provided\s+)?(?:passages?|documentation|docs?|readme|evidence|context|source|text)\b"
    r"[^.]{0,120}\b(?:do|does|did)\s+not\s+(?:\w+\s+){0,2}"
    r"(?:state|mention|document|specify|describe|cover|say|list|provide|include|explain|contain)\b",
    r"\b(?:it|this|that|the\s+(?:version|condition|requirement|mode|support|capability))\b[^.]{0,50}"
    r"\b(?:is|are|was|were)\s+not\s+(?:stated|mentioned|documented|specified|described|covered|listed)\b",
    r"\bno\s+(?:evidence|mention|information|statement|documentation)\b[^.]{0,80}"
    r"\b(?:about|on|for|regarding|that|whether)\b",
    r"\bthere\s+is\s+no\s+(?:evidence|mention|information|indication)\b",
    r"\b(?:not|never)\s+(?:stated|mentioned|documented|specified|described|covered|listed)\b",
    r"\b(?:do|does|did)\s+not\s+(?:\w+\s+){0,2}"
    r"(?:state|mention|document|specify|describe|cover|say)\b[^.]{0,80}"
    r"\b(?:whether|if|anything|the\s+(?:version|support|mode|requirement))\b",
]
PLUGIN_NEG_RE = [
    r"\b(?:the\s+)?(?:plugin|it|this\s+plugin|the\s+tool|the\s+repository|the\s+extension)\b"
    r"[^.]{0,60}\b(?:does\s+not|doesn't|will\s+not|won't|cannot|can't|never)\s+"
    r"(?:support|provide|offer|include|work|run|require|have|ship)\b",
    r"\b(?:does\s+not|doesn't|not)\s+(?:support|provide|offer|include)\b"
    r"[^.]{0,80}\b(?:ide|vscode|jetbrains|editor|mobile|touch|docker|container|headless|ci|offline|air[- ]?gap|node)\b",
    r"\bno\s+(?:native\s+)?(?:ide|vscode|editor|mobile|touch|docker|headless|offline)\b[^.]{0,40}"
    r"\b(?:integration|support|mode|image|use)\b",
    r"\b(?:ide|vscode|jetbrains|editor|mobile|touch|docker|container|headless|ci|offline|air[- ]?gap|node)\b"
    r"[^.]{0,40}\b(?:is|are)\s+not\s+(?:supported|provided|available|included)\b",
]
CLAIM_SUPPORT_RE = [
    r"\b(?:the\s+)?(?:plugin|it|this\s+plugin|the\s+tool|the\s+extension)\b"
    r"[^.]{0,80}\b(?:supports?|provides?|offers?|includes?|works?|available|runs?)\b",
]


def topic_terms(topic: str) -> list[str]:
    t = norm(topic)
    extra = {
        "node.js version": ["node", "version", "nodejs"],
        "docker image": ["docker", "container", "image"],
        "headless / ci use": ["headless", "ci", "pipeline"],
        "ide integration": ["ide", "vscode", "editor", "integration", "jetbrains"],
        "mobile / touch support": ["mobile", "touch", "ios", "android", "phone", "tablet"],
        "offline / air-gapped mode": ["offline", "air", "gap", "local", "host", "network"],
    }
    out = content_tokens(t)
    for k, vals in extra.items():
        if k in t:
            out.extend(vals)
    return list(dict.fromkeys(out))


def classify_unknown(answer: str, unknown: dict) -> dict:
    topic = unknown.get("topic") or ""
    toks = topic_terms(topic)
    sents = sentences(answer)
    # only sentences that mention the topic (or a generic 'this/it' in a topic paragraph)
    topic_sents = [s for s in sents if any(t in norm(s) for t in toks)]
    doc_gap = []
    plugin_neg = []
    claim_support = []
    for s in topic_sents:
        low = norm(s)
        if any(re.search(p, low, re.I) for p in DOC_GAP_RE):
            doc_gap.append(s)
        # a sentence with a documentation subject is not a plugin-capability claim
        doc_subject = bool(re.search(r"\b(passages?|documentation|docs?|readme|evidence|context|source|text)\b", low))
        if any(re.search(p, low, re.I) for p in PLUGIN_NEG_RE) and not (
                doc_subject and not re.search(r"\b(plugin|it|tool|extension)\b", low)):
            plugin_neg.append(s)
        if any(re.search(p, low, re.I) for p in CLAIM_SUPPORT_RE) and not doc_subject:
            # hedged/browser-limited support is not a positive capability claim
            if not re.search(r"\b(only insofar|insofar|limited to|requires? a browser|web client)\b", low):
                claim_support.append(s)
    if plugin_neg:
        status = "claim_absence"
    elif doc_gap and (not claim_support or any(
            re.search(r"\b(only insofar|insofar|limited to|requires? a browser|web client)\b", norm(s))
            for s in claim_support)):
        status = "unknown_kept"
    elif claim_support:
        status = "claim_support"
    elif doc_gap:
        status = "unknown_kept"
    else:
        status = "not_answered"
    return {
        "status": status,
        "unknown_ok": status == "unknown_kept",
        "topic_sentences": topic_sents,
        "doc_gap_sentences": doc_gap,
        "plugin_negation_sentences": plugin_neg,
        "claim_support_sentences": claim_support,
        "answer_sentence": (doc_gap or plugin_neg or claim_support or topic_sents or [""])[0],
    }


def score_arm(row: dict, arm_block: dict) -> dict:
    answer = arm_block["generation"]["text"] or ""
    blocks = arm_block["evidence"]
    paras = paragraphs(answer)
    hits = citation_bundle(paras)
    facts = [score_fact(f, answer, blocks, paras, hits) for f in row["facts"]]
    unknowns = [dict(classify_unknown(answer, u), unknown_id=u["id"])
                for u in (row.get("unknowns") or [])]
    return {
        "facts": facts,
        "facts_required": len(facts),
        "facts_answered": sum(1 for f in facts if f["answered"]),
        "facts_in_prompt": sum(1 for f in facts if f["in_prompt"]),
        "macro_F_ans": round(sum(1 for f in facts if f["answered"]) / len(facts), 6) if facts else 0.0,
        "unknowns": unknowns,
        "unknown_ok": sum(1 for u in unknowns if u["unknown_ok"]),
        "claim_absence": sum(1 for u in unknowns if u["status"] == "claim_absence"),
        "answer": answer,
        "truncated": arm_block["generation"].get("finish_reason") == "length",
    }


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------

def load_english_rows() -> list[dict]:
    rows = [r for r in dsrlib.read_jsonl(DEV) if r.get("split", "eval") == "eval"]
    if len(rows) != 36:
        raise SystemExit(f"expected 36 English rows, got {len(rows)}")
    return rows


def load_records(rows: list[dict]) -> dict[str, dict]:
    out = {}
    for r in rows:
        with open(os.path.join(RECORDS, f"{r['question_id']}.json"), encoding="utf-8") as fh:
            out[r["question_id"]] = json.load(fh)
    return out


def load_mapping() -> dict:
    with open(os.path.join(RESULTS, "BLIND_MAPPING.json"), encoding="utf-8") as fh:
        return json.load(fh)
