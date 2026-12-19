"""A2A server: a 'stock agent' that other agents can delegate to.
Inside, it uses llama3.2:3b (Ollama) plus the MCP server above. Agent-to-AGENT layer."""
import json
import sys
import urllib.request

import uvicorn
from starlette.applications import Starlette

from a2a.helpers import get_message_text, new_task_from_user_message, new_text_message, new_text_part
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill, TaskState
from mcp import Client, StdioServerParameters

OLLAMA = "http://127.0.0.1:11434/api/chat"


def chat(messages, tools=None):
    body = {"model": "llama3.2:3b", "messages": messages, "stream": False, "options": {"temperature": 0}}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.load(resp)["message"]


class StockExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        if not context.current_task:
            await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue=event_queue, task_id=task.id, context_id=task.context_id)
        await updater.update_status(state=TaskState.TASK_STATE_WORKING,
                                    message=new_text_message("Checking the warehouse via MCP..."))

        question = get_message_text(context.message)
        server = StdioServerParameters(command=sys.executable, args=["stock_mcp.py"])
        async with Client(server) as mcp:                      # MCP: agent -> tool
            tools = [{"type": "function", "function": {"name": t.name, "description": t.description,
                      "parameters": t.input_schema}} for t in (await mcp.list_tools()).tools]
            messages = [{"role": "user", "content": question}]
            reply = chat(messages, tools)
            messages.append(reply)
            for call in reply.get("tool_calls", []):
                fn = call["function"]
                result = await mcp.call_tool(fn["name"], fn["arguments"])
                print("MCP tools/call", fn["name"], json.dumps(fn["arguments"]), "->",
                      json.dumps(result.structured_content), flush=True)
                messages.append({"role": "tool", "content": result.content[0].text})
            answer = chat(messages, tools)["content"] if reply.get("tool_calls") else reply["content"]

        await updater.add_artifact(parts=[new_text_part(text=answer, media_type="text/plain")], name="stock_answer")
        await updater.update_status(state=TaskState.TASK_STATE_COMPLETED)

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("cancel not supported")


card = AgentCard(
    name="Stock Agent",
    description="Answers stock questions about our products. Uses an MCP warehouse tool internally.",
    version="1.0.0",
    default_input_modes=["text/plain"],
    default_output_modes=["text/plain"],
    capabilities=AgentCapabilities(streaming=True),
    supported_interfaces=[AgentInterface(protocol_binding="JSONRPC", url="http://127.0.0.1:9999",
                                         protocol_version="1.0")],
    skills=[AgentSkill(id="stock_check", name="Stock check",
                       description="Tells you whether a SKU is in stock and how many units are left.",
                       tags=["inventory"], examples=["Is KB-101 in stock?"])],
)

handler = DefaultRequestHandler(agent_executor=StockExecutor(), task_store=InMemoryTaskStore(), agent_card=card)
app = Starlette(routes=[*create_agent_card_routes(card), *create_jsonrpc_routes(handler, "/")])

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=9999, log_level="warning")
