"""Runs each framework once per question through count_proxy.py (port 11500) to log
how many model requests each makes and how many prompt/output tokens they use."""
import subprocess, os, json
Q1 = "Where is my order A-1042 and when will it arrive?"
Q2 = "Where is my order Z-999 and when will it arrive?"
RUNS = {"LangGraph": (".venv-langgraph", "langgraph_agent.py"),
        "Pydantic AI": (".venv-pydanticai", "pydanticai_agent.py"),
        "smolagents": (".venv-smolagents", "smolagents_agent.py"),
        "OpenAI Agents SDK": (".venv-oaiagents", "openai_agents_agent.py")}
env = dict(os.environ, PYDANTIC_AI_NO_BANNER="1", PYDANTIC_AI_NO_VERSION_CHECK="1", PYTHONIOENCODING="utf-8")
for qn, q in (("Q1", Q1), ("Q2", Q2)):
    for name, (venv, script) in RUNS.items():
        src = open(script, encoding="utf-8").read().replace(Q1, q)
        src = src.replace("http://localhost:11434/v1", "http://localhost:11500/v1")
        src = src.replace('ChatOllama(model="llama3.2:3b", temperature=0)',
                          'ChatOllama(model="llama3.2:3b", temperature=0, base_url="http://localhost:11500")')
        assert "11500" in src, name
        tmp = f"_px_{script}"; open(tmp, "w", encoding="utf-8").write(src)
        open("proxy-log.jsonl", "a").write(json.dumps({"marker": f"{qn} {name}"}) + "\n")
        p = subprocess.run([os.path.join(venv, "Scripts", "python.exe"), tmp], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        print(qn, name, p.returncode, p.stdout.strip().replace("\n", " / ")[:200], p.stderr.strip()[-200:])
        os.remove(tmp)
