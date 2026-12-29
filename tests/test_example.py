import asyncio

from playwright_mcp.config import DEFAULT_SMOKE_URL
from playwright_mcp.mcp_client import DEFAULT_MCP_ARGS, DEFAULT_MCP_PACKAGE, MCPClient


class FakeSession:
    def __init__(self):
        self.calls = []

    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments))
        return {"ok": True, "name": name, "arguments": arguments}


def test_client_uses_playwright_mcp_stdio_defaults():
    client = MCPClient(command="npx")
    params = client.server_params()

    assert params.command == "npx"
    assert params.args == DEFAULT_MCP_ARGS
    assert DEFAULT_MCP_PACKAGE in params.args
    assert not DEFAULT_MCP_PACKAGE.endswith("@latest")
    assert "--headless" in params.args


def test_navigate_uses_browser_navigate_tool():
    client = MCPClient(command="npx")
    client.session = FakeSession()

    result = asyncio.run(client.navigate(DEFAULT_SMOKE_URL))

    assert result["name"] == "browser_navigate"
    assert result["arguments"] == {"url": DEFAULT_SMOKE_URL}
