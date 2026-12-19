# LangGraph 1.3.5 + langchain-ollama 1.2.0, local llama3.2:3b via Ollama
import json
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode, tools_condition

ORDERS = {"A-1042": {"status": "shipped", "carrier": "DHL", "eta": "2027-01-06"}}

@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    print(f"[tool] get_order_status({order_id!r})")
    return json.dumps(ORDERS.get(order_id.strip().upper(), {"error": "order not found"}))

llm = ChatOllama(model="llama3.2:3b", temperature=0).bind_tools([get_order_status])

def call_model(state: MessagesState):
    return {"messages": [llm.invoke(state["messages"])]}

graph = StateGraph(MessagesState)
graph.add_node("model", call_model)
graph.add_node("tools", ToolNode([get_order_status]))
graph.add_edge(START, "model")
graph.add_conditional_edges("model", tools_condition)
graph.add_edge("tools", "model")
app = graph.compile()

result = app.invoke({"messages": [("user", "Where is my order A-1042 and when will it arrive?")]},
                    {"recursion_limit": 10})
print(result["messages"][-1].content)
