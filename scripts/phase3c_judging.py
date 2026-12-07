#!/usr/bin/env python3
"""Phase 3C blind judging: build blinded batches, ingest, validate, resume.

The judge never sees which retriever found a candidate, at what rank, whether it
was already judged, or whether it is a seed. The card carries only the question,
the candidate repository, and frozen README text. Provenance lives in
``results/phase3b/phase3c_pool_dev_v1.jsonl`` and is joined back only after
judging.

Workflow
--------
    python scripts/phase3c_judging.py --build            # write batch_XXX.json
    python scripts/phase3c_judging.py --status           # what is done / pending
    python scripts/phase3c_judging.py --ingest           # validate + merge outputs
    python scripts/phase3c_judging.py --verify-quotes    # quote provenance report

A batch is complete when ``data/phase3c/out/batch_XXX.jsonl`` exists and every
card in it has a schema-valid record. ``--ingest`` is idempotent and only ever
appends new pair ids, so an interrupted run resumes at batch granularity.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import denselib  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402

BASE = os.path.join(dsrlib.DATA, "phase3c")
BATCH_DIR = os.path.join(BASE, "batches")
OUT_DIR = os.path.join(BASE, "out")
RESULT_DIR = os.path.join(hybridlib.RESULTS_DIR, "..", "phase3c")
RESULT_DIR = os.path.abspath(RESULT_DIR)
POOL = os.path.join(hybridlib.RESULTS_DIR, "phase3c_pool_dev_v1.jsonl")

LABELS = ("relevant", "partially_relevant", "not_relevant", "ambiguous")
SCHEMA = "phase3c-judgment/v1"
RUBRIC_VERSION = "phase3c-rubric/v1"

EXCERPT_BUDGET = 2600
PREAMBLE_CHARS = 900
MAX_HEADINGS = 16
PRIORITY_HEADINGS = (
    "features", "capabilities", "what it does", "overview", "configuration",
    "config", "options", "settings", "requirements", "limitations", "constraints",
    "usage", "install", "quick start", "getting started", "commands", "cli",
    "faq", "troubleshooting", "compatibility", "permissions", "security",
)

WS_RE = re.compile(r"\s+")


def norm(s: str) -> str:
    return WS_RE.sub(" ", s or "").strip()


def load_pool() -> list[dict]:
    rows = list(dsrlib.read_jsonl(POOL))
    return [r for r in rows if r["pool_status"] == "new_to_judge"]


def _priority_rank(heading: str) -> int:
    h = (heading or "").lower()
    for i, key in enumerate(PRIORITY_HEADINGS):
        if key in h:
            return i
    return len(PRIORITY_HEADINGS)


def build_card(pool_row: dict, con, repo_cache: dict) -> dict:
    repo = pool_row["repo"]
    if repo not in repo_cache:
        con_row = cs.get_repo(repo, con)
        sections = cs.repo_sections(repo, con)
        repo_cache[repo] = (con_row or {}, sections)
    repo_row, sections = repo_cache[repo]
    readme = repo_row.get("readme") or ""

    headings_all = [s["heading_path"] for s in sections]
    headings = headings_all[:MAX_HEADINGS]
    chosen, used = [], 0
    if len(readme) <= EXCERPT_BUDGET:
        excerpt = readme
        mode = "full_readme"
    else:
        parts = [readme[:PREAMBLE_CHARS]]
        used = PREAMBLE_CHARS
        ranked = sorted(sections, key=lambda s: (_priority_rank(s["heading_path"]),
                                                 s["chunk_index"]))
        preview_cid = pool_row.get("chunk_id")
        # always include the section the pool surfaced, then priority sections
        ordered = [s for s in sections if s["chunk_id"] == preview_cid] + ranked
        seen: set[str] = set()
        for s in ordered:
            if s["chunk_id"] in seen:
                continue
            seen.add(s["chunk_id"])
            body = cs.get_chunk(s["chunk_id"], con)
            if not body:
                continue
            text = body["text"]
            if used + len(text) > EXCERPT_BUDGET:
                continue
            parts.append(f"\n\n=== [{s['heading_path']}] ===\n{text}")
            used += len(text)
        excerpt = "".join(parts)
        mode = "bounded_excerpt"

    return {
        "pair_id": pool_row["pair_id"],
        "query_id": pool_row["query_id"],
        "query": pool_row["query"],
        "task_type": pool_row["task_type"],
        "subtype": pool_row["subtype"],
        "repo": repo,
        "repo_description": (repo_row.get("description") or "")[:300],
        "repo_language": repo_row.get("language"),
        "readme_chars": len(readme),
        "headings": headings,
        "headings_total": len(headings_all),
        "excerpt_mode": mode,
        "readme_excerpt": excerpt,
        "surfaced_passage": {
            "chunk_id": pool_row.get("chunk_id"),
            "heading_path": pool_row.get("heading_path"),
            "text": (pool_row.get("chunk_preview") or "")[:700],
        },
        "full_readme_command": f"python scripts/content_store.py --repo {repo}",
        "chunk_command": "python scripts/content_store.py --chunk <chunk_id> --json",
    }


def build_batches(batch_size: int = 30, force: bool = False, log=print) -> dict:
    dsrlib.ensure_dir(BATCH_DIR)
    pool = load_pool()
    con = cs.connect()
    repo_cache: dict = {}

    existing = sorted(os.listdir(BATCH_DIR)) if os.path.isdir(BATCH_DIR) else []
    if existing and not force:
        log(f"{len(existing)} batch files already exist; use --force to rebuild")
    else:
        for f in existing:
            os.remove(os.path.join(BATCH_DIR, f))
        n_batches = (len(pool) + batch_size - 1) // batch_size
        for b in range(n_batches):
            chunk = pool[b * batch_size:(b + 1) * batch_size]
            cards = [build_card(r, con, repo_cache) for r in chunk]
            payload = {
                "batch_id": f"batch_{b:03d}",
                "schema": SCHEMA,
                "rubric_version": RUBRIC_VERSION,
                "n_cards": len(cards),
                "cards": cards,
            }
            dsrlib.write_json(os.path.join(BATCH_DIR, f"batch_{b:03d}.json"), payload)
        log(f"wrote {n_batches} batches covering {len(pool)} pairs "
            f"(batch_size={batch_size})")
    con.close()

    files = sorted(f for f in os.listdir(BATCH_DIR) if f.endswith(".json"))
    modes = Counter()
    for f in files:
        with open(os.path.join(BATCH_DIR, f), "r", encoding="utf-8") as fh:
            d = json.load(fh)
        for c in d["cards"]:
            modes[c["excerpt_mode"]] += 1
    return {"batches": len(files), "pairs": len(pool), "excerpt_modes": dict(modes)}


def batch_ids() -> list[str]:
    if not os.path.isdir(BATCH_DIR):
        return []
    return [f[:-5] for f in sorted(os.listdir(BATCH_DIR)) if f.endswith(".json")]


def status(log=print) -> dict:
    done, pending, partial = [], [], []
    for bid in batch_ids():
        with open(os.path.join(BATCH_DIR, f"{bid}.json"), "r", encoding="utf-8") as fh:
            want = {c["pair_id"] for c in json.load(fh)["cards"]}
        out = os.path.join(OUT_DIR, f"{bid}.jsonl")
        if not os.path.isfile(out):
            pending.append(bid)
            continue
        got = set()
        for r in dsrlib.read_jsonl(out):
            got.add(r.get("pair_id"))
        if want <= got:
            done.append(bid)
        else:
            partial.append((bid, len(want - got)))
    log(f"batches: {len(done)} done, {len(pending)} pending, {len(partial)} partial")
    if partial:
        log(f"  partial: {partial[:5]}")
    return {"done": done, "pending": pending,
            "partial": [p[0] for p in partial]}


# ------------------------------------------------------------------- ingest

def _validate(rec: dict, card: dict) -> tuple[bool, str]:
    if rec.get("schema") != SCHEMA:
        return False, "schema"
    if rec.get("pair_id") != card["pair_id"]:
        return False, "pair_id"
    if rec.get("label") not in LABELS:
        return False, f"label={rec.get('label')!r}"
    if not isinstance(rec.get("rationale"), str) or len(rec["rationale"]) < 8:
        return False, "rationale"
    for ev in rec.get("evidence") or []:
        if not ev.get("quote"):
            return False, "evidence_without_quote"
    if rec["label"] in ("relevant", "partially_relevant"):
        if not (rec.get("evidence") or []):
            return False, "positive_without_evidence"
    for c in rec.get("constraints") or []:
        if c.get("status") not in ("satisfied", "missing", "unconfirmed"):
            return False, "constraint_status"
    return True, ""


def verify_quote(quote: str, readme: str, chunk_text: str | None = None) -> dict:
    """Locate a quote in the repo's frozen README and report offsets."""
    q = norm(quote)
    if len(q) < 12:
        return {"ok": False, "why": "too_short"}
    target = norm(readme)
    idx = target.find(q)
    if idx < 0:
        return {"ok": False, "why": "not_in_readme"}
    if chunk_text is not None:
        if q not in norm(chunk_text):
            return {"ok": False, "why": "not_in_claimed_chunk", "readme_offset": idx}
    return {"ok": True, "readme_offset": idx, "quote_chars": len(q)}


