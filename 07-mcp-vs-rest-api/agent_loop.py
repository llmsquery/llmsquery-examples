"""A minimal MCP host: llama3.2:3b (Ollama) chooses the tool, the MCP client calls it.
Also measures how many prompt tokens the tool definition adds."""
import asyncio
import json
import sys
import urllib.request

from mcp import Client, StdioServerParameters

OLLAMA = "http://127.0.0.1:11434/api/chat"
MODEL = "llama3.2:3b"
QUESTION = "Is the KB-101 keyboard in stock, and what does it cost?"


def chat(messages, tools=None):
    body = {"model": MODEL, "messages": messages, "stream": False, "options": {"temperature": 0}}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.load(resp)


def to_ollama(tool) -> dict:
    # MCP tool definition -> the function-calling format the model API expects
    return {"type": "function", "function": {
        "name": tool.name, "description": tool.description, "parameters": tool.input_schema}}


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["inventory_mcp.py"])
    async with Client(params) as client:
        tools = [to_ollama(t) for t in (await client.list_tools()).tools]
        user = [{"role": "user", "content": QUESTION}]

        bare = chat(user)
        first = chat(user, tools)
        print("prompt tokens without tools:", bare["prompt_eval_count"])
        print("prompt tokens with 1 MCP tool:", first["prompt_eval_count"])

        calls = first["message"].get("tool_calls", [])
        print("model asked for:", json.dumps([c["function"] for c in calls]))
        messages = user + [first["message"]]
        for call in calls:
            fn = call["function"]
            result = await client.call_tool(fn["name"], fn["arguments"])
            print("MCP tools/call ->", json.dumps(result.structured_content))
            messages.append({"role": "tool", "content": result.content[0].text})
        final = chat(messages, tools)
        print("answer:", final["message"]["content"])


asyncio.run(main())
