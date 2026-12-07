"""Serve the DSH README interface and the frozen Phase 4 model on loopback."""
import argparse
import json
import mimetypes
import sys
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

WEB = Path(__file__).resolve().parent
sys.path.insert(0, str(WEB.parent / "scripts"))
WEB_DISCOVERY_GUIDANCE = (
    "For plugin discovery, recommend only a plugin whose own cited passage explicitly "
    "describes performing the requested task. Unless the user asks for a longer list, "
    "give one or two direct matches, each with its exact owner/repo and citation. "
    "Skip incidental keyword matches, catalogs and suggestions to search for another tool, "
    "unless searching a catalog is itself the requested task. If none match, say you "
    "could not verify a match by outputting exactly NO_DIRECT_MATCH and nothing else.\n"
)
WEB_DOCUMENTATION_GUIDANCE = (
    "Answer each part separately using the named repository's own passages. "
    "Copy installation commands exactly. For a supported or unsupported capability, "
    "cite text that explicitly confirms or rules it out. A documented workflow is "
    "only one example. If a part is undecided, answer 'unspecified in these passages' "
    "in the question's language and move on.\n"
)


def read_examples():
    path = WEB.parent / "results" / "phase4b" / "dev_set.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    by_id = {row["question_id"]: row["question"] for row in rows}
    return [
        {"title": "Send email from DSH", "kind": "Find a plugin",
         "question": "i want to find a plugin that enables dsh to send emails."},
        {"title": "Switch search engines from the composer", "kind": "Find a plugin",
         "question": "Find me a plugin that can switch search engines from the composer without opening Settings."},
        {"title": "How does context compaction change?", "kind": "Read the docs",
         "question": by_id["d4b_docqa_11"]},
        {"title": "Why does the web UI fail to start?", "kind": "Read the docs",
         "question": by_id["d4b_docqa_09"]},
    ]


class Engine:
    def __init__(self):
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.lock = threading.Lock()
        self.state = "warming"
        self.pool.submit(self.prepare)

    def prepare(self):
        try:
            import ask_readme
            from discovery import WebSearcher
            ask_readme.dsrlib.load_frozen()
            config = ask_readme.localgen.load_config()
            args = argparse.Namespace(context_tokens=None, max_new_tokens=None,
                                      max_chunk_tokens=None, max_blocks=None, budget_preset="phase4b")
            self.budget = ask_readme.resolve_budget(args, config)
            self.searcher = WebSearcher()
            self.searcher.set_dense_device("cpu")
            self.model = ask_readme.localgen.build_backend("transformers", "qwen3_5_4b")
            self.model.generate([{"role": "user", "content": "Reply with READY."}], max_new_tokens=8)
            self.searcher.set_dense_device("cuda")
            self.state = "ready"
        except Exception:
            traceback.print_exc()
            self.state = "unavailable"

    def answer(self, question):
        from ask_readme import answer_one
        try:
            record = answer_one(question, self.searcher, self.model, self.budget, strategy="named_hits_first",
                                extra_instructions=WEB_DISCOVERY_GUIDANCE,
                                named_instructions=WEB_DOCUMENTATION_GUIDANCE)
        finally:
            # Queue on the same GPU worker so the next retrieval waits its turn.
            self.pool.submit(self.prepare_next_query)
        cited = {entry["number"] for entry in record["checks"]["citations"]}
        sources = [{key: item[key] for key in (
            "cite", "repo", "heading_path", "quote", "url", "citation_status", "commit_sha", "chunk_id"
        )} for item in record["evidence"] if item["cite"] in cited]
        answer = record["generation"]["text"]
        if answer.strip().lower().startswith(("no_direct_match", "no direct match.")):
            answer = ("当前检索到的 README 片段不足以确认有插件支持这个功能。"
                      if record["question_language"] == "zh" else
                      "I couldn't verify a plugin for that task in the retrieved README excerpts.")
            sources = []
        return {"question": question, "answer": answer,
                "finish": record["generation"]["finish_reason"], "sources": sources,
                "model": record["model"]["model"], "revision": record["model"]["revision"],
                "config": "named_hits_first · document/discovery prompts · 2600 prompt / 280 output tokens",
                "timings": record["timings"]}

    def prepare_next_query(self):
        try:
            self.searcher.set_dense_device("cuda")
        except Exception:
            # answer_one retries placement before searching on the next request.
            traceback.print_exc()


class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def json(self, status, payload):
        self.send_data(status, json.dumps(payload, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/status":
            return self.json(200, {"state": self.server.engine.state})
        if path == "/api/examples":
            return self.json(200, self.server.examples)
        if path == "/":
            file = WEB / "index.html"
        elif path in {"/app.js", "/style.css"}:
            file = WEB / path[1:]
        elif path == "/assets/dsh-black-whale.png":
            file = WEB / "assets" / path[8:]
        else:
            return self.json(404, {"error": "Page not found."})
        if not file.is_file():
            return self.json(404, {"error": "File not found."})
        self.send_data(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")

    def do_POST(self):
        if urlsplit(self.path).path != "/api/ask":
            return self.json(404, {"error": "Unknown endpoint."})
        if self.headers.get_content_type() != "application/json":
            return self.json(415, {"error": "Send the question as JSON."})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 32768:
                return self.json(413, {"error": "Question is too large or missing."})
            data = json.loads(self.rfile.read(size))
            question = data.get("question") if isinstance(data, dict) else None
            if not isinstance(question, str) or not 0 < len(question.strip()) <= 4000:
                return self.json(400, {"error": "Enter a question of up to 4,000 characters."})
        except (UnicodeError, ValueError):
            return self.json(400, {"error": "Invalid question."})
        engine = self.server.engine
        if engine.state != "ready":
            return self.json(503, {"error": "The model is still starting or unavailable. Check its status and retry."})
        if not engine.lock.acquire(blocking=False):
            return self.json(409, {"error": "The GPU is answering another question. Try again shortly."})
        try:
            answer = engine.pool.submit(engine.answer, question.strip()).result()
        except Exception:
            traceback.print_exc()
            return self.json(500, {"error": "Generation failed on the host. Your question is ready to retry."})
        finally:
            engine.lock.release()
        self.json(200, answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.examples = read_examples()
        server.engine = Engine()
        print(f"DSH README: http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