def ingest(log=print) -> dict:
    dsrlib.ensure_dir(RESULT_DIR)
    merged_path = os.path.join(RESULT_DIR, "judgments_new.jsonl")
    existing: dict[str, dict] = {}
    if os.path.isfile(merged_path):
        for r in dsrlib.read_jsonl(merged_path):
            existing[r["pair_id"]] = r

    con = cs.connect()
    stats = Counter()
    problems = []
    new_rows = []
    for bid in batch_ids():
        out = os.path.join(OUT_DIR, f"{bid}.jsonl")
        if not os.path.isfile(out):
            continue
        with open(os.path.join(BATCH_DIR, f"{bid}.json"), "r", encoding="utf-8") as fh:
            cards = {c["pair_id"]: c for c in json.load(fh)["cards"]}
        seen = set()
        for rec in dsrlib.read_jsonl(out):
            pid = rec.get("pair_id")
            if pid not in cards:
                stats["unknown_pair"] += 1
                continue
            if pid in seen:
                stats["duplicate_in_batch"] += 1
                continue
            seen.add(pid)
            if pid in existing:
                stats["already_ingested"] += 1
                continue
            ok, why = _validate(rec, cards[pid])
            if not ok:
                stats[f"invalid:{why}"] += 1
                problems.append({"pair_id": pid, "batch": bid, "why": why,
                                 "label": rec.get("label")})
                continue
            card = cards[pid]
            repo_row = cs.get_repo(card["repo"], con) or {}
            readme = repo_row.get("readme") or ""
            ev_out = []
            for ev in rec.get("evidence") or []:
                chunk_id = ev.get("chunk_id")
                chunk_text = None
                if chunk_id:
                    crow = cs.get_chunk(chunk_id, con)
                    chunk_text = crow["text"] if crow else None
                check = verify_quote(ev.get("quote", ""), readme, chunk_text)
                stats["quote_ok" if check["ok"] else f"quote_bad:{check['why']}"] += 1
                ev_out.append({
                    "repo": card["repo"],
                    "heading_path": ev.get("heading_path") or "",
                    "chunk_id": chunk_id,
                    "quote": (ev.get("quote") or "")[:1000],
                    "quote_verified": check["ok"],
                    "quote_check": check,
                })
            new_rows.append({
                "pair_id": pid,
                "query_id": card["query_id"],
                "repo": card["repo"],
                "label": rec["label"],
                "rationale": rec["rationale"][:600],
                "constraints": rec.get("constraints") or [],
                "evidence": ev_out,
                "context_used": rec.get("context_used", "excerpt"),
                "judge": rec.get("judge", "unknown"),
                "batch_id": bid,
                "schema": SCHEMA,
                "rubric_version": rec.get("rubric_version", RUBRIC_VERSION),
                "source": "phase3c_blind_judgment",
            })
            stats[rec["label"]] += 1
        stats["missing_in_batch"] += len(set(cards) - seen)

    if new_rows:
        all_rows = list(existing.values()) + new_rows
        all_rows.sort(key=lambda r: r["pair_id"])
        dsrlib.write_jsonl(merged_path, all_rows)
    con.close()

    problems_path = os.path.join(RESULT_DIR, "judgment_problems.jsonl")
    if problems:
        dsrlib.write_jsonl(problems_path, problems)

    total = len(existing) + len(new_rows)
    log(f"ingested {len(new_rows)} new judgments; total {total}")
    log(f"  stats: {dict(stats)}")
    return {"new": len(new_rows), "total": total, "stats": dict(stats),
            "problems": len(problems)}


