# 16-langgraph-vs-crewai

The same research task in LangGraph and CrewAI (crew and Flow), every LLM call counted through a proxy; human-in-the-loop demo.

Article: [LangGraph vs CrewAI: Which Agent Framework Fits Your Project?](https://llmsquery.com/langgraph-vs-crewai/)

Recorded December 2026 on a Windows 11 laptop (Intel i5-1135G7, 7.7 GB RAM) with Ollama and `llama3.2:3b` unless the article says otherwise. The `.txt`, `.json` and `.jsonl` files are the raw outputs of those runs, unedited apart from replacing local paths with placeholders.

## Files

- `analyse.py`
- `bench-runs.jsonl`
- `bench.py`
- `crew_research.py`
- `crew_research_flow.py`
- `crew_research_tool.py`
- `data/mcp-notes.txt`
- `lg_research.py`
- `lg_research_hitl.py`
- `lg_research_tool.py`
- `ollama_proxy.py`
- `pilot/bench-runs.jsonl`
- `pilot/proxy-log.jsonl`
- `proxy-log.jsonl`
- `run-log-2026-12-19.txt`

## Running

Create a virtual environment, install the packages named at the top of each script (exact versions are in the article), start Ollama with `ollama pull llama3.2:3b`, then run the scripts with `python <script>.py`. Results from a small local model vary from run to run.
