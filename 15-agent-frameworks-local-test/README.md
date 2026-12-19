# 15-agent-frameworks-local-test

One single-tool agent in LangGraph, Pydantic AI, smolagents and the OpenAI Agents SDK against Ollama; a counting proxy, install sizes, import times and pinned versions.

Article: [Best AI Agent Frameworks in 2026: LangGraph, CrewAI, OpenAI Agents SDK, and More](https://llmsquery.com/best-ai-agent-frameworks/)

Recorded December 2026 on a Windows 11 laptop (Intel i5-1135G7, 7.7 GB RAM) with Ollama and `llama3.2:3b` unless the article says otherwise. The `.txt`, `.json` and `.jsonl` files are the raw outputs of those runs, unedited apart from replacing local paths with placeholders.

## Files

- `bench-log-2026-12-19.txt`
- `bench-results.json`
- `bench.py`
- `count_proxy.py`
- `freeze-langgraph.txt`
- `freeze-oaiagents.txt`
- `freeze-pydanticai.txt`
- `freeze-smolagents.txt`
- `import-times.txt`
- `import_times.py`
- `install-sizes.txt`
- `install-times.txt`
- `langgraph_agent.py`
- `openai_agents_agent.py`
- `proxy-log.jsonl`
- `proxy-run-log-2026-12-19.txt`
- `proxy_run.py`
- `pydanticai_agent.py`
- `smolagents-docstring-error-2026-12-19.txt`
- `smolagents_agent.py`

## Running

Create a virtual environment, install the packages named at the top of each script (exact versions are in the article), start Ollama with `ollama pull llama3.2:3b`, then run the scripts with `python <script>.py`. Results from a small local model vary from run to run.
