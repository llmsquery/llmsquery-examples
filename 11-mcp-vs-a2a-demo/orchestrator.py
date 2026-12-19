"""A2A client: an orchestrator agent that discovers the stock agent and delegates a task."""
import asyncio

import httpx
from google.protobuf.json_format import MessageToJson

from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import new_text_message
from a2a.types import Role, SendMessageRequest


async def main() -> None:
    async with httpx.AsyncClient() as http:
        card = await A2ACardResolver(httpx_client=http, base_url="http://127.0.0.1:9999").get_agent_card()
    print("Discovered:", card.name, "| skills:", [s.id for s in card.skills])

    http = httpx.AsyncClient(timeout=300)  # a local 3B model can take a while
    client = await create_client(agent=card, client_config=ClientConfig(streaming=True, httpx_client=http))
    request = SendMessageRequest(message=new_text_message("Is KB-101 in stock?", role=Role.ROLE_USER))
    async for event in client.send_message(request):
        print("---", MessageToJson(event, indent=1))
    await client.close()
    await http.aclose()


asyncio.run(main())