def repair_quotes(log=print) -> dict:
    """Make every quote locatable.

    A quote that is genuinely in the repository README but was attributed to the
    wrong section is not a fabrication — it is a citation-precision error. This
    resolves the real chunk that contains it, records character offsets into the
    README, and marks the record ``repaired``. Quotes that are not in the README
    at all stay unverified.
    """
    path = os.path.join(RESULT_DIR, "judgments_new.jsonl")
    if not os.path.isfile(path):
        raise SystemExit("no judgments yet")
    con = cs.connect()
    rows = list(dsrlib.read_jsonl(path))
    readme_cache: dict[str, str] = {}
    section_cache: dict[str, list[dict]] = {}
    n_repaired = n_ok = n_bad = 0
    for r in rows:
        repo = r["repo"]
        if repo not in readme_cache:
            readme_cache[repo] = (cs.get_repo(repo, con) or {}).get("readme") or ""
            section_cache[repo] = cs.repo_sections(repo, con)
        readme = readme_cache[repo]
        for ev in r.get("evidence") or []:
            q = norm(ev.get("quote", ""))
            if len(q) < 12:
                ev["quote_verified"] = False
                n_bad += 1
                continue
            chunk = cs.get_chunk(ev["chunk_id"], con) if ev.get("chunk_id") else None
            check = verify_quote(ev["quote"], readme, chunk["text"] if chunk else None)
            if check["ok"]:
                offsets = _readme_span(readme, q)
                ev.update(quote_verified=True, repaired=False,
                          char_start=offsets[0], char_end=offsets[1],
                          quote_check={"ok": True, "reason": "in_readme_and_chunk"})
                n_ok += 1
                continue
            if check.get("why") == "not_in_claimed_chunk":
                offsets = _readme_span(readme, q)
                fixed = None
                for s in section_cache[repo]:
                    body = cs.get_chunk(s["chunk_id"], con)
                    if body and q in norm(body["text"]):
                        fixed = s
                        break
                if fixed:
                    ev.update(chunk_id=fixed["chunk_id"], heading_path=fixed["heading_path"],
                              quote_verified=True, repaired=True,
                              char_start=offsets[0], char_end=offsets[1],
                              quote_check={"ok": True, "reason": "wrong_chunk_corrected",
                                           "original_chunk_id": check.get("original")})
                    n_repaired += 1
                    continue
            ev["quote_verified"] = False
            ev["quote_check"] = check
            n_bad += 1
        r["evidence"] = r.get("evidence") or []
    con.close()
    dsrlib.write_jsonl(path, rows)
    report = {"quotes_ok": n_ok, "quotes_repaired": n_repaired, "quotes_unverified": n_bad,
              "total": n_ok + n_repaired + n_bad}
    log(f"quote repair: {n_ok} ok, {n_repaired} repaired, {n_bad} unverified "
        f"of {report['total']}")
    return report


