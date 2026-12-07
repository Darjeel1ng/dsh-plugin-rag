#!/usr/bin/env python3
"""Temporary writer for batch_068 judgments (not part of the pipeline)."""
import json
import os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "data", "phase3c", "out", "batch_068.jsonl")
JUDGE = "deepseek-flash"


def rec(pair_id, label, rationale, constraints, evidence, context_used):
    return {
        "schema": "phase3c-judgment/v1",
        "pair_id": pair_id,
        "label": label,
        "rationale": rationale,
        "constraints": constraints,
        "evidence": evidence,
        "context_used": context_used,
        "judge": JUDGE,
    }


def c(text, status, note):
    return {"constraint": text, "status": status, "note": note}


def e(chunk_id, heading_path, quote):
    return {"chunk_id": chunk_id, "heading_path": heading_path, "quote": quote}


Q8 = [
    "Counts every model invocation, including steps triggered by tool results",
    "The count is measured against a threshold",
    "The count survives compaction",
    "The count survives paging",
    "The count survives restarts",
]
Q10 = [
    "OpenAI-compatible HTTP surface exposed by the running harness",
    "GET /v1/models endpoint",
    "Streaming POST /v1/chat/completions",
    "Callable from my own scripts with a standard OpenAI client",
]

records = []

# ---------------------------------------------------------------- q-windows_desktop-008
records.append(rec(
    "q-windows_desktop-008__TsFreddie_dsh-compaction-instant",
    "not_relevant",
    "A drop-in compaction engine, not a counter: thresholdRatio here is the context-window fraction that triggers compaction, and the engine makes no model call, so no count of model invocations is kept against a threshold or persisted.",
    [
        c(Q8[0], "missing", "No invocation counter; the plugin compiles compacted checkpoints without making a model call."),
        c(Q8[1], "missing", "thresholdRatio is a context-window fraction that triggers compaction, not a threshold on invocation counts."),
        c(Q8[2], "missing", "There is no count to preserve."),
        c(Q8[3], "missing", "There is no count to preserve."),
        c(Q8[4], "missing", "There is no count to preserve."),
    ],
    [],
    "excerpt",
))

records.append(rec(
    "q-windows_desktop-008__chenmiao8563_dsh-token-ledger",
    "partially_relevant",
    "A durable ledger: it counts each completed assistant/message step (tool-loop steps included) plus each compaction/summary call, and recomputes totals from raw logs so the counts survive restarts and compaction; however, no threshold or budget is provided for the count.",
    [
        c(Q8[0], "satisfied", "Counts every completed assistant/message step (tool-loop steps included) and each compaction/summary call; failed or cancelled attempts are excluded."),
        c(Q8[1], "missing", "No threshold, quota or budget is configured; the ledger reports totals, rates and a bill."),
        c(Q8[2], "satisfied", "Compaction calls are counted explicitly and the ledger is folded from the durable session log, not the compacted context."),
        c(Q8[3], "unconfirmed", "Paging is never mentioned in the README."),
        c(Q8[4], "satisfied", "The totals are kept restart-safe, and startup backfill re-folds stored session logs."),
    ],
    [
        e("md_cap512-ac768df380ee7530", "dsh-token-ledger > Counting rules",
          "Usage is taken from `assistant/message` (a completed step) and `compaction/summary` (one compaction call)."),
        e("md_cap512-7503ac2711bebcdf", "dsh-token-ledger",
          "A ledger, not a dashboard. It folds the durable DSH session log into token\ntotals, keeps them restart-safe"),
    ],
    "full_readme",
))

records.append(rec(
    "q-windows_desktop-008__tingfeng-droid_dsh-compaction-vcc",
    "not_relevant",
    "The same LLM-free approach as dsh-compaction-instant: a drop-in dsh-compaction-basic replacement whose thresholdRatio triggers context compaction. It never routes a model and keeps no invocation counter, so nothing is counted against a threshold or persisted.",
    [
        c(Q8[0], "missing", "No invocation counter; the engine compiles checkpoints with zero model calls."),
        c(Q8[1], "missing", "thresholdRatio is a context-window fraction that triggers compaction, not a count threshold."),
        c(Q8[2], "missing", "There is no count to preserve."),
        c(Q8[3], "missing", "There is no count to preserve."),
        c(Q8[4], "missing", "There is no count to preserve."),
    ],
    [],
    "excerpt",
))

