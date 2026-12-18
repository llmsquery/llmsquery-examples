"""An MCP server that wraps the inventory REST API as one tool."""
import json
import sys
import urllib.error
import urllib.request

from pydantic import BaseModel

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

API = "http://127.0.0.1:8080"
mcp = MCPServer("inventory")


class Product(BaseModel):
    sku: str
    name: str
    price_usd: float
    stock: int


@mcp.tool()
def get_product(sku: str) -> Product:
    """Look up a product by SKU (e.g. "KB-101"). Returns name, USD price and units in stock. Call this before telling a user whether an item is available."""
    try:
        with urllib.request.urlopen(f"{API}/products/{sku}", timeout=5) as resp:
            return Product(**json.load(resp))
    except urllib.error.HTTPError as err:
        raise ToolError(f"No product with SKU {sku!r} (HTTP {err.code})") from err


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "http":
        mcp.run(transport="streamable-http", port=8765, json_response=True, stateless_http=True)
    else:
        mcp.run(transport="stdio")
