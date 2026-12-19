# smolagents 1.26.1 (smolagents[openai]), local llama3.2:3b via Ollama's OpenAI-compatible API
import json
from smolagents import ToolCallingAgent, OpenAIServerModel, tool

ORDERS = {"A-1042": {"status": "shipped", "carrier": "DHL", "eta": "2027-01-06"}}

@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID.

    Args:
        order_id: The order ID.
    """
    print(f"[tool] get_order_status({order_id!r})")
    return json.dumps(ORDERS.get(order_id.strip().upper(), {"error": "order not found"}))

model = OpenAIServerModel(model_id="llama3.2:3b", api_base="http://localhost:11434/v1",
                          api_key="ollama", temperature=0)
agent = ToolCallingAgent(tools=[get_order_status], model=model, max_steps=5, verbosity_level=0)
print(agent.run("Where is my order A-1042 and when will it arrive?"))
