"""Repeat the prompt-token measurement and isolate the per-tool cost (llama3.2:3b via Ollama)."""
import copy
import json
import urllib.request

with open("tool_def.json") as f:
    TOOL = json.load(f)
USER = [{"role": "user", "content": "Is the KB-101 keyboard in stock, and what does it cost?"}]


def prompt_tokens(tools):
    body = {"model": "llama3.2:3b", "messages": USER, "stream": False,
            "options": {"temperature": 0, "num_predict": 1}}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["prompt_eval_count"]


second = copy.deepcopy(TOOL)
second["function"]["name"] = "get_product_copy"
for run in (1, 2):
    print(f"run {run}: no tools={prompt_tokens(None)}  1 tool={prompt_tokens([TOOL])}  2 tools={prompt_tokens([TOOL, second])}")
print("tool definition (compact JSON):", len(json.dumps(TOOL, separators=(",", ":"))), "characters")