records.append(rec(
    "q-windows_desktop-008__fegnze_dsh-session-metrics",
    "partially_relevant",
    "It does count model steps from the durable session log (step/start and assistant/message, so tool-loop steps are included), but the counters are memory-only and lost when the plugin unloads or DSH restarts, and no threshold is applied to the step count.",
    [
        c(Q8[0], "satisfied", "step/start and assistant/message drive the step count, so tool-loop steps are included."),
        c(Q8[1], "missing", "No threshold or quota is applied to the counts; the row and panel only display them."),
        c(Q8[2], "unconfirmed", "Counters fold the durable log, but the README states no rule about compaction."),
        c(Q8[3], "unconfirmed", "Paging is never mentioned."),
        c(Q8[4], "missing", "Counters live in memory and are lost when the plugin unloads or DSH restarts; nothing is written to disk."),
    ],
    [
        e("md_cap512-e29b488e5e400d56", "DSH Session Metrics > Behavior",
          "The Host subscribes to `session/event` and folds the durable log into per-Session counters: `turn/start` and `step/start` drive the turn and step counts"),
        e("md_cap512-e29b488e5e400d56", "DSH Session Metrics > Behavior",
          "Counters live in memory and are lost when the plugin unloads or DSH restarts; nothing is written to disk."),
    ],
    "full_readme",
))

records.append(rec(
    "q-windows_desktop-008__windwhiterain_dsh-compaction-threshold",
    "not_relevant",
    "It makes the compaction trigger percentage per session and stores that setting durably, but it counts no model invocations: the threshold is a share of the context window, so there is no count to measure, survive compaction, or persist.",
    [
        c(Q8[0], "missing", "No counter; it only stores a per-session trigger percentage."),
        c(Q8[1], "missing", "The threshold is a share of the context window, not a threshold on invocation counts."),
        c(Q8[2], "missing", "No count is stored."),
        c(Q8[3], "missing", "No count is stored."),
        c(Q8[4], "missing", "The threshold setting survives restarts, but there is no invocation count."),
    ],
    [],
    "full_readme",
))

records.append(rec(
    "q-windows_desktop-008__Perfirstvito_dsh-compaction-micro",
    "not_relevant",
    "A micro-clear tier that replaces whitelisted, re-runnable tool results with placeholders at microThresholdRatio; it is an observer that makes no model call, so it keeps no invocation count against a threshold and has nothing durable to survive restarts.",
    [
        c(Q8[0], "missing", "No model call is made and no invocation counter exists."),
        c(Q8[1], "missing", "microThresholdRatio is a context-window fraction for clearing tool results."),
        c(Q8[2], "missing", "There is no count to preserve."),
        c(Q8[3], "missing", "There is no count to preserve."),
        c(Q8[4], "missing", "There is no count to preserve."),
    ],
    [],
    "excerpt",
))

records.append(rec(
    "q-windows_desktop-008__DeZhou123_dsh-model-orchestrator",
    "not_relevant",
    "A two-level model/channel routing plugin: its thresholds are switch margins, repeat-failure counts and a per-turn output-token budget, and its usage panel is not a durable per-invocation count, so it does not count invocations toward a threshold.",
    [
        c(Q8[0], "missing", "No per-invocation counter; the health panel reports routing and usage totals."),
        c(Q8[1], "missing", "Thresholds govern routing (switchMargin, requestRepeatThreshold) and a per-turn turnTokenBudget."),
        c(Q8[2], "missing", "No count is carried across compaction."),
        c(Q8[3], "missing", "No count is said to survive paging."),
        c(Q8[4], "missing", "No invocation tally is persisted."),
    ],
    [],
    "excerpt",
))

records.append(rec(
    "q-windows_desktop-008__Leafyezi233_dsh-model-gateway",
    "not_relevant",
    "An OpenAI-compatible model relay, not an invocation counter: its persisted statistics aggregate grouped requests and answer rates per day/hour, and direct model calls produce no statistics at all; there is no count measured against a threshold.",
    [
        c(Q8[0], "missing", "Only grouped calls are counted; direct model calls produce no statistics."),
        c(Q8[1], "missing", "The aggregate statistics have no threshold."),
        c(Q8[2], "missing", "No per-invocation count is preserved."),
        c(Q8[3], "missing", "No per-invocation count is preserved."),
        c(Q8[4], "missing", "Aggregates persist across restarts, but there is no per-invocation count."),
    ],
    [],
    "full_readme",
))

