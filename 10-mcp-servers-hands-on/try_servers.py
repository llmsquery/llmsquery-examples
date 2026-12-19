"""Launch official reference MCP servers with uvx (stdio), list their tools with the
official Python SDK Client (mcp 2.3.0), and make one safe call to each.
Usage: python try_servers.py <path-to-throwaway-git-repo>"""
import asyncio
import sys

from mcp import Client, StdioServerParameters

REPO = sys.argv[1]
SERVERS = {
    "git":   (["mcp-server-git==2026.12.18", "--repository", REPO], "git_status", {"repo_path": REPO}),
    "fetch": (["mcp-server-fetch==2026.12.18"], "fetch", {"url": "https://example.com", "max_length": 300}),
    "time":  (["mcp-server-time==2026.12.18"], "get_current_time", {"timezone": "Asia/Dhaka"}),
}


async def try_server(name, args, tool, tool_args):
    params = StdioServerParameters(command="uvx", args=args)
    async with Client(params) as client:
        tools = (await client.list_tools()).tools
        print(f"[{name}] protocol {client.protocol_version}, {len(tools)} tools:")
        for t in tools:
            a = t.annotations
            ro = "read-only" if a and a.read_only_hint else "writes"
            print(f"    {t.name:<20} {ro}")
        result = await client.call_tool(tool, tool_args)
        text = result.content[0].text if result.content else ""
        print(f"[{name}] {tool} -> {text[:300]!r}")


async def main():
    for name, (args, tool, tool_args) in SERVERS.items():
        try:
            await try_server(name, args, tool, tool_args)
        except Exception as e:  # report failures honestly
            print(f"[{name}] FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
