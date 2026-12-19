"""LLM function calling, full round trip, against a local Ollama server.

Standard library only. Two tools, parallel calls, argument validation and
error results sent back to the model. Tested with Ollama 0.40.22 + llama3.2:3b.
"""
import json
import sys
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2:3b"
MAX_STEPS = 5  # hard cap on model round trips per question

# ---------------------------------------------------------------- 1. the tools
PARCELS = {  # stand-in for a real courier API, so the demo runs offline
    "LQ1001": {"status": "out for delivery", "city": "Dhaka", "eta": "today 18:00"},
    "LQ1002": {"status": "held at customs", "city": "Chattogram", "eta": "unknown"},
}
RATES_PER_KG = {"bangladesh": 1.20, "india": 4.50, "germany": 11.00}


def track_parcel(tracking_id: str) -> dict:
    parcel = PARCELS.get(tracking_id.strip().upper())
    if parcel is None:
        raise LookupError(f"No parcel with tracking ID {tracking_id!r}. IDs look like LQ1001.")
    return {"tracking_id": tracking_id, **parcel}


def shipping_quote(weight_kg: float, country: str) -> dict:
    rate = RATES_PER_KG.get(country.strip().lower())
    if rate is None:
        raise LookupError(f"We do not ship to {country!r}. Supported: {sorted(RATES_PER_KG)}.")
    return {"country": country, "weight_kg": weight_kg, "price_usd": round(weight_kg * rate, 2)}


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "track_parcel",
            "description": "Get the delivery status of ONE parcel by its tracking ID. "
                           "Call once per tracking ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tracking_id": {"type": "string", "description": "Tracking ID, e.g. LQ1001"},
                },
                "required": ["tracking_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "shipping_quote",
            "description": "Get the price in USD to ship a parcel of a given weight to a country.",
            "parameters": {
                "type": "object",
                "properties": {
                    "weight_kg": {"type": "number", "description": "Parcel weight in kilograms"},
                    "country": {"type": "string", "description": "Destination country, e.g. India"},
                },
                "required": ["weight_kg", "country"],
            },
        },
    },
]
REGISTRY = {"track_parcel": track_parcel, "shipping_quote": shipping_quote}
JSON_TYPES = {"string": str, "number": (int, float), "integer": int, "boolean": bool}


# ------------------------------------------------- 2. validate model arguments
def check_args(name: str, args: dict) -> dict:
    """Minimal JSON Schema check: required fields, known fields, basic types.
    Returns cleaned args or raises ValueError with a message the model can act on."""
    schema = next(t["function"]["parameters"] for t in TOOLS if t["function"]["name"] == name)
    props = schema["properties"]
    missing = [k for k in schema["required"] if k not in args]
    if missing:
        raise ValueError(f"Missing required argument(s): {missing}")
    clean = {}
    for key, value in args.items():
        if key not in props:
            raise ValueError(f"Unknown argument {key!r}. Allowed: {sorted(props)}")
        expected = props[key]["type"]
        if expected == "number" and isinstance(value, str):
            try:
                value = float(value)  # small models often send "2.5" instead of 2.5
            except ValueError:
                raise ValueError(f"{key!r} must be a number, got {value!r}") from None
        if not isinstance(value, JSON_TYPES[expected]):
            raise ValueError(f"{key!r} must be of type {expected}, got {value!r}")
        clean[key] = value
    return clean


# ------------------------------------------------------- 3. execute one call
def run_tool_call(call: dict) -> dict:
    """Execute one tool call. Never raises: errors become a result the model can read."""
    name = call["function"]["name"]
    args = call["function"]["arguments"]
    if isinstance(args, str):  # OpenAI-style APIs send arguments as a JSON string
        args = json.loads(args)
    if name not in REGISTRY:
        return {"error": f"Unknown tool {name!r}. Available: {sorted(REGISTRY)}"}
    try:
        return {"ok": REGISTRY[name](**check_args(name, args))}
    except (ValueError, LookupError) as exc:
        return {"error": str(exc)}


# ------------------------------------------------------------ 4. the loop
def chat(messages: list) -> dict:
    body = {"model": MODEL, "messages": messages, "tools": TOOLS, "stream": False,
            "options": {"temperature": 0, "seed": 42}}
    req = urllib.request.Request(OLLAMA_URL, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.load(resp)["message"]


def ask(question: str) -> str:
    print(f"\n=== user: {question}")
    messages = [
        {"role": "system", "content": "You are a courier support assistant. Use the tools for "
                                      "parcel status and prices. If a tool returns an error, "
                                      "tell the user plainly; do not invent data."},
        {"role": "user", "content": question},
    ]
    for step in range(1, MAX_STEPS + 1):
        msg = chat(messages)
        messages.append(msg)  # keep the assistant turn, tool_calls included
        calls = msg.get("tool_calls") or []
        if not calls:
            print(f"[step {step}] final answer: {msg['content']}")
            return msg["content"]
        print(f"[step {step}] model requested {len(calls)} tool call(s):")
        for call in calls:  # handle EVERY call, not just the first
            result = run_tool_call(call)
            print(f"   -> {call['function']['name']}({json.dumps(call['function']['arguments'])})")
            print(f"   <- {json.dumps(result)}")
            messages.append({"role": "tool", "tool_name": call["function"]["name"],
                             "content": json.dumps(result)})
    return "Stopped: step limit reached."


if __name__ == "__main__":
    questions = sys.argv[1:] or [
        "Where are my parcels LQ1001 and LQ1002?",
        "How much does it cost to send a 2.5 kg parcel to India?",
        "Can you track parcel LQ9999 for me?",
    ]
    for q in questions:
        ask(q)
