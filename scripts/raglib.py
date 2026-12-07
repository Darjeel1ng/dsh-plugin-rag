#!/usr/bin/env python3
"""Phase 4A RAG core: evidence assembly, prompt, citation parsing and checking.

The retrieval half is frozen (Phase 3D §11): ``HybridSearcher`` with
``rrf_k=10, w_bm25=1.5, w_dense=1.0, candidate depth 100, final depth 10`` and
≤3 evidence chunks per repository. Nothing here changes weights, depth or the
retrieval unit, and nothing here reads the test set.

What this module adds is the part Phase 3 did not have:

1. **Full text, by chunk id.** ``query_hybrid.py --json`` returns a 400-character
   preview; that is kept for previews only. Every candidate is re-read from the
   shared content store by ``chunk_id`` so the model sees the whole chunk.
2. **Selection under a token budget.** Candidates are offered in round-robin
   order across repositories (rank 1 chunk of every repo, then rank 2, ...), so a
   discovery question is not starved by the top repository's three chunks.
   Blocks are packed until the model's own tokenizer says the prompt would
   exceed the budget; nothing is silently truncated at the character level, and a
   chunk that does not fit is *dropped and recorded*, not half-sent.
3. **Numbering after selection.** ``[n]`` is assigned only once the final block
   list is fixed, so a number always points at text the model actually saw. The
   quote stored next to that number is the exact text that was sent, which is
   what makes the citation checkable.
4. **Programmatic checks.** Citation numbers are resolved back to sources; out
   of range numbers, uncited claims, cross-repository attribution and
   identifiers (config keys, commands, paths) that do not appear in the cited
   passage are all reported instead of being hidden in prose.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import citationlib  # noqa: E402
import dsrlib  # noqa: E402

SYSTEM_PROMPT = """You answer questions about DeepSeek Harness (DSH) plugins using ONLY the numbered README passages supplied by the user.

