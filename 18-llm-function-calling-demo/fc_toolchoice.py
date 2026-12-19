"""Does Ollama's OpenAI-compatible endpoint honour tool_choice? (It is listed as unsupported.)"""
import json, urllib.request
from fc_demo import MODEL, TOOLS
def post(body):
    req = urllib.request.Request("http://localhost:11434/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)
for choice in ["none", "required", {"type": "function", "function": {"name": "shipping_quote"}}]:
    out = post({"model": MODEL, "temperature": 0, "seed": 42, "tools": TOOLS, "tool_choice": choice,
                "messages": [{"role": "user", "content": "Where is parcel LQ1001?"}]})
    m = out["choices"][0]["message"]
    print(json.dumps(choice), "->", [(c["function"]["name"], c["function"]["arguments"]) for c in m.get("tool_calls") or []] or m["content"][:80])
