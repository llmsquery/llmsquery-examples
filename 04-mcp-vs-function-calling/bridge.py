"""Bridge: MCP discovers the tools, function calling lets the model pick one, MCP executes it."""
import asyncio
import json
import sys

import requests
from mcp import Client, StdioServerParameters

OLLAMA = "http://localhost:11434/api/chat"
MODEL = "llama3.2:3b"


def to_ollama_tool(tool) -> dict:
    """Convert an MCP tool definition into the function-calling schema Ollama expects."""
    return {"type": "function", "function": {
        "name": tool.name,
        "description": tool.description or "",
        "parameters": tool.input_schema,
    }}


def chat(messages: list, tools: list) -> dict:
    body = {"model": MODEL, "messages": messages, "tools": tools, "stream": False,
            "options": {"temperature": 0, "seed": 42}}
    return requests.post(OLLAMA, json=body, timeout=300).json()["message"]


async def ask(client: Client, tools: list, question: str) -> None:
    print(f"\nuser: {question}")
    messages = [{"role": "user", "content": question}]
    for _ in range(5):  # hard cap on loop iterations
        msg = chat(messages, tools)
        messages.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls:
            print("model answer:", msg["content"])
            return
        for call in calls:
            name, args = call["function"]["name"], call["function"]["arguments"]
            print(f"model picked: {name} {json.dumps(args)}")
            result = await client.call_tool(name, args)  # executed by the MCP server
            text = result.content[0].text if result.content else ""
            print(f"mcp tools/call -> {' '.join(text.split())}")
            messages.append({"role": "tool", "tool_name": name, "content": text})


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["weather_server.py"])
    async with Client(params) as client:
        listed = await client.list_tools()
        tools = [to_ollama_tool(t) for t in listed.tools]
        print("discovered via MCP:", [t.name for t in listed.tools])
        await ask(client, tools, "What's the weather in Dhaka right now, in celsius?")
        await ask(client, tools, "What time is it in Tokyo?")


if __name__ == "__main__":
    asyncio.run(main())
