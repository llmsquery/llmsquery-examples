"""Smoke test: launch notes_server.py as a subprocess over stdio and call every primitive."""

import asyncio
import json
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

SERVER = Path(__file__).parent / "notes_server.py"


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
    async with Client(params) as client:
        print("protocol:", client.protocol_version)
        print("server:", client.server_info.name if client.server_info else None)

        tools = await client.list_tools()
        print("tools:", [t.name for t in tools.tools])

        result = await client.call_tool("search_notes", {"query": "pgvector", "limit": 3})
        print("search_notes ->", json.dumps(result.structured_content))

        bad = await client.call_tool("search_notes", {"query": "pgvector", "limit": 99})
        print("limit=99 -> is_error:", bad.is_error, "|", bad.content[0].text.splitlines()[2].strip())

        note = await client.read_resource("notes://release-checklist")
        print("resource first line:", note.contents[0].text.splitlines()[0])

        prompt = await client.get_prompt("summarize_note", {"name": "standup-2026-12-15"})
        print("prompt starts:", prompt.messages[0].content.text[:60])


asyncio.run(main())
