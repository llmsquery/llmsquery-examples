"""A tiny MCP host: a local Ollama model chooses tools from notes_server.py.

Needs Ollama running locally with a tool-capable model (we used llama3.2:3b).
"""

import asyncio
import json
import sys
import urllib.request
from pathlib import Path

from mcp import Client, StdioServerParameters

OLLAMA = "http://127.0.0.1:11434/api/chat"
MODEL = "llama3.2:3b"
SERVER = Path(__file__).parent / "notes_server.py"


def ollama_chat(payload: dict) -> dict:
    request = urllib.request.Request(OLLAMA, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)


async def main(question: str) -> None:
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
    async with Client(params) as mcp_client:
        # 1. Turn the server's MCP tools into Ollama's function-calling format.
        listed = await mcp_client.list_tools()
        tools = [
            {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.input_schema}}
            for t in listed.tools
        ]
        messages = [
            {"role": "system", "content": "You answer questions about the team's project notes. Always call a tool first, then answer only from what the tools returned."},
            {"role": "user", "content": question},
        ]

        # 2. Let the model pick a tool, run it through MCP, send the result back.
        for _ in range(3):
            payload = {"model": MODEL, "messages": messages, "tools": tools, "stream": False}
            reply = await asyncio.to_thread(ollama_chat, payload)
            message = reply["message"]
            messages.append(message)
            if not message.get("tool_calls"):
                print("answer:", message["content"])
                return
            for call in message["tool_calls"]:
                name, args = call["function"]["name"], call["function"]["arguments"]
                print(f"model called {name}({json.dumps(args)})")
                result = await mcp_client.call_tool(name, args)
                text = json.dumps(result.structured_content) if result.structured_content else result.content[0].text
                print("  tool returned:", text[:160])
                messages.append({"role": "tool", "content": text})


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Which vector database did we pick, and why?"))
