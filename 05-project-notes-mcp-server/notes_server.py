"""Project Notes: an MCP server that searches, reads and adds Markdown notes in one folder.

Run over stdio (for desktop hosts):   python notes_server.py
Run over Streamable HTTP:             python notes_server.py --http
"""

import logging
import os
import sys
from datetime import date
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, Field

from mcp import MCPError
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.shared.path_security import safe_join
from mcp.types import INVALID_PARAMS, ToolAnnotations

# The folder this server is allowed to touch. Set NOTES_DIR in the host config;
# the default is the "notes" folder next to this file.
NOTES_DIR = Path(os.environ.get("NOTES_DIR", Path(__file__).parent / "notes")).resolve()

log = logging.getLogger("project-notes")  # logging goes to stderr, never stdout

mcp = MCPServer(
    "project-notes",
    instructions=(
        "Notes are Markdown files identified by a kebab-case name. "
        "Call search_notes before add_note so you do not create duplicates."
    ),
)


# ---------- structured output models ----------
class NoteInfo(BaseModel):
    name: str = Field(description="Note name: the file name without .md")
    title: str = Field(description="First line of the note, without the leading #")
    size_bytes: int


class SearchHit(BaseModel):
    note: str
    line: int = Field(description="1-based line number of the match")
    text: str


class SearchResult(BaseModel):
    query: str
    total_matches: int
    hits: list[SearchHit]


class SavedNote(BaseModel):
    name: str
    uri: str = Field(description="Resource URI to read the note back")
    size_bytes: int


def _note_files() -> list[Path]:
    return sorted(NOTES_DIR.glob("*.md"))


# ---------- tools: actions the model can call ----------
@mcp.tool(
    title="List notes",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def list_notes() -> list[NoteInfo]:
    """List every note in the project folder with its title and size."""
    notes = []
    for path in _note_files():
        text = path.read_text(encoding="utf-8")
        first_line = text.splitlines()[0] if text else ""
        notes.append(NoteInfo(name=path.stem, title=first_line.lstrip("# ").strip(), size_bytes=path.stat().st_size))
    return notes


@mcp.tool(
    title="Search notes",
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def search_notes(
    query: Annotated[str, Field(min_length=2, max_length=100, description="Words to look for (case-insensitive).")],
    limit: Annotated[int, Field(ge=1, le=20, description="Maximum number of matching lines to return.")] = 5,
) -> SearchResult:
    """Search all notes and return matching lines, best matches first.

    A line matches if it contains any query word; lines with more words rank higher.
    """
    words = [w for w in query.lower().split() if len(w) >= 2]
    scored: list[tuple[int, SearchHit]] = []
    for path in _note_files():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            score = sum(word in line.lower() for word in words)
            if score:
                scored.append((score, SearchHit(note=path.stem, line=number, text=line.strip()[:200])))
    scored.sort(key=lambda item: item[0], reverse=True)  # stable: ties keep file order
    return SearchResult(query=query, total_matches=len(scored), hits=[hit for _, hit in scored[:limit]])


@mcp.tool(
    title="Add a note",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False),
)
def add_note(
    name: Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$", description="kebab-case name, e.g. 'sprint-42-retro'.")],
    body: Annotated[str, Field(min_length=1, max_length=20_000, description="Markdown body of the note.")],
) -> SavedNote:
    """Create a new Markdown note. Never overwrites an existing note."""
    path = safe_join(NOTES_DIR, f"{name}.md")
    if path.exists():
        # ToolError: the model chose a taken name, so it should see why and retry.
        raise ToolError(f"A note named {name!r} already exists. Choose another name or read notes://{name}.")
    text = f"# {name}\n\n_Added {date.today().isoformat()}_\n\n{body.strip()}\n"
    path.write_text(text, encoding="utf-8")
    log.info("added note %s (%d bytes)", name, len(text.encode("utf-8")))
    return SavedNote(name=name, uri=f"notes://{name}", size_bytes=path.stat().st_size)


# ---------- resource: data the application can load ----------
@mcp.resource("notes://{name}", mime_type="text/markdown")
def read_note(name: str) -> str:
    """The full Markdown text of one note."""
    path = safe_join(NOTES_DIR, f"{name}.md")
    if not path.is_file():
        raise ResourceNotFoundError(f"No note named {name!r}.")
    return path.read_text(encoding="utf-8")


# ---------- prompt: a template the user picks ----------
@mcp.prompt(title="Summarise a note")
def summarize_note(
    name: Annotated[str, Field(description="Name of the note to summarise.")],
    audience: Annotated[str, Field(description="Who the summary is for.")] = "a teammate who missed the meeting",
) -> str:
    """Summarise one note and pull out its action items."""
    path = safe_join(NOTES_DIR, f"{name}.md")
    if not path.is_file():
        raise MCPError(code=INVALID_PARAMS, message=f"No note named {name!r}.")
    return (
        f"Summarise the note below for {audience} in at most three bullet points, "
        f"then list any action items with their owners.\n\n---\n{path.read_text(encoding='utf-8')}"
    )


def main() -> None:
    """Entry point: stdio by default, Streamable HTTP with --http."""
    if "--http" in sys.argv:
        mcp.run(transport="streamable-http", host="127.0.0.1", port=8000)
    else:
        mcp.run()


if __name__ == "__main__":
    main()
