"""Run the agent from the command line.

    python main.py "Your task here" ["Another task" ...]
    python main.py --bare "..."      # all guards off, to see what they do

Environment: AGENT_BASE_URL (default http://localhost:11434/v1 = Ollama),
AGENT_MODEL (default llama3.2:3b), AGENT_API_KEY (Ollama ignores it).
"""
import argparse
import time
from pathlib import Path

from miniagent import Agent, AgentConfig, NoteStore, OpenAIChat, Tracer, build_tools

HERE = Path(__file__).parent


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("tasks", nargs="+")
    p.add_argument("--bare", action="store_true", help="disable repeat guard, nudge and error stop")
    p.add_argument("--max-steps", type=int, default=8)
    p.add_argument("--trace", default=str(HERE / "traces.jsonl"))
    p.add_argument("--db", default=str(HERE / "agent_memory.db"))
    args = p.parse_args()

    cfg = AgentConfig(max_steps=args.max_steps)
    if args.bare:
        cfg = AgentConfig(max_steps=args.max_steps, repeat_guard=False, text_call_nudge=False, calls_per_step=None,
                          max_tool_errors=10**6, answer_on_limit=False)
    notes = NoteStore(args.db)
    llm = OpenAIChat()
    agent = Agent(llm, build_tools(HERE / "workspace", notes), cfg,
                  Tracer(args.trace, echo=True))
    print(f"model={llm.model} mode={'bare' if args.bare else 'full'} max_steps={cfg.max_steps}")
    for task in args.tasks:  # each task is a fresh session: new short-term memory
        print(f"\nTASK: {task}")
        t0 = time.perf_counter()
        r = agent.run(task)
        print(f"RESULT ({r.stop_reason}, {r.steps} steps, {r.tool_calls} tool calls, "
              f"{time.perf_counter() - t0:.0f}s): {r.answer}")
    notes.close()


if __name__ == "__main__":
    main()
