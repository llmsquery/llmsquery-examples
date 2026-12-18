"""Launch the MCP server over stdio, list its tools and call one."""
import asyncio
import json
import sys

from mcp import Client, StdioServerParameters


def dump(model) -> dict:
    return model.model_dump(mode="json", by_alias=True, exclude_none=True)


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["inventory_mcp.py"])
    async with Client(params) as client:
        print("protocol:", client.protocol_version)
        tools = dump(await client.list_tools())["tools"]
        print("tools/list ->", json.dumps(tools, indent=2))
        print("chars:", len(json.dumps(tools, separators=(",", ":"))))
        ok = await client.call_tool("get_product", {"sku": "KB-101"})
        print("tools/call KB-101 ->", json.dumps(dump(ok)["structuredContent"]), "isError:", ok.is_error)
        bad = await client.call_tool("get_product", {"sku": "XX-1"})
        print("tools/call XX-1 ->", bad.content[0].text, "isError:", bad.is_error)


asyncio.run(main())
