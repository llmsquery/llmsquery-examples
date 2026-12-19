"""Run a script N times through the proxy; record wall time, import time and output.
usage: bench.py <venv-python> <script> <label> <n>"""
import json, os, subprocess, sys, time, pathlib

py, script, label, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
here = pathlib.Path(__file__).parent
env = dict(os.environ, OLLAMA_URL="http://127.0.0.1:11435", PYTHONIOENCODING="utf-8",
           CREWAI_DISABLE_TELEMETRY="true", OTEL_SDK_DISABLED="true", CREWAI_TRACING_ENABLED="false")
for i in range(1, n + 1):
    t0 = time.time()
    p = subprocess.run([py, script], capture_output=True, text=True, encoding="utf-8", env=env, cwd=here,
                       stdin=subprocess.DEVNULL)
    t1 = time.time()
    rec = {"label": label, "run": i, "start": t0, "end": t1, "wall_s": round(t1 - t0, 1),
           "rc": p.returncode, "stdout": p.stdout, "stderr": p.stderr[-4000:]}
    with open(here / "bench-runs.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(label, i, "rc", p.returncode, "wall", rec["wall_s"], "s")
