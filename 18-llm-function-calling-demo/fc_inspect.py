"""Inspect what goes over the wire (and into the model) for one function-calling turn."""
import json
import urllib.request

from fc_demo import MODEL, TOOLS

QUESTION = "Where are my parcels LQ1001 and LQ1002?"
OPTS = {"temperature": 0, "seed": 42}


def post(url: str, body: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer ollama"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.load(resp)


msgs = [{"role": "user", "content": QUESTION}]

print("### A. native /api/chat: assistant message")
native = post("http://localhost:11434/api/chat",
              {"model": MODEL, "messages": msgs, "tools": TOOLS, "stream": False, "options": OPTS})
print(json.dumps(native["message"], indent=2))

print("\n### B. OpenAI-compatible /v1/chat/completions: choices[0].message")
compat = post("http://localhost:11434/v1/chat/completions",
              {"model": MODEL, "messages": msgs, "tools": TOOLS, "temperature": 0, "seed": 42})
print(json.dumps(compat["choices"][0]["message"], indent=2))
print("finish_reason:", compat["choices"][0]["finish_reason"])

print("\n### C. OpenAI-compatible /v1/responses: output items")
try:
    resp_tools = [{"type": "function", **t["function"]} for t in TOOLS]  # flat Responses shape
    r = post("http://localhost:11434/v1/responses",
             {"model": MODEL, "input": QUESTION, "tools": resp_tools, "temperature": 0})
    print(json.dumps(r.get("output"), indent=2))
except Exception as exc:  # report, do not hide
    print("error:", exc)

print("\n### D. what the model actually generates (raw prompt via /api/generate, raw=true)")
tool_lines = "\n".join(json.dumps(t, separators=(",", ":")) for t in TOOLS)
raw_prompt = (
    "<|start_header_id|>system<|end_header_id|>\n\nCutting Knowledge Date: December 2023\n\n"
    "When you receive a tool call response, use the output to format an answer to the orginal "
    "user question.\n\nYou are a helpful assistant with tool calling capabilities.<|eot_id|>"
    "<|start_header_id|>user<|end_header_id|>\n\n"
    "Given the following functions, please respond with a JSON for a function call with its "
    "proper arguments that best answers the given prompt.\n\n"
    'Respond in the format {"name": function name, "parameters": dictionary of argument name '
    'and its value}. Do not use variables.\n\n'
    f"{tool_lines}\n\n{QUESTION}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n"
)
gen = post("http://localhost:11434/api/generate",
           {"model": MODEL, "prompt": raw_prompt, "raw": True, "stream": False, "options": OPTS})
print(repr(gen["response"]))
print("prompt_eval_count:", gen.get("prompt_eval_count"), "eval_count:", gen.get("eval_count"))
print("native prompt_eval_count:", native.get("prompt_eval_count"))
