#!/usr/bin/env python3
"""Build batch 06 adjudication draft from verbatim record answers."""
from __future__ import annotations

import json
import os
import re

OUT = os.path.join("results", "phase4_test_en", "adjudication_drafts", "batch_06.json")
REC = os.path.join("results", "phase4_test_en", "records")
ORDER = [
    "q-plugin_developer-027",
    "q-plugin_developer-028",
    "q-plugin_developer-029",
    "q-plugin_developer-030",
    "q-plugin_developer-032",
    "q-plugin_developer-033",
    "q-plugin_developer-035",
    "q-security_privacy-001",
    "q-security_privacy-004",
    "q-security_privacy-005",
    "q-security_privacy-006",
    "q-security_privacy-007",
]


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", (t or "")).strip()


# (query, fact, expressed, start-marker, end-marker, cited nums, excerpt, candidate, reason)
D = [
    ("q-plugin_developer-027", "F1", True,
     "**Initial Cadence**:", "[1].", [1],
     "on load, every 60 s while the page is visible, immediately when the window regains focus, and immediately when the stored account credential changes",
     None,
     "States the 60 s visible-page cadence plus focus and credential-change triggers; the on-load and pill-click triggers are omitted, but no wrong interval is given and the accept note's equivalent example is matched."),
    ("q-plugin_developer-027", "F2", True,
     "**Backoff on Failure**:", "[1].", [1],
     "a failed read retries after 15 s, then 30 s, 60 s and at most 120 s",
     None,
     "Gives the 15/30/60/120 s backoff and says an outage is not polled at the normal cadence, and the separate Reset bullet states one success resets it."),
    ("q-plugin_developer-028", "F1", True,
     "**Internal API changes leaking into SDKs:**", "[2].", [2],
     "internal API changes that leak into SDKs will occasionally surface without an entry until reported",
     None,
     "Gives the judgment-call limitation: internal API changes that leak into SDKs can surface without an entry until reported."),
    ("q-plugin_developer-028", "F2", True,
     "**Squashed or amended histories:**", "[2].", [2],
     "The diff-reconciliation is only as complete as the diff",
     None,
     "Explains the diff-reconciliation is only as complete as the diff, so squashed or amended histories cannot be reconciled."),
    ("q-plugin_developer-029", "F1", True,
     "**Not a live database or certification service:**", "[1].", [1],
     "The service returns bounded historical official safety alerts and frozen official law/guidance excerpts. It is not a live legal database, certification service or product approval.",
     None,
     "Says the connector is not a live legal database, certification service or product approval and returns bounded historical alerts and frozen official excerpts."),
    ("q-plugin_developer-029", "F2", True,
     "**No upstream model inference:**", "[1].", [1],
     "The service invokes no upstream model; inference uses the customer's own host/provider entitlements.",
     None,
     "States the service invokes no upstream model and inference uses the customer's own host/provider entitlements."),
    ("q-plugin_developer-030", "F1", False, None, None, [], "", None,
     "The answer says the passages contain no /mem command information at all, so the mirroring relationship is not stated."),
    ("q-plugin_developer-030", "F2", False, None, None, [], "", None,
     "The answer says the passages do not describe /mem tidy or /mem export, so tidy's extra archiving behaviour is not stated."),
    ("q-plugin_developer-030", "F3", False, None, None, [], "", None,
     "The answer says the passages do not describe a --force flag for export, so the flag's effect is not stated."),
    ("q-plugin_developer-032", "F1", True,
     "`autoBoot`:", "[4].", [4],
     "`autoBoot` | `true` | Play the startup opening",
     None,
     "Names autoBoot=false as the switch that stops the startup opening (and the adjacent motion bullet adds reduced/off), matching the accept note."),
    ("q-plugin_developer-032", "F2", True,
     "The `cellAspect` option controls", "[4].", [4],
     "Read host cell measurements; fall back to height / width = 2",
     None,
     "Explains cellAspect reads host cell measurements to infer font proportions, defaults to 0 and is calibrated with values such as 1.8 or 2.2."),
    ("q-plugin_developer-033", "F1", True,
     "In `dsh-theme-frost`, the `panelOpacity` key", "[1].", [1],
     "- `panelOpacity`: settings panel opacity.",
     None,
     "Correctly identifies panelOpacity as the settings-panel opacity key."),
    ("q-plugin_developer-033", "F2", True,
     "The key that decides which image", "[1].", [1],
     "`wallpaper`: which image to use when no scheme has its own.",
     None,
     "Correctly identifies wallpaper as the fallback image key when a colour scheme has no wallpaper of its own."),
    ("q-plugin_developer-035", "F1", True,
     "When installing a plugin via the **Lawrenoug", "[3].", [3],
     "**The server only accepts npm package names or GitHub repositories** (`owner/repo`); anything else is rejected (HTTP 400)",
     None,
     "States the server accepts only npm package names or owner/repo GitHub repositories and rejects anything else with HTTP 400."),
    ("q-plugin_developer-035", "F2", True,
     "A GitHub repository might fail", "[3].", [3],
     "resolves the repo's `package.json` `name` to an npm package before installing; rejects if no npm package exists",
     None,
     "Explains the GitHub source resolves the repo's package.json name to an npm package and rejects the install when no npm package exists."),
    ("q-security_privacy-001", "F1", True,
     "The **Chhlafiu4312/promptwall** repository provides", "[1].", [1],
     "It inspects untrusted tool output before the model sees it",
     "Chhlafiu4312/promptwall",
     "Names Chhlafiu4312/promptwall and attributes pre-model inspection of untrusted tool output to it, which the cited passage states."),
    ("q-security_privacy-001", "F2", True,
     "**Secret Egress Guard**:", "[1].", [1],
     "asks for approval before likely credentials enter network-capable tools",
     None,
     "States egress arguments are scanned and the call is allowed, approved or denied, matching the approval gate for secret-like values headed to a network tool."),
    ("q-security_privacy-004", "F1", True,
     "Yes, **StudyHub**", "review your performance after each round.", [3],
     "Turn your lecture slides into questions that each link back to their page",
     "EricWang1358/dsh-web-studyhub",
     "Names StudyHub as a self-hosted tutor and says it turns lecture slides into questions with round-by-round performance review."),
    ("q-security_privacy-004", "F2", True,
     "Yes, **StudyHub**", "[3].", [3],
     "your materials stay on your computer",
     None,
     "Says StudyHub keeps your materials on your computer, i.e. local storage rather than a hosted account."),
    ("q-security_privacy-004", "F3", True,
     "Yes, **StudyHub**", "[3].", [3],
     "",
     None,
     "States no accounts and no billing are required, but the cited StudyHub passage only says free/open-source and that you pay your own model usage; it never mentions accounts."),
    ("q-security_privacy-005", "F1", False, None, None, [], "", None,
     "No acceptable repository (vitaliy-bobrov/dsh-plugin-bmad-sprint-board) is named; the answer says none of the referenced projects provide such a panel."),
    ("q-security_privacy-005", "F2", False, None, None, [], "", None,
     "The answer only says other plugins are not read-only; it never states a read-only health board that never writes to the ticket store."),
    ("q-security_privacy-005", "F3", False, None, None, [], "", None,
     "The answer never states a panel whose suggested actions are copyable text."),
    ("q-security_privacy-006", "F1", True,
     "**Key Storage**:", "[1][5].", [1, 5],
     "The key is read from exactly one place: the harness credential store",
     "Momonaka/commandcode-dash",
     "The Key Storage bullet names commandcode-dash and says its API key is read from the harness credential store under COMMANDCODE_API_KEY, an acceptable provider with the requested capability."),
    ("q-security_privacy-006", "F2", True,
     "**Privacy Guarantees**:", "[3].", [3],
     "The API key is never logged, never included in a result, and never sent anywhere except the endpoint that needs it as a bearer token",
     None,
     "Quotes the guarantee that the key is never logged or sent anywhere except the endpoint that needs it, i.e. never logged and only sent to the upstream API."),
    ("q-security_privacy-007", "F1", True,
     "The plugin `initialencounter/dsh-plugin-drone` captures", "[1].", [1],
     "| `flextrek-drag` | `string[]` | Absolute paths of the files / folders dragged out of Explorer |",
     "initialencounter/dsh-plugin-drone",
     "Names initialencounter/dsh-plugin-drone and says it captures Explorer-dragged files and broadcasts their absolute paths."),
    ("q-security_privacy-007", "F2", True,
     "Its native binding", "[1].", [1],
     "Windows x64 (the `flextrek` native binding currently supports `win32-x64-msvc` only)",
     None,
     "States the native binding supports Windows x64 only, specifically win32-x64-msvc."),
]

