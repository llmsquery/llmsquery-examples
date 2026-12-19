"""Tool registry: turn plain Python functions into tools with a JSON schema."""
from __future__ import annotations

import inspect
import json
import types
import typing
from dataclasses import dataclass
from typing import Any, Callable, Literal, get_args, get_origin, get_type_hints

PY_TO_JSON = {str: "string", int: "integer", float: "number", bool: "boolean"}


class ToolError(Exception):
    """An error the model should see and can recover from."""


def _json_type(tp: Any) -> dict:
    """Map a Python type hint to a JSON-schema fragment."""
    origin = get_origin(tp)
    if origin is Literal:
        values = list(get_args(tp))
        return {"type": PY_TO_JSON[type(values[0])], "enum": values}
    if origin in (list, typing.List):
        (item,) = get_args(tp) or (str,)
        return {"type": "array", "items": _json_type(item)}
    if origin in (typing.Union, types.UnionType):  # Optional[X] -> X
        args = [a for a in get_args(tp) if a is not type(None)]
        return _json_type(args[0])
    if tp in PY_TO_JSON:
        return {"type": PY_TO_JSON[tp]}
    raise TypeError(f"unsupported type hint: {tp!r}")


def _parse_doc(fn: Callable) -> tuple[str, dict[str, str]]:
    """First docstring paragraph = description; 'name: text' lines = arg docs."""
    doc = inspect.getdoc(fn) or ""
    summary, _, rest = doc.partition("\n\n")
    arg_docs = {}
    for line in rest.splitlines():
        name, sep, text = line.strip().partition(":")
        if sep and name.isidentifier():
            arg_docs[name] = text.strip()
    return " ".join(summary.split()), arg_docs


@dataclass
class Tool:
    name: str
    fn: Callable[..., Any]
    schema: dict

    def spec(self) -> dict:
        """The OpenAI-style tool definition sent to the model."""
        return {"type": "function", "function": self.schema}


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def tool(self, fn: Callable) -> Callable:
        """Decorator: register fn, building its schema from type hints + docstring."""
        hints = get_type_hints(fn)
        description, arg_docs = _parse_doc(fn)
        props, required = {}, []
        for pname, param in inspect.signature(fn).parameters.items():
            prop = _json_type(hints[pname])
            if pname in arg_docs:
                prop["description"] = arg_docs[pname]
            props[pname] = prop
            if param.default is inspect.Parameter.empty:
                required.append(pname)
        schema = {
            "name": fn.__name__,
            "description": description,
            "parameters": {"type": "object", "properties": props, "required": required},
        }
        self._tools[fn.__name__] = Tool(fn.__name__, fn, schema)
        return fn

    def specs(self) -> list[dict]:
        return [t.spec() for t in self._tools.values()]

    def names(self) -> list[str]:
        return list(self._tools)

    def call(self, name: str, raw_args: str | dict, max_chars: int = 4000) -> str:
        """Validate and run a tool. Raises ToolError with a model-readable message."""
        if name not in self._tools:
            raise ToolError(f"unknown tool '{name}'. Available tools: {', '.join(self._tools)}")
        tool = self._tools[name]
        try:
            args = json.loads(raw_args or "{}") if isinstance(raw_args, str) else dict(raw_args)
        except json.JSONDecodeError as e:
            raise ToolError(f"arguments for {name} are not valid JSON: {e.msg}") from None
        props = tool.schema["parameters"]["properties"]
        unknown = set(args) - set(props)
        if unknown:
            raise ToolError(f"{name} got unexpected argument(s) {sorted(unknown)}; "
                            f"expected {list(props)}")
        missing = [p for p in tool.schema["parameters"]["required"] if p not in args]
        if missing:
            raise ToolError(f"{name} is missing required argument(s) {missing}")
        try:
            result = tool.fn(**args)
        except ToolError:
            raise
        except Exception as e:  # tool bugs become messages, not crashes
            raise ToolError(f"{name} failed: {type(e).__name__}: {e}") from e
        text = result if isinstance(result, str) else json.dumps(result)
        if len(text) > max_chars:  # protect the context window
            text = text[:max_chars] + f"\n...[truncated {len(text) - max_chars} chars]"
        return text
