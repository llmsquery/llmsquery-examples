# M6 hands-on test log (18 December 2026, Asia/Dhaka)

Machine: Windows 11 Home, Python 3.12, uv 0.11.27. Client: official MCP Python SDK `mcp[cli]==2.3.0` in `..\.venv` (not global).
Servers launched by the client with `uvx` and pinned versions: mcp-server-git==2026.12.18, mcp-server-fetch==2026.12.18, mcp-server-time==2026.12.18. No global installs, no accounts. Node-based servers (Filesystem, Playwright, Chrome DevTools, etc.) were NOT run.
Throwaway git repo in the session scratchpad: one commit (README.md) + untracked notes.txt.

Files:
- try_servers.py -> run1.txt (first run, includes uv download/npm messages; annotation attribute bug: printed readOnlyHint=None), run2.txt (fixed labels; the output used in the article)
- inspect_tools.py -> inspect_git.txt (raw annotations), remote_mslearn.txt, remote_context7.txt
- guardrails.py -> guardrails.txt

Observations:
1. All five servers reported protocol 2026-07-28.
2. Git: 15 tools; 9 annotated read-only; git_reset, git_checkout, git_merge annotated destructive_hint=true.
3. Fetch, first use: uvx installed 47 packages, then the server ran npm to install Readability.js deps ("added 31 packages in 31s") into the uv cache because Node is on PATH. Documented in its README.
4. Whole first run took 2m02s (downloads). Later runs used the cache.
5. Guardrails: git_status on a repo outside --repository -> isError=True "...is outside the allowed repository..."; fetch http://127.0.0.1:8080/ -> isError=True "Refused to fetch ... not a public address. Start the server with --allow-private-ips ...".
6. Remote: Microsoft Learn 3 tools, Context7 2 tools (no API key), all read_only_hint=true.
