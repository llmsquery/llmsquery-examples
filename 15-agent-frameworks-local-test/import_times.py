"""Times a cold Python start plus the framework imports used in each test script (3 runs each)."""
import subprocess, time, os
IMPORTS = {"langgraph": "from langchain_ollama import ChatOllama; from langgraph.graph import StateGraph; from langgraph.prebuilt import ToolNode",
           "pydanticai": "from pydantic_ai import Agent; from pydantic_ai.models.ollama import OllamaModel",
           "smolagents": "from smolagents import ToolCallingAgent, OpenAIServerModel, tool",
           "oaiagents": "from agents import Agent, Runner, OpenAIChatCompletionsModel"}
for v, imp in IMPORTS.items():
    ts = []
    for _ in range(3):
        t = time.perf_counter(); subprocess.run([os.path.abspath(f".venv-{v}/Scripts/python.exe"), "-c", imp], check=True); ts.append(round(time.perf_counter() - t, 2))
    print(v, ts)
