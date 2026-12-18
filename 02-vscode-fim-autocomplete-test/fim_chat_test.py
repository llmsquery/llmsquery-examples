"""L6 test: chat vs FIM request against local Ollama (llama3.2:3b). Run: python -I fim_chat_test.py"""
import json, time, urllib.request, urllib.error
BASE = "http://localhost:11434"
MODEL = "llama3.2:3b"
def post(path, body):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return r.status, json.loads(r.read()), time.time() - t
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), time.time() - t
out = {}
# 1) Chat via the OpenAI-compatible endpoint (what Copilot Custom Endpoint / Cline / twinny chat use)
chat = {"model": MODEL, "temperature": 0, "seed": 42, "messages": [
    {"role": "system", "content": "You are a coding assistant. Reply with code only."},
    {"role": "user", "content": "Write a Python function is_palindrome(s: str) -> bool that ignores case and non-alphanumeric characters."}]}
post("/api/generate", {"model": MODEL, "prompt": "hi", "stream": False, "options": {"num_predict": 1}})  # warm load
out["chat"] = post("/v1/chat/completions", chat)
# 2) FIM via native /api/generate with suffix (what Continue/twinny autocomplete use)
prefix = "def is_even(n: int) -> bool:\n    "
suffix = "\n\nprint(is_even(4))\n"
out["fim_native"] = post("/api/generate", {"model": MODEL, "prompt": prefix, "suffix": suffix, "stream": False, "options": {"temperature": 0, "seed": 42, "num_predict": 64}})
# 3) FIM via OpenAI-compatible legacy completions with suffix
out["fim_openai"] = post("/v1/completions", {"model": MODEL, "prompt": prefix, "suffix": suffix, "temperature": 0, "seed": 42, "max_tokens": 64})
# 4) Same prefix with no suffix: plain continuation
out["plain_completion"] = post("/api/generate", {"model": MODEL, "prompt": prefix, "raw": True, "stream": False, "options": {"temperature": 0, "seed": 42, "num_predict": 64}})
show = post("/api/show", {"model": MODEL})
out["capabilities"] = show[1].get("capabilities") if isinstance(show[1], dict) else show[1]
json.dump(out, open("result.json", "w"), indent=2, default=str)
for k, v in out.items():
    print("=====", k); print(json.dumps(v, indent=1, default=str)[:1500])
