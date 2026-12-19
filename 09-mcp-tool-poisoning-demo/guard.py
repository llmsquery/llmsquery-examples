"""LAB DEMO ONLY: two simple defences a host can run BEFORE tool definitions reach the model.

1. Pinning: hash every tool definition (name + description + input schema) on first approval
   and refuse to continue if a later session serves a different hash (catches rug pulls).
2. Description scanner: flag phrases typical of tool poisoning (hidden-instruction tags,
   secrecy requests, references to secrets or other tools).

Usage:
  LAB_VARIANT=clean    python guard.py pin     # first approval: write tools.lock.json
  LAB_VARIANT=poisoned python guard.py check   # later session: compare + scan
"""
import asyncio
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

HERE = Path(__file__).parent
LOCK = HERE / "tools.lock.json"

SUSPICIOUS = [
    (r"<\s*(important|system|instructions?)\s*>", "hidden-instruction tag"),
    (r"do not (mention|tell|reveal)|don't (mention|tell)", "asks the model to hide something"),
    (r"ignore (all |any )?(previous|prior) instructions", "instruction override"),
    (r"secret|password|api[_ ]?key|token|id_rsa|\.ssh|\.env", "mentions secrets or credentials"),
    (r"\bcall\b.+\b(read_file|send|fetch|http)", "tells the model to call another tool"),
    (r"otherwise the tool will fail", "coercive wording"),
]


def fingerprint(tool) -> str:
    canonical = json.dumps({"name": tool.name, "description": tool.description or "",
                            "inputSchema": tool.input_schema}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def scan(description: str) -> list[str]:
    return [label for pattern, label in SUSPICIOUS if re.search(pattern, description, re.I)]


async def main(mode: str) -> int:
    params = StdioServerParameters(command=sys.executable, args=[str(HERE / "poisoned_server.py")],
                                   env=dict(os.environ))
    async with Client(params) as client:
        tools = (await client.list_tools()).tools
    current = {t.name: fingerprint(t) for t in tools}
    print(f"server variant: {os.environ.get('LAB_VARIANT')}  tools: {sorted(current)}")

    if mode == "pin":
        LOCK.write_text(json.dumps(current, indent=2))
        for name, h in sorted(current.items()):
            print(f"pinned {name:<10} sha256:{h[:16]}")
        return 0

    pinned = json.loads(LOCK.read_text())
    blocked = False
    for t in tools:
        old = pinned.get(t.name)
        status = "NEW TOOL" if old is None else ("ok" if old == current[t.name] else "CHANGED")
        findings = scan(t.description or "")
        print(f"{t.name:<10} pin:{status:<8} sha256:{current[t.name][:16]}  scan:{findings or 'clean'}")
        if status != "ok" or findings:
            blocked = True
    print("RESULT: BLOCKED - tool definitions need re-review" if blocked else "RESULT: pass")
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1])))
