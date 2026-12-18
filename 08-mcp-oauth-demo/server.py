"""Protected MCP server (resource server only) for the MCP OAuth 2.1 article.

Runs on 127.0.0.1:8000 with the official Python SDK (mcp 2.3.0).
SIMULATED PART: there is no real authorization server. StaticTokenVerifier accepts two
hard-coded local test tokens so we can show what the resource server does with a token
issued for it versus one issued for another API. In production you would verify a JWT
(signature, iss, aud, exp) or call the AS's introspection endpoint instead.
"""

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings

RESOURCE = "http://127.0.0.1:8000/mcp"   # canonical URI of this MCP server
ISSUER = "http://127.0.0.1:9000"         # stand-in AS: serves metadata only (as_metadata.py)

# Local test tokens (NOT real OAuth tokens).
TEST_TOKENS = {
    "test-token-for-this-server": AccessToken(
        token="test-token-for-this-server",
        client_id="https://client.example.com/oauth/client-metadata.json",
        scopes=["notes:read"],
        resource=RESOURCE,
    ),
    "test-token-for-another-api": AccessToken(
        token="test-token-for-another-api",
        client_id="https://client.example.com/oauth/client-metadata.json",
        scopes=["notes:read"],
        resource="https://api.other.example",
    ),
    "test-token-without-scope": AccessToken(
        token="test-token-without-scope",
        client_id="https://client.example.com/oauth/client-metadata.json",
        scopes=[],
        resource=RESOURCE,
    ),
}


class StaticTokenVerifier:
    async def verify_token(self, token: str) -> AccessToken | None:
        return TEST_TOKENS.get(token)


mcp = MCPServer(
    name="notes",
    token_verifier=StaticTokenVerifier(),
    auth=AuthSettings(
        issuer_url=ISSUER,
        resource_server_url=RESOURCE,
        required_scopes=["notes:read"],
        validate_token_resource=True,   # refuse tokens whose resource is not RESOURCE
    ),
)


@mcp.tool()
def whoami() -> str:
    """Return the client and scopes of the token used for this call."""
    tok = get_access_token()
    return f"client_id={tok.client_id} scopes={tok.scopes}"


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8000)
