import json
from jsonschema import validate, ValidationError
from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")  # key is required but ignored

CONVERT_SCHEMA = {
    "type": "object",
    "properties": {
        "amount": {"type": "number"},
        "from_currency": {"type": "string"},
        "to_currency": {"type": "string"},
    },
    "required": ["amount", "from_currency", "to_currency"],
}
tools = [{"type": "function", "function": {
    "name": "convert_currency",
    "description": "Convert an amount of money from one currency to another.",
    "parameters": CONVERT_SCHEMA}}]

resp = client.chat.completions.create(
    model="llama3.2:3b",
    messages=[{"role": "user", "content": "Convert 250 US dollars to euros."}],
    tools=tools,
    temperature=0,
)
for call in resp.choices[0].message.tool_calls or []:
    args = json.loads(call.function.arguments)  # a JSON *string* on /v1
    try:
        validate(args, CONVERT_SCHEMA)
    except ValidationError as e:
        print("Invalid arguments:", e.message)  # send this back to the model, or coerce
