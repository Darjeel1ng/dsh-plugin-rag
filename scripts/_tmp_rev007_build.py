#!/usr/bin/env python3
"""Build data/phase3c/revision/out/rev_007.jsonl with quote verification."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs

BATCH = os.path.join("data", "phase3c", "revision", "batches", "rev_007.json")
OUT = os.path.join("data", "phase3c", "revision", "out", "rev_007.jsonl")
JUDGE = "deepseek-flash"

R = []

R.append(dict(
    pair_id="q-technical_power_user-031__DoiiarX_dsh-weather-plugin",
    query_id="q-technical_power_user-031",
    object_match="different", answers="none", label="not_relevant",
    chunk_id="md_cap512-45c2339f4be51ad9",
    quote="Persistent DeepSeek Harness bundle wrapping the wttr.in weather API.",
    rationale=("DoiiarX/dsh-weather-plugin documents a different plugin: a wttr.in-backed bundle "
               "whose tools are `weather_query` and `weather_history`. It never mentions "
               "whaoran1018-cmd's `dsh-plugin-weather`, so it cannot name the one-shot CLI "
               "(`bin/cli.mjs` / `dsh-weather`) that the target exposes beside its MCP server."),
))

R.append(dict(
    pair_id="q-technical_power_user-031__shenmy-git_dsh-weather-plugin",
    query_id="q-technical_power_user-031",
    object_match="different", answers="none", label="not_relevant",
    chunk_id="md_cap512-da537f3f1b8413c0",
    quote="天气工具 + **沉浸式天气主题**的 DSH UI 增强插件",
    rationale=("shenmy-git/dsh-weather-plugin is a different package: a weather tool plus immersive "
               "theming/whale-pet UI plugin installed as `dsh plugin --profile web add "
               "dsh-weather-plugin`. Its name is a transposition of the target and it never mentions "
               "whaoran1018-cmd's `dsh-plugin-weather` or any one-shot CLI, so the asked CLI name is absent."),
))

R.append(dict(
    pair_id="q-technical_power_user-032__DZQJOKER_dsh-plugin-local-model",
    query_id="q-technical_power_user-032",
    object_match="different", answers="none", label="not_relevant",
    chunk_id="md_cap512-a609f61b82b8722c",
    quote="给 **DeepSeek Harness（dsh）** 用的本地模型插件：在设置里管理本地 GGUF 模型",
    rationale=("DZQJOKER/dsh-plugin-local-model documents its own plugin: a settings-page GGUF model "
               "manager that auto-starts llama.cpp and unloads after five idle minutes. It never mentions "
               "Vmarcelo49's `dsh-local-models`, so it cannot supply that plugin's per-K and per-V KV-cache "
               "launch options or say what its context slider caps against."),
))

R.append(dict(
    pair_id="q-technical_power_user-032__Leonlee114514_dsh-local-trim",
    query_id="q-technical_power_user-032",
    object_match="different", answers="none", label="not_relevant",
    chunk_id="md_cap512-60ad5ca39c229b47",
    quote="**它做什么**：把工具面、系统提示词、工具 schema 三个面同时收窄，并把注入的整份系统提示词",
    rationale=("Leonlee114514/dsh-local-trim documents a different plugin: per-provider tool mask, prompt "
               "trimming and a one-page system prompt for local backends. Its `--cache-type-k q8_0 "
               "--cache-type-v q8_0` line is a llama-server example inside that plugin's own panel docs, and "
               "the README never names Vmarcelo49's `dsh-local-models` or its context slider."),
))

R.append(dict(
    pair_id="q-technical_power_user-033__1234ab484_dsh-question",
    query_id="q-technical_power_user-033",
    object_match="different", answers="none", label="not_relevant",
    chunk_id="md_cap512-093529bb47d6657a",
    quote="给 [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)（DSH）的提问卡片插件。",
    rationale=("1234ab484/dsh-question is a different plugin: it renders model-initiated questions as an "
               "in-place answer card and only trims the shared `*_description` field. It never mentions "
               "svgop's `dsh-rich-questions` or its `ask_survey` spec, so it cannot list the per-option "
               "`description` / `insight` / `diagram` fields."),
))

R.append(dict(
    pair_id="q-technical_power_user-033__GUOZIJAN_dsh-tech-stack-survey",
    query_id="q-technical_power_user-033",
    object_match="different", answers="none", label="not_relevant",
    chunk_id="md_cap512-0a97df1fa59b6f30",
    quote="Tech-Stack Survey Plugin for DeepSeek Harness (DSH).",
    rationale=("GUOZIJAN/dsh-tech-stack-survey documents `design_stack_survey`, a tech-stack questionnaire "
               "that builds 2-5 adaptive questions x 3 options from a built-in knowledge bank. It is not "
               "svgop's `dsh-rich-questions` and never documents that plugin's survey spec, so the asked "
               "`description` / `insight` / `diagram` per-option fields are absent."),
))

R.append(dict(
    pair_id="q-technical_power_user-033__jinhuang712_dsh-survey",
    query_id="q-technical_power_user-033",
    object_match="different", answers="none", label="not_relevant",
    chunk_id="md_cap512-d4fd7fc1e1241b70",
    quote=("`do_a_survey` is a tool plugin for "
           "[DeepSeek Harness](https://github.com/deepseek-ai/DeepSeek-Harness)."),
    rationale=("jinhuang712/dsh-survey documents `do_a_survey`, a batch questionnaire whose answers come "
               "back as `{ id, selected, custom?, skipped? }`. It never mentions svgop's "
               "`dsh-rich-questions` or its survey spec, so the asked per-option `description` / `insight` / "
               "`diagram` fields are not documented here."),
))

R.append(dict(
    pair_id="q-technical_power_user-033__vb2250158_dsh-proactive-questioning",
    query_id="q-technical_power_user-033",
    object_match="different", answers="none", label="not_relevant",
    chunk_id="md_cap512-107a20c97bfa3120",
    quote="它向所有 DSH 对话全局提供 `queue_user_question`：Agent 可以在推理时把一个可选问题放进当前对话",
    rationale=("vb2250158/dsh-proactive-questioning documents a different private plugin, "
               "`queue_user_question`, whose own question/option fields are `detail` and `description`. "
               "It never mentions svgop's `dsh-rich-questions` or its survey spec, so it cannot answer which "
               "of `description` / `insight` / `diagram` that spec accepts."),
))

R.append(dict(
    pair_id="q-troubleshooting-026__trespassmk_dsh-monokai-pro",
    query_id="q-troubleshooting-026",
    object_match="different", answers="none", label="not_relevant",
    chunk_id="md_cap512-fd189590befefd83",
    quote=("**A dark UI/UX theme for the DeepSeek Harness Web GUI, ported from "
           "[Monokai Pro](https://monokai.pro/).**"),
    rationale=("trespassmk/dsh-monokai-pro documents the Monokai Pro theme bundle: six official filters "
               "offered as swatches in its own settings row. It never mentions xiaoyanzi191's "
               "`dsh-premium-themes`, its imported palettes or a palette row that can be removed, so it "
               "cannot answer the switch/remove question."),
))

R.append(dict(
    pair_id="q-troubleshooting-026__wnanbei_dsh-terminal-theme",
    query_id="q-troubleshooting-026",
    object_match="different", answers="none", label="not_relevant",
    chunk_id="md_cap512-5ae37d12903ff8cc",
    quote=("Color themes for the [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) "
           "terminal panel: choose a built-in palette, or import your own from JSON."),
    rationale=("wnanbei/dsh-terminal-theme is terminal-only colour theming: its Usage steps (Settings -> "
               "Terminal colors, then \"Follow app theme\") answer a near-identical question for a different "
               "package. The README never mentions xiaoyanzi191's `dsh-premium-themes`, so switching to its "
               "imported palettes or dropping its palette row is not documented."),
))


def norm(s: str) -> str:
    return " ".join(s.split())


batch = json.load(open(BATCH, encoding="utf-8"))
cards = {c["query_id"]: c for c in batch["cards"]}
pairs = {}
for c in batch["cards"]:
    for cand in c["candidates"]:
        pairs[cand["pair_id"]] = (c, cand)

con = cs.connect()
errors = []
records = []
for r in R:
    q, cand = pairs[r["pair_id"]]
    repo = cand["repo"]
    ch = cs.get_chunk(r["chunk_id"], con)
    readme = cs.get_repo(repo, con)["readme"] or ""
    checks = {
        "chunk_exists": ch is not None,
        "chunk_repo_matches": ch is not None and ch["repo"] == repo,
        "quote_in_chunk": ch is not None and norm(r["quote"]) in norm(ch["text"]),
        "quote_in_readme": norm(r["quote"]) in norm(readme),
        "quote_len": 12 <= len(r["quote"]) <= 400,
        "rationale_len": 8 <= len(r["rationale"]) <= 400,
        "label_enum": r["label"] in ("relevant", "partially_relevant", "not_relevant", "ambiguous"),
        "object_enum": r["object_match"] in ("same", "different", "unclear"),
        "answers_enum": r["answers"] in ("full", "partial", "none"),
    }
    bad = [k for k, v in checks.items() if not v]
    if bad:
        errors.append((r["pair_id"], bad))
        print("FAIL", r["pair_id"], bad)
        if ch is not None and not checks["quote_in_chunk"]:
            print("  chunk:", repr(ch["text"][:400]))
    records.append({
        "schema": "phase3c1-review/v1",
        "pair_id": r["pair_id"],
        "query_id": r["query_id"],
        "question_scope": "plugin_specific",
        "object_match": r["object_match"],
        "object_evidence": r["quote"],
        "answers": r["answers"],
        "label": r["label"],
        "rationale": r["rationale"],
        "evidence": [{
            "chunk_id": ch["chunk_id"],
            "heading_path": ch["heading_path"],
            "quote": r["quote"],
        }],
        "judge": JUDGE,
    })
con.close()

# coverage check: one record per candidate, in batch order
batch_order = [cand["pair_id"] for c in batch["cards"] for cand in c["candidates"]]
got_order = [r["pair_id"] for r in records]
assert sorted(batch_order) == sorted(got_order), "pair coverage mismatch"
assert len(got_order) == len(set(got_order)) == batch["n_pairs"], "duplicate or wrong count"
missing = [p for p in batch_order if p not in set(got_order)]

if errors:
    print(f"{len(errors)} record(s) failed verification; not writing")
    sys.exit(1)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    for rec in records:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

from collections import Counter
cnt = Counter(r["label"] for r in records)
mismatch = sum(1 for r in records if r["object_match"] == "different")
print(f"wrote {OUT}: {len(records)} records")
print(f"labels: {dict(cnt)}")
print(f"object_mismatch={mismatch}")
print(f"pairs={len(batch_order)} unique={len(set(got_order))} missing={missing}")
