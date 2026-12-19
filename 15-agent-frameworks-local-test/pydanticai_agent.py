# Pydantic AI 2.82.0 (pydantic-ai-slim[openai]), local llama3.2:3b via Ollama
import json
from pydantic_ai import Agent
from pydantic_ai.models.ollama import OllamaModel
from pydantic_ai.providers.ollama import OllamaProvider

ORDERS = {"A-1042": {"status": "shipped", "carrier": "DHL", "eta": "2027-01-06"}}

model = OllamaModel("llama3.2:3b", provider=OllamaProvider(base_url="http://localhost:11434/v1"))
agent = Agent(model, model_settings={"temperature": 0})

@agent.tool_plain
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    print(f"[tool] get_order_status({order_id!r})")
    return json.dumps(ORDERS.get(order_id.strip().upper(), {"error": "order not found"}))

result = agent.run_sync("Where is my order A-1042 and when will it arrive?")
print(result.output)
