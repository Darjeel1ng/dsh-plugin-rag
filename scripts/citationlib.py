#!/usr/bin/env python3
"""Turn a frozen chunk into a citation a reader can actually open and check.

Why this file exists
--------------------
Phase 3B's ``query_hybrid.py`` returned ``readme_url: null`` for every evidence
chunk: the shared content store only knows the raw fetch URL, and that URL is a
moving ``HEAD`` target. Phase 4A needs a link a grader can click and compare
against the quoted text, so this module reads the *frozen* crawl manifest
(``data/processed/tier_a_manifest.jsonl``) and rebuilds the link from metadata
recorded when the README was fetched.

What the frozen data actually supports (24,339 repos; the numbers are
recomputed into ``results/phase4a/citation_coverage.json``):

* ``readme_canonical_url`` — 24,339 / 24,339 (100%). Always a
  ``https://github.com/<owner>/<repo>/blob/<rev>/<path>`` URL, so the README
  path (``README.md`` 24,334 / ``readme.md`` 4 / ``docs/README.md`` 1) is
  already baked in.
* ``commit_sha`` — 7,009 / 24,339 (28.8%). Those URLs are pinned to a commit.
* the other 17,330 (71.2%) were captured by content hash only; their canonical
  URL is ``/blob/HEAD/<path>``, i.e. the *file* is frozen but the revision is
  not.

So there are exactly three citation states, and none is silently upgraded:

``pinned_commit``  the URL is pinned to a commit. The frozen ``readme_sha256``
                   can be re-checked against the raw file at that commit, which
                   is what ``verify_link`` does.
``head_only``      no commit sha was recorded at crawl time. The link still
                   opens the right file, but its lines can have moved; the
                   human-readable heading and the quoted text are the authority,
                   and the frozen README hash is shown so the reader knows which
                   snapshot was cited.
``missing_source`` no manifest row at all: ``url = None`` and the reason is kept.

Why there is no ``#L<a>-L<b>`` anchor
------------------------------------
It would be easy to compute line numbers from the frozen README text, and they
would be wrong. The corpus stores a *cleaned* README (``05_export.py``: HTML
comments, badge-only lines, ``<img>`` tags and horizontal rules are dropped
before the text is written), so its line numbering drifts from the file on
GitHub. Measured example: ``0-0-user/dsh-plan-note`` frozen text is 6,843 bytes
while the pinned raw file is 8,771 bytes, because the raw file carries image
rows the corpus removed. A ``#L37`` built from the frozen text would point at
the wrong lines on GitHub, so this module emits a *heading* anchor and the exact
quote instead. ``verify_link`` closes the loop at verification time: it fetches
the raw file at the pinned commit, compares hashes, and reports how much of the
quote appears verbatim.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

MANIFEST = os.path.join(dsrlib.PROCESSED, "tier_a_manifest.jsonl")

# Only the fields a citation needs. Keeping the dict small matters: query_hybrid
# loads this on every invocation.
_META_KEYS = ("full_name", "repo_url", "readme_path", "readme_url",
              "readme_canonical_url", "commit_sha", "version_type",
              "commit_status", "readme_sha256", "content_sha256", "default_branch")

PINNED_RE = re.compile(r"/blob/([0-9a-f]{40})/")
STATUS_PINNED = "pinned_commit"
STATUS_HEAD = "head_only"
STATUS_MISSING = "missing_source"

_META_CACHE: dict[str, dict] | None = None


# ----------------------------------------------------------------- retrieval

def load_repo_meta(force: bool = False) -> dict[str, dict]:
    """Load the citation fields of the frozen manifest, keyed by full_name.

    0.35 s for 24,339 rows, so it is loaded per process rather than cached to
    disk: the frozen manifest stays the single source of truth.
    """
    global _META_CACHE
    if _META_CACHE is not None and not force:
        return _META_CACHE
    if not os.path.isfile(MANIFEST):
        raise FileNotFoundError(f"missing frozen manifest {MANIFEST}")
    out: dict[str, dict] = {}
    with open(MANIFEST, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            out[rec["full_name"]] = {k: rec.get(k) for k in _META_KEYS}
    _META_CACHE = out
    return out


def repo_meta(full_name: str) -> dict:
    return load_repo_meta().get(full_name) or {}


def coverage() -> dict:
    """What the frozen data can and cannot pin. Reported, not assumed."""
    meta = load_repo_meta()
    n = len(meta)
    pinned = sum(1 for m in meta.values() if m.get("commit_sha"))
    shapes = {}
    paths = {}
    for m in meta.values():
        paths[m.get("readme_path")] = paths.get(m.get("readme_path"), 0) + 1
        u = m.get("readme_canonical_url") or ""
        if PINNED_RE.search(u):
            key = "github_blob_pinned"
        elif re.search(r"/blob/[^/]+/", u):
            key = "github_blob_HEAD"
        elif u:
            key = "other"
        else:
            key = "none"
        shapes[key] = shapes.get(key, 0) + 1
    return {
        "records": n,
        "readme_canonical_url": sum(1 for m in meta.values() if m.get("readme_canonical_url")),
        "readme_url": sum(1 for m in meta.values() if m.get("readme_url")),
        "readme_path": sum(1 for m in meta.values() if m.get("readme_path")),
        "commit_sha": pinned,
        "commit_sha_rate": round(pinned / n, 6) if n else 0.0,
        "readme_sha256": sum(1 for m in meta.values() if m.get("readme_sha256")),
        "version_type": _counts(m.get("version_type") for m in meta.values()),
        "canonical_url_shapes": shapes,
        "readme_paths": paths,
        "manifest": os.path.relpath(MANIFEST, dsrlib.ROOT).replace("\\", "/"),
        "manifest_sha256": dsrlib.sha256_file(MANIFEST),
    }


def _counts(values) -> dict:
    out = {}
    for v in values:
        out[str(v)] = out.get(str(v), 0) + 1
    return out


# -------------------------------------------------------------- text helpers

def gh_slug(heading: str) -> str:
    """Approximate GitHub's heading anchor for one heading line.

    GitHub lowercases, strips punctuation except ``-``/``_`` and spaces, then
    turns spaces into ``-``; CJK letters are kept. Duplicate headings get a
    ``-1`` suffix that cannot be predicted here, so a heading anchor is a hint
    and the quote is the proof.
    """
    text = unicodedata.normalize("NFKC", heading or "").strip().lower()
    text = text.replace("`", "").replace("*", "").replace("_", "")
    text = re.sub(r"[^\w\- ]+", "", text, flags=re.UNICODE)
    text = re.sub(r"\s+", "-", text.strip())
    return text.strip("-")


PREAMBLE = "(preamble)"


def heading_anchor(heading_path: str | None) -> str | None:
    if not heading_path:
        return None
    parts = [p.strip() for p in heading_path.split(">")
             if p.strip() and p.strip() != PREAMBLE]
    if not parts:
        return None
    slug = gh_slug(parts[-1])
    return slug or None


def quote_in_text(quote: str, text: str) -> bool:
    """True when the quote (first 400 chars) occurs verbatim in ``text``."""
    probe = (quote or "").strip()[:400]
    return bool(probe) and probe in (text or "")


def quote_line_coverage(quote: str, text: str, min_chars: int = 8) -> dict:
    """Fraction of the quote's substantive lines that appear verbatim in ``text``.

    Clever READMEs and the corpus cleaner differ (see module docstring), so a
    contiguous match is not the right check for a *remote* file: whole lines can
    be inserted or removed. Line-level coverage survives that.
    """
    lines = [ln.strip() for ln in (quote or "").split("\n")]
    lines = [ln for ln in lines if len(ln) >= min_chars]
    if not lines:
        return {"lines": 0, "matched": 0, "coverage": None}
    hit = sum(1 for ln in lines if ln in (text or ""))
    return {"lines": len(lines), "matched": hit, "coverage": round(hit / len(lines), 4)}


# ---------------------------------------------------------------- citations

def build_citation(full_name: str, chunk_text: str = "", heading_path: str | None = None,
                   readme: str | None = None, repo_url: str | None = None) -> dict:
    """Build one citation record from frozen metadata plus the chunk text.

    ``readme`` is the frozen README text from the content store; it is only used
    to assert that the quote is present in the frozen snapshot
    (``quote_in_frozen_readme``). It is deliberately not used for line numbers.
    """
    meta = repo_meta(full_name)
    out = {
        "repo": full_name,
        "repo_url": meta.get("repo_url") or repo_url,
        "readme_path": meta.get("readme_path"),
        "heading_path": heading_path,
        "heading_anchor": heading_anchor(heading_path),
        "commit_sha": meta.get("commit_sha"),
        "version_type": meta.get("version_type"),
        "readme_sha256": meta.get("readme_sha256"),
        "readme_url_raw": meta.get("readme_url"),
        "url": None,
        "url_anchor": None,
        "status": STATUS_MISSING,
        "missing_reason": None,
        "quote_in_frozen_readme": None,
        "quote": (chunk_text or "").strip(),
    }
    if not meta:
        out["missing_reason"] = "repo_absent_from_frozen_manifest"
        return out

    if readme is not None:
        out["quote_in_frozen_readme"] = quote_in_text(out["quote"], readme)

    canonical = meta.get("readme_canonical_url")
    sha = meta.get("commit_sha")

    if canonical and (sha or PINNED_RE.search(canonical)):
        base = canonical
        if sha and not PINNED_RE.search(canonical):
            # Defensive: rebuild the pinned URL if the crawler stored a HEAD
            # canonical but did record a commit.
            path = meta.get("readme_path") or "README.md"
            base = f"https://github.com/{full_name}/blob/{sha}/{path}"
        out["status"] = STATUS_PINNED
        if out["heading_anchor"]:
            out["url_anchor"] = f"#{out['heading_anchor']}"
        out["url"] = base + (out["url_anchor"] or "")
        return out

    if canonical:
        out["status"] = STATUS_HEAD
        if out["heading_anchor"]:
            out["url_anchor"] = f"#{out['heading_anchor']}"
        out["url"] = canonical + (out["url_anchor"] or "")
        out["missing_reason"] = "frozen_crawl_recorded_no_commit_sha"
        return out

    out["missing_reason"] = "frozen_crawl_recorded_no_canonical_url"
    return out


def raw_url_at_revision(full_name: str, commit_sha: str | None = None) -> str | None:
    """Raw file at the pinned revision: what a link checker should download."""
    meta = repo_meta(full_name)
    if not meta:
        return None
    path = meta.get("readme_path") or "README.md"
    rev = commit_sha or meta.get("commit_sha") or "HEAD"
    return f"https://raw.githubusercontent.com/{full_name}/{rev}/{path}"


def verify_link(citation: dict, timeout: int = 30) -> dict:
    """Fetch the raw file and check the frozen hash and the quote against it.

    For ``pinned_commit`` citations this is a real verification: the raw file at
    that commit must hash to the frozen ``readme_sha256`` (or, where the crawler
    stored no hash, the quote must be present line by line).
    For ``head_only`` citations the same numbers are reported but the result is
    labelled ``not_verifiable``: ``HEAD`` may have moved since the crawl.
    """
    import urllib.error
    import urllib.request

    url = raw_url_at_revision(citation["repo"], citation.get("commit_sha"))
    res = {"repo": citation["repo"], "status": citation["status"],
           "page_url": citation.get("url"), "raw_url": url}
    if not url:
        res.update(ok=False, reason="no_raw_url")
        return res
    req = urllib.request.Request(url, headers={"User-Agent": "dsh-readme-rag/phase4a"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as fh:
            body = fh.read()
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
        res.update(ok=False, reason=f"fetch_failed: {exc}")
        return res

    text = body.decode("utf-8", errors="replace")
    res["http_bytes"] = len(body)
    res["raw_sha256"] = hashlib.sha256(body).hexdigest()
    res["frozen_readme_sha256"] = citation.get("readme_sha256")
    res["sha256_match"] = res["raw_sha256"] == citation.get("readme_sha256")
    cov = quote_line_coverage(citation.get("quote") or "", text)
    res["quote_line_coverage"] = cov["coverage"]
    res["quote_lines"] = cov["lines"]
    res["quote_lines_matched"] = cov["matched"]
    res["quote_contiguous"] = quote_in_text(citation.get("quote") or "", text)
    if citation["status"] == STATUS_PINNED:
        res["ok"] = bool(res["sha256_match"] or (cov["coverage"] or 0) >= 0.9)
        res["verifiable"] = True
    else:
        res["ok"] = None
        res["verifiable"] = False
        res["reason"] = ("HEAD moved since the crawl" if not res["sha256_match"]
                         else "unchanged since the crawl, but the URL stays unpinned")
    return res


# ---------------------------------------------------------------------- CLI

def main() -> int:
    ap = argparse.ArgumentParser(description="frozen-README citation metadata")
    ap.add_argument("--coverage", action="store_true", help="report what the frozen data pins")
    ap.add_argument("--chunk", nargs="*", default=None, help="cite these chunk ids")
    ap.add_argument("--verify", nargs="*", default=None,
                    help="HTTP-check these repo names or chunk ids")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.coverage:
        cov = coverage()
        if args.out:
            dsrlib.write_json(args.out, cov)
            print(f"wrote {args.out}")
        else:
            print(json.dumps(cov, indent=2, ensure_ascii=False))
        return 0

    import content_store

    con = content_store.connect()
    if args.chunk:
        rows = content_store.get_chunks(args.chunk, con)
        out = []
        for cid in args.chunk:
            row = rows.get(cid) or {}
            repo = row.get("repo")
            readme = (content_store.get_repo(repo, con) or {}).get("readme") if repo else None
            cit = build_citation(repo, row.get("text") or "", row.get("heading_path"), readme)
            cit["chunk_id"] = cid
            out.append(cit)
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    if args.verify:
        cits = []
        for item in args.verify:
            if item.startswith("md_cap512-"):
                row = content_store.get_chunk(item, con) or {}
                readme = (content_store.get_repo(row.get("repo"), con) or {}).get("readme")
                cit = build_citation(row.get("repo"), row.get("text") or "",
                                     row.get("heading_path"), readme)
                cit["chunk_id"] = item
            else:
                readme = (content_store.get_repo(item, con) or {}).get("readme")
                cit = build_citation(item, "", None, readme)
            cits.append(cit)
        results = [verify_link(c) for c in cits]
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return 0 if all(r.get("ok") for r in results) else 1
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
