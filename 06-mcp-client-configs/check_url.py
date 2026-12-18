import asyncio
import sys

from mcp import Client


async def main(url: str) -> None:
    async with Client(url) as client:
        tools = await client.list_tools()
        print(f"{url}: protocol {client.protocol_version}, tools: {[t.name for t in tools.tools]}")


asyncio.run(main(sys.argv[1]))