records.append(rec(
    "q-windows_desktop-008__cty-09_dsh-compact-receipt",
    "not_relevant",
    "It audits whether a compaction summary dropped user requirements, scoring extracted commitments against the summary; it records requirement fidelity, not a count of model invocations toward a threshold, so it does not serve the counting need.",
    [
        c(Q8[0], "missing", "It scores extracted requirements, not model invocations."),
        c(Q8[1], "missing", "No invocation threshold exists."),
        c(Q8[2], "missing", "No count is kept."),
        c(Q8[3], "missing", "No count is kept."),
        c(Q8[4], "missing", "No count is kept."),
    ],
    [],
    "excerpt",
))

records.append(rec(
    "q-windows_desktop-008__GooDAnDReaDY_dsh-opencode-provider",
    "partially_relevant",
    "Its request heatmap counts adapter calls including tool-loop steps and appends them to an append-only JSONL log, with quota bars and 80%/95% warnings; but only this provider's calls count (auxiliary and compaction calls are excluded) and the local count itself is not compared to a threshold.",
    [
        c(Q8[0], "missing", "Counts adapter requests including tool-loop steps, but excludes session-title/compaction calls and covers only this provider's routes; duplicates collapse."),
        c(Q8[1], "missing", "Quota bars warn at 80%/95%, but those percentages come from the provider usage endpoint; the plugin's own request count is not thresholded."),
        c(Q8[2], "satisfied", "The request log is append-only JSONL outside the compacted context."),
        c(Q8[3], "unconfirmed", "Paging is never mentioned."),
        c(Q8[4], "satisfied", "requests.jsonl persists across restarts, although the log compacts at 2 MB to the newest 5000 lines."),
    ],
    [
        e("md_cap512-029048db6de210c9", "📦 @goodandready/dsh-opencode-provider > Configure > Request heatmap",
          "each cell counts calls made through this adapter (including tool-loop steps and `Test connection`)"),
        e("md_cap512-029048db6de210c9", "📦 @goodandready/dsh-opencode-provider > Configure > Request heatmap",
          "The data is append-only metadata in `~/.dsh/storages/dsh-opencode/requests.jsonl`; it never includes prompts, responses or keys."),
    ],
    "full_readme",
))

records.append(rec(
    "q-windows_desktop-008__JoblessJoe_smart-compaction",
    "not_relevant",
    "It lets the model invoke compaction at a safe point and reports token usage against the session's context window; the thresholds are context-pressure triggers, and it keeps no count of model invocations to measure or persist.",
    [
        c(Q8[0], "missing", "No invocation counter; context_status reports token usage."),
        c(Q8[1], "missing", "Thresholds are context-pressure triggers, not count thresholds."),
        c(Q8[2], "missing", "No count is kept."),
        c(Q8[3], "missing", "No count is kept."),
        c(Q8[4], "missing", "No count is kept."),
    ],
    [],
    "excerpt",
))

records.append(rec(
    "q-windows_desktop-008__malko_dsh-malko-prefs",
    "not_relevant",
    "A personal-preferences bundle that exposes the official compaction engine's threshold/retention settings plus llama.cpp model enrichment and notifications; it collects no invocation count, so no count is measured against a threshold or survives restarts.",
    [
        c(Q8[0], "missing", "No invocation counting."),
        c(Q8[1], "missing", "The threshold settings are context-pressure settings."),
        c(Q8[2], "missing", "No count is kept."),
        c(Q8[3], "missing", "No count is kept."),
        c(Q8[4], "missing", "No count is kept."),
    ],
    [],
    "full_readme",
))

