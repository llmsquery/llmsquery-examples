# 10-mcp-servers-hands-on

Scripts that start popular MCP servers, list their tools and check guardrails; raw outputs included.

Article: [Best MCP Servers for Developers in 2026](https://llmsquery.com/best-mcp-servers/)

Recorded December 2026 on a Windows 11 laptop (Intel i5-1135G7, 7.7 GB RAM) with Ollama and `llama3.2:3b` unless the article says otherwise. The `.txt`, `.json` and `.jsonl` files are the raw outputs of those runs, unedited apart from replacing local paths with placeholders.

## Files

- `guardrails.py`
- `guardrails.txt`
- `inspect_git.txt`
- `inspect_tools.py`
- `remote_context7.txt`
- `remote_mslearn.txt`
- `run1.txt`
- `run2.txt`
- `test-log.md`
- `try_servers.py`

## Running

Create a virtual environment, install the packages named at the top of each script (exact versions are in the article), start Ollama with `ollama pull llama3.2:3b`, then run the scripts with `python <script>.py`. Results from a small local model vary from run to run.
