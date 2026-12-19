"""Check two documented guardrails of the reference servers with real calls:
1) git server started with --repository refuses a repo_path outside it;
2) fetch server refuses a loopback address by default."""
import asyncio, sys
from mcp import Client, StdioServerParameters

REPO, OTHER = sys.argv[1], sys.argv[2]

async def call(args, tool, tool_args, label):
    async with Client(StdioServerParameters(command="uvx", args=args)) as c:
        r = await c.call_tool(tool, tool_args)
        print(f"[{label}] isError={r.is_error} -> {r.content[0].text[:260]!r}")

async def main():
    await call(["mcp-server-git==2026.12.18", "--repository", REPO], "git_status", {"repo_path": OTHER}, "git outside --repository")
    await call(["mcp-server-fetch==2026.12.18"], "fetch", {"url": "http://127.0.0.1:8080/"}, "fetch loopback")

asyncio.run(main())
