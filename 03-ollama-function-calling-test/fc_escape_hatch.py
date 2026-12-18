"""Mitigation test: add an 'answer_directly' tool so the model has a legal way to not call a real tool. 18 Dec 2026."""
import json, sys
sys.path.insert(0, '.')
from fc_test_lib import post, TOOLS, MODEL, OPTS
ESC = {"type":"function","function":{"name":"answer_directly","description":"Use this when no other tool is needed: reply to the user directly with your answer.","parameters":{"type":"object","properties":{"answer":{"type":"string","description":"Your full answer to the user"}},"required":["answer"]}}}
res = {}
for name, p in {"capital": "What is the capital of France?", "rest_api": "Explain in one sentence what a REST API is.",
                "weather": "What's the weather in Dhaka right now, in celsius?", "two_tools": "Convert 250 US dollars to euros, and tell me the current time in London."}.items():
    out, secs = post("/api/chat", {"model": MODEL, "messages": [{"role":"user","content":p}], "tools": TOOLS+[ESC], "stream": False, "options": OPTS})
    res[name] = {"prompt": p, "seconds": secs, "message": out["message"]}
    print(name, secs, json.dumps(out["message"])[:300])
json.dump(res, open("fc_escape_hatch_results.json","w",encoding="utf-8"), indent=2, ensure_ascii=False)