def _readme_span(readme: str, normalized_quote: str) -> tuple[int | None, int | None]:
    """Character offsets of a whitespace-normalised quote inside the raw README."""
    if not normalized_quote:
        return None, None
    pattern = r"\s+".join(re.escape(part) for part in normalized_quote.split(" "))
    m = re.search(pattern, readme, flags=re.IGNORECASE | re.DOTALL)
    if not m:
        m = re.search(pattern, readme, flags=re.DOTALL)
    return (m.start(), m.end()) if m else (None, None)


# ------------------------------------------------------- evidence backfill

BACKFILL_BATCH = os.path.join(BASE, "backfill", "batches")
BACKFILL_OUT = os.path.join(BASE, "backfill", "out")


def backfill_targets() -> list[dict]:
    """Inherited positives that have no annotated evidence span yet."""
    import judgments as J2

    merged = J2.build_judged("dev")
    pool = {r["pair_id"]: r for r in dsrlib.read_jsonl(POOL)}
    con = cs.connect()
    targets = []
    for (qid, repo), rec in merged["pairs"].items():
        if rec["label"] not in ("relevant", "partially_relevant"):
            continue
        q = merged["queries_index"][qid]
        have = {(e.get("repo"), (e.get("evidence_text") or "")[:80])
                for e in (q.get("evidence") or [])}
        if any(r == repo and t for (r, t) in have):
            continue
        pid = f"{qid}__{repo.replace('/', '_')}"
        row = pool.get(pid)
        if row is None:
            # an existing positive that never entered the pool: synthesise the fields
            row = {"pair_id": pid, "query_id": qid, "query": q["query"],
                   "task_type": q.get("task_type"), "subtype": q.get("subtype"),
                   "repo": repo, "chunk_id": None, "heading_path": None,
                   "chunk_preview": ""}
        row = dict(row)
        row["known_label"] = rec["label"]
        row["label_source"] = rec["source"]
        targets.append(row)
    con.close()
    return targets


