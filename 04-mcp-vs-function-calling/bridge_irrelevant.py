"""Same bridge, a question that needs no tool: does the model still call one?"""
import asyncio, sys
from mcp import Client, StdioServerParameters
from bridge import ask, to_ollama_tool

async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["weather_server.py"])
    async with Client(params) as client:
        tools = [to_ollama_tool(t) for t in (await client.list_tools()).tools]
        await ask(client, tools, "What is the capital of France?")

asyncio.run(main())
