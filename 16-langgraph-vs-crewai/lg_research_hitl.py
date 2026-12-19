"""Variant C (LangGraph): pause for human review between the two steps, then resume."""
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command, interrupt
from langgraph.graph import StateGraph, START, END
from lg_research import State, research, summarise, SOURCE, QUESTION

def review(state: State) -> dict:
    decision = interrupt({"facts_to_check": state["facts"]})   # graph pauses here
    return {} if decision == "approve" else {"facts": decision}  # or replace the facts

builder = StateGraph(State)
builder.add_node("research", research)
builder.add_node("review", review)
builder.add_node("summarise", summarise)
builder.add_edge(START, "research")
builder.add_edge("research", "review")
builder.add_edge("review", "summarise")
builder.add_edge("summarise", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "review-1"}}
first = graph.invoke({"question": QUESTION, "notes": SOURCE.read_text(encoding="utf-8")}, config)
print("PAUSED BEFORE:", graph.get_state(config).next)
print("INTERRUPT PAYLOAD KEYS:", list(first["__interrupt__"][0].value))
final = graph.invoke(Command(resume="approve"), config)       # a human approves
print("RESUMED. SUMMARY:\n" + final["summary"])
print("CHECKPOINTS SAVED:", len(list(graph.get_state_history(config))))
