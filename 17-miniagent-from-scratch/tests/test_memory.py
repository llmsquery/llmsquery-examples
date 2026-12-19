from miniagent import NoteStore, ShortTermMemory


def test_trimming_keeps_system_goal_and_tool_pairs():
    mem = ShortTermMemory("system prompt", max_chars=900)
    mem.add({"role": "user", "content": "the goal"})
    for i in range(10):
        mem.add({"role": "assistant", "content": "", "tool_calls": [
            {"id": f"c{i}", "type": "function",
             "function": {"name": "read_file", "arguments": "{}"}}]})
        mem.add({"role": "tool", "tool_call_id": f"c{i}", "content": "y" * 100})
    msgs = mem.messages
    assert msgs[0]["content"] == "system prompt" and msgs[1]["content"] == "the goal"
    assert mem.trimmed > 0
    # every tool result still has its assistant tool call right before it
    for i, m in enumerate(msgs):
        if m["role"] == "tool":
            prev = msgs[i - 1]
            assert prev["role"] == "assistant"
            assert prev["tool_calls"][0]["id"] == m["tool_call_id"]
    assert msgs[-1]["tool_call_id"] == "c9"  # newest kept


def test_notes_survive_a_new_session(tmp_path):
    db = tmp_path / "mem.db"
    first = NoteStore(db)
    first.save("Preferred deploy region: eu-west-1")
    first.save("On-call engineer this week: Priya")
    first.close()

    second = NoteStore(db)  # a "new session"
    assert second.search("which deploy region?") == ["Preferred deploy region: eu-west-1"]
    assert second.search("weather") == []
    second.close()
