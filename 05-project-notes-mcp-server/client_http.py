"""Connect to the server running with `python notes_server.py --http`."""

import asyncio
import json

from mcp import Client


async def main() -> None:
    async with Client("http://127.0.0.1:8000/mcp") as client:
        print("protocol:", client.protocol_version)
        result = await client.call_tool("list_notes", {})
        print("list_notes ->", json.dumps(result.structured_content, indent=2))


asyncio.run(main())
