import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from miniagent import NoteStore, build_tools  # noqa: E402


@pytest.fixture
def workspace(tmp_path):
    ws = tmp_path / "workspace"
    ws.mkdir()
    (ws / "notes.md").write_text("Server migration: Saturday 14 Feb, 02:00 UTC.\n", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("do not read", encoding="utf-8")
    return ws


@pytest.fixture
def notes(tmp_path):
    store = NoteStore(tmp_path / "mem.db")
    yield store
    store.close()


@pytest.fixture
def tools(workspace, notes):
    return build_tools(workspace, notes)
