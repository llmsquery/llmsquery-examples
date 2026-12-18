import json
import requests

OLLAMA = "http://localhost:11434/api/chat"
MODEL = "llama3.2:3b"  # swap in qwen3.5:9b, gpt-oss:20b, gemma4:12b ...

def get_weather(city: str, unit: str = "celsius") -> dict:
    # Replace with a real API call. Hard-coded so the example runs offline.
    return {"city": city, "temperature": 24, "unit": unit, "condition": "haze"}

TOOLS = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get the current weather for a city.",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "City name, e.g. Dhaka"},
                "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
            },
            "required": ["city"],
        },
    },
}]
REGISTRY = {"get_weather": get_weather}

messages = [{"role": "user", "content": "What's the weather in Dhaka right now, in celsius?"}]
for _ in range(5):  # hard cap on loop iterations
    resp = requests.post(OLLAMA, json={"model": MODEL, "messages": messages, "tools": TOOLS,
                                       "stream": False, "options": {"temperature": 0}}).json()
    if "message" not in resp: print(resp); break
    msg = resp["message"]
    messages.append(msg)
    calls = msg.get("tool_calls") or []
    if not calls:
        print(msg["content"])
        break
    for call in calls:  # handle every call, not just the first
        fn = REGISTRY.get(call["function"]["name"])
        args = call["function"]["arguments"]  # a dict on /api/chat
        result = fn(**args) if fn else {"error": "unknown tool"}
        messages.append({"role": "tool", "tool_name": call["function"]["name"],
                         "content": json.dumps(result)})
