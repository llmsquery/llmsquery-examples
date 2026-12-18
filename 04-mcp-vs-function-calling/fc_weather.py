"""Plain function calling: the app defines the tool, Ollama's model picks it, the app runs it."""
import json
import requests

OLLAMA = "http://localhost:11434/api/chat"
MODEL = "llama3.2:3b"


def get_weather(city: str, unit: str = "celsius") -> dict:
    # Hard-coded so the example runs offline. Replace with a real weather API.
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
                                       "stream": False, "options": {"temperature": 0, "seed": 42}}).json()
    msg = resp["message"]
    messages.append(msg)
    calls = msg.get("tool_calls") or []
    if not calls:
        print("answer:", msg["content"])
        break
    print("tool_calls:", json.dumps(calls))
    for call in calls:
        fn = REGISTRY.get(call["function"]["name"])
        result = fn(**call["function"]["arguments"]) if fn else {"error": "unknown tool"}
        messages.append({"role": "tool", "tool_name": call["function"]["name"],
                         "content": json.dumps(result)})
