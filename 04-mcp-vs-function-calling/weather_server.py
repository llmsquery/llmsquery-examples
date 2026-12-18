"""The same get_weather tool, now hosted by an MCP server (official Python SDK 2.3.0)."""
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

from mcp.server import MCPServer

mcp = MCPServer("weather")


@mcp.tool()
def get_weather(city: str, unit: Literal["celsius", "fahrenheit"] = "celsius") -> dict:
    """Get the current weather for a city."""
    # Hard-coded so the example runs offline. Replace with a real weather API.
    return {"city": city, "temperature": 24, "unit": unit, "condition": "haze"}


@mcp.tool()
def get_time(timezone: str) -> str:
    """Get the current local time in an IANA timezone, e.g. Asia/Dhaka."""
    return datetime.now(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M")


if __name__ == "__main__":
    mcp.run(transport="stdio")
