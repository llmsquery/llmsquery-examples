# 12-first-ai-agent

A minimal tool-using agent loop over a small workspace, two versions, with the real run log.

Article: [What Are AI Agents? How They Work, Architecture, and Real Examples](https://llmsquery.com/what-are-ai-agents/)

Recorded December 2026 on a Windows 11 laptop (Intel i5-1135G7, 7.7 GB RAM) with Ollama and `llama3.2:3b` unless the article says otherwise. The `.txt`, `.json` and `.jsonl` files are the raw outputs of those runs, unedited apart from replacing local paths with placeholders.

## Files

- `agent.py`
- `agent_v2.py`
- `run-log-2026-12-18.txt`
- `workspace/expenses.txt`
- `workspace/notes.txt`

## Running

Create a virtual environment, install the packages named at the top of each script (exact versions are in the article), start Ollama with `ollama pull llama3.2:3b`, then run the scripts with `python <script>.py`. Results from a small local model vary from run to run.
