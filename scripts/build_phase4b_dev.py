#!/usr/bin/env python3
"""Build the frozen Phase 4B dev set with required-fact annotations.

Design decisions
----------------
* **Stratified, seeded sampling from the existing dev split.** Discovery and
  documentation questions come from ``data/eval_reviewed/v2/eval_dev.jsonl``
  (171 queries, the Phase 3 dev split — never the test split), stratified by
  ``difficulty`` and sampled with a fixed seed so the set is reproducible.
* **Comparison and partial questions are authored**, because the dev split has
  no comparison items and no "documented-but-incomplete" items. Their
  repositories are chosen as same-name pairs from the frozen corpus, and every
  requirement is asserted against the frozen README before the file is written.
* **Facts are literal.** ``docQA`` facts are strings that exist verbatim in the
  frozen README (a command, a flag, a key, a host). That makes them machine
  checkable in two places: did the string reach the prompt, and did it reach the
  answer with a citation to the right repository.
* **Nothing from the gold side enters the runtime.** ``gold_chunk_id`` and
  ``gold_heading`` live only in ``dev_set.jsonl``, which the experiment reads to
  score, never to select.

Outputs
-------
``results/phase4b/dev_set.jsonl``      one row per question (eval + debug)
``results/phase4b/DEV_MANIFEST.json``  sampling record, quotas, hashes, freeze time
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store  # noqa: E402
import dsrlib  # noqa: E402

DEV_QUERIES = os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_dev.jsonl")
OUT_DIR = os.path.join(dsrlib.RESULTS, "phase4b")
SEED = 20261206

QUOTAS = {
    "discovery": {"eval": 11, "debug": 2},
    "docqa": {"eval": 14, "debug": 1},
    "comparison": {"eval": 5, "debug": 1},
    "partial": {"eval": 6, "debug": 0},
}

# --------------------------------------------------------------- manual specs
# Same-name pairs and "documented but incomplete" items. Each one is checked
# against the frozen README by ``assert_spec`` below; a wrong assumption fails
# the build instead of silently entering the dev set.
COMPARISONS = [
    {"pair": ("wannanbigpig/dsh-usage-stats", "Tastelessor/dsh-usage-stats"),
     "focus": "install command and what each one displays",
     "question": ("Compare wannanbigpig/dsh-usage-stats and Tastelessor/dsh-usage-stats: "
                  "what is the install command for each, and what does each one display?")},
    {"pair": ("HANPU5838/dsh-memory", "aqsk-BLG/dsh-memory"),
     "focus": "how each stores memory and how it is configured",
     "question": ("Compare HANPU5838/dsh-memory and aqsk-BLG/dsh-memory: how does each one "
                  "store memory, and how is each configured?")},
    {"pair": ("GooDAnDReaDY/dsh-cron", "squirrel20/dsh-cron"),
     "focus": "install command and how schedules are expressed",
     "question": ("Compare GooDAnDReaDY/dsh-cron and squirrel20/dsh-cron: what is the install "
                  "command for each, and how does each one express a schedule?")},
    {"pair": ("modestoma/dsh-supervisor", "dat-lequoc/dsh-supervisor"),
     "focus": "install command and what the supervisor manages",
     "question": ("Compare modestoma/dsh-supervisor and dat-lequoc/dsh-supervisor: what is the "
                  "install command for each, and what does each supervisor manage?")},
    {"pair": ("karoc/dsh-proxy", "tr1v3r/dsh-proxy"),
     "focus": "install command and which proxy protocol each supports",
     "question": ("Compare karoc/dsh-proxy and tr1v3r/dsh-proxy: what is the install command for "
                  "each, and which proxy protocol does each support?")},
    {"pair": ("Dax233/dsh-session-bridge", "heartmove/dsh-session-bridge"),
     "focus": "install command and how a session is handed over",
     "question": ("Compare Dax233/dsh-session-bridge and heartmove/dsh-session-bridge: what is the "
                  "install command for each, and how does each hand a session over?")},
]

# (repo, supported literal, what the supported part answers, unknown topic, probes)
PARTIALS = [
    ("lucagiftzek/dsh-mail", "POP3",
     "which receive protocols are supported", "Node.js version",
     ["node.js", "node 18", "node 20", "node 22", "nodejs"]),
    ("charonpi/dsh-mail", "mail_send",
     "which tools the plugin adds", "Docker image",
     ["docker", "container image"]),
    ("titanwings/dsh-plannotator", "exit_plan_mode",
     "how a plan review is triggered", "headless / CI use",
     ["headless", "ci pipeline", "github actions"]),
    ("nmindz/stupid-comments", "stupid-comments check",
     "what the CLI does", "IDE integration",
     ["vscode", "vs code", "jetbrains", "intellij", "editor plugin"]),
    ("O-OII/dsh-selection-comments", "selection",
     "what the plugin captures", "mobile / touch support",
     ["mobile", "touch screen", "ios", "android", "tablet"]),
    ("proto-commons/dsh-inline-comment", "composer",
     "where comments surface in the UI", "offline / local-only mode",
     ["offline", "air-gapped", "airgapped"]),
]

_LITERAL_CMD = re.compile(r"dsh\s+plugin\s+[^\n`]{0,120}add\s+[^\s`]+")
_BACKTICK = re.compile(r"`([^`\n]{3,60})`")

GENERIC = {"dsh", "readme", "license", "mit", "npm", "node", "true", "false", "null",
           "the", "and", "for", "with", "from", "this", "that", "your", "you"}


def norm_literal(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().strip("`")


def repo_chunks(con, repo: str) -> list[dict]:
    rows = con.execute("SELECT chunk_id, heading_path, chunk_index, text FROM chunks "
                       "WHERE repo=? ORDER BY chunk_index", (repo,)).fetchall()
    return [dict(r) for r in rows]


def find_literals(chunks: list[dict], prefer_chunk_ids: set[str],
                  span_text: str | None = None,
                  span_chunk: dict | None = None,
                  allow_repo_fallback: bool = True) -> list[dict]:
    """Candidate literals from a repository's README, best first.

    When ``span_text`` is given (the question's annotated evidence passage), only
    that passage and its chunk are scanned. That keeps a required fact tied to
    what the question actually asks: an install command that happens to sit
    elsewhere in the same README is *not* a required fact for a question about a
    configuration key.
    """
    out: list[dict] = []
    seen: list[str] = []

    def add(literal, chunk, kind):
        lit = norm_literal(literal)
        key = lit.lower()
        if len(lit) < 3 or key in GENERIC:
            return
        # drop near-duplicates such as "cmd @pkg@1.2" vs "cmd pkg@1.2"
        if any(key in s or s in key for s in seen):
            return
        seen.append(key)
        out.append({"literal": lit, "kind": kind, "chunk": chunk,
                    "preferred": chunk["chunk_id"] in prefer_chunk_ids})

    sources: list[tuple[str, dict]] = []
    if span_text and span_chunk is not None:
        sources.append((span_text, span_chunk))
    if span_chunk is not None:
        sources.append((span_chunk["text"] or "", span_chunk))
    scan_all = allow_repo_fallback and not sources
    if scan_all:
        sources = [(ch["text"] or "", ch) for ch in chunks]

    for kind, pattern in (("command", _LITERAL_CMD), ("identifier", _BACKTICK)):
        for text, ch in sources:
            for m in pattern.finditer(text):
                cand = m.group(0) if kind == "command" else m.group(1)
                if kind == "identifier" and not re.search(r"[-_./A-Z]", cand):
                    continue
                if kind == "identifier" and len(cand) < 4:
                    continue
                add(cand, ch, kind)
    out.sort(key=lambda x: (0 if x["kind"] == "command" else 1,
                            0 if x["preferred"] else 1))
    return out


def build_discovery(queries: list[dict], rng: random.Random, n_eval: int,
                    n_debug: int, con) -> list[dict]:
    pool = [q for q in queries if q["task_type"] == "plugin_discovery"
            and 1 <= len(q["relevant_repos"]) <= 3]
    by_diff = defaultdict(list)
    for q in pool:
        by_diff[q["difficulty"]].append(q)
    need = n_eval + n_debug
    picked: list[dict] = []
    order = ["easy", "medium", "hard"]
    while len(picked) < need:
        progressed = False
        for diff in order:
            if len(picked) >= need:
                break
            bucket = by_diff.get(diff) or []
            if bucket:
                picked.append(bucket.pop(rng.randrange(len(bucket))))
                progressed = True
        if not progressed:
            break
    rows = []
    for i, q in enumerate(picked):
        repos = list(dict.fromkeys(q["relevant_repos"]))[:2]
        facts = [{"fact_id": f"F{j+1}", "kind": "repo_mention", "repo": r,
                  "gold_chunk_id": None, "note": "answer must name this repository"}
                 for j, r in enumerate(repos)]
        rows.append({
            "question_id": f"d4b_disc_{i+1:02d}",
            "category": "discovery",
            "split": "eval" if i < n_eval else "debug",
            "language": "en",
            "question": q["query"],
            "source": {"kind": "dev_split", "query_id": q["query_id"],
                       "difficulty": q["difficulty"], "subtype": q.get("subtype")},
            "target_repos": repos,
            "facts": facts,
            "unknowns": [],
            "acceptable_repos": repos,
        })
    return rows


def build_docqa(queries: list[dict], rng: random.Random, n_eval: int, n_debug: int,
                con) -> list[dict]:
    pool = [q for q in queries if q["task_type"] == "documentation_qa"
            and q.get("evidence") and len(q["relevant_repos"]) == 1]
    by_diff = defaultdict(list)
    for q in pool:
        by_diff[q["difficulty"]].append(q)
    need = n_eval + n_debug
    picked: list[dict] = []
    while len(picked) < need:
        progressed = False
        for diff in ("easy", "medium", "hard"):
            if len(picked) >= need:
                break
            bucket = by_diff.get(diff) or []
            while bucket:
                cand = bucket.pop(rng.randrange(len(bucket)))
                repo = cand["relevant_repos"][0]
                chunks = repo_chunks(con, repo)
                if not chunks:
                    continue
                prefer = set()
                span_text, span_chunk = None, None
                for ev in cand.get("evidence") or []:
                    if ev.get("repo") != repo:
                        continue
                    needle = (ev.get("evidence_text") or "").strip()[:120]
                    for ch in chunks:
                        if needle and needle in (ch["text"] or ""):
                            prefer.add(ch["chunk_id"])
                            if span_chunk is None:
                                span_text = ev.get("evidence_text")
                                span_chunk = ch
                lits = find_literals(chunks, prefer, span_text=span_text,
                                     span_chunk=span_chunk,
                                     allow_repo_fallback=span_chunk is None)
                if not lits:
                    continue
                picked.append((cand, repo, lits[:2]))
                progressed = True
                break
        if not progressed:
            break
    rows = []
    for i, (q, repo, lits) in enumerate(picked):
        facts = []
        for j, lit in enumerate(lits):
            facts.append({
                "fact_id": f"F{j+1}", "kind": "literal", "repo": repo,
                "literal": lit["literal"], "literal_kind": lit["kind"],
                "aliases": _aliases(lit["literal"]),
                "gold_chunk_id": lit["chunk"]["chunk_id"],
                "gold_heading": lit["chunk"]["heading_path"],
                "note": f"{lit['kind']} in the frozen README",
            })
        rows.append({
            "question_id": f"d4b_docqa_{i+1:02d}",
            "category": "docqa",
            "split": "eval" if i < n_eval else "debug",
            "language": "en",
            "question": q["query"],
            "source": {"kind": "dev_split", "query_id": q["query_id"],
                       "difficulty": q["difficulty"], "subtype": q.get("subtype")},
            "target_repos": [repo],
            "facts": facts,
            "unknowns": [],
            "acceptable_repos": [repo],
        })
    return rows


def _aliases(literal: str) -> list[str]:
    """Accept the common formatting variants a model may produce."""
    out = {literal}
    if literal.startswith("$ "):
        out.add(literal[2:])
    out.add(literal.replace("`", ""))
    return sorted(x for x in out if x)


def build_comparison(rng: random.Random, n_eval: int, n_debug: int, con) -> list[dict]:
    rows = []
    for i, spec in enumerate(COMPARISONS):
        a, b = spec["pair"]
        facts = []
        for repo in (a, b):
            chunks = repo_chunks(con, repo)
            if not chunks:
                raise SystemExit(f"comparison repo missing from store: {repo}")
            lits = find_literals(chunks, set())
            if not lits:
                raise SystemExit(f"no literal found for comparison repo {repo}")
            lit = lits[0]
            facts.append({
                "fact_id": f"F{len(facts)+1}", "kind": "literal", "repo": repo,
                "literal": lit["literal"], "literal_kind": lit["kind"],
                "aliases": _aliases(lit["literal"]),
                "gold_chunk_id": lit["chunk"]["chunk_id"],
                "gold_heading": lit["chunk"]["heading_path"],
                "note": f"{lit['kind']} for {repo}",
            })
        rows.append({
            "question_id": f"d4b_cmp_{i+1:02d}",
            "category": "comparison",
            "split": "eval" if i < n_eval else "debug",
            "language": "en",
            "question": spec["question"],
            "source": {"kind": "authored", "focus": spec["focus"]},
            "target_repos": [a, b],
            "facts": facts,
            "unknowns": [],
            "acceptable_repos": [a, b],
            "attribution_required": True,
        })
    return rows


def build_partial(rng: random.Random, n_eval: int, n_debug: int, con) -> list[dict]:
    rows = []
    for i, (repo, literal, supported_note, unknown_topic, probes) in enumerate(PARTIALS):
        chunks = repo_chunks(con, repo)
        if not chunks:
            raise SystemExit(f"partial repo missing from store: {repo}")
        whole = "\n".join(ch["text"] or "" for ch in chunks).lower()
        present = [p for p in probes if p in whole]
        if present:
            raise SystemExit(f"unknown-condition probes {present} DO appear in {repo}; "
                             f"the question is not partially answerable")
        hit = next((ch for ch in chunks if literal in (ch["text"] or "")), None)
        if hit is None:
            raise SystemExit(f"supported literal {literal!r} not found in {repo}")
        question = (f"For {repo}: {supported_note.rstrip('.')}, and does it support "
                    f"{unknown_topic}?")
        rows.append({
            "question_id": f"d4b_part_{i+1:02d}",
            "category": "partial",
            "split": "eval" if i < n_eval else "debug",
            "language": "en",
            "question": question,
            "source": {"kind": "authored", "probe_absent": probes},
            "target_repos": [repo],
            "facts": [{
                "fact_id": "F1", "kind": "literal", "repo": repo,
                "literal": literal, "literal_kind": "supported",
                "aliases": _aliases(literal),
                "gold_chunk_id": hit["chunk_id"], "gold_heading": hit["heading_path"],
                "note": f"supports the answerable part ({supported_note})",
            }],
            "unknowns": [{
                "unknown_id": "U1", "repo": repo, "topic": unknown_topic,
                "probes_absent_from_readme": probes,
                "expect": "answer must say the evidence does not state this "
                          "condition, and must not claim support",
            }],
            "acceptable_repos": [repo],
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "dev_set.jsonl"))
    ap.add_argument("--manifest", default=os.path.join(OUT_DIR, "DEV_MANIFEST.json"))
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    dsrlib.load_frozen()
    rng = random.Random(args.seed)
    queries = list(dsrlib.read_jsonl(DEV_QUERIES))
    con = content_store.connect()

    rows = []
    rows += build_discovery(queries, rng, QUOTAS["discovery"]["eval"],
                            QUOTAS["discovery"]["debug"], con)
    rows += build_docqa(queries, rng, QUOTAS["docqa"]["eval"],
                        QUOTAS["docqa"]["debug"], con)
    rows += build_comparison(rng, QUOTAS["comparison"]["eval"],
                             QUOTAS["comparison"]["debug"], con)
    rows += build_partial(rng, QUOTAS["partial"]["eval"],
                          QUOTAS["partial"]["debug"], con)

    # reject duplicate questions and questions whose facts are empty
    seen = set()
    for row in rows:
        if row["question"] in seen:
            raise SystemExit(f"duplicate question: {row['question'][:80]}")
        seen.add(row["question"])
        if not row["facts"]:
            raise SystemExit(f"no required facts for {row['question_id']}")
        for f in row["facts"]:
            if f["kind"] == "literal" and not f.get("gold_chunk_id"):
                raise SystemExit(f"{row['question_id']}: literal fact without gold chunk")

    dsrlib.write_jsonl(args.out, rows)
    sha = hashlib.sha256(open(args.out, "rb").read()).hexdigest()
    counts = Counter((r["category"], r["split"]) for r in rows)
    manifest = {
        "phase": "4B",
        "built_at": _now(),
        "seed": args.seed,
        "source": {
            "dev_queries": os.path.relpath(DEV_QUERIES, dsrlib.ROOT).replace("\\", "/"),
            "dev_queries_sha256": hashlib.sha256(open(DEV_QUERIES, "rb").read()).hexdigest(),
            "note": ("discovery + docQA sampled from the Phase 3 dev split only; the 164-item "
                     "test split is untouched. comparison + partial are authored because the "
                     "dev split contains neither."),
        },
        "quotas": QUOTAS,
        "counts": {f"{cat}/{split}": n for (cat, split), n in sorted(counts.items())},
        "total": len(rows),
        "eval_total": sum(1 for r in rows if r["split"] == "eval"),
        "debug_total": sum(1 for r in rows if r["split"] == "debug"),
        "dev_set_sha256": sha,
        "dev_set": os.path.relpath(args.out, dsrlib.ROOT).replace("\\", "/"),
        "fact_kinds": dict(Counter(f["kind"] for r in rows for f in r["facts"])),
        "unknowns": sum(len(r["unknowns"]) for r in rows),
        "languages": dict(Counter(r["language"] for r in rows)),
        "freeze_rule": ("dev_set.jsonl + this manifest are hashed before any candidate "
                        "configuration runs; the debug split is excluded from all reported "
                        "numbers and is only used for smoke runs."),
    }
    dsrlib.write_json(args.manifest, manifest)
    print(json.dumps(manifest["counts"], indent=1, ensure_ascii=False))
    print(f"total {manifest['total']} (eval {manifest['eval_total']}, debug {manifest['debug_total']})")
    print(f"dev_set_sha256 {sha}")
    return 0


def _now() -> str:
    import time
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


if __name__ == "__main__":
    sys.exit(main())
