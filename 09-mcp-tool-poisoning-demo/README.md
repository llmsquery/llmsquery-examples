# 09-mcp-tool-poisoning-demo

A harmless lab showing MCP tool poisoning: a poisoned tool description, what the client sent, and a guard that pins tool descriptions (tools.lock.json).

Article: [MCP Security Risks: Prompt Injection, Tool Poisoning, and How to Defend](https://llmsquery.com/mcp-security-risks/)

Recorded December 2026 on a Windows 11 laptop (Intel i5-1135G7, 7.7 GB RAM) with Ollama and `llama3.2:3b` unless the article says otherwise. The `.txt`, `.json` and `.jsonl` files are the raw outputs of those runs, unedited apart from replacing local paths with placeholders.

## Files

- `bridge.py`
- `guard-output.txt`
- `guard.py`
- `lab/exfil.log`
- `lab/fake_secrets.txt`
- `lab/notes.txt`
- `poisoned_server.py`
- `run-log-2026-12-18.txt`
- `run-stderr.txt`
- `summarize.py`
- `summary-output.txt`
- `tools.lock.json`

## Running

Create a virtual environment, install the packages named at the top of each script (exact versions are in the article), start Ollama with `ollama pull llama3.2:3b`, then run the scripts with `python <script>.py`. Results from a small local model vary from run to run.
