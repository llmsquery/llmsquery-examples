"""Tiny logging proxy in front of Ollama (localhost:11434 -> :11435).
Counts every HTTP request each framework sends, so LLM calls are measured
the same way for LangGraph and CrewAI. Appends one JSON line per request
to the file given as argv[1]."""
import http.server, json, sys, time, urllib.request

UPSTREAM = "http://127.0.0.1:11434"
LOG = sys.argv[1]

class H(http.server.BaseHTTPRequestHandler):
    def _fwd(self, method):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if method == "POST" else None
        t0 = time.perf_counter()
        req = urllib.request.Request(UPSTREAM + self.path, data=body, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                data, status = r.read(), r.status
                ctype = r.headers.get("Content-Type", "application/json")
        except urllib.error.HTTPError as e:
            data, status, ctype = e.read(), e.code, "application/json"
        dt = time.perf_counter() - t0
        rec = {"t": time.time(), "method": method, "path": self.path, "status": status, "secs": round(dt, 2)}
        if body:
            try:
                j = json.loads(body)
                rec["model"] = j.get("model"); rec["stream"] = j.get("stream")
                rec["n_messages"] = len(j.get("messages", [])); rec["tools"] = len(j.get("tools") or [])
                rec["request"] = j
            except Exception:
                pass
            # Ollama native API: last NDJSON line holds the token counts;
            # OpenAI-compatible /v1 API: "usage" object (or SSE chunks)
            text = data.decode("utf-8", "replace"); rec["response"] = text
            try:
                if self.path.startswith("/v1/"):
                    lines = [l[5:].strip() for l in text.splitlines() if l.startswith("data:")] or [text]
                    for l in lines:
                        if l and l != "[DONE]":
                            u = json.loads(l).get("usage")
                            if u: rec["prompt_tokens"] = u.get("prompt_tokens"); rec["output_tokens"] = u.get("completion_tokens")
                else:
                    last = json.loads(text.strip().splitlines()[-1])
                    rec["prompt_tokens"] = last.get("prompt_eval_count"); rec["output_tokens"] = last.get("eval_count")
            except Exception:
                pass
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self): self._fwd("POST")
    def do_GET(self): self._fwd("GET")
    def do_HEAD(self): self._fwd("HEAD")
    def log_message(self, *a): pass

http.server.ThreadingHTTPServer(("127.0.0.1", 11435), H).serve_forever()
