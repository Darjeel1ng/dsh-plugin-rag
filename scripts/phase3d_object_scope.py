#!/usr/bin/env python3
"""Phase 3D — docQA object scope, recorded from the question text before retrieval.

For every documentation_qa test question this script extracts the object
reference(s) that actually appear in the question, then resolves each reference
against the frozen corpus:

    1. exact ``owner/repo`` in the question;
    2. exact repository basename (normalised: lowercase, punctuation removed,
       leading ``dsh-`` / ``dsh-plugin-`` / ``plugin-`` stripped);
    3. unique substring match of the reference in repository basenames;
    4. unique README title / package-name match.

A question is ``identified`` only when the reference resolves to exactly one
repository. Zero or two-or-more matches make it ``ambiguous`` — even when one of
the matches happens to be the benchmark seed, because the seed is generation
metadata and is not available to the judge.

The reference list below is a hand-curated extraction of the question text. It is
part of the pre-registered protocol: no ranking, label or seed information was
used to write it. ``--audit`` only reports, after the fact, whether the seed is
among the resolved repositories; that flag never feeds the classification.

    python scripts/phase3d_object_scope.py --build
    python scripts/phase3d_object_scope.py --dump
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402
import dsrlib  # noqa: E402

TEST = os.path.join(dsrlib.DATA, "eval_reviewed", "v2", "eval_test.jsonl")
OUT_DIR = os.path.join(dsrlib.DATA, "phase3d_test", "object_scope")
OUT = os.path.join(OUT_DIR, "docqa_object_scope.jsonl")
SUMMARY = os.path.join(OUT_DIR, "docqa_object_scope_summary.json")
TABLE = os.path.join(OUT_DIR, "docqa_object_scope.md")

# Object references extracted from the question text, one entry per query.
# ``refs`` are normalised-name candidates; ``title_refs`` are document-title
# references that cannot be resolved from a repository name.
REFS: dict[str, dict] = {
    "q-advanced_dsh_user-022": {"refs": ["dsh-openpencil"]},
    "q-advanced_dsh_user-026": {"refs": ["dsh-kernel-mesh"]},
    "q-advanced_dsh_user-031": {"refs": ["mimo-agent-tools"]},
    "q-beginner-021": {"refs": ["dsh-legal-workbench"]},
    "q-beginner-024": {"refs": ["dsh-report-studio"]},
    "q-beginner-026": {"refs": ["dsh-usage-monitor"]},
    "q-beginner-028": {"refs": ["dsh-openup-lewis"]},
    "q-beginner-029": {"refs": ["dsh-secrets"]},
    "q-beginner-031": {"refs": ["dsh-purge"]},
    "q-beginner-032": {"refs": ["dsh-plugin-adapter"]},
    "q-devops_infra-023": {"refs": ["dsh-jira"]},
    "q-devops_infra-024": {"refs": ["dsh-meter"]},
    "q-devops_infra-026": {"refs": ["web-forager"]},
    "q-devops_infra-031": {"refs": ["dsh-purge"]},
    "q-devops_infra-032": {"refs": ["dsh-abaqus"]},
    "q-devops_infra-034": {"refs": ["dsh-code-lens"]},
    "q-devops_infra-035": {"refs": ["dsh-telegram-channel-ru"]},
    "q-plugin_developer-021": {"refs": ["dsh-stock-assistant"]},
    "q-plugin_developer-022": {"refs": [], "title_refs": ["abstract plugins index"]},
    "q-plugin_developer-023": {"refs": ["dsh-plugin-discourse"]},
    "q-plugin_developer-024": {"refs": ["dsh-mcp-tavily"]},
    "q-plugin_developer-025": {"refs": ["xiaoqi"]},
    "q-plugin_developer-027": {"refs": ["dsh-plugin-balance-badge"]},
    "q-plugin_developer-028": {"refs": ["changelog-capture"]},
    "q-plugin_developer-029": {"refs": ["xc-compliance"]},
    "q-plugin_developer-030": {"refs": ["dsh-memory-keeper"]},
    "q-plugin_developer-032": {"refs": ["dsh-tui-marathon"]},
    "q-plugin_developer-033": {"refs": ["dsh-theme-frost"]},
    "q-plugin_developer-035": {"refs": ["dsh-plugin-market"]},
    "q-security_privacy-021": {"refs": ["promptwall"]},
    "q-security_privacy-023": {"refs": ["dsh-xiaozhi"]},
    "q-security_privacy-024": {"refs": ["dsh-lesson-loop"]},
    "q-security_privacy-026": {"refs": ["dsh-peer-chat"]},
    "q-security_privacy-027": {"refs": ["dsh-vm-control"]},
    "q-security_privacy-031": {"refs": ["dsh-model-sync"]},
    "q-technical_power_user-021": {"refs": ["dsh-narra-channel"]},
    "q-technical_power_user-025": {"refs": ["dsh-mcp-autoload"]},
    "q-technical_power_user-026": {"refs": ["dsh-free-web-search"]},
    "q-technical_power_user-028": {"refs": ["deadline-guard"]},
    "q-technical_power_user-030": {"refs": ["dsh-community-plugins"]},
    "q-technical_power_user-035": {"refs": ["dsh-im-hub"]},
    "q-troubleshooting-029": {"refs": ["dsh-plugin-background-compaction"]},
    "q-troubleshooting-031": {"refs": ["leppy-loop"]},
    "q-troubleshooting-032": {"refs": ["dsh-worktree"]},
    "q-troubleshooting-033": {"refs": ["dsh-doudizhu"]},
    "q-vague_requirement-021": {"refs": ["dsh-supervisor"]},
    "q-vague_requirement-023": {"refs": ["anysearch"]},
    "q-vague_requirement-024": {"refs": ["retire-this-session"]},
    "q-vague_requirement-025": {"refs": ["dsh-automation"]},
    "q-vague_requirement-026": {"refs": ["dsh-mobile-responsive"]},
    "q-vague_requirement-028": {"refs": ["dsh-seesion-copy-enhance"]},
    "q-vague_requirement-030": {"refs": ["dsh-honcho"]},
    "q-vague_requirement-031": {"refs": ["dsh-supervisor"]},
    "q-vague_requirement-032": {"refs": ["callai"]},
    "q-vague_requirement-033": {"refs": ["dsh-git-ops"]},
    "q-vague_requirement-034": {"refs": ["dsh-failover-continue"]},
    "q-vague_requirement-035": {"refs": ["dsh-livevoice"]},
    "q-web_profile-021": {"refs": ["dsh-whale-pet"]},
    "q-web_profile-023": {"refs": ["dsh-openrouter-monitor"]},
    "q-web_profile-025": {"refs": ["dsh-ollama-cloud"]},
    "q-web_profile-028": {"refs": ["dsh-growth"]},
    "q-windows_desktop-021": {"refs": ["dsh-dataset-card"]},
    "q-windows_desktop-023": {"refs": ["dsh-plugin-zn-agent-client"]},
    "q-windows_desktop-025": {"refs": ["dsh-skill-prompt-injector"]},
    "q-windows_desktop-027": {"refs": ["cost-tracker"]},
    "q-windows_desktop-028": {"refs": ["agent-plaza"]},
    "q-windows_desktop-029": {"refs": ["dsh-pages"]},
    "q-windows_desktop-030": {"refs": ["dsh-plugin-workbench"]},
    "q-windows_desktop-031": {"refs": ["dsh-plugin-development"]},
    "q-windows_desktop-033": {"refs": ["dsh-ops-kit-legacy"]},
    "q-windows_desktop-035": {"refs": ["dsh-plugin-dxpdf"]},
}

WS = re.compile(r"[^a-z0-9]+")
PREFIXES = ("dsh-plugin-", "dsh-", "plugin-", "dsh-theme-", "theme-")


def norm_name(text: str) -> str:
    return WS.sub("", (text or "").lower())


def core_name(text: str) -> str:
    t = (text or "").lower().strip()
    for p in PREFIXES:
        if t.startswith(p):
            t = t[len(p):]
            break
    return norm_name(t)


def norm_phrase(text: str) -> str:
    return " ".join((text or "").lower().split())


def load_repos() -> list[dict]:
    con = cs.connect()
    rows = [dict(r) for r in con.execute(
        "SELECT full_name, readme, description FROM repos ORDER BY full_name")]
    con.close()
    return rows


def build_index(repos: list[dict]) -> dict:
    full, base, core = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in repos:
        name = r["full_name"]
        short = name.split("/")[-1]
        full[name.lower()].append(name)
        base[norm_name(short)].append(name)
        core[core_name(short)].append(name)
    return {"full": full, "base": base, "core": core}


def resolve(ref: str, index: dict) -> dict:
    """Resolve one reference; strongest available method wins."""
    raw = ref.strip()
    if "/" in raw:
        hits = index["full"].get(raw.lower()) or []
        if hits:
            return {"ref": raw, "method": "full_name", "matches": sorted(hits)}
    n_full, n_core = norm_name(raw), core_name(raw)
    for method, key in (("basename_exact", n_full), ("basename_core", n_core)):
        hits = sorted(set(index["base"].get(key) or []) | set(index["core"].get(key) or []))
        if hits:
            return {"ref": raw, "method": method, "matches": hits}
    token = core_name(raw)
    if len(token) >= 5:
        hits = sorted({r for k, rs in index["core"].items() if token in k for r in rs})
        if hits:
            return {"ref": raw, "method": "basename_contains", "matches": hits}
    return {"ref": raw, "method": "unresolved", "matches": []}


def resolve_readme_name(ref: str, repos: list[dict]) -> dict:
    """Last resort for a package name that is not a repository basename.

    Some plugins publish under a package name that differs from the repository
    name (``dsh-openup-lewis`` lives in ``FerrariLewis/dsopen``). A name that
    occurs in exactly one README identifies that repository; a name that occurs
    in several READMEs remains ambiguous.
    """
    token = ref.strip().lower()
    if len(token) < 5:
        return {"ref": ref, "method": "readme_name", "matches": []}
    pattern = re.compile(r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])")
    hits = []
    for r in repos:
        text = (r["readme"] or "")[:20000].lower()
        if pattern.search(text):
            hits.append(r["full_name"])
    return {"ref": ref, "method": "readme_name", "matches": sorted(hits)}


def resolve_titles(title_refs: list[str], repos: list[dict]) -> list[dict]:
    """Resolve document-title references against README headings / first lines."""
    out = []
    for ref in title_refs:
        phrase = norm_phrase(ref)
        hits = []
        for r in repos:
            if phrase and phrase in norm_phrase(r["readme"][:4000]):
                hits.append(r["full_name"])
        out.append({"ref": ref, "method": "readme_title", "matches": sorted(hits)})
    return out


def classify(query: dict, resolutions: list[dict]) -> dict:
    """identified only if exactly one repository is supported by the evidence."""
    all_matches: list[str] = []
    for r in resolutions:
        if r["matches"]:
            all_matches.extend(r["matches"])
    unique = sorted(set(all_matches))
    if len(unique) == 1:
        scope = "identified"
        basis = ("question reference %r resolves to exactly one frozen repository: %s"
                 % (resolutions[0]["ref"], unique[0]))
    elif len(unique) > 1:
        scope = "ambiguous"
        basis = ("question reference resolves to %d repositories (%s); bare name / missing "
                 "owner cannot identify one object"
                 % (len(unique), ", ".join(unique[:6])))
    else:
        scope = "ambiguous"
        basis = ("no object reference in the question resolves to a repository in the frozen "
                 "corpus; the plugin is unnamed or only described generically")
    return {"object_scope": scope, "matched_repos": unique, "basis": basis}


def build() -> dict:
    dsrlib.ensure_dir(OUT_DIR)
    gate = os.path.join(dsrlib.RESULTS, "phase3d_test", "rankings")
    if os.path.isdir(gate) and any(os.scandir(gate)):
        raise SystemExit("test rankings already exist; object scope must be recorded before retrieval")
    queries = [q for q in dsrlib.read_jsonl(TEST) if q["task_type"] == "documentation_qa"]
    repos = load_repos()
    index = build_index(repos)
    rows = []
    for q in queries:
        spec = REFS.get(q["query_id"])
        if spec is None:
            raise SystemExit(f"missing pre-registered refs for {q['query_id']}")
        resolutions = [resolve(r, index) for r in spec.get("refs") or []]
        resolutions = [
            (resolve_readme_name(x["ref"], repos) if x["method"] == "unresolved" else x)
            for x in resolutions]
        resolutions += resolve_titles(spec.get("title_refs") or [], repos)
        cls = classify(q, resolutions)
        seed = (q.get("seed_repos") or [None])[0]
        rows.append({
            "schema": "phase3d-object-scope/v1",
            "query_id": q["query_id"],
            "query": q["query"],
            "subtype": q.get("subtype"),
            "object_scope": cls["object_scope"],
            "refs": resolutions,
            "matched_repos": cls["matched_repos"],
            "basis": cls["basis"],
            "audit_seed": seed,
            "audit_seed_in_matches": seed in cls["matched_repos"] if seed else None,
            "audit_note": ("seed shown only as a post-hoc diagnostic; it was not an input to "
                           "the resolution or the scope decision"),
            "recorded_before_retrieval": True,
        })
    dsrlib.write_jsonl(OUT, rows)

    summary = {
        "schema": "phase3d-object-scope-summary/v1",
        "queries": len(rows),
        "by_scope": dict(Counter(r["object_scope"] for r in rows)),
        "ambiguous_by_reason": {
            "name_collision": sum(1 for r in rows if r["object_scope"] == "ambiguous"
                                  and len(r["matched_repos"]) > 1),
            "unresolved_or_unnamed": sum(1 for r in rows if r["object_scope"] == "ambiguous"
                                         and len(r["matched_repos"]) == 0),
        },
        "identified_without_owner": sum(
            1 for r in rows if r["object_scope"] == "identified"
            and "full_name" not in {x["method"] for x in r["refs"]}),
        "audit_seed_in_matches": sum(1 for r in rows if r["audit_seed_in_matches"]),
        "method_counts": dict(Counter(x["method"] for r in rows for x in r["refs"])),
    }
    dsrlib.write_json(SUMMARY, summary)

    lines = [
        "# Phase 3D — docQA 物体范围（检索前登记）",
        "",
        f"- 记录时点：**任何 test 检索之前**；输入仅为题面与冻结语料",
        f"- 71 条 docQA：identified **{summary['by_scope'].get('identified', 0)}** / "
        f"ambiguous **{summary['by_scope'].get('ambiguous', 0)}**",
        "",
        "| query_id | scope | refs → matches | basis |",
        "|---|---|---|---|",
    ]
    for r in rows:
        refs = "; ".join(
            f"`{x['ref']}`→{len(x['matches'])}" for x in r["refs"]) or "—"
        lines.append(f"| {r['query_id']} | **{r['object_scope']}** | {refs} | {r['basis'][:120]} |")
    lines += ["", "> `audit_seed_in_matches` 只是事后诊断，不参与分类。", ""]
    with open(TABLE, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))

    freeze = {
        "freeze_version": "phase3d-object-scope-freeze/v1",
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "recorded_before_retrieval": True,
        "retrieval_artifacts_present": os.path.isdir(gate) and any(os.scandir(gate)),
        "queries": len(rows),
        "summary": summary,
        "files": [
            {"path": os.path.relpath(p, dsrlib.ROOT).replace("\\", "/"),
             "bytes": os.path.getsize(p), "sha256": dsrlib.sha256_file(p)}
            for p in (OUT, SUMMARY, TABLE)
        ],
    }
    dsrlib.write_json(os.path.join(OUT_DIR, "FREEZE.json"), freeze)
    return {"rows": len(rows), "summary": summary, "freeze": freeze["frozen_at"]}


def dump() -> None:
    for qid, spec in REFS.items():
        print(qid, spec)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--dump", action="store_true")
    args = ap.parse_args()
    dsrlib.load_frozen()
    if args.dump:
        dump()
    if args.build:
        out = build()
        print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
