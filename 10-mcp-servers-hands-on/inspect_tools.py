"""Print raw tool annotations for a uvx-launched server, or list tools of a remote URL."""
import asyncio, json, sys
from mcp import Client, StdioServerParameters

async def main():
    target = sys.argv[1]
    src = target if target.startswith("http") else StdioServerParameters(command="uvx", args=sys.argv[1:])
    async with Client(src) as client:
        tools = (await client.list_tools()).tools
        print(f"{target}: protocol {client.protocol_version}, {len(tools)} tools")
        for t in tools:
            a = t.annotations.model_dump(exclude_none=True) if t.annotations else {}
            print(f"  {t.name}  annotations={json.dumps(a)}")
asyncio.run(main())
