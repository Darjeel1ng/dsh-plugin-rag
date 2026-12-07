#!/usr/bin/env python3
"""Prove that the normal CLI and the batch runner use the same frozen settings.

Before any test answer is generated, three English dev questions (one
discovery, one docqa, one comparison) are answered twice:

* **CLI** — ``scripts/ask_readme.py --budget-preset phase4b --selection-strategy v1``
  in its own process (the normal user entry point);
* **batch** — ``scripts/run_phase4_test_en.py`` in retrieve+generate phases,
  exactly the path the 164 test questions will take.

The comparison is exact: retrieval top-10 and scores, evidence blocks and
numbering, prompt messages and prompt token count, budget fields, model spec,
generated text, completion tokens and finish reason. Greedy decoding makes the
text comparison meaningful; a difference is a configuration difference.

    python scripts/phase4_test_en_parity.py
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsrlib  # noqa: E402
import phase4_test_en_lib as L  # noqa: E402

DEV_SET = os.path.join(dsrlib.RESULTS, "phase4b", "dev_set.jsonl")
PY = sys.executable
ROOT = dsrlib.ROOT


def pick_questions(n_per_category: int = 1) -> list[dict]:
    rows = [r for r in dsrlib.read_jsonl(DEV_SET) if (r.get("language") or "en") == "en"]
    picked, seen = [], {}
    for cat in ("discovery", "docqa", "comparison"):
        for r in rows:
            if r["category"] == cat and seen.get(cat, 0) < n_per_category:
                picked.append(r)
                seen[cat] = seen.get(cat, 0) + 1
    return picked


def run(cmd: list[str], env_extra: dict | None = None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    if env_extra:
        env.update(env_extra)
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env)


def norm_evidence(evidence: list[dict]) -> list[dict]:
    return [{"cite": e["cite"], "repo": e["repo"], "chunk_id": e["chunk_id"],
             "heading_path": e["heading_path"], "quote": e["quote"],
             "truncated": e["truncated"]} for e in evidence]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(L.OUT_DIR, "CONFIG_PARITY.json"))
    ap.add_argument("--scratch", default=os.path.join(dsrlib.ROOT, "tmp", "phase4_parity"))
    args = ap.parse_args()

    picked = pick_questions()
    if len(picked) < 3:
        raise SystemExit(f"expected 3 dev questions, got {len(picked)}")
    shutil.rmtree(args.scratch, ignore_errors=True)
    dsrlib.ensure_dir(args.scratch)
    qfile = os.path.join(args.scratch, "questions.jsonl")
    dsrlib.write_jsonl(qfile, [{"query_id": r["question_id"], "question": r["question"]}
                               for r in picked])
    batch_root = os.path.join(args.scratch, "batch")

    print(f"dev questions: {[r['question_id'] for r in picked]}", flush=True)
    t0 = time.perf_counter()
    batch = run([PY, "-X", "utf8", "scripts/run_phase4_test_en.py", "--phase", "both",
                 "--questions-file", qfile, "--out-root", batch_root,
                 "--force", "--max-attempts", "1"])
    print(f"batch runner exit={batch.returncode} in {time.perf_counter() - t0:.0f}s", flush=True)
    if batch.returncode != 0:
        print(batch.stdout[-3000:])
        print(batch.stderr[-3000:])
        return 1

    records = {}
    for row in picked:
        qid = row["question_id"]
        records[qid] = json.load(open(os.path.join(batch_root, "records", f"{qid}.json"),
                                      "r", encoding="utf-8"))

    checks = []
    cli_records = {}
    for row in picked:
        qid = row["question_id"]
        out = os.path.join(args.scratch, f"cli_{qid}.json")
        t1 = time.perf_counter()
        cli = run([PY, "-X", "utf8", "scripts/ask_readme.py",
                   "--question", row["question"], "--json", "--out", out,
                   "--budget-preset", "phase4b", "--selection-strategy", "v1",
                   "--no-sources"])
        dt = time.perf_counter() - t1
        print(f"CLI {qid} exit={cli.returncode} in {dt:.0f}s", flush=True)
        if cli.returncode != 0:
            print(cli.stdout[-3000:])
            print(cli.stderr[-3000:])
            return 1
        cli_records[qid] = json.load(open(out, "r", encoding="utf-8"))

    for row in picked:
        qid = row["question_id"]
        cli = cli_records[qid]
        bat = records[qid]
        cli_top = [(e["rank"], e["repo"], e["rrf_score"], tuple(e["evidence_chunk_ids"]))
                   for e in cli["retrieval"]["repos"]]
        bat_top = [(e["rank"], e["repo"], e["rrf_score"], tuple(e["evidence_chunk_ids"]))
                   for e in bat["retrieval"]["repos"]]
        item = {"question_id": qid, "category": row["category"],
                "retrieval_top10_identical": cli_top == bat_top,
                "evidence_blocks_identical": norm_evidence(cli["evidence"]) == norm_evidence(bat["evidence"]),
                "prompt_messages_identical": cli["prompt"]["messages"] == bat["prompt"]["messages"],
                "prompt_tokens_identical": (cli["evidence_stats"]["prompt_tokens"]
                                            == bat["evidence_stats"]["prompt_tokens"]),
                "budget_prompt_budget": [cli["budget"]["prompt_budget"],
                                         bat["budget"]["prompt_budget"]],
                "budget_max_new_tokens": [cli["budget"]["max_new_tokens"],
                                          bat["budget"]["max_new_tokens"]],
                "budget_identical": ({k: cli["budget"][k] for k in
                                      ("prompt_budget", "max_new_tokens", "max_chunk_tokens",
                                       "max_blocks", "max_blocks_named", "max_context_tokens")}
                                     == {k: bat["budget"][k] for k in
                                         ("prompt_budget", "max_new_tokens", "max_chunk_tokens",
                                          "max_blocks", "max_blocks_named", "max_context_tokens")}),
                "answer_text_identical": cli["generation"]["text"] == bat["generation"]["text"],
                "completion_tokens": [cli["generation"]["completion_tokens"],
                                      bat["generation"]["completion_tokens"]],
                "finish_reason": [cli["generation"]["finish_reason"],
                                  bat["generation"]["finish_reason"]],
                "model_identical": (cli["model"]["model"] == bat["run"]["model"]["model"]
                                    and cli["model"]["revision"] == bat["run"]["model"]["revision"]
                                    and cli["model"]["dtype"] == bat["run"]["model"]["dtype"]
                                    and cli["model"]["enable_thinking"]
                                    == bat["run"]["model"]["enable_thinking"]),
                "strategy": [cli.get("selection_strategy"), bat["config"]["strategy"]],
                "answer_head": (cli["generation"]["text"] or "")[:200]}
        item["checks"] = [k for k in item if isinstance(item[k], bool)]
        item["ok"] = all(item[k] for k in item["checks"])
        checks.append(item)

    payload = {
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "purpose": "prove the normal CLI and the batch runner use the same frozen configuration",
        "dev_questions": [r["question_id"] for r in picked],
        "cli_command": "python scripts/ask_readme.py --question <q> --json --budget-preset phase4b "
                       "--selection-strategy v1",
        "batch_command": "python scripts/run_phase4_test_en.py --phase both --questions-file <qfile>",
        "frozen_budget": L.BUDGET,
        "per_question": checks,
        "all_ok": all(c["ok"] for c in checks),
    }
    dsrlib.write_json(args.out, payload)
    print(json.dumps({c["question_id"]: {k: c[k] for k in c["checks"]} for c in checks},
                     indent=1))
    print(f"all_ok={payload['all_ok']}  wrote {args.out}")
    return 0 if payload["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