records.append(rec(
    "q-windows_desktop-008__lloydzhou_dsh-smart-compaction",
    "not_relevant",
    "A cache-first compaction engine with an adaptive cost policy: it instruments summary attempts and observed llm/stream calls for diagnostics, but states those are not a reliable call count and keeps no durable invocation count against a threshold.",
    [
        c(Q8[0], "missing", "Only summary attempts are instrumented; the README says summaryAttempts is not a model-call count."),
        c(Q8[1], "missing", "The policy uses context pressure and cost assumptions, not a count threshold."),
        c(Q8[2], "missing", "No durable count is kept."),
        c(Q8[3], "missing", "No durable count is kept."),
        c(Q8[4], "missing", "No durable count is kept."),
    ],
    [],
    "full_readme",
))

# ---------------------------------------------------------------- q-windows_desktop-010
records.append(rec(
    "q-windows_desktop-010__wangzhongyang_dsh-endpoint",
    "relevant",
    "It exposes the providers and models already configured in the running harness as an OpenAI-compatible HTTP endpoint, with GET /v1/models and streaming or non-streaming POST /v1/chat/completions, so scripts can call it instead of a stdio bridge.",
    [
        c(Q10[0], "satisfied", "The plugin runs in the DSH host and forwards every model call through ctx.llm.stream()."),
        c(Q10[1], "satisfied", "GET /v1/models lists provider/model ids plus aliases."),
        c(Q10[2], "satisfied", "POST /v1/chat/completions is documented as streaming and non-streaming."),
        c(Q10[3], "satisfied", "curl, the OpenAI Python/Node SDKs and other clients use a custom base URL."),
    ],
    [
        e("md_cap512-7f229c5c3278453a", "dsh-endpoint > HTTP API",
          "| `GET` | `/v1/models` | `provider/model` ids plus aliases |\n| `GET` | `/v1/models/{id}` | one model |\n| `POST` | `/v1/chat/completions` | streaming and non-streaming |"),
        e("md_cap512-7d1e8bbb9f5f1d9a", "dsh-endpoint",
          "The endpoint only forwards. It holds no provider credentials and never talks to a\nprovider directly: every model call goes through `ctx.llm.stream()`"),
    ],
    "full_readme",
))

records.append(rec(
    "q-windows_desktop-010__Hjay1101_dsh-plugin-voice-input",
    "not_relevant",
    "A voice-input plugin that records audio in the composer and sends it to external STT providers; the OpenAI-compatible mentions are outbound client calls to those services, not an HTTP surface that exposes the harness.",
    [
        c(Q10[0], "missing", "Only outbound calls to external STT/LLM APIs; no HTTP surface is exposed."),
        c(Q10[1], "missing", "No /v1/models endpoint is served."),
        c(Q10[2], "missing", "No chat-completions endpoint is served."),
        c(Q10[3], "missing", "Scripts cannot call the harness through this plugin."),
    ],
    [],
    "excerpt",
))

records.append(rec(
    "q-windows_desktop-010__Leafyezi233_dsh-model-gateway",
    "relevant",
    "It mounts an OpenAI-compatible /v1 interface on the running harness and forwards the already-registered models through DSH's llm service; /v1/models and /v1/chat/completions with stream: true are documented for standard OpenAI clients.",
    [
        c(Q10[0], "satisfied", "The plugin is mounted in DSH and forwards requests through the DSH llm service."),
        c(Q10[1], "satisfied", "GET /v1/models lists all registered provider models and groups."),
        c(Q10[2], "satisfied", "POST /v1/chat/completions supports stream: true; streaming responses are standard SSE ending in data: [DONE]."),
        c(Q10[3], "satisfied", "The README shows the OpenAI Python client and curl against http://127.0.0.1:3080/v1."),
    ],
    [
        e("md_cap512-b1fdbfd55d105491", "模型中转站 (@leaf233/dsh-model-gateway) > 用法",
          "| `GET` | `/v1/models` | 列出所有已注册 provider 的模型，以及你的模型分组 |\n| `POST` | `/v1/chat/completions` | 对话，支持 `stream: true` |"),
        e("md_cap512-a4999fe168d06fb9", "模型中转站 (@leaf233/dsh-model-gateway)",
          "给 DeepSeek Harness 挂一个 OpenAI 兼容的 `/v1` 接口，把 harness 里已注册的大模型（比如 `@tnnevol/dsh-codebuddy` 里的 CodeBuddy 模型）反代出去"),
    ],
    "full_readme",
))

