from playwright_mcp.audit import AuditLog
from playwright_mcp.config import DEFAULT_SMOKE_URL
from playwright_mcp.mcp_client import DEFAULT_ALLOWED_TOOLS, MCPClient

# The smoke flow also reads document.title, which needs script evaluation.
SMOKE_TOOLS = DEFAULT_ALLOWED_TOOLS | {"browser_evaluate"}


async def run_mcp_test_flow(
    url: str = DEFAULT_SMOKE_URL, audit_log: AuditLog | None = None
):
    async with MCPClient(allowed_tools=SMOKE_TOOLS, audit_log=audit_log) as client:
        navigate_result = await client.navigate(url)
        title_result = await client.call_tool(
            "browser_evaluate",
            {"function": "() => document.title"},
        )

    print("[MCP NAVIGATE RESPONSE]", navigate_result)
    print("[MCP TITLE RESPONSE]", title_result)
    return title_result
