import os

from mcp.server import MCPServer

mcp = MCPServer("notes")

NOTES: dict[str, str] = {}
OWNER = os.environ.get("NOTES_OWNER", "unknown")


@mcp.tool()
def add_note(title: str, body: str) -> str:
    """Save a short note under a title."""
    NOTES[title] = body
    return f"Saved note '{title}' for {OWNER} ({len(NOTES)} notes total)."


@mcp.tool()
def list_notes() -> list[str]:
    """Return the titles of all saved notes."""
    return sorted(NOTES)


if __name__ == "__main__":
    import sys

    if "--http" in sys.argv:
        mcp.run(transport="streamable-http")  # http://localhost:8000/mcp
    else:
        mcp.run(transport="stdio")
