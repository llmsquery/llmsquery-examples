# 13-agent-vs-workflow-vs-chatbot

The same task done three ways (chatbot, fixed workflow, agent) on a local model; all runs kept, including an aborted one with a leaky prompt example.

Article: [AI Agent vs Agentic Workflow vs Chatbot: What's the Difference?](https://llmsquery.com/ai-agent-vs-agentic-workflow/)

Recorded December 2026 on a Windows 11 laptop (Intel i5-1135G7, 7.7 GB RAM) with Ollama and `llama3.2:3b` unless the article says otherwise. The `.txt`, `.json` and `.jsonl` files are the raw outputs of those runs, unedited apart from replacing local paths with placeholders.

## Files

- `agent_v3_no_examples.py`
- `results-run1.json`
- `results-run3.json`
- `results-run4-agent_v3.json`
- `run1-log-2026-12-18.txt`
- `run2-ABORTED-leaky-example-log.txt`
- `run3-log-2026-12-18.txt`
- `run4-agent_v3-log-2026-12-18.txt`
- `three_ways.py`
- `three_ways_run1.py`

## Running

Create a virtual environment, install the packages named at the top of each script (exact versions are in the article), start Ollama with `ollama pull llama3.2:3b`, then run the scripts with `python <script>.py`. Results from a small local model vary from run to run.
