# 11-mcp-vs-a2a-demo

A stock-lookup MCP server, an A2A agent and an orchestrator that uses both, with the raw HTTP requests and responses.

Article: [MCP vs A2A: Agent Protocols Compared (With a Working Demo)](https://llmsquery.com/mcp-vs-a2a/)

Recorded December 2026 on a Windows 11 laptop (Intel i5-1135G7, 7.7 GB RAM) with Ollama and `llama3.2:3b` unless the article says otherwise. The `.txt`, `.json` and `.jsonl` files are the raw outputs of those runs, unedited apart from replacing local paths with placeholders.

## Files

- `orchestrator.py`
- `out_agent_card.txt`
- `out_agent_server.txt`
- `out_curl_gettask.txt`
- `out_curl_mcp_tools_call.txt`
- `out_curl_mcp_tools_list.txt`
- `out_curl_sendmessage.txt`
- `out_mcp_http_server.txt`
- `out_orchestrator.txt`
- `req_get.json`
- `req_send.json`
- `stock_agent.py`
- `stock_mcp.py`

## Running

Create a virtual environment, install the packages named at the top of each script (exact versions are in the article), start Ollama with `ollama pull llama3.2:3b`, then run the scripts with `python <script>.py`. Results from a small local model vary from run to run.
