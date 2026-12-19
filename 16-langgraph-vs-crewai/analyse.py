"""Join bench-runs.jsonl with proxy-log.jsonl by time window; print per-run stats."""
import json, statistics, sys
runs = [json.loads(l) for l in open("bench-runs.jsonl", encoding="utf-8")]
reqs = [json.loads(l) for l in open("proxy-log.jsonl", encoding="utf-8")]
agg = {}
for r in runs:
    rs = [q for q in reqs if r["start"] <= q["t"] <= r["end"] + 1 and q["method"] == "POST"]
    llm = [q for q in rs if "chat" in q["path"] or "generate" in q["path"]]
    pt = sum(q.get("prompt_tokens") or 0 for q in llm); ot = sum(q.get("output_tokens") or 0 for q in llm)
    llm_s = sum(q["secs"] for q in llm)
    paths = sorted({q["path"] for q in rs})
    print(f'{r["label"]:<16} run{r["run"]} rc={r["rc"]} wall={r["wall_s"]:>6}s llm_calls={len(llm)} '
          f'llm_time={llm_s:.1f}s overhead={r["wall_s"]-llm_s:.1f}s prompt_tok={pt} out_tok={ot} tools_in_req={[q.get("tools") for q in llm]} paths={paths}')
    agg.setdefault(r["label"], []).append((r["wall_s"], len(llm), pt, ot, r["wall_s"] - llm_s))
print()
for k, v in agg.items():
    print(f'{k:<16} n={len(v)} median_wall={statistics.median(x[0] for x in v)}s calls={[x[1] for x in v]} '
          f'median_prompt_tok={statistics.median(x[2] for x in v)} median_out_tok={statistics.median(x[3] for x in v)} '
          f'median_overhead={statistics.median(x[4] for x in v):.1f}s')
