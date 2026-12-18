"""Follow-up: does a system prompt stop the unneeded tool call? And: does amount come back as a number if the request is repeated? 18 Dec 2026."""
import json, sys
sys.path.insert(0, '.')
from fc_test_lib import post, TOOLS, MODEL, OPTS
SYS = "You can call tools, but only when the user's request needs one. If you can answer from your own knowledge, answer directly without calling any tool."
res = {}
for name, msgs in {
  "no_tool_needed_with_system_prompt": [{"role":"system","content":SYS},{"role":"user","content":"What is the capital of France?"}],
  "no_tool_needed_2": [{"role":"system","content":SYS},{"role":"user","content":"Explain in one sentence what a REST API is."}],
  "weather_with_system_prompt": [{"role":"system","content":SYS},{"role":"user","content":"What's the weather in Dhaka right now, in celsius?"}],
  "no_tool_no_system_2": [{"role":"user","content":"Explain in one sentence what a REST API is."}],
}.items():
    out, secs = post("/api/chat", {"model": MODEL, "messages": msgs, "tools": TOOLS, "stream": False, "options": OPTS})
    res[name] = {"messages": msgs, "seconds": secs, "message": out["message"]}
    print(name, secs, json.dumps(out["message"])[:300])
json.dump(res, open("fc_followup_results.json","w",encoding="utf-8"), indent=2, ensure_ascii=False)
