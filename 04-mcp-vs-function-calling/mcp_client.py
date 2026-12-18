"""An MCP client discovers the server's tools at runtime and calls one. No model involved."""
import asyncio
import json
import sys

from mcp import Client, StdioServerParameters


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["weather_server.py"])
    async with Client(params) as client:
        print("protocol:", client.protocol_version)
        listed = await client.list_tools()
        for tool in listed.tools:
            print("tools/list ->", json.dumps(tool.model_dump(by_alias=True, exclude_none=True)))
        result = await client.call_tool("get_weather", {"city": "Dhaka", "unit": "celsius"})
        print("tools/call ->", json.dumps(json.loads(result.content[0].text)))


asyncio.run(main())