def build_backfill(batch_size: int = 20, force: bool = False, log=print) -> dict:
    dsrlib.ensure_dir(BACKFILL_BATCH)
    dsrlib.ensure_dir(BACKFILL_OUT)
    targets = backfill_targets()
    existing = [f for f in os.listdir(BACKFILL_BATCH) if f.endswith(".json")]
    if existing and not force:
        log(f"{len(existing)} backfill batches already exist")
    else:
        for f in existing:
            os.remove(os.path.join(BACKFILL_BATCH, f))
        con = cs.connect()
        cache: dict = {}
        n = 0
        for b in range(0, len(targets), batch_size):
            chunk = targets[b:b + batch_size]
            cards = []
            for row in chunk:
                card = build_card(row, con, cache)
                card["known_label"] = row.get("known_label")
                card["label_source"] = row.get("label_source")
                card["task"] = "evidence_backfill"
                cards.append(card)
            bid = f"backfill_{b // batch_size:03d}"
            dsrlib.write_json(os.path.join(BACKFILL_BATCH, f"{bid}.json"),
                              {"batch_id": bid,
                               "schema": "phase3c-backfill/v1",
                               "rubric_version": RUBRIC_VERSION,
                               "n_cards": len(cards), "cards": cards})
            n += 1
        con.close()
        log(f"wrote {n} backfill batches covering {len(targets)} inherited positives")
    return {"targets": len(targets),
            "batches": len([f for f in os.listdir(BACKFILL_BATCH) if f.endswith(".json")])}


def ingest_backfill(log=print) -> dict:
    dest = os.path.join(RESULT_DIR, "evidence_backfill.jsonl")
    merged: dict[str, dict] = {}
    if os.path.isfile(dest):
        for r in dsrlib.read_jsonl(dest):
            merged[r["pair_id"]] = r
    con = cs.connect()
    added = 0
    not_found = 0
    for f in sorted(os.listdir(BACKFILL_BATCH)) if os.path.isdir(BACKFILL_BATCH) else []:
        if not f.endswith(".json"):
            continue
        with open(os.path.join(BACKFILL_BATCH, f), "r", encoding="utf-8") as fh:
            cards = {c["pair_id"]: c for c in json.load(fh)["cards"]}
        out = os.path.join(BACKFILL_OUT, f.replace(".json", ".jsonl"))
        if not os.path.isfile(out):
            continue
        for rec in dsrlib.read_jsonl(out):
            pid = rec.get("pair_id")
            if pid not in cards or pid in merged:
                continue
            card = cards[pid]
            readme = (cs.get_repo(card["repo"], con) or {}).get("readme") or ""
            evs = []
            for ev in rec.get("evidence") or []:
                chunk = cs.get_chunk(ev["chunk_id"], con) if ev.get("chunk_id") else None
                chk = verify_quote(ev.get("quote", ""), readme,
                                   chunk["text"] if chunk else None)
                if not chk.get("ok") and chk.get("why") == "not_in_claimed_chunk":
                    chk = verify_quote(ev.get("quote", ""), readme, None)
                    if chk.get("ok"):
                        for s in cs.repo_sections(card["repo"], con):
                            body = cs.get_chunk(s["chunk_id"], con)
                            if body and norm(ev["quote"]) in norm(body["text"]):
                                ev["chunk_id"] = s["chunk_id"]
                                ev["heading_path"] = s["heading_path"]
                                break
                evs.append({"repo": card["repo"], "chunk_id": ev.get("chunk_id"),
                            "heading_path": ev.get("heading_path"),
                            "quote": ev.get("quote", "")[:1000],
                            "quote_verified": chk["ok"], "quote_check": chk})
            status = rec.get("evidence_status", "found" if evs else "not_found")
            if status == "not_found" or not any(e["quote_verified"] for e in evs):
                not_found += 1
            merged[pid] = {"pair_id": pid, "query_id": card["query_id"],
                           "repo": card["repo"], "known_label": card["known_label"],
                           "label_source": card.get("label_source"),
                           "evidence": evs, "evidence_status": status,
                           "rationale": (rec.get("rationale") or "")[:400],
                           "judge": rec.get("judge", "unknown")}
            added += 1
    con.close()
    dsrlib.write_jsonl(dest, sorted(merged.values(), key=lambda r: r["pair_id"]))
    log(f"backfill ingested {added}; total {len(merged)}; not_found {not_found}")
    return {"added": added, "total": len(merged), "not_found": not_found}


