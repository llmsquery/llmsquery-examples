"""The agent loop: model -> tool calls -> results -> model, with limits and guards."""
from __future__ import annotations

import json
import re
import time
from collections import Counter
from dataclasses import dataclass

from .llm import LLM
from .memory import ShortTermMemory
from .tools import ToolError, ToolRegistry
from .tracing import Tracer

SYSTEM_PROMPT = """You are a careful assistant that completes tasks by calling tools.
- Use a tool whenever it can give you a fact or a number; do not guess.
- Call one tool at a time and wait for its result before the next step.
- If a tool returns ERROR, read the message, fix the arguments and try again.
- Never repeat a call you have already made; reuse the earlier result.
- When you have everything you need, reply with the final answer in plain words."""

# A tool call written as text instead of through the API, e.g. {"name": "x", "parameters": {...}}
TEXT_TOOL_CALL = re.compile(r'^\s*\{\s*"(name|function)"\s*:', re.S)
# Narrated actions such as 'Calling the "grep" tool...' (the tool may not even exist)
NARRATED_CALL = re.compile(r"\b(call|calling|use|using)\s+(the\s+)?[\"'`]?\w+[\"'`]?\s+tool\b", re.I)


@dataclass
class AgentConfig:
    max_steps: int = 8            # hard cap on model calls with tools
    max_tool_errors: int = 3      # stop after this many steps in a row with only errors
    calls_per_step: int | None = 1  # run at most this many tool calls per model turn
    repeat_guard: bool = True     # refuse an identical (tool, args) call
    text_call_nudge: bool = True  # catch tool calls written or announced as text, once
    answer_on_limit: bool = True  # at the cap, ask once more for an answer, no tools
    memory_chars: int = 12_000    # ~3k tokens: fits Ollama's 4k default context


@dataclass
class RunResult:
    answer: str
    stop_reason: str  # final | max_steps | too_many_errors | unreliable
    steps: int
    tool_calls: int


def _key(name: str, raw_args: str) -> tuple[str, str]:
    try:
        return name, json.dumps(json.loads(raw_args or "{}"), sort_keys=True)
    except json.JSONDecodeError:
        return name, raw_args


class Agent:
    def __init__(self, llm: LLM, tools: ToolRegistry, config: AgentConfig | None = None,
                 tracer: Tracer | None = None, system_prompt: str = SYSTEM_PROMPT):
        self.llm, self.tools = llm, tools
        self.config = config or AgentConfig()
        self.tracer = tracer or Tracer()
        self.system_prompt = system_prompt

    def _talks_about_tools(self, text: str) -> bool:
        """A tool call written as JSON text, or a reply that names a tool ("I'll call list_files")."""
        return bool(TEXT_TOOL_CALL.match(text) or NARRATED_CALL.search(text)) or any(
            re.search(rf"\b{re.escape(n)}\b", text) for n in self.tools.names())

    def run(self, goal: str) -> RunResult:
        cfg, tr = self.config, self.tracer
        memory = ShortTermMemory(self.system_prompt, cfg.memory_chars)
        memory.add({"role": "user", "content": goal})
        tr.start_run(goal)
        seen: Counter = Counter()
        error_streak = n_calls = 0
        nudged = False

        for step in range(1, cfg.max_steps + 1):
            t0 = time.perf_counter()
            reply = self.llm.complete(memory.messages, self.tools.specs())
            tr.event("llm", step=step, secs=round(time.perf_counter() - t0, 2),
                     tool_calls=[c.name for c in reply.tool_calls], text=reply.content[:200])

            if not reply.tool_calls:
                if cfg.text_call_nudge and not nudged and self._talks_about_tools(reply.content):
                    nudged = True  # only once: a second time, we accept the answer
                    memory.add(reply.as_message())
                    memory.add({"role": "user", "content":
                                "You wrote about a tool call instead of making it. Your tools are: "
                                + ", ".join(self.tools.names()) + ". If you need one, call it now "
                                "through the tool interface; otherwise give the final answer "
                                "using only real tool results."})
                    tr.event("guard", step=step, kind="text_tool_call")
                    continue
                if cfg.text_call_nudge and nudged and self._talks_about_tools(reply.content):
                    # still narrating tool calls after a nudge: likely invented results
                    tr.event("stop", step=step, reason="unreliable", text=reply.content[:200])
                    return RunResult("Stopped: the model described tool calls it never made, so "
                                     "its answer is not grounded in tool results.",
                                     "unreliable", step, n_calls)
                tr.event("final", step=step, answer=reply.content)
                return RunResult(reply.content, "final", step, n_calls)

            memory.add(reply.as_message())
            limit = cfg.calls_per_step or len(reply.tool_calls)
            to_run, skipped = reply.tool_calls[:limit], reply.tool_calls[limit:]
            errors = 0
            for call in to_run:
                n_calls += 1
                key = _key(call.name, call.arguments)
                t0 = time.perf_counter()
                if cfg.repeat_guard and seen[key]:
                    result, ok = ("ERROR: repeated call. You already have this result in the "
                                  "conversation above; use it instead of calling again."), False
                    tr.event("guard", step=step, kind="repeat", tool=call.name, args=call.arguments)
                else:
                    seen[key] += 1
                    try:
                        result, ok = self.tools.call(call.name, call.arguments), True
                    except ToolError as e:
                        result, ok = f"ERROR: {e}", False
                errors += not ok
                tr.event("tool", step=step, tool=call.name, args=call.arguments, ok=ok,
                         secs=round(time.perf_counter() - t0, 3), result=result[:300])
                memory.add({"role": "tool", "tool_call_id": call.id, "content": result})
            for call in skipped:  # every tool_call_id needs an answer, even if not run
                tr.event("guard", step=step, kind="skipped", tool=call.name, args=call.arguments)
                memory.add({"role": "tool", "tool_call_id": call.id, "content":
                            "NOT RUN: one tool call per step. Read the result above, then "
                            "call the next tool if you still need it."})

            error_streak = error_streak + 1 if errors == len(to_run) else 0
            if error_streak >= cfg.max_tool_errors:
                msg = f"Stopped: {error_streak} steps in a row ended in tool errors."
                tr.event("stop", step=step, reason="too_many_errors")
                return RunResult(msg, "too_many_errors", step, n_calls)

        tr.event("stop", step=cfg.max_steps, reason="max_steps", trimmed=memory.trimmed)
        if cfg.answer_on_limit:  # one last call without tools: best answer from what we have
            memory.add({"role": "user", "content": "Step limit reached. Answer now using only "
                        "the information above, and say if anything is missing."})
            reply = self.llm.complete(memory.messages, [])
            tr.event("final", step=cfg.max_steps, answer=reply.content, forced=True)
            return RunResult(reply.content, "max_steps", cfg.max_steps, n_calls)
        return RunResult("Stopped: step limit reached.", "max_steps", cfg.max_steps, n_calls)
