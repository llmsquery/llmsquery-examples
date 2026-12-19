# OpenAI Agents SDK 0.28.0, local llama3.2:3b via Ollama's OpenAI-compatible API
import json
from openai import AsyncOpenAI
from agents import Agent, Runner, ModelSettings, OpenAIChatCompletionsModel, function_tool, set_tracing_disabled

set_tracing_disabled(True)  # traces go to OpenAI by default; we have no OpenAI key
ORDERS = {"A-1042": {"status": "shipped", "carrier": "DHL", "eta": "2027-01-06"}}

@function_tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of a customer order by its order ID."""
    print(f"[tool] get_order_status({order_id!r})")
    return json.dumps(ORDERS.get(order_id.strip().upper(), {"error": "order not found"}))

client = AsyncOpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
agent = Agent(name="Order assistant",
              model=OpenAIChatCompletionsModel(model="llama3.2:3b", openai_client=client),
              model_settings=ModelSettings(temperature=0), tools=[get_order_status])

result = Runner.run_sync(agent, "Where is my order A-1042 and when will it arrive?", max_turns=5)
print(result.final_output)