records.append(rec(
    "q-windows_desktop-010__backrooms-yrc_dsh-openai-gateway",
    "relevant",
    "It exposes the harness as an OpenAI-compatible API server whose calls run real agent sessions, documenting POST /v1/chat/completions (stream and non-stream) and GET /v1/models for scripts and OpenAI SDKs.",
    [
        c(Q10[0], "satisfied", "It starts a plugin-owned HTTP listener on the harness host and backs every API call with a real DSH agent session."),
        c(Q10[1], "satisfied", "GET /v1/models (and /v1/models/:id) reads the dsh model catalog."),
        c(Q10[2], "satisfied", "POST /v1/chat/completions handles streaming and non-streaming; the Python sample uses stream=True."),
        c(Q10[3], "satisfied", "curl and the OpenAI Python SDK point at a custom base URL such as http://127.0.0.1:41540/v1."),
    ],
    [
        e("md_cap512-fe5547084c4e555c", "dsh-openai-gateway",
          "**Expose [DeepSeek Harness (dsh)](https://github.com/deepseek-ai/deepseek-harness) as an OpenAI-compatible API server** — `POST /v1/chat/completions` (stream + non-stream) and `GET /v1/models`."),
        e("md_cap512-42bcce6d8ffff729", "dsh-openai-gateway > 端点",
          "| POST | `/v1/chat/completions` | 流式/非流式；`max_tokens` 映射单请求输出上限 |\n| GET | `/v1/models`、`/v1/models/:id` | 从 dsh 模型目录读取，模型名为 `provider/model` |"),
    ],
    "full_readme",
))

records.append(rec(
    "q-windows_desktop-010__JsonLing_trae-cn-provider",
    "partially_relevant",
    "It mounts a standard OpenAI-compatible endpoint on the host web server with /v1/models and /v1/chat/completions (SSE when stream: true), but only for the Trae CN provider under /trae-cn/v1; the README steers other frameworks to the separate serve/gateway modes.",
    [
        c(Q10[0], "satisfied", "mountOpenAIEndpoint: true (default) mounts the endpoint on the DSH host web server."),
        c(Q10[1], "satisfied", "/trae-cn/v1/models lists the Trae models; the path carries the /trae-cn prefix."),
        c(Q10[2], "satisfied", "/trae-cn/v1/chat/completions returns SSE only for explicit stream: true."),
        c(Q10[3], "satisfied", "Any OpenAI-compatible framework can connect, though the README recommends the standalone serve/gateway modes."),
        c("Serves the harness's configured models rather than a single added provider route", "missing",
          "It serves only the Trae CN route; the harness's configured models are not exposed, and mode A's port changes on restart."),
    ],
    [
        e("md_cap512-61e3b3848d8e10c8", "trae-cn-provider > OpenAI 兼容接口",
          "| GET | `/trae-cn/v1/models` | 模型列表 |\n| POST | `/trae-cn/v1/chat/completions` | 对话（含 `reasoning_content` 与 tool calls）。**`stream` 缺省为非流式**，与 OpenAI 规范一致；只有显式 `stream: true` 才返回 SSE |"),
        e("md_cap512-24e79768fc8908eb", "trae-cn-provider > 让别的 agent 框架也用上（以 Hermes 为例）",
          "**不推荐走 A**：`127.0.0.1:<DSH端口>/trae-cn/v1` 虽然能通，但 DSH 每次重启端口都变，"),
    ],
    "full_readme",
))

records.append(rec(
    "q-windows_desktop-010__BitDG_dsh-cloud-model-providers",
    "not_relevant",
    "It adds Ant Digital MaaS and NVIDIA NIM provider routes to a DSH profile; the OpenAI-compatible endpoints it names are upstream services the adapter calls, not an HTTP surface exposed for callers.",
    [
        c(Q10[0], "missing", "It only registers provider routes; no HTTP surface is exposed."),
        c(Q10[1], "missing", "The /v1/models mentions describe upstream endpoints the adapter interrogates."),
        c(Q10[2], "missing", "No chat-completions endpoint is served."),
        c(Q10[3], "missing", "Scripts cannot call the harness through this bundle."),
    ],
    [],
    "excerpt",
))

