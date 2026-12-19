"""Short-term memory (the message list, trimmed to a budget) and long-term notes (SQLite)."""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def _size(msg: dict) -> int:
    """Rough size in characters (about 4 characters per token for English)."""
    return len(json.dumps(msg, ensure_ascii=False))


class ShortTermMemory:
    """Message history with a size budget.

    The system prompt and the first user message (the goal) are pinned. Older
    messages are dropped in whole units: an assistant message that requested
    tools is always dropped together with its tool results, because most APIs
    reject a tool result whose tool call is missing.
    """

    def __init__(self, system_prompt: str, max_chars: int = 12_000):
        self.max_chars = max_chars
        self.messages: list[dict] = [{"role": "system", "content": system_prompt}]
        self.trimmed = 0  # how many messages have been dropped so far

    def add(self, msg: dict) -> None:
        self.messages.append(msg)
        self._trim()

    def _units(self) -> list[list[dict]]:
        units: list[list[dict]] = []
        for m in self.messages[2:]:  # skip pinned system + goal
            if m["role"] == "tool" and units:
                units[-1].append(m)
            else:
                units.append([m])
        return units

    def _trim(self) -> None:
        if len(self.messages) < 3:
            return
        pinned, units = self.messages[:2], self._units()
        total = sum(_size(m) for m in self.messages)
        while total > self.max_chars and len(units) > 1:  # always keep the newest unit
            dropped = units.pop(0)
            total -= sum(_size(m) for m in dropped)
            self.trimmed += len(dropped)
        self.messages = pinned + [m for u in units for m in u]


class NoteStore:
    """Long-term memory: plain-text notes in SQLite that survive between runs."""

    def __init__(self, path: str | Path = "agent_memory.db"):
        self.db = sqlite3.connect(str(path))
        self.db.execute("CREATE TABLE IF NOT EXISTS notes ("
                        "id INTEGER PRIMARY KEY, text TEXT NOT NULL, created TEXT NOT NULL)")
        self.db.commit()

    def save(self, text: str) -> int:
        text = text.strip()
        if not text:
            raise ValueError("note is empty")
        cur = self.db.execute("INSERT INTO notes (text, created) VALUES (?, ?)",
                              (text, datetime.now(timezone.utc).isoformat(timespec="seconds")))
        self.db.commit()
        return cur.lastrowid

    def search(self, query: str, limit: int = 5) -> list[str]:
        """Return notes that share at least one word (3+ letters) with the query, best first."""
        words = {w for w in re.findall(r"[a-z0-9-]+", query.lower()) if len(w) >= 3}
        rows = self.db.execute("SELECT id, text FROM notes ORDER BY id DESC").fetchall()
        scored = []
        for note_id, text in rows:
            hits = sum(1 for w in words if w in text.lower())
            if hits:
                scored.append((hits, note_id, text))
        scored.sort(reverse=True)
        return [text for _, _, text in scored[:limit]]

    def close(self) -> None:
        self.db.close()
