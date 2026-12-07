#!/usr/bin/env python3
"""Merge generated candidates and run automated QC.

Checks that can be automated are done here, so the human/agent validators only
spend attention on judgement calls:

  * JSONL well-formedness and required fields
  * seed repo exists in the frozen corpus
  * evidence_text really is a substring of that repo's README
  * plugin-name leakage in discovery queries
  * exact and near-duplicate queries (token Jaccard)
  * template-like openings and query length

    python scripts/merge_candidates.py

Writes data/eval/work/validated_pool.jsonl and candidates_qc.json.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402

WS_RE = re.compile(r"\s+")
REQUIRED = ["cand_id", "role", "task_type", "subtype", "query", "seed_repo",
            "difficulty", "specificity", "evidence"]

DISCOVERY_SUBTYPES = {"semantic", "technical_capability", "constrained", "lexical"}
DOC_SUBTYPES = {"installation", "configuration", "usage", "capabilities",
                "limitations", "commands", "options", "troubleshooting"}

# things that directly identify a plugin/package and must not appear in a
# plugin_discovery query
LEAK_PATTERNS = [
    re.compile(r"\bdsh-plugin-[a-z0-9-]+", re.I),
    re.compile(r"@[a-z0-9][a-z0-9._-]*/[a-z0-9][a-z0-9._-]*", re.I),
    re.compile(r"\bpackage\.json\b", re.I),
    re.compile(r"\bnpm\s+install\s+[a-z0-9@._/-]+", re.I),
    re.compile(r"github\.com/[a-z0-9._-]+/[a-z0-9._-]+", re.I),
]


def norm(s: str) -> str:
    return WS_RE.sub(" ", s or "").strip()


def token_set(s: str) -> set[str]:
    return {t for t in dsrlib.tokenize(s) if len(t) > 2}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen-dir", default=os.path.join(dsrlib.EVAL_WORK, "gen"))
    ap.add_argument("--out", default=os.path.join(dsrlib.EVAL_WORK, "validated_pool.jsonl"))
    ap.add_argument("--qc-out", default=os.path.join(dsrlib.EVAL_WORK, "candidates_qc.json"))
    args = ap.parse_args()

    frozen = dsrlib.load_frozen()
    offsets = json.load(open(os.path.join(dsrlib.WORK, "corpus_index.json"),
                             encoding="utf-8"))["offsets"]

    rows: list[dict] = []
    problems: list[dict] = []
    per_role = Counter()
    for name in sorted(os.listdir(args.gen_dir)):
        if not name.startswith("candidates_") or not name.endswith(".jsonl"):
            continue
        role = name[len("candidates_"):-len(".jsonl")]
        path = os.path.join(args.gen_dir, name)
        with open(path, "r", encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError as exc:
                    problems.append({"file": name, "line": lineno, "error": f"json: {exc}"})
                    continue
                missing = [f for f in REQUIRED if not obj.get(f)]
                if missing:
                    problems.append({"file": name, "line": lineno, "error": f"missing {missing}"})
                    continue
                obj["source_file"] = name
                rows.append(obj)
                per_role[role] += 1

    print(f"loaded {len(rows)} candidates from {len(per_role)} roles: {dict(per_role)}")
    if problems:
        print(f"{len(problems)} malformed rows skipped (first 3: {problems[:3]})")

    # ---------------------------------------------------------------- evidence check
    def readme_of(full_name: str) -> str | None:
        off = offsets.get(full_name)
        if off is None:
            return None
        with open(dsrlib.CORPUS, "rb") as fh:
            fh.seek(off)
            return json.loads(fh.readline())["readme"]

    readme_cache: dict[str, str | None] = {}

    for obj in rows:
        qc = {"evidence_verified": False, "evidence_reason": "", "leakage": [],
              "dup_of": None, "near_dup_of": None, "words": len(obj["query"].split())}
        seed = obj["seed_repo"]
        if seed not in offsets:
            qc["evidence_reason"] = "seed repo not in corpus"
        else:
            if seed not in readme_cache:
                readme_cache[seed] = readme_of(seed)
            text = norm(readme_cache[seed] or "")
            ev = obj.get("evidence") or []
            ok = False
            for e in ev:
                needle = norm(e.get("evidence_text") or "")
                if needle and (needle in text or needle[:120] in text):
                    ok = True
                    break
            qc["evidence_verified"] = ok
            if not ok:
                qc["evidence_reason"] = "evidence_text not found in seed README"

        # leakage: discovery queries must not name the plugin
        if obj["task_type"] == "plugin_discovery":
            low = obj["query"].lower()
            repo_part = seed.split("/")[-1].lower()
            leaks = []
            if repo_part and repo_part in low:
                leaks.append(f"repo name '{repo_part}'")
            for pat in LEAK_PATTERNS:
                m = pat.search(obj["query"])
                if m:
                    leaks.append(m.group(0))
            qc["leakage"] = sorted(set(leaks))
        obj["qc"] = qc

    # ---------------------------------------------------------------- duplicates
    by_key = defaultdict(list)
    for i, obj in enumerate(rows):
        by_key[norm(obj["query"]).lower()].append(i)
    for key, idxs in by_key.items():
        if len(idxs) > 1:
            for j in idxs[1:]:
                rows[j]["qc"]["dup_of"] = rows[idxs[0]]["cand_id"]

    seen: list[tuple[int, set[str]]] = []
    for i, obj in enumerate(rows):
        if obj["qc"]["dup_of"]:
            continue
        ts = token_set(obj["query"])
        for j, other in seen:
            inter = len(ts & other)
            union = len(ts | other) or 1
            if inter / union >= 0.85:
                rows[i]["qc"]["near_dup_of"] = rows[j]["cand_id"]
                break
        seen.append((i, ts))

    # ---------------------------------------------------------------- templates
    starters = Counter()
    for obj in rows:
        words = obj["query"].lower().split()
        starters[" ".join(words[:3])] += 1
    common = {s: c for s, c in starters.items() if c >= 8}
    for obj in rows:
        words = obj["query"].lower().split()
        obj["qc"]["template_starter"] = " ".join(words[:3]) if common.get(" ".join(words[:3])) else None

    dsrlib.write_jsonl(args.out, rows)

    # ---------------------------------------------------------------- summary
    def bucket(field):
        return dict(Counter(r[field] for r in rows))

    summary = {
        "dataset_id": frozen["dataset_id"],
        "candidates": len(rows),
        "per_role": dict(per_role),
        "task_type": bucket("task_type"),
        "subtype": bucket("subtype"),
        "difficulty": bucket("difficulty"),
        "malformed_rows": len(problems),
        "malformed_examples": problems[:5],
        "evidence_verified": sum(1 for r in rows if r["qc"]["evidence_verified"]),
        "evidence_failed": sum(1 for r in rows if not r["qc"]["evidence_verified"]),
        "leakage_flagged": sum(1 for r in rows if r["qc"]["leakage"]),
        "exact_duplicates": sum(1 for r in rows if r["qc"]["dup_of"]),
        "near_duplicates": sum(1 for r in rows if r["qc"]["near_dup_of"]),
        "template_flagged": sum(1 for r in rows if r["qc"]["template_starter"]),
        "words": {
            "min": min(r["qc"]["words"] for r in rows),
            "median": sorted(r["qc"]["words"] for r in rows)[len(rows) // 2],
            "max": max(r["qc"]["words"] for r in rows),
            "mean": round(sum(r["qc"]["words"] for r in rows) / len(rows), 1),
        },
        "pool_sha256": dsrlib.sha256_file(args.out),
    }
    dsrlib.write_json(args.qc_out, summary)
    print(json.dumps({k: v for k, v in summary.items()
                      if k not in ("malformed_examples", "per_role")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
