"""Follow-up run: agent_v2 again, but with every example removed from tool
descriptions and error messages (run 3 showed the model copying them)."""
import json, sys, time
import three_ways as tw

tw.TOOLS[0]["function"]["parameters"]["properties"]["product"]["description"] = "Product name or SKU."
tw.TOOLS[1]["function"]["description"] = "Evaluate an arithmetic expression made of plain numbers."
_orig = tw.calculator
def calculator(expression):
    out = json.loads(_orig(expression))
    if "error" in out:
        out = {"error": "calculator accepts plain numbers only. Call lookup_price first, "
                        "then pass the returned prices."}
    return json.dumps(out)
tw.FUNCS["calculator"] = calculator

tw.chat([{"role": "user", "content": "hi"}])
rows = []
for qid, q, expected in tw.QUESTIONS:
    tw.STATS.update(calls=0, tokens=0); trace = []
    t0 = time.perf_counter()
    ans = tw.agent(q, trace=trace, system=tw.AGENT_V2_PROMPT)
    secs = time.perf_counter() - t0
    hit = any(e in ans for e in expected)
    print(f"\n=== {qid} | agent_v3 | {secs:.1f}s | {tw.STATS['calls']} calls | "
          f"{tw.STATS['tokens']} tokens | expected value present: {hit}")
    for t in trace: print("   tool:", t)
    print(ans.strip()); sys.stdout.flush()
    rows.append({"q": qid, "arch": "agent_v3", "seconds": round(secs, 1), "llm_calls": tw.STATS["calls"],
                 "tokens": tw.STATS["tokens"], "contains_expected": hit, "answer": ans, "trace": trace})
json.dump(rows, open("results-run4-agent_v3.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
