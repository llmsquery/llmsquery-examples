"""Runs each framework script 3x on two questions; records wall time and output. Usage: python -I bench.py"""
import subprocess, time, json, os, sys, datetime
Q1 = "Where is my order A-1042 and when will it arrive?"
Q2 = "Where is my order Z-999 and when will it arrive?"   # not in ORDERS: correct answer = not found
RUNS = {"LangGraph": (".venv-langgraph", "langgraph_agent.py"),
        "Pydantic AI": (".venv-pydanticai", "pydanticai_agent.py"),
        "smolagents": (".venv-smolagents", "smolagents_agent.py"),
        "OpenAI Agents SDK": (".venv-oaiagents", "openai_agents_agent.py")}
env = dict(os.environ, PYDANTIC_AI_NO_BANNER="1", PYDANTIC_AI_NO_VERSION_CHECK="1", PYTHONIOENCODING="utf-8")
results = []
for qname, q in (("Q1", Q1), ("Q2", Q2)):
    for name, (venv, script) in RUNS.items():
        src = open(script, encoding="utf-8").read().replace(Q1, q)
        tmp = f"_tmp_{script}"; open(tmp, "w", encoding="utf-8").write(src)
        for i in range(3):
            t = time.perf_counter()
            p = subprocess.run([os.path.join(venv, "Scripts", "python.exe"), tmp], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=600)
            dt = time.perf_counter() - t
            r = {"q": qname, "framework": name, "run": i + 1, "seconds": round(dt, 1), "rc": p.returncode,
                 "stdout": p.stdout.strip(), "stderr_tail": p.stderr.strip()[-600:]}
            results.append(r); print(json.dumps(r, ensure_ascii=False)); sys.stdout.flush()
        os.remove(tmp)
json.dump({"date": datetime.datetime.now().isoformat(timespec="minutes"), "results": results},
          open("bench-results.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
