from typing import Literal, Optional

import pytest

from miniagent import ToolError, ToolRegistry


def test_schema_from_type_hints_and_docstring():
    reg = ToolRegistry()

    @reg.tool
    def search(query: str, limit: int = 5, sort: Literal["new", "top"] = "top",
               tags: Optional[list[str]] = None) -> str:
        """Search the index.

        query: words to look for
        """
        return query

    fn = reg.specs()[0]["function"]
    assert fn["name"] == "search"
    assert fn["description"] == "Search the index."
    props = fn["parameters"]["properties"]
    assert props["query"] == {"type": "string", "description": "words to look for"}
    assert props["limit"] == {"type": "integer"}
    assert props["sort"] == {"type": "string", "enum": ["new", "top"]}
    assert props["tags"] == {"type": "array", "items": {"type": "string"}}
    assert fn["parameters"]["required"] == ["query"]


def test_bad_arguments_become_readable_errors(tools):
    with pytest.raises(ToolError, match="not valid JSON"):
        tools.call("read_file", "{filename: notes.md}")
    with pytest.raises(ToolError, match="unexpected argument"):
        tools.call("calculator", '{"filename": "notes.md"}')
    with pytest.raises(ToolError, match="missing required"):
        tools.call("read_file", "{}")
    with pytest.raises(ToolError, match="unknown tool 'calculate_total'"):
        tools.call("calculate_total", "{}")


def test_read_file_is_sandboxed(tools):
    assert "Server migration" in tools.call("read_file", '{"filename": "notes.md"}')
    with pytest.raises(ToolError, match="access denied"):
        tools.call("read_file", '{"filename": "../secret.txt"}')
    with pytest.raises(ToolError, match="Files in the workspace: notes.md"):
        tools.call("read_file", '{"filename": "missing.md"}')


@pytest.mark.parametrize("expr, expected", [("3*249*0.85", "3*249*0.85 = 634.95"),
                                            ("2,480 * 0.175", "2,480 * 0.175 = 434.0"),
                                            ("-(2**3)", "-(2**3) = -8")])
def test_calculator(tools, expr, expected):
    assert tools.call("calculator", {"expression": expr}) == expected


@pytest.mark.parametrize("expr", ["15%*3", "__import__('os')", "open('x')"])
def test_calculator_rejects_non_arithmetic(tools, expr):
    with pytest.raises(ToolError):
        tools.call("calculator", {"expression": expr})


def test_long_results_are_truncated():
    reg = ToolRegistry()

    @reg.tool
    def big() -> str:
        """Return a lot of text."""
        return "x" * 10_000

    out = reg.call("big", "{}", max_chars=100)
    assert out.startswith("x" * 100) and "truncated 9900 chars" in out
