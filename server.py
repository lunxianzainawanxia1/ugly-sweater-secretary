"""Ugly Sweater Voice Secretary — zero-dependency web server.

Runs on a Fly.io Sprite as the `http` service on port 8080.
State persists in ./data/state.json on the Sprite's disk,
so the secretary remembers everything across sleeps.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import agent

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", "8080"))


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif self.path == "/api/state":
            state = agent.load_state()
            state["connector"] = "github-gateway" if agent.github_gateway_base() else "public-fallback"
            self._send(200, json.dumps(state, ensure_ascii=False))
        elif self.path == "/healthz":
            self._send(200, "the sweater lives")
        else:
            self._send(404, json.dumps({"error": "lost in the knitwear"}))

    def do_POST(self):
        if self.path != "/api/chat":
            self._send(404, json.dumps({"error": "lost in the knitwear"}))
            return
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
            message = str(payload.get("message", "")).strip()
        except json.JSONDecodeError:
            message = ""
        if not message:
            self._send(400, json.dumps({"error": "say something, boss"}))
            return
        state = agent.load_state()
        reply = agent.handle(message, state)
        agent.save_state(state)
        state["connector"] = "github-gateway" if agent.github_gateway_base() else "public-fallback"
        self._send(200, json.dumps({"reply": reply, "state": state}, ensure_ascii=False))

    def log_message(self, fmt, *args):  # keep the Sprite logs festive but short
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    print(f"Ugly Sweater Voice Secretary knitting on :{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
