"""MCP server: one tool that reads warehouse stock. Agent-to-TOOL layer."""
import sys

from pydantic import BaseModel

from mcp.server import MCPServer

STOCK = {"KB-101": 14, "MS-202": 0}
mcp = MCPServer("warehouse")


class Stock(BaseModel):
    sku: str
    units: int


@mcp.tool()
def check_stock(sku: str) -> Stock:
    """Return units in stock for a product SKU such as "KB-101"."""
    return Stock(sku=sku, units=STOCK.get(sku, 0))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "http":
        mcp.run(transport="streamable-http", port=8765, json_response=True, stateless_http=True)
    else:
        mcp.run(transport="stdio")
