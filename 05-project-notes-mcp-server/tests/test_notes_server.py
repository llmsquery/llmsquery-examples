"""In-memory tests for notes_server.py: no subprocess, no port."""

import shutil
from pathlib import Path

import pytest

import notes_server
from mcp import Client, MCPError

SAMPLE_NOTES = Path(__file__).parent.parent / "notes"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def notes_dir(tmp_path, monkeypatch):
    """Give every test its own copy of the sample notes."""
    target = tmp_path / "notes"
    shutil.copytree(SAMPLE_NOTES, target)
    monkeypatch.setattr(notes_server, "NOTES_DIR", target)
    return target


@pytest.fixture
async def client(notes_dir):
    async with Client(notes_server.mcp, raise_exceptions=True) as c:
        yield c


@pytest.mark.anyio
async def test_lists_three_tools(client):
    tools = await client.list_tools()
    assert [t.name for t in tools.tools] == ["list_notes", "search_notes", "add_note"]
    search = next(t for t in tools.tools if t.name == "search_notes")
    assert search.input_schema["properties"]["limit"]["maximum"] == 20
    assert search.annotations.read_only_hint is True


@pytest.mark.anyio
async def test_search_returns_structured_hits(client):
    result = await client.call_tool("search_notes", {"query": "PGVECTOR"})
    assert result.is_error is False
    assert result.structured_content["total_matches"] == 1
    assert result.structured_content["hits"][0]["note"] == "vector-db-decision"


@pytest.mark.anyio
async def test_lines_matching_more_words_rank_first(client):
    result = await client.call_tool("search_notes", {"query": "vector database"})
    hits = result.structured_content["hits"]
    assert result.structured_content["total_matches"] == 3
    assert hits[0]["note"] == "standup-2026-12-15"  # contains both words
    assert {"vector-db-decision"} <= {h["note"] for h in hits[1:]}


@pytest.mark.anyio
async def test_limit_out_of_range_is_a_tool_error(client):
    result = await client.call_tool("search_notes", {"query": "mcp", "limit": 500})
    assert result.is_error is True
    assert "less than or equal to 20" in result.content[0].text


@pytest.mark.anyio
async def test_add_note_writes_file(client, notes_dir):
    result = await client.call_tool("add_note", {"name": "sprint-42-retro", "body": "Ship the MCP server."})
    assert result.is_error is False
    assert result.structured_content["uri"] == "notes://sprint-42-retro"
    assert "Ship the MCP server." in (notes_dir / "sprint-42-retro.md").read_text(encoding="utf-8")


@pytest.mark.anyio
async def test_add_note_refuses_to_overwrite(client):
    result = await client.call_tool("add_note", {"name": "release-checklist", "body": "oops"})
    assert result.is_error is True
    assert "already exists" in result.content[0].text


@pytest.mark.anyio
@pytest.mark.parametrize("bad_name", ["../escape", "Has Spaces", "C:evil"])
async def test_add_note_rejects_unsafe_names(client, notes_dir, bad_name):
    result = await client.call_tool("add_note", {"name": bad_name, "body": "x"})
    assert result.is_error is True
    assert len(list(notes_dir.glob("*.md"))) == 3  # nothing was written


@pytest.mark.anyio
async def test_read_note_resource(client):
    result = await client.read_resource("notes://vector-db-decision")
    assert "pgvector" in result.contents[0].text


@pytest.mark.anyio
async def test_missing_note_is_a_protocol_error(client):
    with pytest.raises(MCPError):
        await client.read_resource("notes://does-not-exist")


@pytest.mark.anyio
async def test_summarize_prompt_embeds_the_note(client):
    prompt = await client.get_prompt("summarize_note", {"name": "standup-2026-12-15", "audience": "the CTO"})
    text = prompt.messages[0].content.text
    assert text.startswith("Summarise the note below for the CTO")
    assert "staging needs a new API key" in text
