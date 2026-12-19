"""Agent loop tests with a scripted FakeLLM: fast, free and deterministic."""
from miniagent import Agent, AgentConfig, FakeLLM, Reply, Tracer
from miniagent.llm import call


def make(tools, replies, **cfg):
    llm = FakeLLM(replies)
    return Agent(llm, tools, AgentConfig(**cfg), Tracer()), llm


def test_answer_without_tools(tools):
    agent, _ = make(tools, [Reply("Hello!")])
    r = agent.run("Say hello")
    assert (r.answer, r.stop_reason, r.steps, r.tool_calls) == ("Hello!", "final", 1, 0)


def test_tool_result_is_fed_back(tools):
    agent, llm = make(tools, [Reply(tool_calls=[call("calculator", '{"expression": "3*249*0.85"}')]),
                              Reply("The total is 634.95.")])
    r = agent.run("3 licences at 249 with 15% off?")
    assert r.answer == "The total is 634.95."
    tool_msg = llm.calls[1][-1]
    assert tool_msg == {"role": "tool", "tool_call_id": "call_calculator", "content": "3*249*0.85 = 634.95"}
    assert llm.calls[1][-2]["tool_calls"][0]["function"]["name"] == "calculator"


def test_tool_error_lets_model_recover(tools):
    agent, llm = make(tools, [
        Reply(tool_calls=[call("calculator", '{"expression": "15%*249"}', id="a")]),
        Reply(tool_calls=[call("calculator", '{"expression": "0.15*249"}', id="b")]),
        Reply("37.35")])
    r = agent.run("15% of 249")
    assert r.answer == "37.35" and r.tool_calls == 2
    assert llm.calls[1][-1]["content"].startswith("ERROR: ")
    assert "decimals" in llm.calls[1][-1]["content"]


def test_repeat_guard_refuses_identical_calls(tools):
    same = '{"filename": "notes.md"}'
    agent, llm = make(tools, [Reply(tool_calls=[call("read_file", same, id="1")]),
                              Reply(tool_calls=[call("read_file", same, id="2")]),
                              Reply("Saturday 14 Feb")])
    r = agent.run("When is the migration?")
    assert r.answer == "Saturday 14 Feb"
    assert llm.calls[2][-1]["content"].startswith("ERROR: repeated call")
    assert [e["kind"] for e in agent.tracer.events if e["event"] == "guard"] == ["repeat"]


def test_argument_order_does_not_fool_the_repeat_guard(tools):
    agent, llm = make(tools, [Reply(tool_calls=[call("save_note", '{"text": "a"}', id="1")]),
                              Reply(tool_calls=[call("save_note", '{ "text":"a" }', id="2")]),
                              Reply("done")])
    agent.run("save a")
    assert llm.calls[2][-1]["content"].startswith("ERROR: repeated call")


def test_only_one_tool_call_runs_per_step(tools):
    spray = [call("list_files", "{}", id="1"), call("read_file", '{"filename": "guess.md"}', id="2")]
    agent, llm = make(tools, [Reply(tool_calls=spray), Reply("notes.md")])
    r = agent.run("what files?")
    results = llm.calls[1][-2:]
    assert "notes.md" in results[0]["content"]            # list_files ran
    assert results[1]["tool_call_id"] == "2"              # guessed read_file was answered...
    assert results[1]["content"].startswith("NOT RUN")    # ...but not executed
    assert r.tool_calls == 1


def test_step_limit_then_forced_answer(tools):
    loop = [Reply(tool_calls=[call("calculator", f'{{"expression": "{i}+1"}}', id=str(i))])
            for i in range(3)]
    agent, llm = make(tools, loop + [Reply("best effort")], max_steps=3)
    r = agent.run("loop forever")
    assert (r.stop_reason, r.answer, r.steps) == ("max_steps", "best effort", 3)
    assert len(llm.calls) == 4  # 3 steps + 1 forced answer without tools


def test_step_limit_without_forced_answer(tools):
    loop = [Reply(tool_calls=[call("list_files", "{}", id=str(i))]) for i in range(2)]
    agent, _ = make(tools, loop, max_steps=2, repeat_guard=False, answer_on_limit=False)
    assert agent.run("x").stop_reason == "max_steps"


def test_stops_after_consecutive_tool_errors(tools):
    bad = [Reply(tool_calls=[call("nope", "{}", id=str(i))]) for i in range(3)]
    agent, _ = make(tools, bad, max_tool_errors=3)
    r = agent.run("x")
    assert r.stop_reason == "too_many_errors" and r.steps == 3


def test_text_tool_call_gets_one_nudge(tools):
    agent, llm = make(tools, [Reply('{"name": "calculate_total", "parameters": {"total": "71.24"}}'),
                              Reply("The total is 71.24.")])
    r = agent.run("total?")
    assert r.answer == "The total is 71.24." and r.steps == 2
    assert "instead of making it" in llm.calls[1][-1]["content"]


def test_announced_but_not_made_call_gets_a_nudge(tools):
    agent, llm = make(tools, [Reply("I'll call the list_files tool to see what exists."),
                              Reply(tool_calls=[call("list_files")]),
                              Reply("migration-plan.md is there."),])
    r = agent.run("Which files exist?")
    assert r.answer == "migration-plan.md is there." and r.tool_calls == 1


def test_narrated_call_to_a_made_up_tool_gets_a_nudge(tools):
    agent, llm = make(tools, [Reply('Calling the "grep" tool...\nMigration date: 2023-03-15'),
                              Reply("I could not find it.")])
    agent.run("find the migration date")
    nudge = llm.calls[1][-1]["content"]
    assert "Your tools are: list_files, read_file" in nudge


def test_second_narrated_call_stops_instead_of_inventing(tools):
    fake = 'Calling the "grep" tool...\nMigration date: 2023-03-15'
    agent, _ = make(tools, [Reply(fake), Reply(fake)])
    r = agent.run("find the migration date")
    assert r.stop_reason == "unreliable" and "2023" not in r.answer


def test_missing_file_error_lists_real_files(tools):
    agent, llm = make(tools, [Reply(tool_calls=[call("read_file", '{"filename": "server.md"}')]),
                              Reply("ok")])
    agent.run("read the server file")
    assert "Files in the workspace: notes.md" in llm.calls[1][-1]["content"]


def test_long_term_memory_across_sessions(tools, notes):
    agent, _ = make(tools, [Reply(tool_calls=[call("save_note", '{"text": "Deploy region: eu-west-1"}')]),
                            Reply("Saved.")])
    agent.run("Remember my deploy region is eu-west-1")
    agent2, llm2 = make(tools, [Reply(tool_calls=[call("search_notes", '{"query": "deploy region"}')]),
                                Reply("eu-west-1")])
    r = agent2.run("Which region do I deploy to?")
    assert r.answer == "eu-west-1"
    assert "eu-west-1" in llm2.calls[1][-1]["content"]
    assert len(llm2.calls[0]) == 2  # new session: only system + goal in short-term memory


def test_trace_records_every_step(tools, tmp_path):
    path = tmp_path / "t.jsonl"
    llm = FakeLLM([Reply(tool_calls=[call("list_files")]), Reply("notes.md")])
    agent = Agent(llm, tools, tracer=Tracer(path))
    agent.run("what files?")
    kinds = [e["event"] for e in agent.tracer.events]
    assert kinds == ["run_start", "llm", "tool", "llm", "final"]
    assert len(path.read_text(encoding="utf-8").splitlines()) == 5
