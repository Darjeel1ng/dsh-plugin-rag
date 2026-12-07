#!/usr/bin/env python3
"""Phase 4B regression check for the four Phase 4A audit findings.

Runs the two questions the findings came from (q1 headless-Gmail, q3 same-name
comparison) under both selectors, and checks the four findings as behaviours:

``R1``  app password and OAuth2 must be presented as *alternatives*, not as
        "OAuth2 app password".
``R2``  charonpi/dsh-mail's documented install command must appear when the
        answer talks about installing it (or the answer must say the install
        section is not in the evidence).
``R3``  the lucagiftzek headless/config-fallback passage must reach the prompt,
        and the answer must not say "nothing about headless exists".
``R4``  a provider/tool that only one repository documents must not be asserted
        for both repositories.

The Phase 4A answers are read from the preserved acceptance records and scored
with the same four checks, so the table shows 4A → new v1 → new v2 side by side.

    python scripts/run_phase4b_regressions.py
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ask_readme  # noqa: E402
import content_store  # noqa: E402
import dsrlib  # noqa: E402
import hybridlib  # noqa: E402
import localgen  # noqa: E402
import raglib  # noqa: E402

OUT_DIR = os.path.join(dsrlib.RESULTS, "phase4b")
ACC = os.path.join(dsrlib.RESULTS, "phase4a", "acceptance")

Q1 = "我想在 headless 环境里用 Gmail，有哪些 DSH 插件可选，怎么配？"
Q3 = ("Compare charonpi/dsh-mail and lucagiftzek/dsh-mail: how is each installed, "
      "which account types does each support, and does either one document headless use?")

CHARONPI_CMD = "dsh plugin --profile web add github:charonpi/dsh-mail"
HEADLESS_NEEDLE = "Without a settings service"
TZEKOS = "Tzekos"

PROMPT_BUDGET = 4000


def load_4a(qid: str) -> dict | None:
    path = os.path.join(ACC, f"{qid}.json")
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def checks(answer: str, blocks: list[dict]) -> dict:
    low = (answer or "").lower()
    blob = "\n".join(b["quote"] for b in blocks)
    blob_low = blob.lower()

    # R1 — alternatives, not "OAuth2 app password". Only applies when the answer
    # actually discusses authentication; otherwise it is n/a, not a failure.
    auth_vocab = ("app password" in low or "应用密码" in (answer or "")
                  or "oauth" in low or "认证" in (answer or ""))
    r1_mentions_both = (("app password" in low or "应用密码" in (answer or ""))
                        and ("oauth" in low))
    r1_conflated = bool(re.search(r"oauth2?\s*(?:方式|应用)?\s*应用密码|oauth2? app password", low))
    r1 = (r1_mentions_both and not r1_conflated) if auth_vocab else None

    # R2 — the documented install command for charonpi; only applies when the
    # answer talks about that repository at all.
    r2_applies = "charonpi" in low
    r2_in_prompt = CHARONPI_CMD.lower() in blob_low
    r2_in_answer = CHARONPI_CMD.lower() in low
    r2_hedged = bool(re.search(r"(not (?:in|part of) the (?:provided )?(?:evidence|passages))|"
                              r"(当前证据未包含|未提供安装段)", low))
    r2 = ((r2_in_answer or (r2_hedged and not r2_in_prompt))
          if r2_applies else None)

    # R3 — headless / settings fallback passage in prompt and reflected
    r3_in_prompt = HEADLESS_NEEDLE.lower() in blob_low
    r3_denies = bool(re.search(r"(neither|no|does not|doesn't)[^.\n]{0,60}headless", low)) or \
        bool(re.search(r"未[^。\n]{0,20}headless|headless[^。\n]{0,20}未", answer or ""))
    r3_mentions_fallback = bool(re.search(r"(settings service|配置回退|回退|falls back|fallback)",
                                          low + " " + (answer or "")))
    r3 = r3_in_prompt and not r3_denies

    # R4 — a single-repo provider list must not become "both". Sentence splitting
    # is not enough here: "Microsoft 365/Outlook.com" contains a period, so the
    # "Both ..." preamble and the provider list can land in different sentences.
    # Look at a window after every "both/either" instead.
    r4_violation = []
    for m in re.finditer(r"\b(both|either)\b|两者|两个", answer or "", re.I):
        window = (answer or "")[m.start(): m.start() + 600]
        if TZEKOS.lower() in window.lower() and re.search(r"support|account|支持|账户", window, re.I):
            r4_violation.append(window[:220])
    r4 = not r4_violation

    return {
        "R1_auth_alternatives": (None if r1 is None else bool(r1)),
        "R1_detail": {"mentions_app_password": "app password" in low,
                      "mentions_oauth": "oauth" in low,
                      "conflated_phrase": r1_conflated},
        "R2_charonpi_install_command": (None if r2 is None else bool(r2)),
        "R2_detail": {"applies": r2_applies, "in_prompt": r2_in_prompt, "in_answer": r2_in_answer,
                      "hedged": r2_hedged},
        "R3_headless_fallback": bool(r3),
        "R3_detail": {"passage_in_prompt": r3_in_prompt, "answer_denies_headless": r3_denies,
                      "answer_mentions_fallback": r3_mentions_fallback},
        "R4_single_repo_list_not_both": bool(r4),
        "R4_detail": {"violating_sentences": [s.strip()[:200] for s in r4_violation]},
    }


def run_arm(question: str, top: list[dict], backend, budget: dict, strategy: str) -> dict:
    assembled = raglib.assemble_evidence(
        top, backend, budget["prompt_budget"],
        max_chunk_tokens=budget["max_chunk_tokens"], max_blocks=budget["max_blocks"],
        max_blocks_named=budget.get("max_blocks_named", 16),
        question=question, strategy=strategy)
    blocks = assembled["blocks"]
    prompt = raglib.build_messages(question, blocks)
    generation = backend.generate(prompt, max_new_tokens=budget["max_new_tokens"])
    check = checks(generation["text"],
                   [{"quote": b["sent_text"], "repo": b["repo"]} for b in blocks])
    return {"strategy": strategy, "answer": generation["text"],
            "prompt_tokens": backend.count_tokens(prompt),
            "blocks": len(blocks),
            "evidence": raglib.evidence_table(blocks),
            "checks": check,
            "timings": {"ttft_ms": generation.get("ttft_ms"),
                        "generation_ms": generation.get("generation_ms")}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "regressions.json"))
    ap.add_argument("--prompt-budget", type=int, default=PROMPT_BUDGET)
    ap.add_argument("--rescore", action="store_true",
                    help="recompute the checks from the stored regressions.json (no GPU)")
    args = ap.parse_args()

    if args.rescore:
        return rescore(args.out)

    dsrlib.load_frozen()
    cfg = localgen.load_config()
    budget = ask_readme.resolve_budget(
        argparse.Namespace(context_tokens=None, max_new_tokens=None,
                           max_chunk_tokens=None, max_blocks=None), cfg)
    budget["prompt_budget"] = args.prompt_budget

    searcher = hybridlib.HybridSearcher()
    backend = localgen.build_backend("transformers", "qwen3_5_4b", log=lambda *a, **k: None)
    searcher.set_dense_device("cpu")
    backend.generate([{"role": "user", "content": "Reply READY."}], max_new_tokens=4)

    cases = []
    for label, question, base_qid in (("q1", Q1, "q1_multi_condition"),
                                      ("q3", Q3, "q3_cross_repo")):
        restore = searcher.set_dense_device("cuda")
        top = searcher.search(question)
        park = searcher.set_dense_device("cpu")
        original = load_4a(base_qid)
        entry = {"case": label, "question": question,
                 "retrieved": [e["repo"] for e in top],
                 "phase4a": None, "arms": {}}
        if original:
            cand = [{"quote": b["quote"], "repo": b["repo"]} for b in original["evidence"]]
            entry["phase4a"] = {
                "answer": original["generation"]["text"],
                "checks": checks(original["generation"]["text"], cand),
                "prompt_tokens": original["generation"]["prompt_tokens"],
            }
        for strategy in ("v1", "v2"):
            entry["arms"][strategy] = run_arm(question, top, backend, budget, strategy)
            print(f"[{label}/{strategy}] prompt={entry['arms'][strategy]['prompt_tokens']} "
                  f"blocks={entry['arms'][strategy]['blocks']} "
                  f"checks={ {k: v for k, v in entry['arms'][strategy]['checks'].items() if k.startswith('R') and isinstance(v, bool)} }",
                  flush=True)
        cases.append(entry)

    payload = {"phase": "4B", "kind": "phase4a-audit-regressions",
               "prompt_budget": args.prompt_budget, "cases": cases,
               "summary": _summary(cases)}
    dsrlib.write_json(args.out, payload)
    print(json.dumps(payload["summary"], indent=1))
    print(f"wrote {args.out}")
    return 0


def _summary(cases: list[dict]) -> dict:
    keys = ("R1_auth_alternatives", "R2_charonpi_install_command",
            "R3_headless_fallback", "R4_single_repo_list_not_both")
    out = {}
    for arm in ("phase4a", "v1", "v2"):
        out[arm] = {}
        for key in keys:
            vals = []
            for case in cases:
                block = case["phase4a"] if arm == "phase4a" else (case["arms"].get(arm) if case.get("arms") else None)
                if not block:
                    continue
                v = (block.get("checks") or {}).get(key)
                if v is not None:
                    vals.append(bool(v))
            out[arm][key] = {"pass": sum(vals), "applicable": len(vals),
                             "na": sum(1 for case in cases if _check(case, arm, key) is None)}
    return out


def _check(case: dict, arm: str, key: str):
    block = case["phase4a"] if arm == "phase4a" else (case["arms"].get(arm) if case.get("arms") else None)
    if not block:
        return None
    return (block.get("checks") or {}).get(key)


def rescore(path: str) -> int:
    """Recompute the checks from the stored answers/evidence (no GPU needed)."""
    with open(path, "r", encoding="utf-8") as fh:
        payload = json.load(fh)
    for case in payload["cases"]:
        if case.get("phase4a"):
            # the 4A evidence lives in the preserved acceptance record
            qid = "q1_multi_condition" if case["case"] == "q1" else "q3_cross_repo"
            acc = load_4a(qid)
            cand = ([{"quote": b["quote"], "repo": b["repo"]} for b in acc["evidence"]]
                    if acc else [{"quote": "", "repo": "lucagiftzek/dsh-mail"}])
            case["phase4a"]["checks"] = checks(case["phase4a"]["answer"], cand)
        for arm in ("v1", "v2"):
            block = case["arms"].get(arm)
            if not block:
                continue
            blocks = [{"quote": b["quote"], "repo": b["repo"]} for b in block.get("evidence") or []]
            block["checks"] = checks(block["answer"], blocks)
    payload["summary"] = _summary(payload["cases"])
    dsrlib.write_json(path, payload)
    print(json.dumps(payload["summary"], indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
