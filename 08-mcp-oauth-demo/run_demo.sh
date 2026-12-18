#!/usr/bin/env bash
# Sends the requests shown in the article to the local demo server and prints raw responses.
URL=http://127.0.0.1:8000/mcp
H=(-H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" -H "MCP-Protocol-Version: 2026-07-28")
LIST='{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}'
CALL='{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"whoami","arguments":{},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}'
echo '$ curl -i -X POST $URL  (no Authorization header)'
curl -s -i -X POST $URL "${H[@]}" -H "Mcp-Method: tools/list" --data "$LIST"; echo; echo
echo '$ curl -s http://127.0.0.1:8000/.well-known/oauth-protected-resource/mcp'
curl -s http://127.0.0.1:8000/.well-known/oauth-protected-resource/mcp; echo; echo
echo '$ curl -i ... -H "Authorization: Bearer test-token-for-another-api"'
curl -s -i -X POST $URL "${H[@]}" -H "Mcp-Method: tools/list" -H "Authorization: Bearer test-token-for-another-api" --data "$LIST"; echo; echo
echo '$ curl -i ... -H "Authorization: Bearer test-token-without-scope"'
curl -s -i -X POST $URL "${H[@]}" -H "Mcp-Method: tools/list" -H "Authorization: Bearer test-token-without-scope" --data "$LIST"; echo; echo
echo '$ curl -s ... -H "Authorization: Bearer test-token-for-this-server"  (tools/call whoami)'
curl -s -X POST $URL "${H[@]}" -H "Mcp-Method: tools/call" -H "Mcp-Name: whoami" -H "Authorization: Bearer test-token-for-this-server" --data "$CALL"; echo
