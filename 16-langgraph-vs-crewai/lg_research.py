"""Research-and-summarise in LangGraph: two nodes, explicit state."""
import os, pathlib
from typing import TypedDict
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START, END

SOURCE = pathlib.Path(__file__).parent / "data" / "mcp-notes.txt"
QUESTION = "What changed in the MCP 2026-07-28 specification revision?"
llm = ChatOllama(model="llama3.2:3b", temperature=0, seed=42,
                 base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"))

class State(TypedDict):
    question: str
    notes: str
    facts: str
    summary: str

def research(state: State) -> dict:
    prompt = (f"Source text:\n{state['notes']}\n\nList the facts from the source text "
              f"that answer: {state['question']}\nUse only the source. One fact per line.")
    return {"facts": llm.invoke(prompt).content}

def summarise(state: State) -> dict:
    prompt = (f"Facts:\n{state['facts']}\n\nWrite a 3-sentence summary answering: "
              f"{state['question']}\nUse only these facts.")
    return {"summary": llm.invoke(prompt).content}

builder = StateGraph(State)
builder.add_node("research", research)
builder.add_node("summarise", summarise)
builder.add_edge(START, "research")
builder.add_edge("research", "summarise")
builder.add_edge("summarise", END)
graph = builder.compile()

if __name__ == "__main__":
    result = graph.invoke({"question": QUESTION, "notes": SOURCE.read_text(encoding="utf-8")})
    print("FACTS:\n" + result["facts"] + "\n\nSUMMARY:\n" + result["summary"])
