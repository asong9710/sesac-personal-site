"""Local-only server: allowlisted portfolio assets and one JSON endpoint."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from wiki_chat import ROOT, answer_question

ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/wiki-chat.js": ("wiki-chat.js", "text/javascript; charset=utf-8"),
    "/wiki-chat.css": ("wiki-chat.css", "text/css; charset=utf-8"),
}


class PortfolioServer(ThreadingHTTPServer):
    def __init__(self, port=8000, answer=answer_question):
        self.answer = answer
        super().__init__(("127.0.0.1", port), Handler)


class Handler(BaseHTTPRequestHandler):
    def emit(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, payload):
        self.emit(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                  "application/json; charset=utf-8")

    def local_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def do_GET(self):
        if not self.local_host():
            self.send_json(403, {"error": "로컬 주소에서만 열 수 있어요."})
            return
        if self.path not in ASSETS:
            self.send_json(404, {"error": "페이지를 찾을 수 없어요."})
            return
        file, mime = ASSETS[self.path]
        self.emit(200, (ROOT / file).read_bytes(), mime)

    def do_POST(self):
        origin = self.headers.get("Origin")
        if not self.local_host() or (origin and origin != "http://" + self.headers["Host"]):
            self.send_json(403, {"error": "로컬 사이트에서만 질문을 보낼 수 있어요."})
            return
        if self.path != "/api/chat":
            self.send_json(404, {"error": "페이지를 찾을 수 없어요."})
            return
        try:
            kind = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            length = int(self.headers.get("Content-Length", "0"))
            if kind != "application/json" or not 1 <= length <= 10_000:
                raise ValueError
            payload = json.loads(self.rfile.read(length))
            question = payload.get("question")
            if not isinstance(question, str) or not 1 <= len(question.strip()) <= 1000:
                raise ValueError
        except (AttributeError, ValueError, UnicodeError):
            self.send_json(400, {"error": "1~1,000자의 질문을 입력해 주세요."})
            return
        try:
            result = self.server.answer(question.strip())
        except RuntimeError as error:
            self.send_json(502, {"error": str(error)})
            return
        self.send_json(200, result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with PortfolioServer(args.port) as server:
        print(f"포트폴리오: http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
