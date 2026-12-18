# LLMs Query examples

These are the code and raw test outputs behind the hands-on parts of articles on [llmsquery.com](https://llmsquery.com). Everything here was run on real hardware, and the results are recorded word for word in each folder's `RESULTS.md` or `out_*.txt` / `*-output.txt` files. Nothing has been tidied up after the fact.

Test machine for the local-LLM folders: Intel i5-1135G7 laptop, 7.7 GB RAM, NVIDIA MX330 (2 GB), Windows 11, Ollama 0.40.22. MCP folders use the official Python SDK `mcp` 2.3.0, protocol revision 2026-07-28.

| Folder | What it shows | Article |
|---|---|---|
| `01-ollama-laptop-benchmark` | Llama 3.2 3B in Ollama: about 8 tok/s; a 2 GB GPU barely helps | [How to run LLMs locally](https://llmsquery.com/run-llm-locally/) |
| `02-vscode-fim-autocomplete-test` | Chat model refused FIM; `qwen2.5-coder:1.5b-base` autocomplete got 4 of 5 correct, 0.6–1.3 s | [Local LLM in VS Code](https://llmsquery.com/local-llm-vs-code/) |
| `03-ollama-function-calling-test` | Tool calling with a 3B model: what worked and what didn't | [Best open-source LLMs for function calling](https://llmsquery.com/best-open-source-llm-for-function-calling/) |
| `04-mcp-vs-function-calling` | The same tool via function calling, via MCP, and bridged | [MCP vs function calling](https://llmsquery.com/mcp-vs-function-calling/) |
| `05-project-notes-mcp-server` | A complete MCP server in Python: 3 tools, a resource and a prompt; 12 pytest tests | [Build an MCP server in Python](https://llmsquery.com/build-mcp-server-python/) |
| `06-mcp-client-configs` | Tested configs for Claude Desktop, Cursor and VS Code Copilot, plus two broken ones | [Add an MCP server to Claude Desktop, Cursor and VS Code](https://llmsquery.com/add-mcp-server-to-cursor/) |
| `07-mcp-vs-rest-api` | One REST API called directly and as an MCP tool; token cost measured | [MCP vs API](https://llmsquery.com/mcp-vs-api/) |
| `08-mcp-oauth-demo` | Local demo of the 401, Protected Resource Metadata, scope errors and PKCE | [MCP OAuth 2.1](https://llmsquery.com/mcp-oauth/) |

Some articles are scheduled and will be live by mid-January 2027.

## Running an example

```bash
cd 05-project-notes-mcp-server
python -m venv .venv
.venv/bin/pip install "mcp[cli]==2.3.0" pytest   # on Windows: .venv\Scripts\pip
.venv/bin/python -m pytest -v
```

Paths in the example configs and outputs use placeholders such as `C:\path\to\project` and `/Users/you/...`. Replace them with your own.

Related: [rag-chatbot-python](https://github.com/llmsquery/rag-chatbot-python), a RAG chatbot in plain Python.

## License

MIT
