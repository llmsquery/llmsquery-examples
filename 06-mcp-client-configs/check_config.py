"""Launch every stdio server in an MCP client config file the way a client would,
then list its tools and call one. Usage: python check_config.py <config.json>"""
import asyncio
import json
import os
import sys

from mcp import Client, StdioServerParameters


async def check(name: str, entry: dict) -> None:
    if "command" not in entry:
        print(f"[{name}] skipped: remote server ({entry.get('url')})")
        return
    params = StdioServerParameters(
        command=entry["command"],
        args=entry.get("args", []),
        env={**os.environ, **entry.get("env", {})},
    )
    async with Client(params) as client:
        tools = await client.list_tools()
        print(f"[{name}] protocol {client.protocol_version}, "
              f"tools: {[t.name for t in tools.tools]}")
        result = await client.call_tool("add_note", {"title": "setup", "body": "it works"})
        print(f"[{name}] add_note -> {result.content[0].text}")


async def main(path: str) -> None:
    with open(path, encoding="utf-8") as f:
        config = json.load(f)
    servers = config.get("mcpServers") or config.get("servers") or {}
    print(f"{os.path.basename(path)}: {len(servers)} server(s)")
    for name, entry in servers.items():
        await check(name, entry)


asyncio.run(main(sys.argv[1]))