def export_blind_cards(log=print) -> dict:
    """Export the actual Phase 3C judge view as one JSONL, for audit.

    This is byte-for-byte what the judges saw (the batch cards concatenated). The
    Phase 3B ``phase3c_pool_dev_v1_blind.jsonl`` still carries a ``judged_before``
    flag because it described the whole 2,493-pair pool; the Phase 3C view must not
    carry any provenance at all, and this export is the authoritative one.
    """
    from collections import Counter

    rows = []
    provenance_keys = {"found_by", "ranks", "best_rank", "n_systems", "inherited_label",
                       "inherited_source", "judged_before", "is_seed", "seed_repos",
                       "pool_status", "score"}
    leaked = Counter()
    for bid in batch_ids():
        with open(os.path.join(BATCH_DIR, f"{bid}.json"), "r", encoding="utf-8") as fh:
            for card in json.load(fh)["cards"]:
                for k in card:
                    if k in provenance_keys:
                        leaked[k] += 1
                rows.append(card)
    dest = os.path.join(RESULT_DIR, "blind_cards_dev_v1.jsonl")
    dsrlib.write_jsonl(dest, rows)
    report = {"cards": len(rows), "provenance_leaks": dict(leaked),
              "path": os.path.relpath(dest, dsrlib.ROOT).replace("\\", "/"),
              "sha256": dsrlib.sha256_file(dest)}
    log(f"exported {len(rows)} blind cards; provenance leaks: {dict(leaked) or 'none'}")
    return report


def verify_all_quotes(log=print) -> dict:
    """Re-verify every stored evidence quote against the frozen README."""
    path = os.path.join(RESULT_DIR, "judgments_new.jsonl")
    if not os.path.isfile(path):
        raise SystemExit("no judgments yet")
    con = cs.connect()
    readmes: dict[str, str] = {}
    total = ok = 0
    failures = []
    by_label = Counter()
    for r in dsrlib.read_jsonl(path):
        repo = r["repo"]
        if repo not in readmes:
            readmes[repo] = (cs.get_repo(repo, con) or {}).get("readme") or ""
        for ev in r.get("evidence") or []:
            total += 1
            chunk_text = None
            if ev.get("chunk_id"):
                crow = cs.get_chunk(ev["chunk_id"], con)
                chunk_text = crow["text"] if crow else None
            res = verify_quote(ev.get("quote", ""), readmes[repo], chunk_text)
            if res["ok"]:
                ok += 1
                by_label[r["label"]] += 1
            else:
                failures.append({"pair_id": r["pair_id"], "repo": repo,
                                 "why": res["why"], "chunk_id": ev.get("chunk_id")})
    con.close()
    report = {
        "quotes_total": total, "quotes_verified": ok,
        "verification_rate": round(ok / total, 4) if total else None,
        "verified_by_label": dict(by_label),
        "failures": failures[:50], "failure_count": len(failures),
    }
    dsrlib.write_json(os.path.join(RESULT_DIR, "quote_verification.json"), report)
    log(f"quotes: {ok}/{total} verified against the frozen README "
        f"({report['verification_rate']})")
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--batch-size", type=int, default=30)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--ingest", action="store_true")
    ap.add_argument("--verify-quotes", action="store_true")
    ap.add_argument("--repair-quotes", action="store_true")
    ap.add_argument("--build-backfill", action="store_true")
    ap.add_argument("--ingest-backfill", action="store_true")
    ap.add_argument("--export-blind", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    dsrlib.ensure_dir(OUT_DIR)

    if args.build:
        print(json.dumps(build_batches(args.batch_size, args.force), indent=2))
    if args.status:
        status()
    if args.ingest:
        print(json.dumps(ingest(), indent=2))
    if args.verify_quotes:
        print(json.dumps(verify_all_quotes(), indent=2)[:2000])
    if args.repair_quotes:
        print(json.dumps(repair_quotes(), indent=2))
    if args.build_backfill:
        print(json.dumps(build_backfill(force=args.force), indent=2))
    if args.ingest_backfill:
        print(json.dumps(ingest_backfill(), indent=2))
    if args.export_blind:
        print(json.dumps(export_blind_cards(), indent=2))
    if not any([args.build, args.status, args.ingest, args.verify_quotes,
                args.repair_quotes, args.build_backfill, args.ingest_backfill,
                args.export_blind]):
        status()
    return 0


if __name__ == "__main__":
    sys.exit(main())
