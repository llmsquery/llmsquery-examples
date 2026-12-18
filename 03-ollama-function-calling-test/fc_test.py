"""Real tool-calling test against local Ollama (llama3.2:3b). 18 Dec 2026.
Sends tool requests to /api/chat (native) and /v1/chat/completions (OpenAI-compatible),
temperature 0, seed 42, num_ctx 4096. Saves raw JSON responses."""
import json, time, urllib.request, sys

BASE = "http://localhost:11434"
MODEL = "llama3.2:3b"
TOOLS = [
    {"type": "function", "function": {
        "name": "get_weather",
        "description": "Get the current weather for a city.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "City name, e.g. Dhaka"},
            "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}},
            "required": ["city"]}}},
    {"type": "function", "function": {
        "name": "convert_currency",
        "description": "Convert an amount of money from one currency to another.",
        "parameters": {"type": "object", "properties": {
            "amount": {"type": "number"},
            "from_currency": {"type": "string", "description": "ISO 4217 code, e.g. USD"},
            "to_currency": {"type": "string", "description": "ISO 4217 code, e.g. EUR"}},
            "required": ["amount", "from_currency", "to_currency"]}}},
    {"type": "function", "function": {
        "name": "get_time",
        "description": "Get the current local time in an IANA time zone.",
        "parameters": {"type": "object", "properties": {
            "timezone": {"type": "string", "description": "IANA time zone, e.g. Europe/London"}},
            "required": ["timezone"]}}},
]
PROMPTS = {
    "single": "What's the weather in Dhaka right now, in celsius?",
    "parallel_same_tool": "What's the weather in Paris and in Tokyo?",
    "two_different_tools": "Convert 250 US dollars to euros, and tell me the current time in London.",
    "no_tool_needed": "What is the capital of France?",
}
OPTS = {"temperature": 0, "seed": 42, "num_ctx": 4096}

def post(path, body):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=600) as r:
        out = json.loads(r.read())
    return out, round(time.time() - t, 2)

results = {"model": MODEL, "options": OPTS, "native": {}, "openai": {}, "round_trip": None}
# warm-up load (not measured)
post("/api/chat", {"model": MODEL, "messages": [{"role": "user", "content": "hi"}], "stream": False, "options": OPTS})

for name, p in PROMPTS.items():
    out, secs = post("/api/chat", {"model": MODEL, "messages": [{"role": "user", "content": p}],
                                   "tools": TOOLS, "stream": False, "options": OPTS})
    results["native"][name] = {"prompt": p, "seconds": secs, "message": out["message"],
                               "eval_count": out.get("eval_count"), "done_reason": out.get("done_reason")}
    print("native", name, secs, json.dumps(out["message"])[:400])

for name, p in PROMPTS.items():
    out, secs = post("/v1/chat/completions", {"model": MODEL, "messages": [{"role": "user", "content": p}],
                                              "tools": TOOLS, "temperature": 0, "seed": 42})
    ch = out["choices"][0]
    results["openai"][name] = {"prompt": p, "seconds": secs, "message": ch["message"], "finish_reason": ch.get("finish_reason")}
    print("openai", name, secs, ch.get("finish_reason"), json.dumps(ch["message"])[:400])

# round trip: execute the single-call tool with a fake (illustrative) result and send it back
msgs = [{"role": "user", "content": PROMPTS["single"]}]
first = results["native"]["single"]["message"]
msgs.append(first)
for call in first.get("tool_calls", []):
    fake = {"city": "Dhaka", "temperature": 24, "unit": "celsius", "condition": "haze"}
    msgs.append({"role": "tool", "tool_name": call["function"]["name"], "content": json.dumps(fake)})
out, secs = post("/api/chat", {"model": MODEL, "messages": msgs, "tools": TOOLS, "stream": False, "options": OPTS})
results["round_trip"] = {"messages_sent": msgs, "seconds": secs, "final": out["message"]}
print("round_trip", secs, json.dumps(out["message"])[:500])

json.dump(results, open(sys.argv[1] if len(sys.argv) > 1 else "fc_results.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