Rules:
1. Every factual claim (capability, requirement, configuration key, command, limit, default value) must carry the number(s) of the passage(s) that state it in square brackets, immediately after the claim: [2] or [2][5]. Do not collect all citations at the end of the answer.
2. Use only the passages. Do not use outside knowledge, and never invent configuration keys, commands, versions, URLs, repository names or file paths.
3. Always write the full owner/repo name (for example alice/dsh-foo) when you name a repository. Never attribute one repository's behaviour, install steps or configuration to another repository.
4. If the passages answer only part of the question, first answer the supported part with citations, then state which requirement the evidence does not cover, for example: "The current evidence does not state whether ...". Never guess to fill the gap, and never infer one property from a different one (for example, do not conclude that a plugin works headless because it "runs on the host" or "is a host plugin").
5. Only cite numbers that exist in the passage list. If no passage supports a claim, do not make the claim.
6. Answer in the same language as the question: a Chinese question gets a Chinese answer, an English question an English answer.
7. Be compact: no preamble, no restating of the question, no closing summary.
8. If the passages do not explicitly say that two repositories are the same project, treat them as different projects and compare them as alternatives. Never claim that two repositories are the same, a fork, a rename or a mirror, and never describe what the evidence "cannot" do — compare the repositories.
9. In a comparison, attribute every bullet to exactly one owner/repo. Use "both" only when a cited passage positively states the fact for each repository; otherwise write one bullet per repository.
10. Start with the answer itself, not with a statement about the evidence."""

CJK_RE = re.compile(r"[\u3400-\u9fff]")
CITE_RE = re.compile(r"[\[【]\s*(\d+(?:\s*[-–,，、]\s*\d+)*)\s*[\]】]")
REPO_RE = re.compile(r"(?<![\w./-])([A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*)")
IDENT_RE = re.compile(r"`([^`\n]{1,80})`")
CODEISH_RE = re.compile(r"(?<![A-Za-z0-9_`])(--?[A-Za-z][\w-]*|[A-Z][A-Z0-9_]{3,}|[A-Za-z][\w-]*_[A-Za-z0-9_]+|[A-Za-z0-9_.-]+\.(?:json|ya?ml|toml|md|ts|js|py|sh|env))")

STOPWORDS = set("""a an the and or but if then than that this these those is are was were be been being
of to in on at by for with from as into over under about after before between during without within
it its they them their we our you your i me my he she his her not no nor so such very can could may might
must shall should will would do does did done have has had having also more most other some any each
which who whom whose what when where why how all both few many much own same too s t just now only
use used using via per e g eg ie etc vs whether while because therefore however""".split())


# --------------------------------------------------------------- question

def question_language(question: str) -> str:
    """'zh' when the question is mostly Chinese, else 'en'."""
    cjk = len(CJK_RE.findall(question or ""))
    latin = len(re.findall(r"[A-Za-z]", question or ""))
    return "zh" if cjk and cjk * 3 >= latin else "en"


def language_instruction(question: str) -> str:
    lang = question_language(question)
    if lang == "zh":
        return ("The question is in Chinese. Write the whole answer in Chinese, "
                "keeping repository names, configuration keys and commands exactly as "
                "they appear in the passages. 请用中文回答。")
    return ("The question is in English. Write the whole answer in English, keeping "
            "repository names, configuration keys and commands exactly as they appear "
            "in the passages.")


# --------------------------------------------------------------- candidates

def focus_repos(question: str, repos: list[str]) -> set[str]:
    """Repositories the question names explicitly.

    A named repository gets its own chunks first; the rest of the budget then
    goes to one chunk per remaining repository. This is a *selection* rule, not
    a retrieval one: the ranking is untouched, only the order in which the
    frozen candidates are offered to the model changes.
    """
    q = (question or "").lower()
    named = {r for r in repos if r.lower() in q}
    if named:
        return named
    for repo in repos:
        short = repo.split("/", 1)[-1].lower()
        if len(short) >= 4 and re.search(
                rf"(?<![\w/-]){re.escape(short)}(?![\w/-])", q):
            named.add(repo)
    return named


def flatten_candidates(top_results: list[dict], question: str = "",
                       expand: bool = True) -> tuple[list[dict], set[str]]:
    """Order candidates: explicitly named repos first, then round-robin.

    Frozen evidence is ≤3 chunks per repository; Phase 3's own evaluation found
    that discovery questions are hurt by sibling repositories crowding out the
    target, so the default pass offers every repository's best chunk before any
    repository gets its second.

    When the question names repositories, those repositories own the evidence
    budget instead: a configuration question is answered by reading one README
    deeply, and a "compare A and B" question must not spend its context on
    siblings of A that happened to match the owner name in BM25. Returns the
    ordered candidates and the set of named repositories.
    """
    per_repo = []
    for ent in top_results:
        evs = ent.get("evidence") or []
        if evs:
            per_repo.append((ent["rank"], ent["repo"], evs))
    named = focus_repos(question, [r for _, r, _ in per_repo])

    out = []
    if named:
        if not expand:
            ordered = sorted([(r, repo, evs) for r, repo, evs in per_repo if repo in named],
                             key=lambda x: x[0])
            max_slots = max((len(e) for _, _, e in ordered), default=0)
            for slot in range(max_slots):
                for repo_rank, repo, evs in ordered:
                    if slot < len(evs):
                        ev = evs[slot]
                        out.append({"repo": repo, "repo_rank": repo_rank, "slot": slot + 1,
                                    "chunk_id": ev["chunk_id"],
                                    "found_by": ev.get("found_by"),
                                    "rank_by": ev.get("rank_by"), "focused": True,
                                    "origin": "retrieved"})
            return out, named

        import content_store

        retrieved = {}
        for repo_rank, repo, evs in per_repo:
            for ev in evs:
                retrieved[ev["chunk_id"]] = {"repo_rank": repo_rank, "ev": ev}
        queues: dict[str, list[dict]] = {}
        for repo in named:
            rank = next((r for r, name, _ in per_repo if name == repo), 99)
            queue = []
            for sec in content_store.repo_sections(repo):
                hit = retrieved.get(sec["chunk_id"])
                queue.append({
                    "repo": repo, "repo_rank": rank, "slot": sec["chunk_index"],
                    "chunk_id": sec["chunk_id"],
                    "found_by": (hit["ev"].get("found_by") if hit else []),
                    "rank_by": (hit["ev"].get("rank_by") if hit else {}),
                    "focused": True,
                    "origin": "retrieved" if hit else "expanded_readme",
                })
            queues[repo] = queue
        # Interleave the named repositories so a long README cannot starve the
        # other one when the question compares two of them.
        depth = max((len(q) for q in queues.values()), default=0)
        for i in range(depth):
            for repo in sorted(queues, key=lambda r: next(
                    (rank for rank, name, _ in per_repo if name == r), 99)):
                if i < len(queues[repo]):
                    out.append(queues[repo][i])
        return out, named

    max_slots = max((len(e) for _, _, e in per_repo), default=0)
    for slot in range(max_slots):
        for repo_rank, repo, evs in per_repo:
            if slot < len(evs):
                ev = evs[slot]
                out.append({"repo": repo, "repo_rank": repo_rank, "slot": slot + 1,
                            "chunk_id": ev["chunk_id"], "found_by": ev.get("found_by"),
                            "rank_by": ev.get("rank_by"), "focused": False,
                            "origin": "retrieved"})
    return out, named


def expand_named_repo(candidates: list[dict], named: set[str], con=None,
                      max_extra_per_repo: int = 12) -> list[dict]:
    """Append the rest of a *named* repository's chunks, in README order.

    The frozen retriever spends at most 3 evidence chunks per repository, which
    is right for discovery but cannot answer "what are the exact install
    commands" against a 33 K-character README: the table holding the answer is
    chunk 5, and only chunks 1-3 are ever retrieved. When the user names the
    repository, the rest of that same frozen README is appended here — retrieval
    ranking is untouched, nothing outside the named repository is added, and
    every appended chunk is marked ``origin: expanded_readme`` in the record.
    """
    if not named:
        return candidates
    import content_store

    own = con is None
    con = con or content_store.connect()
    try:
        have = {c["chunk_id"] for c in candidates}
        per_repo: dict[str, list[dict]] = {}
        for repo in named:
            rank = next((c["repo_rank"] for c in candidates if c["repo"] == repo), 99)
            queue = []
            for sec in content_store.repo_sections(repo, con):
                if len(queue) >= max_extra_per_repo:
                    break
                if sec["chunk_id"] in have:
                    continue
                have.add(sec["chunk_id"])
                queue.append({"repo": repo, "repo_rank": rank,
                              "slot": sec["chunk_index"],
                              "chunk_id": sec["chunk_id"], "found_by": [],
                              "rank_by": {}, "focused": True,
                              "origin": "expanded_readme"})
            per_repo[repo] = queue
        # Interleave the named repositories so one long README cannot starve the
        # other when the question compares them.
        out = list(candidates)
        depth = max((len(q) for q in per_repo.values()), default=0)
        for i in range(depth):
            for repo in sorted(per_repo, key=lambda r: next(
                    (c["repo_rank"] for c in candidates if c["repo"] == r), 99)):
                if i < len(per_repo[repo]):
                    out.append(per_repo[repo][i])
        return out
    finally:
        if own:
            con.close()


# ---------------------------------------------------- Phase 4B: section choice

# Section prior over the README's own headings. The lexicon is deliberately
# small and literal: it is a *prior*, not a classifier, and the lexical term is
# weighted against it so a matching heading never wins on its own.
_SECTION_PATTERNS = [
    (re.compile(r"\binstall|安装|部署|\bdeploy", re.I), 1.00),
    (re.compile(r"quick\s*start|getting started|快速开始|上手|开始使用", re.I), 0.95),
    (re.compile(r"\bsetup\b|\bbegin\b|初始化", re.I), 0.80),
    (re.compile(r"config|settings|configure|配置|设置", re.I), 1.00),
    (re.compile(r"requirement|prerequisite|dependenc|依赖|环境|前提", re.I), 0.75),
    (re.compile(r"\baccount|账号|账户|授权", re.I), 0.70),
    (re.compile(r"\busage|how to use|使用|用法", re.I), 0.60),
    (re.compile(r"\btool|接口|\bapi\b|命令", re.I), 0.45),
    (re.compile(r"troubleshoot|faq|故障|排查|常见问题", re.I), 0.40),
    (re.compile(r"security|安全|隐私|privacy", re.I), 0.40),
]

_WORD_RE = re.compile(r"[a-z0-9][a-z0-9_.\-/]{2,}")


def section_prior(heading_path: str | None) -> float:
    """0.1 for an unknown section, up to 1.0 for install/config sections."""
    if not heading_path:
        return 0.10
    best = 0.10
    for pattern, weight in _SECTION_PATTERNS:
        if pattern.search(heading_path):
            best = max(best, weight)
    return best


def query_terms(question: str) -> set[str]:
    """Latin/number terms from the question; empty for a pure-CJK question."""
    return set(_WORD_RE.findall((question or "").lower()))


def lexical_overlap(terms: set[str], text: str) -> float:
    if not terms:
        return 0.0
    low = (text or "").lower()
    return sum(1 for t in terms if t in low) / len(terms)


def term_weights(terms: set[str], corpus_texts: list[str]) -> dict[str, float]:
    """IDF-style weight per question term inside one repository.

    A term that appears in every chunk of the README (the package name, "dsh")
    carries almost no selection signal; a term that appears in exactly one chunk
    ("headless") is the strongest signal available without a model. Weights are
    ``1 / (1 + document frequency)`` so they stay bounded and comparable.
    """
    weights = {}
    lows = [t.lower() for t in corpus_texts]
    for term in terms:
        df = sum(1 for low in lows if term in low)
        weights[term] = 1.0 / (1.0 + df)
    return weights


def weighted_overlap(weights: dict[str, float], text: str) -> float:
    total = sum(weights.values())
    if total <= 0:
        return 0.0
    low = (text or "").lower()
    return sum(w for term, w in weights.items() if term in low) / total


def score_section(weights: dict[str, float], heading_path: str | None, text: str,
                  in_evidence: bool) -> dict:
    """The v2 ranking score for one chunk, with its parts kept for audit."""
    prior = section_prior(heading_path)
    lex = weighted_overlap(weights, (heading_path or "") + "\n" + (text or ""))
    code = 1.0 if "```" in (text or "") else 0.0
    # A passage that contains an actual `dsh plugin ...` invocation is what a
    # "how do I configure this" question is looking for; without this term the
    # exact-command chunk loses to neighbouring prose sections.
    command = 1.0 if re.search(r"dsh\s+plugin\b", text or "", re.I) else 0.0
    score = (1.10 * prior + 1.60 * lex + 0.35 * (1.0 if in_evidence else 0.0)
             + 0.10 * code + 0.25 * command)
    return {"score": round(score, 6), "section_prior": round(prior, 3),
            "lexical": round(lex, 3), "code_block": bool(code),
            "install_command": bool(command),
            "from_frozen_evidence": bool(in_evidence)}


def ordered_candidates_v2(top_results: list[dict], question: str, con=None,
                          max_chunks_per_repo: int = 40) -> tuple[list[dict], set[str]]:
    """Order candidates by *section relevance* instead of README position.

    Phase 4A offered each repository's chunks in the order the frozen retriever
    ranked them (unnamed repositories) or in README order (named ones). Both
    miss the same class of passage: a chunk far down the README that answers the
    question but is neither a top-3 retrieval hit nor an early chunk. This
    strategy keeps the frozen repository ranking untouched — same 10 repos — and
    only re-orders *within* each repository, using the question's own terms plus
    a heading prior for install/config/usage sections.

    Breadth is preserved: candidates are still interleaved round-robin across
    repositories, so each repository gets its best section before any repository
    gets its second.
    """
    import content_store

    own = con is None
    con = con or content_store.connect()
    try:
        per_repo = [(ent["rank"], ent["repo"], ent.get("evidence") or [])
                    for ent in top_results]
        named = focus_repos(question, [r for _, r, _ in per_repo])
        terms = query_terms(question)
        queues: dict[str, list[dict]] = {}
        ranks: dict[str, int] = {}
        for rank, repo, evs in per_repo:
            if named and repo not in named:
                continue
            ranks[repo] = rank
            ev_by_id = {e["chunk_id"]: e for e in evs}
            sections = content_store.repo_sections(repo, con)[:max_chunks_per_repo]
            rows = content_store.get_chunks([s["chunk_id"] for s in sections], con)
            usable = [(sec, rows.get(sec["chunk_id"])) for sec in sections
                      if rows.get(sec["chunk_id"])]
            weights = term_weights(terms, [f"{r['heading_path'] or ''}\n{r['text']}"
                                           for _, r in usable])
            scored = []
            for sec, row in usable:
                hit = ev_by_id.get(sec["chunk_id"])
                parts = score_section(weights, row["heading_path"], row["text"], hit is not None)
                scored.append({
                    "repo": repo, "repo_rank": rank, "slot": sec["chunk_index"],
                    "chunk_id": sec["chunk_id"],
                    "found_by": (hit.get("found_by") if hit else []),
                    "rank_by": (hit.get("rank_by") if hit else {}),
                    "focused": bool(named),
                    "origin": "retrieved" if hit else "expanded_readme",
                    "score_parts": parts,
                })
            scored.sort(key=lambda c: (-c["score_parts"]["score"], c["slot"]))
            queues[repo] = scored

        # Phase 1 — one best section per repository, so breadth is preserved.
        out = []
        for repo in sorted(queues, key=lambda r: ranks[r]):
            if queues[repo]:
                out.append(queues[repo][0])
        # Phase 2 — fill the rest of the budget globally by score. Discovery
        # questions cap a repository at the frozen 3-chunk evidence budget so one
        # README cannot take over; a question that names its repositories reads
        # them deeply instead.
        per_repo_cap = 8 if named else 3
        used = {repo: 1 for repo in queues if queues[repo]}
        rest = []
        for repo, queue in queues.items():
            for cand in queue[1:per_repo_cap]:
                rest.append(cand)
        rest.sort(key=lambda c: (-c["score_parts"]["score"], ranks[c["repo"]], c["slot"]))
        for cand in rest:
            if used.get(cand["repo"], 0) >= per_repo_cap:
                continue
            out.append(cand)
            used[cand["repo"]] = used.get(cand["repo"], 0) + 1
        return out, named
    finally:
        if own:
            con.close()


def load_candidate_text(candidates: list[dict], con=None) -> list[dict]:
    """Attach full chunk text, heading and citation to every candidate."""
    import content_store

    own = con is None
    con = con or content_store.connect()
    try:
        ids = [c["chunk_id"] for c in candidates]
        rows = content_store.get_chunks(ids, con)
        readmes: dict[str, str] = {}
        out = []
        for cand in candidates:
            row = rows.get(cand["chunk_id"])
            if not row:
                cand = dict(cand)
                cand["missing"] = "chunk_not_in_content_store"
                out.append(cand)
                continue
            repo = row["repo"]
            if repo not in readmes:
                readmes[repo] = (content_store.get_repo(repo, con) or {}).get("readme") or ""
            cit = citationlib.build_citation(repo, row["text"], row["heading_path"],
                                             readmes[repo])
            out.append({**cand, "repo": repo, "heading_path": row["heading_path"],
                        "text": row["text"], "token_count": row.get("token_count"),
                        "citation": cit, "missing": None})
        return out
    finally:
        if own:
            con.close()


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def truncate_to_tokens(text: str, max_tokens: int, tokenizer=None) -> tuple[str, bool]:
    """Cut a chunk at a paragraph boundary when it exceeds the per-chunk cap."""
    if max_tokens <= 0:
        return text, False
    count = tokenizer.count_text if tokenizer else _approx_tokens
    if count(text) <= max_tokens:
        return text, False
    paras = re.split(r"(\n{2,})", text)
    out, used = [], 0
    for piece in paras:
        n = count(piece)
        if used + n > max_tokens and out:
            break
        out.append(piece)
        used += n
    cut = "".join(out).rstrip()
    if not cut:
        # a single paragraph longer than the cap: hard character cut, marked
        chars = max(200, int(len(text) * max_tokens / max(1, count(text))))
        cut = text[:chars].rstrip()
    return cut + "\n…[passage truncated to fit the context budget]", True


def _approx_tokens(text: str) -> int:
    return max(1, len(text) // 3)


def assemble_evidence(top_results: list[dict], tokenizer, prompt_budget: int,
                      max_chunk_tokens: int = 900, max_blocks: int = 40,
                      max_blocks_named: int = 16,
                      con=None, extra_instructions: str = "", question: str = "",
                      expand_named: bool = True, strategy: str = "v1",
                      max_blocks_v2: int = 20) -> dict:
    """Pick the evidence blocks the model will actually see.

    Returns ``{"blocks": [...], "dropped": [...], "stats": {...}}``. ``blocks``
    is ordered and numbered; index *i* is citation ``[i+1]``.

    ``strategy`` selects which candidates are offered and in what order, and is
    the only thing the Phase 4B paired experiment changes:

    ``v1``  Phase 4A behaviour: unnamed repositories contribute only their
            frozen retrieval evidence, in retriever order; a named repository
            contributes all its chunks in README order.
    ``v2``  same repositories, but every repository's chunks are ranked by
            question-term overlap and a heading prior for install/config/usage
            sections (``ordered_candidates_v2``). Breadth is unchanged: the
            round-robin interleave is the same.

    named_hits_first uses v1 discovery ordering. For explicitly named repos,
    it offers the retrieved passages first and fills remaining space in README
    order, interleaving repositories in both passes.

    Everything downstream — dedupe, per-chunk token cap, prompt budget,
    numbering, prompt text, decode parameters — is shared, so a v1/v2 difference
    is attributable to the section choice alone.

    ``max_blocks`` governs discovery questions, where breadth matters and each
    extra repository costs a passage. ``max_blocks_named`` is larger because a
    question that names its repositories is answered by reading those READMEs,
    and the token budget still applies on top of both.
    """
    if strategy == "v2":
        candidates, named = ordered_candidates_v2(top_results, question, con=con)
    elif strategy in {"v1", "named_hits_first"}:
        candidates, named = flatten_candidates(top_results, question, expand=expand_named)
        if named and expand_named and strategy == "named_hits_first":
            # Keep round-robin coverage for comparisons, then spend spare
            # context on other sections of the explicitly named READMEs.
            hits, _ = flatten_candidates(top_results, question, expand=False)
            hit_ids = {item["chunk_id"] for item in hits}
            candidates = hits + [item for item in candidates if item["chunk_id"] not in hit_ids]
    else:
        raise ValueError(f"unknown evidence strategy {strategy!r}")
    candidates = load_candidate_text(candidates, con=con)
    if named:
        block_cap = max_blocks_named
    elif strategy == "v2":
        # v2 uses the context budget it was given: Phase 4A stopped at 12 blocks
        # while spending only ~3.4 K of a 7.2 K prompt. Both arms still share the
        # same *token* budget; this cap only lets v2 fill it.
        block_cap = max_blocks_v2
    else:
        block_cap = max_blocks

    seen_text: dict[str, str] = {}
    seen_chunk: dict[str, str] = {}
    unique, dropped = [], []
    for cand in candidates:
        cid = cand["chunk_id"]
        if cid in seen_chunk:
            dropped.append({"chunk_id": cid, "repo": cand["repo"], "reason": "duplicate_chunk"})
            continue
        seen_chunk[cid] = cid
        key = _norm(cand.get("text"))
        if key and key in seen_text:
            dropped.append({"chunk_id": cid, "repo": cand["repo"],
                            "reason": "duplicate_text", "same_as": seen_text[key]})
            continue
        if key:
            seen_text[key] = cid
        unique.append(cand)

    selected, overflow = [], []
    for cand in unique[:block_cap]:
        if not cand.get("text"):
            dropped.append({"chunk_id": cand["chunk_id"], "repo": cand["repo"],
                            "reason": "empty_text"})
            continue
        text, truncated = truncate_to_tokens(cand["text"], max_chunk_tokens, tokenizer)
        block = {"repo": cand["repo"], "chunk_id": cand["chunk_id"],
                 "heading_path": cand.get("heading_path"),
                 "repo_rank": cand["repo_rank"], "repo_slot": cand["slot"],
                 "focused": cand.get("focused", False),
                 "origin": cand.get("origin", "retrieved"),
                 "found_by": cand.get("found_by"), "rank_by": cand.get("rank_by"),
                 "sent_text": text, "full_chars": len(cand["text"]),
                 "sent_chars": len(text), "truncated": truncated,
                 "token_count": cand.get("token_count"),
                 "score_parts": cand.get("score_parts"),
                 "citation": cand.get("citation")}
        trial = selected + [block]
        if _prompt_tokens(question, trial, tokenizer, extra_instructions) > prompt_budget:
            overflow.append({"chunk_id": cand["chunk_id"], "repo": cand["repo"],
                             "reason": "context_budget"})
            # keep trying smaller items further down the list
            continue
        selected.append(block)

    for i, block in enumerate(selected, 1):
        block["cite"] = i
        block["text"] = render_block(block, i)

    stats = {
        "strategy": strategy,
        "candidates": len(candidates),
        "selection_policy": ("named_repositories" if named else "round_robin_repos"),
        "named_repositories": sorted(named),
        "expanded_from_readme": sum(1 for c in candidates if c.get("origin") == "expanded_readme"),
        "unique_after_dedupe": len(unique),
        "selected": len(selected),
        "selected_repos": len({b["repo"] for b in selected}),
        "dropped_duplicates": sum(1 for d in dropped if d["reason"].startswith("duplicate")),
        "dropped_budget": len(overflow),
        "truncated_blocks": sum(1 for b in selected if b["truncated"]),
        "focused_repos": sorted({b["repo"] for b in selected if b.get("focused")}),
        "sent_tokens": sum((tokenizer.count_text(b["sent_text"]) if tokenizer
                            else _approx_tokens(b["sent_text"])) for b in selected),
        "prompt_tokens": _prompt_tokens(question, selected, tokenizer, extra_instructions),
        "prompt_budget": prompt_budget,
        "block_cap": block_cap,
    }
    return {"blocks": selected, "dropped": dropped + overflow, "stats": stats}


def render_block(block: dict, cite: int) -> str:
    return (f"[{cite}] {block['repo']} — {block['heading_path'] or '(no heading)'}\n"
            f"{block['sent_text']}")


def _prompt_tokens(question: str, blocks: list[dict], tokenizer,
                   extra_instructions: str = "") -> int:
    if not blocks:
        return 0
    messages = build_messages(question, blocks, extra_instructions)
    return tokenizer.count_tokens(messages)


def build_messages(question: str, blocks: list[dict], extra_instructions: str = "") -> list[dict]:
    evidence = "\n\n".join(render_block(b, i) for i, b in enumerate(blocks, 1))
    user = (f"Reference passages:\n\n{evidence}\n\n"
            f"{language_instruction(question)}\n"
            f"{extra_instructions}"
            f"Question: {question}\n\n"
            f"Answer with inline [n] citations:")
    return [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user}]


# --------------------------------------------------------------- citations

def parse_citations(text: str) -> list[dict]:
    """Every ``[n]`` / ``[n, m]`` / ``[n-m]`` marker, in reading order."""
    out = []
    for m in CITE_RE.finditer(text or ""):
        raw = m.group(1)
        numbers = []
        for part in re.split(r"[,，、]\s*", raw):
            rng = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part.strip())
            if rng:
                lo, hi = int(rng.group(1)), int(rng.group(2))
                if lo <= hi and hi - lo <= 20:
                    numbers.extend(range(lo, hi + 1))
                else:
                    numbers.append(lo)
            elif part.strip().isdigit():
                numbers.append(int(part.strip()))
        out.append({"raw": m.group(0), "numbers": numbers,
                    "start": m.start(), "end": m.end()})
    return out


def _split_sentences(text: str) -> list[dict]:
    """Line- and sentence-aware split that keeps citation markers attached."""
    out = []
    for line in (text or "").split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith(("#", "|", ">", "---")):
            out.append({"text": line, "kind": "structural"})
            continue
        bullet = re.match(r"^([-*+]|\d+[.)])\s+", line)
        body = line[bullet.end():] if bullet else line
        for piece in re.split(r"(?<=[。！？!?；;])|(?<=\.)\s+(?=[A-Z0-9\u4e00-\u9fff`])", body):
            piece = piece.strip()
            if piece:
                out.append({"text": piece, "kind": "sentence"})
    return out


def _content_tokens(text: str) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z0-9_.\-/]{3,}", text or "")
    return [w.lower() for w in words if w.lower() not in STOPWORDS]


def check_answer(answer: str, blocks: list[dict], question: str) -> dict:
    """Resolve every citation and flag the failure modes that matter here.

    Returns a dict with:
      ``citations``        resolved number -> source, in order of first appearance
      ``invalid_numbers``  numbers with no matching passage
      ``uncited_numbers``  numbers never cited
      ``uncited_claims``   sentences carrying a factual-looking claim without a citation
      ``attribution``      sentences that name a repo but cite only a different repo
      ``unverified_identifiers`` code-ish tokens in a sentence that appear in none of
                           the passages it cites (the hallucination check)
    """
    by_number = {b["cite"]: b for b in blocks}
    max_n = len(blocks)
    markers = parse_citations(answer)
    used: list[int] = []
    invalid: list[int] = []
    for m in markers:
        for n in m["numbers"]:
            if 1 <= n <= max_n:
                if n not in used:
                    used.append(n)
            elif n not in invalid:
                invalid.append(n)

    sentences = _split_sentences(answer)
    # map each sentence to the citations that follow it in the same sentence
    uncited_claims, attribution, unverified = [], [], []
    shared_claims: list[dict] = []
    shared_re = re.compile(r"\b(both|either|neither)\b|两者|二者|两个|都支持|均支持", re.I)
    evidence_repos = {b["repo"] for b in blocks}
    repo_short = {}
    for b in blocks:
        repo_short.setdefault(b["repo"].split("/", 1)[-1].lower(), set()).add(b["repo"])

    for sent in sentences:
        if sent["kind"] == "structural":
            continue
        text = sent["text"]
        nums = []
        for m in parse_citations(text):
            nums.extend(n for n in m["numbers"] if 1 <= n <= max_n)
        words = _content_tokens(text)
        has_claim = len(words) >= 3
        if has_claim and not nums:
            uncited_claims.append(text[:240])

        cited_blocks = [by_number[n] for n in dict.fromkeys(nums) if n in by_number]
        cited_repos = {b["repo"] for b in cited_blocks}

        # --- cross-repository attribution
        named = {m.group(1) for m in REPO_RE.finditer(text)
                 if m.group(1) in evidence_repos}
        for short, fulls in repo_short.items():
            if len(fulls) == 1 and re.search(rf"(?<![\w/-]){re.escape(short)}(?![\w/-])",
                                             text, flags=re.I):
                named |= fulls
        if named and cited_repos and not (named & cited_repos):
            attribution.append({"sentence": text[:240],
                                "named_repos": sorted(named),
                                "cited_repos": sorted(cited_repos)})

        # --- a "both repositories ..." claim backed by one repository only
        if shared_re.search(text) and len(cited_repos) == 1 and len(evidence_repos) > 1:
            shared_claims.append({"sentence": text[:240],
                                  "cited_repos": sorted(cited_repos),
                                  "evidence_repos": sorted(evidence_repos)})

        # --- identifiers that the cited passages do not contain
        idents = set()
        for m in IDENT_RE.finditer(text):
            idents.add(m.group(1).strip())
        for m in CODEISH_RE.finditer(re.sub(r"`[^`]*`", " ", text)):
            idents.add(m.group(1).strip())
        idents = {i for i in idents if len(i) >= 3 and not i.replace("-", "").isdigit()}
        # Repository names are metadata, not content: a passage never contains
        # its own "owner/repo" string, so checking for it would always fail.
        self_names = set()
        for b in blocks:
            self_names.add(b["repo"].lower())
            self_names.add(b["repo"].split("/", 1)[-1].lower())
        idents = {i for i in idents if i.lower() not in self_names}
        if idents and cited_blocks:
            blob = "\n".join(b["sent_text"] for b in cited_blocks).lower()
            missing = sorted(i for i in idents if i.lower() not in blob)
            if missing:
                unverified.append({"sentence": text[:240], "identifiers": missing,
                                   "cited_numbers": nums})

    return {
        "citations": [{"number": n, "repo": by_number[n]["repo"],
                       "chunk_id": by_number[n]["chunk_id"],
                       "heading_path": by_number[n]["heading_path"],
                       "citation_status": (by_number[n]["citation"] or {}).get("status"),
                       "url": (by_number[n]["citation"] or {}).get("url")} for n in used],
        "invalid_numbers": invalid,
        "uncited_numbers": sorted(set(by_number) - set(used)),
        "uncited_claims": uncited_claims[:20],
        "attribution_conflicts": attribution,
        "shared_claims_single_source": shared_claims[:20],
        "unverified_identifiers": unverified[:20],
        "n_markers": len(markers),
        "n_sentences": sum(1 for s in sentences if s["kind"] == "sentence"),
        "cites_evidence": bool(used),
        "gap_statement": bool(re.search(
            r"(not (?:stated|mentioned|documented|specified|described|covered|clear)|"
            r"no (?:evidence|mention|information)|does not (?:state|mention|document|cover|describe|specify)|"
            r"未(?:说明|提及|描述|覆盖|明确)|没有(?:说明|提及|提到)|无法(?:确认|确定|判断))",
            answer or "", flags=re.I)),
    }


# ------------------------------------------------------------------ output

def render_sources(blocks: list[dict]) -> str:
    lines = ["", "Sources"]
    for b in blocks:
        cit = b.get("citation") or {}
        status = cit.get("status") or "missing_source"
        bits = [f"[{b['cite']}] {b['repo']} — {b['heading_path'] or '(no heading)'}"]
        if cit.get("url"):
            bits.append(f"    {cit['url']}")
            bits.append(f"    citation_status={status}"
                        + (f"  commit={cit['commit_sha'][:12]}" if cit.get("commit_sha") else "")
                        + (f"  readme_sha256={cit['readme_sha256'][:12]}" if cit.get("readme_sha256") else ""))
        else:
            bits.append(f"    (no link) citation_status={status} reason={cit.get('missing_reason')}")
        quote = (b["sent_text"] or "").strip().replace("\n", " ")
        if len(quote) > 260:
            quote = quote[:260] + " …"
        bits.append(f"    \"{quote}\"")
        lines.append("\n".join(bits))
    return "\n".join(lines)


def render_validation(check: dict) -> str:
    lines = ["", "Citation check"]
    resolved = ", ".join("[{}] {}".format(c["number"], c["repo"]) for c in check["citations"])
    lines.append(f"  resolved: {resolved or '(none)'}")
    if check["invalid_numbers"]:
        lines.append(f"  INVALID citation numbers (no such passage): {check['invalid_numbers']}")
    if check["uncited_numbers"]:
        lines.append(f"  passages never cited: {check['uncited_numbers']}")
    lines.append(f"  sentences without a citation: {len(check['uncited_claims'])}"
                 f" / {check['n_sentences']}")
    if check["attribution_conflicts"]:
        lines.append(f"  cross-repository attribution conflicts: {len(check['attribution_conflicts'])}")
    if check.get("shared_claims_single_source"):
        lines.append("  'both/either' claims supported by a single repository: "
                     f"{len(check['shared_claims_single_source'])}")
    if check["unverified_identifiers"]:
        lines.append(f"  identifiers not found in the cited passage: {len(check['unverified_identifiers'])}")
    return "\n".join(lines)


def evidence_table(blocks: list[dict]) -> list[dict]:
    """The per-block record the acceptance artifacts store."""
    return [{
        "cite": b["cite"],
        "repo": b["repo"],
        "chunk_id": b["chunk_id"],
        "heading_path": b["heading_path"],
        "repo_rank": b["repo_rank"],
        "repo_slot": b["repo_slot"],
        "focused": b.get("focused", False),
        "origin": b.get("origin", "retrieved"),
        "selection_score": b.get("score_parts"),
        "url": (b.get("citation") or {}).get("url"),
        "citation_status": (b.get("citation") or {}).get("status"),
        "commit_sha": (b.get("citation") or {}).get("commit_sha"),
        "readme_sha256": (b.get("citation") or {}).get("readme_sha256"),
        "readme_path": (b.get("citation") or {}).get("readme_path"),
        "quote": b["sent_text"],
        "full_chars": b["full_chars"],
        "sent_chars": b["sent_chars"],
        "truncated": b["truncated"],
    } for b in blocks]
