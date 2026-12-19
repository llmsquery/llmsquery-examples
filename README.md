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
| `09-mcp-tool-poisoning-demo` | A harmless lab showing MCP tool poisoning | [MCP Security Risks](https://llmsquery.com/mcp-security-risks/) |
| `10-mcp-servers-hands-on` | Scripts that start popular MCP servers, list their tools and check guardrails | [Best MCP Servers for Developers in 2026](https://llmsquery.com/best-mcp-servers/) |
| `11-mcp-vs-a2a-demo` | A stock-lookup MCP server, an A2A agent and an orchestrator that uses both, with the raw HTTP requests and responses | [MCP vs A2A](https://llmsquery.com/mcp-vs-a2a/) |
| `12-first-ai-agent` | A minimal tool-using agent loop over a small workspace, two versions, with the real run log | [What Are AI Agents? How They Work, Architecture, and Real Examples](https://llmsquery.com/what-are-ai-agents/) |
| `13-agent-vs-workflow-vs-chatbot` | The same task done three ways (chatbot, fixed workflow, agent) on a local model | [AI Agent vs Agentic Workflow vs Chatbot](https://llmsquery.com/ai-agent-vs-agentic-workflow/) |
| `14-react-vs-native-tool-calling` | Text ReAct vs native tool calls on the same 5 questions with a local 3B model | [ReAct Prompting Explained](https://llmsquery.com/react-prompting/) |
| `15-agent-frameworks-local-test` | One single-tool agent in LangGraph, Pydantic AI, smolagents and the OpenAI Agents SDK against Ollama | [Best AI Agent Frameworks in 2026](https://llmsquery.com/best-ai-agent-frameworks/) |
| `16-langgraph-vs-crewai` | The same research task in LangGraph and CrewAI (crew and Flow), every LLM call counted through a proxy | [LangGraph vs CrewAI](https://llmsquery.com/langgraph-vs-crewai/) |
| `17-miniagent-from-scratch` | A framework-free AI agent | [How to Build an AI Agent in Python from Scratch (No Framework)](https://llmsquery.com/build-ai-agent-python/) |
| `18-llm-function-calling-demo` | The function-calling cycle in plain Python against a local model | [How LLM Function Calling Works (with a Python Example)](https://llmsquery.com/llm-function-calling/) |

Some articles are scheduled and will be live by early February 2027.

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
