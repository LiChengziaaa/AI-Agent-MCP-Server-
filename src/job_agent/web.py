"""Zero-dependency web UI (http.server) + JSON API.

    python -m job_agent.cli serve --port 8765
    open http://127.0.0.1:8765
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import analyze, interview_prep, rank_jobs
from .tracker import Tracker

STATIC = Path(__file__).resolve().parents[2] / "web" / "index.html"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep console quiet
        pass

    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, data: dict) -> None:
        self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            if STATIC.exists():
                self._send(200, STATIC.read_bytes(), "text/html; charset=utf-8")
            else:
                self._send(200, b"job-agent-mcp API is running", "text/plain")
        elif self.path == "/api/stats":
            tracker = Tracker()
            self._json(200, {"stats": tracker.stats(),
                             "due_followups": tracker.due_followups()})
        elif self.path == "/health":
            self._json(200, {"ok": True})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._json(400, {"error": "invalid json"})
        try:
            if self.path == "/api/analyze":
                result = analyze(payload.get("resume_text", ""), payload.get("job_text", ""),
                                 payload.get("company", ""), payload.get("role", ""))
                self._json(200, result.to_dict())
            elif self.path == "/api/rank":
                self._json(200, {"ranked": rank_jobs(payload.get("resume_text", ""),
                                                     payload.get("jobs", []))})
            elif self.path == "/api/prep":
                self._json(200, interview_prep(payload.get("resume_text", ""),
                                               payload.get("job_text", ""),
                                               payload.get("role", "")))
            elif self.path == "/api/track":
                self._json(200, Tracker().add(payload["company"], payload["role"],
                                              payload.get("platform", ""),
                                              payload.get("score")))
            else:
                self._json(404, {"error": "not found"})
        except Exception as exc:
            self._json(400, {"error": str(exc)})


def serve(port: int = 8765) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"job-agent web UI: http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    serve()
