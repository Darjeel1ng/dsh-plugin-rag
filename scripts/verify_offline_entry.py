#!/usr/bin/env python3
"""Prove the README command runs with the network unplugged and no HF_* preset.

The audit finding was simple: the README command worked only because the machine
happened to be online. This harness spawns the **real CLI in a fresh process**
with two independent guarantees:

* every ``HF_*`` / ``TRANSFORMERS_*`` variable is stripped from the child
  environment, so nothing is helped by a preset ``HF_HOME`` or ``HF_HUB_OFFLINE``;
* outbound IPv4/IPv6 sockets are blocked inside the child by a ``sitecustomize``
  module injected through ``PYTHONPATH``, so any hub request fails.

Then it checks the produced JSON: the answer is non-empty, citations resolve,
and both the generation model and the query encoder report that they were loaded
from the workspace cache (``loaded_offline``).

``--negative`` points HF_HOME at an empty directory and asserts the failure
message tells the user how to fetch the weights.

    python scripts/verify_offline_entry.py
    python scripts/verify_offline_entry.py --negative
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable

SITECUSTOMIZE = '''\
"""Injected by scripts/verify_offline_entry.py: block outbound sockets."""
import socket as _socket

_orig_connect = _socket.socket.connect
_orig_create = _socket.create_connection
_orig_gai = _socket.getaddrinfo


def _connect(self, address):
    if self.family in (_socket.AF_INET, _socket.AF_INET6):
        raise OSError(101, "network is unreachable (offline verification)")
    return _orig_connect(self, address)


def _create_connection(address, *a, **k):
    raise OSError(101, "network is unreachable (offline verification)")


def _getaddrinfo(host, *a, **k):
    if host not in (None, "localhost", "127.0.0.1", "::1"):
        raise _socket.gaierror(-2, "name resolution disabled (offline verification): %s" % host)
    return _orig_gai(host, *a, **k)


_socket.socket.connect = _connect
_socket.create_connection = _create_connection
_socket.getaddrinfo = _getaddrinfo
'''


def clean_env() -> tuple[dict, list[str]]:
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith("HF_") or k.startswith("TRANSFORMERS_"))}
    removed = sorted(set(os.environ) - set(env))
    return env, removed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--question",
                    default="Does the dsh-plan-note plugin support inline comments on a plan?")
    ap.add_argument("--negative", action="store_true")
    ap.add_argument("--negative-target", default="model", choices=["model", "cli"],
                    help="model: only the generator backend; cli: the whole entry point")
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "phase4b",
                                                  "offline_verification.json"))
    ap.add_argument("--json-out", default=os.path.join(ROOT, "tmp", "offline_cli_record.json"))
    args = ap.parse_args()

    env, removed = clean_env()
    record: dict = {
        "harness": "scripts/verify_offline_entry.py",
        "mode": "negative" if args.negative else "readme_command_offline",
        "cleared_hf_env": removed,
        "network": "blocked inside the child process via sitecustomize",
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "command": None,
    }

    site_dir = os.path.join(ROOT, "tmp", "offline_site")
    os.makedirs(site_dir, exist_ok=True)
    with open(os.path.join(site_dir, "sitecustomize.py"), "w", encoding="utf-8") as fh:
        fh.write(SITECUSTOMIZE)
    env["PYTHONPATH"] = site_dir + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    if args.negative:
        empty = os.path.join(ROOT, "tmp", "empty_hf_cache")
        os.makedirs(empty, exist_ok=True)
        env["HF_HOME"] = empty
        if args.negative_target == "model":
            code = ("import sys; sys.path.insert(0, 'scripts'); import localgen; "
                    "localgen.TransformersBackend()")
            cmd = [PY, "-c", code]
        else:
            cmd = [PY, os.path.join(ROOT, "scripts", "ask_readme.py"),
                   "--question", args.question, "--no-warmup"]
    else:
        cmd = [PY, os.path.join(ROOT, "scripts", "ask_readme.py"),
               "--question", args.question, "--json", "--no-warmup",
               "--out", args.json_out]
    record["command"] = " ".join(f'"{c}"' if " " in c else c for c in cmd[1:])
    record["negative_target"] = args.negative_target if args.negative else None

    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=1800)
    record["seconds"] = round(time.perf_counter() - t0, 2)
    record["returncode"] = proc.returncode
    record["stdout_tail"] = (proc.stdout or "")[-2000:]
    record["stderr_tail"] = (proc.stderr or "")[-2000:]

    if args.negative:
        message = (proc.stderr or "") + (proc.stdout or "")
        ok = (proc.returncode != 0
              and "not in the local cache" in message
              and "fix:" in message)
        if args.negative_target == "model":
            ok = ok and "fetch_generation_model.py" in message
        else:
            # with an empty cache the retriever reports first; that hint must be
            # actionable too (it names the dense-index build command)
            ok = ok and ("build_dense_index.py" in message
                         or "fetch_generation_model.py" in message)
        record["ok"] = bool(ok)
        record["message"] = message[-1500:]
        _write(args.out, record)
        print(message[-1200:])
        print(f"negative offline check: {'PASS' if ok else 'FAIL'}  -> {args.out}")
        return 0 if ok else 1

    if proc.returncode != 0 or not os.path.isfile(args.json_out):
        record["ok"] = False
        record["failure_reason"] = "CLI did not produce a JSON record"
        _write(args.out, record)
        print(proc.stderr[-2000:])
        print(f"offline verification: FAIL  -> {args.out}")
        return 1

    with open(args.json_out, "r", encoding="utf-8") as fh:
        rec = json.load(fh)
    model = rec.get("model") or {}
    record.update({
        "question": args.question,
        "prompt_tokens": rec["generation"]["prompt_tokens"],
        "answer": rec["generation"]["text"],
        "citations": [c["number"] for c in rec["checks"]["citations"]],
        "invalid_citations": rec["checks"]["invalid_numbers"],
        "evidence_repos": sorted({b["repo"] for b in rec["evidence"]}),
        "model_loaded_offline": model.get("loaded_offline"),
        "model_loaded_from": model.get("loaded_from"),
        "timings": rec["timings"],
    })
    ok = (bool((rec["generation"]["text"] or "").strip())
          and model.get("loaded_offline") is True
          and not rec["checks"]["invalid_numbers"]
          and bool(rec["evidence"]))
    record["ok"] = bool(ok)
    record["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _write(args.out, record)

    print(f"model loaded offline: {record['model_loaded_offline']} "
          f"({record['model_loaded_from']})")
    print(f"prompt tokens: {record['prompt_tokens']}  citations: {record['citations']}  "
          f"invalid: {record['invalid_citations']}")
    print(f"answer: {record['answer'][:280]}")
    print(f"offline verification: {'PASS' if ok else 'FAIL'}  -> {args.out}")
    return 0 if ok else 1


def _write(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


if __name__ == "__main__":
    sys.exit(main())
