"""LLM clients. The agent depends only on the `LLM` protocol, so tests can swap in FakeLLM."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str  # raw JSON string, exactly as the model produced it


@dataclass
class Reply:
    content: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)

    def as_message(self) -> dict:
        """The assistant message to append to history (OpenAI chat format)."""
        msg: dict = {"role": "assistant", "content": self.content}
        if self.tool_calls:
            msg["tool_calls"] = [
                {"id": c.id, "type": "function",
                 "function": {"name": c.name, "arguments": c.arguments}}
                for c in self.tool_calls
            ]
        return msg


class LLM(Protocol):
    def complete(self, messages: list[dict], tools: list[dict]) -> Reply: ...


class OpenAIChat:
    """Any OpenAI-compatible Chat Completions server: Ollama, vLLM, llama.cpp, OpenAI..."""

    def __init__(self, model: str | None = None, base_url: str | None = None,
                 api_key: str | None = None, temperature: float = 0.0,
                 seed: int | None = 42, max_retries: int = 3, timeout: float = 300):
        from openai import OpenAI  # imported here so tests never need the package

        self.model = model or os.getenv("AGENT_MODEL", "llama3.2:3b")
        self.temperature, self.seed = temperature, seed
        # The SDK retries connection errors, 408/409/429 and 5xx with backoff.
        self.client = OpenAI(
            base_url=base_url or os.getenv("AGENT_BASE_URL", "http://localhost:11434/v1"),
            api_key=api_key or os.getenv("AGENT_API_KEY", "ollama"),  # Ollama ignores it
            max_retries=max_retries, timeout=timeout,
        )

    def complete(self, messages: list[dict], tools: list[dict]) -> Reply:
        kwargs = {"model": self.model, "messages": messages,
                  "temperature": self.temperature}
        if tools:
            kwargs["tools"] = tools
        if self.seed is not None:
            kwargs["seed"] = self.seed
        msg = self.client.chat.completions.create(**kwargs).choices[0].message
        calls = [ToolCall(c.id, c.function.name, c.function.arguments or "{}")
                 for c in (msg.tool_calls or [])]
        return Reply(content=msg.content or "", tool_calls=calls)


class FakeLLM:
    """Returns scripted replies in order and records what it was sent. For tests."""

    def __init__(self, replies: list[Reply]):
        self.replies = list(replies)
        self.calls: list[list[dict]] = []

    def complete(self, messages: list[dict], tools: list[dict]) -> Reply:
        self.calls.append([dict(m) for m in messages])
        if not self.replies:
            raise AssertionError("FakeLLM ran out of scripted replies")
        return self.replies.pop(0)


def call(name: str, arguments: str = "{}", id: str | None = None) -> ToolCall:
    """Shorthand for building scripted tool calls in tests."""
    return ToolCall(id or f"call_{name}", name, arguments)
