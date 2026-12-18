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