records.append(rec(
    "q-windows_desktop-010__WooLeo1995_dsh-llm-ai",
    "not_relevant",
    "A multi-provider LLM adapter that consumes OpenAI-compatible endpoints (openai-completions); it implements the client side on the ctx.llm seam and exposes no HTTP server that scripts could call.",
    [
        c(Q10[0], "missing", "Client-side adapter only; no HTTP listener."),
        c(Q10[1], "missing", "It queries providers' /models; it does not serve /v1/models."),
        c(Q10[2], "missing", "No chat-completions endpoint is served."),
        c(Q10[3], "missing", "Scripts cannot call the harness through this adapter."),
    ],
    [],
    "excerpt",
))

records.append(rec(
    "q-windows_desktop-010__cuboteam_dsh-plugin-dit",
    "not_relevant",
    "A DIT.ai provider bundle that registers provider routes pointed at DIT's /v1/chat/completions and /v1/messages; it is a provider adapter, not an OpenAI-compatible server for external callers.",
    [
        c(Q10[0], "missing", "Provider routes only; no HTTP surface is exposed."),
        c(Q10[1], "missing", "No /v1/models endpoint is served."),
        c(Q10[2], "missing", "No chat-completions endpoint is served."),
        c(Q10[3], "missing", "Scripts cannot call the harness through this bundle."),
    ],
    [],
    "excerpt",
))

records.append(rec(
    "q-windows_desktop-010__wertyBSd_dsh-local-llm",
    "not_relevant",
    "It manages local GGUF models and runs llama-server; its /api/local-llm/* routes are management endpoints and the OpenAI-compatible chat API belongs to llama-server, not to the harness.",
    [
        c(Q10[0], "missing", "Only /api/local-llm/* management routes are exposed."),
        c(Q10[1], "missing", "No /v1/models endpoint is served by the plugin."),
        c(Q10[2], "missing", "Chat requests go to llama-server's endpoint, not a harness surface."),
        c(Q10[3], "missing", "Scripts cannot call the harness's models through this plugin."),
    ],
    [],
    "excerpt",
))

records.append(rec(
    "q-windows_desktop-010__qilin-zhu_dsh-model-relay",
    "relevant",
    "It mounts an OpenAI-compatible /v1 interface on the running harness and relays the already-registered models through DSH's llm service; /v1/models and /v1/chat/completions with stream: true are documented for any OpenAI client.",
    [
        c(Q10[0], "satisfied", "The plugin runs inside DSH and forwards requests through the DSH llm service."),
        c(Q10[1], "satisfied", "GET /v1/models lists all registered provider models."),
        c(Q10[2], "satisfied", "POST /v1/chat/completions supports stream: true and returns standard SSE ending in data: [DONE]."),
        c(Q10[3], "satisfied", "The README shows the OpenAI Python client and curl at http://127.0.0.1:3080/v1."),
    ],
    [
        e("md_cap512-7ca0395d8f7e6be9", "模型中转站 (dsh-model-relay) > 用法",
          "| `GET` | `/v1/models` | 列出所有已注册 provider 的模型 |\n| `POST` | `/v1/chat/completions` | 对话，支持 `stream: true` |"),
        e("md_cap512-ee63b0b5b69cc0b4", "模型中转站 (dsh-model-relay)",
          "给 DeepSeek Harness 挂一个 OpenAI 兼容的 `/v1` 接口，把 harness 里已注册的大模型（比如 `@tnnevol/dsh-codebuddy` 里的 CodeBuddy 模型）反代出去"),
    ],
    "full_readme",
))

records.append(rec(
    "q-windows_desktop-010__snnh_dsh-llm-service-lite",
    "not_relevant",
    "A provider-profile adapter that speaks OpenAI-compatible chat-completions and Responses to third-party endpoints and can query their /v1/models; it has no server of its own, so scripts cannot call the harness through it.",
    [
        c(Q10[0], "missing", "Adapter transports only; no HTTP surface is exposed."),
        c(Q10[1], "missing", "It queries endpoints' /v1/models listings; it does not serve one."),
        c(Q10[2], "missing", "No chat-completions endpoint is served."),
        c(Q10[3], "missing", "Scripts cannot call the harness through this adapter."),
    ],
    [],
    "excerpt",
))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    for r in records:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"wrote {len(records)} records to {OUT}")
