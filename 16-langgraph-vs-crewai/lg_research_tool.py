"""Variant B (LangGraph): the research step must call a read_notes tool itself."""
import os, pathlib
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition

DATA = pathlib.Path(__file__).parent / "data"
QUESTION = "What changed in the MCP 2026-07-28 specification revision?"
llm = ChatOllama(model="llama3.2:3b", temperature=0, seed=42,
                 base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"))

@tool
def read_notes(filename: str) -> str:
    """Read a research notes file from the data folder, e.g. 'mcp-notes.txt'."""
    path = (DATA / filename).resolve()
    if path.parent != DATA.resolve() or not path.exists():
        return f"Error: no file named {filename!r}"
    return path.read_text(encoding="utf-8")

llm_with_tools = llm.bind_tools([read_notes])

def research(state: MessagesState) -> dict:
    return {"messages": [llm_with_tools.invoke(state["messages"])]}

def summarise(state: MessagesState) -> dict:
    facts = state["messages"][-1].content
    prompt = (f"Facts:\n{facts}\n\nWrite a 3-sentence summary answering: {QUESTION}\n"
              "Use only these facts.")
    return {"messages": [llm.invoke(prompt)]}

builder = StateGraph(MessagesState)
builder.add_node("research", research)
builder.add_node("tools", ToolNode([read_notes]))
builder.add_node("summarise", summarise)
builder.add_edge(START, "research")
builder.add_conditional_edges("research", tools_condition, {"tools": "tools", END: "summarise"})
builder.add_edge("tools", "research")
builder.add_edge("summarise", END)
graph = builder.compile()

if __name__ == "__main__":
    task = (f"Use the read_notes tool to read 'mcp-notes.txt'. Then list the facts from it that "
            f"answer: {QUESTION}\nUse only the file. One fact per line.")
    result = graph.invoke({"messages": [("user", task)]}, {"recursion_limit": 10})
    for m in result["messages"]:
        calls = getattr(m, "tool_calls", None)
        print(f"[{m.type}] " + (f"tool_calls={calls}" if calls else m.content[:600]))