EXTRA = {
    "q-security_privacy-006": [
        {
            "type": "unsupported_assertion",
            "sentence": "Yes, the **qing-gu-web/dsh-prompt-expansion** plugin meets your requirements. It stores the API key in the harness credential store and explicitly guarantees that the key is never logged or sent anywhere except the model endpoint:",
            "reason": "The endorsed plugin is not one of the acceptable provider integrations and its cited Privacy section [3] never says it reads the key from the harness credential store; that detail belongs to commandcode-dash ([1]) and the TUI ([5]).",
        }
    ]
}


def expand(raw: str) -> list[int]:
    out = []
    for part in re.split(r"[,，、]\s*", raw or ""):
        part = part.strip()
        m = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            if lo <= hi and hi - lo <= 20:
                out.extend(range(lo, hi + 1))
        elif part.isdigit():
            out.append(int(part))
    return sorted(set(out))


def cited(sentence: str) -> list[int]:
    return sorted({n for mm in re.finditer(r"\[([0-9][0-9,\s\-–]*)", sentence)
                   for n in expand(mm.group(1))})


def main() -> None:
    by_q: dict[str, list] = {}
    for row in D:
        by_q.setdefault(row[0], []).append(row)
    out = []
    for qid in ORDER:
        rec = json.load(open(os.path.join(REC, qid + ".json"), encoding="utf-8"))
        ans = rec["answer"]
        blocks = rec.get("evidence") or []
        facts = []
        for (_q, fid, expressed, start, end, nums, excerpt, cand, reason) in by_q[qid]:
            sentence = ""
            if expressed:
                i = ans.index(start)
                j = ans.index(end, i) + len(end)
                sentence = ans[i:j]
                assert norm(sentence) in norm(ans)
                deriv = cited(sentence)
                assert deriv == nums, (qid, fid, deriv, nums)
                if excerpt:
                    hit = None
                    for n in nums:
                        for b in blocks:
                            if b["cite"] == n and norm(excerpt) in norm(b["quote"]):
                                hit = n
                                break
                        if hit:
                            break
                    assert hit, (qid, fid, "excerpt not found in cited blocks", nums)
            row = {
                "fact_id": fid,
                "expressed": expressed,
                "answer_sentence": sentence,
                "citation_supports": bool(expressed and excerpt),
                "cited_numbers": nums,
                "cited_excerpt": excerpt if (expressed and excerpt) else "",
                "truncation_suspect": False,
                "reason": reason,
            }
            if cand:
                row["candidate_repo"] = cand
            facts.append(row)
        out.append({
            "query_id": qid,
            "facts": facts,
            "unknowns": [],
            "extra_claims": EXTRA.get(qid, []),
        })
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("wrote", OUT, "questions", len(out),
          "facts", sum(len(q["facts"]) for q in out),
          "expressed", sum(1 for q in out for f in q["facts"] if f["expressed"]),
          "citation", sum(1 for q in out for f in q["facts"] if f["citation_supports"]),
          "extra", sum(len(q["extra_claims"]) for q in out))


if __name__ == "__main__":
    main()
