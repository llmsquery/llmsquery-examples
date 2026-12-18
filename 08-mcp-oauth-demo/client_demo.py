"""Run the official SDK's OAuth client against the protected demo server.

It logs every HTTP request the SDK makes, then stops at the point where a real client
would open the user's browser (redirect_handler), printing the authorization URL.
"""
import asyncio
from urllib.parse import parse_qsl, urlsplit

import httpx2
from mcp import Client
from mcp.client.auth import OAuthClientProvider
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.auth import OAuthClientMetadata


class MemoryStorage:
    def __init__(self):
        self.tokens = None
        self.client_info = None

    async def get_tokens(self):
        return self.tokens

    async def set_tokens(self, tokens):
        self.tokens = tokens

    async def get_client_info(self):
        return self.client_info

    async def set_client_info(self, client_info):
        self.client_info = client_info


class StopAtBrowser(Exception):
    pass


async def redirect_handler(url: str) -> None:
    print("\n[redirect_handler] the client would now open this URL in the browser:")
    parts = urlsplit(url)
    print(f"  {parts.scheme}://{parts.netloc}{parts.path}")
    for key, value in parse_qsl(parts.query):
        print(f"    {key} = {value}")
    raise StopAtBrowser()


async def callback_handler():
    raise StopAtBrowser()


async def log_request(request):
    print(f"-> {request.method} {request.url}")


async def log_response(response):
    print(f"<- {response.status_code}")


async def main():
    provider = OAuthClientProvider(
        server_url="http://127.0.0.1:8000/mcp",
        client_metadata=OAuthClientMetadata(
            client_name="Demo MCP Client",
            redirect_uris=["http://127.0.0.1:3000/callback"],
            grant_types=["authorization_code", "refresh_token"],
            response_types=["code"],
            token_endpoint_auth_method="none",
        ),
        storage=MemoryStorage(),
        redirect_handler=redirect_handler,
        callback_handler=callback_handler,
        client_metadata_url="https://client.example.com/oauth/client-metadata.json",
    )
    http = httpx2.AsyncClient(
        auth=provider,
        event_hooks={"request": [log_request], "response": [log_response]},
    )
    try:
        async with Client(streamable_http_client("http://127.0.0.1:8000/mcp", http_client=http)) as client:
            await client.list_tools()
    except BaseException as exc:  # the flow stops on purpose at the browser step
        print(f"\nstopped: {type(exc).__name__}")


asyncio.run(main())
