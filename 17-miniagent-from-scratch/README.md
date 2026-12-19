# miniagent: an AI agent in plain Python (no framework)

Companion code for "How to Build an AI Agent in Python from Scratch (No Framework)" on llmsquery.com.

- `miniagent/llm.py` - OpenAI-compatible client (Ollama by default) and a scripted `FakeLLM` for tests
- `miniagent/tools.py` - tool registry: JSON schema from type hints, argument validation, output cap
- `miniagent/builtin_tools.py` - demo tools: sandboxed file reader, safe calculator, long-term notes
- `miniagent/agent.py` - the agent loop: step limit, repeat guard, one call per step, nudge, error stop
- `miniagent/memory.py` - short-term history trimming and SQLite long-term notes
- `miniagent/tracing.py` - JSONL tracing of every model call, tool call and guard
- `tests/` - pytest suite with a fake LLM (no network, deterministic)
- `runs/` - real logs from llama3.2:3b on Ollama 0.40.22 (19 December 2026), failures included

## Run

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
ollama pull llama3.2:3b
pytest -q
python main.py "We are buying 3 licences at 249 dollars each with a 15% discount, plus a 12 dollar setup fee. What do we pay in total?"
```

Use another provider by setting `AGENT_BASE_URL`, `AGENT_MODEL` and `AGENT_API_KEY`
(any server that speaks the OpenAI Chat Completions API with tools).

## The runs/ folder

The code in this folder is the final version (v5). The logs were produced by earlier versions as the harness evolved:

| Log | Version | Change from the previous version |
|---|---|---|
| run1-full-v1 | v1 | repeat guard, step limit, error stop, forced final answer |
| run2-full-v2 | v2 | one tool call per step; calculator echoes its expression |
| run3-full-v3 | v3 | missing-file error lists real files; nudge when a tool is named but not called |
| run4-full-v4-task1 | v4 | nudge also catches narrated calls ("Calling the grep tool") |
| run5-full-v5 | v5 | stop as `unreliable` if the model fakes a tool call after the nudge |
| run6-bare-v5 | v5 `--bare` | guards switched off, for comparison |

All runs: Ollama 0.40.22, llama3.2:3b, temperature 0, seed 42, CPU only, 19 December 2026.


Article: [How to Build an AI Agent in Python from Scratch (No Framework)](https://llmsquery.com/build-ai-agent-python/)
