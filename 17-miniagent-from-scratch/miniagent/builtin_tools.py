"""The demo tools: a sandboxed file reader, a safe calculator and long-term notes."""
from __future__ import annotations

import ast
import operator
from pathlib import Path

from .memory import NoteStore
from .tools import ToolError, ToolRegistry

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg,
        ast.UAdd: operator.pos}


def safe_eval(expression: str) -> float:
    """Evaluate + - * / ** and brackets on numbers. No names, no calls, no eval()."""
    def ev(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        raise ToolError("only numbers, + - * / ** and brackets are allowed; "
                        "write percentages as decimals (15% -> 0.15)")
    try:
        tree = ast.parse(expression.replace(",", ""), mode="eval")
    except SyntaxError:
        raise ToolError(f"cannot parse {expression!r}; use plain arithmetic like 3*249*0.85 "
                        "and write percentages as decimals (15% -> 0.15)") from None
    return ev(tree.body)


def build_tools(workspace: str | Path, notes: NoteStore) -> ToolRegistry:
    root = Path(workspace).resolve()
    reg = ToolRegistry()

    @reg.tool
    def list_files() -> list[str]:
        """List the files in the workspace folder."""
        return sorted(p.name for p in root.iterdir() if p.is_file())

    @reg.tool
    def read_file(filename: str) -> str:
        """Read a text file from the workspace folder.

        filename: a file name returned by list_files, e.g. 'notes.md'
        """
        path = (root / filename).resolve()
        if root not in path.parents:
            raise ToolError("access denied: only files inside the workspace can be read")
        if not path.is_file():
            names = ", ".join(sorted(p.name for p in root.iterdir() if p.is_file()))
            raise ToolError(f"no file named {filename!r}. Files in the workspace: {names}")
        return path.read_text(encoding="utf-8")

    @reg.tool
    def calculator(expression: str) -> str:
        """Evaluate an arithmetic expression and return the number.

        expression: plain arithmetic, e.g. '3*249*0.85'. Write percentages as decimals.
        """
        value = round(safe_eval(expression), 6)
        return f"{expression} = {value}"  # echo the input so the model sees what was included

    @reg.tool
    def save_note(text: str) -> str:
        """Save a fact to long-term memory so it can be recalled in a later session.

        text: one self-contained fact, e.g. 'Preferred deploy region: eu-west-1'
        """
        return f"saved note #{notes.save(text)}"

    @reg.tool
    def search_notes(query: str) -> list[str]:
        """Search long-term memory for notes saved in earlier sessions.

        query: keywords to look for, e.g. 'deploy region'
        """
        return notes.search(query) or ["no matching notes"]

    return reg
