"""Structured tracing: every model call and tool call becomes one JSON line."""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path


class Tracer:
    def __init__(self, path: str | Path | None = None, echo: bool = False):
        self.path = Path(path) if path else None
        self.echo = echo
        self.run_id = ""
        self.events: list[dict] = []  # kept in memory too, so tests can inspect them

    def start_run(self, goal: str) -> None:
        self.run_id = uuid.uuid4().hex[:8]
        self.event("run_start", goal=goal)

    def event(self, name: str, **data) -> None:
        record = {"ts": round(time.time(), 3), "run": self.run_id, "event": name, **data}
        self.events.append(record)
        if self.path:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        if self.echo:
            shown = {k: v for k, v in data.items() if k != "goal"}
            print(f"  [{name}] " + json.dumps(shown, ensure_ascii=False)[:300])
