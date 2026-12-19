"""Logging proxy: forwards localhost:11500 -> Ollama on 11434, records each model request
(path, number of messages, tools sent, prompt and output tokens) to proxy-log.jsonl."""
import http.server, json, re, sys, urllib.request
UP = "http://localhost:11434"
LOG = sys.argv[1] if len(sys.argv) > 1 else "proxy-log.jsonl"
class H(http.server.BaseHTTPRequestHandler):
    def _fwd(self, method):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if method == "POST" else None
        req = urllib.request.Request(UP + self.path, data=body, method=method,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=900) as r:
            data, status, ctype = r.read(), r.status, r.headers.get("Content-Type", "application/json")
        if method == "POST" and ("chat" in self.path):
            rq = json.loads(body or b"{}")
            text = data.decode("utf-8", "replace")
            pt = re.findall(r'"(?:prompt_tokens|prompt_eval_count)":\s*(\d+)', text)
            ot = re.findall(r'"(?:completion_tokens|eval_count)":\s*(\d+)', text)
            rec = {"label": self.headers.get("X-Label", ""), "path": self.path, "stream": rq.get("stream"),
                   "messages": len(rq.get("messages", [])), "tools": len(rq.get("tools") or []),
                   "system_chars": sum(len(m.get("content") or "") for m in rq.get("messages", []) if m.get("role") == "system"),
                   "prompt_tokens": int(pt[-1]) if pt else None, "output_tokens": int(ot[-1]) if ot else None,
                   "options": rq.get("options"), "temperature": rq.get("temperature")}
            open(LOG, "a", encoding="utf-8").write(json.dumps(rec) + "\n")
        self.send_response(status); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_POST(self): self._fwd("POST")
    def do_GET(self): self._fwd("GET")
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", 11500), H).serve_forever()
