from __future__ import annotations

import asyncio
import os
import time
from collections.abc import Iterable, Mapping
from contextlib import AsyncExitStack
from typing import Any

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from playwright_mcp.audit import AuditLog
from playwright_mcp.config import DEFAULT_SMOKE_URL


DEFAULT_MCP_PACKAGE = "@playwright/mcp@0.0.88"
DEFAULT_MCP_ARGS = [
    "-y",
    DEFAULT_MCP_PACKAGE,
    "--headless",
    "--browser",
    "chrome",
    "--isolated",
]

# Tools a client may call unless the caller passes its own list.
DEFAULT_ALLOWED_TOOLS = frozenset(
    {"browser_navigate", "browser_snapshot", "browser_close"}
)

# Variables the server process needs. The MCP SDK adds HOME, PATH and a few
# others; everything else, API keys included, stays in this process.
ENV_ALLOWLIST = frozenset(
    {
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "NO_PROXY",
        "NODE_EXTRA_CA_CERTS",
        "NPM_CONFIG_CACHE",
        "NPM_CONFIG_PREFIX",
        "NPM_CONFIG_REGISTRY",
        "PLAYWRIGHT_BROWSERS_PATH",
        "TMPDIR",
        "XDG_CACHE_HOME",
    }
)
ENV_PREFIX = "PLAYWRIGHT_MCP_"


class ToolError(RuntimeError):
    """The server reported that a tool call failed."""


class ToolNotAllowedError(PermissionError):
    """The tool is not on the client's allowlist."""


def server_environment(source: Mapping[str, str]) -> dict[str, str]:
    """Keep only the variables the server process may see."""
    return {
        name: value
        for name, value in source.items()
        if name.upper() in ENV_ALLOWLIST or name.upper().startswith(ENV_PREFIX)
    }


def result_text(result: Any) -> str:
    """Join the text parts of a tool result."""
    parts = getattr(result, "content", [])
    return "\n".join(part.text for part in parts if getattr(part, "text", None))


class MCPClient:
    """Python MCP client that starts Playwright MCP over stdio."""

    def __init__(
        self,
        command: str | None = None,
        args: list[str] | None = None,
        env: dict[str, str] | None = None,
        allowed_tools: Iterable[str] = DEFAULT_ALLOWED_TOOLS,
        audit_log: AuditLog | None = None,
        call_timeout: float = 30.0,
        startup_timeout: float = 120.0,
    ):
        self.command = command or os.getenv(
            "PLAYWRIGHT_MCP_COMMAND",
            "npx.cmd" if os.name == "nt" else "npx",
        )
        self.args = args or DEFAULT_MCP_ARGS.copy()
        self.env = {**server_environment(os.environ), **(env or {})}
        # close() always needs browser_close.
        self.allowed_tools = frozenset(allowed_tools) | {"browser_close"}
        self.audit_log = audit_log or AuditLog()
        self.call_timeout = call_timeout
        self.startup_timeout = startup_timeout
        self.session: ClientSession | None = None
        self._exit_stack: AsyncExitStack | None = None

    def server_params(self) -> StdioServerParameters:
        return StdioServerParameters(
            command=self.command,
            args=self.args,
            env=self.env,
        )

    async def connect(self):
        if self.session:
            return self.session

        self._exit_stack = AsyncExitStack()
        try:
            read, write = await self._exit_stack.enter_async_context(
                stdio_client(self.server_params())
            )
            session = await self._exit_stack.enter_async_context(
                ClientSession(read, write)
            )
            async with asyncio.timeout(self.startup_timeout):
                await session.initialize()
        except BaseException:
            await self.close()
            raise

        self.session = session
        return session

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None):
        """Call an allowed tool, log the outcome and raise if it failed."""
        arguments = arguments or {}
        if name not in self.allowed_tools:
            self.audit_log.record(name, arguments, "denied")
            raise ToolNotAllowedError(f"tool {name!r} is not on the allowlist")
        if not self.session:
            raise RuntimeError("MCP not connected")

        started = time.monotonic()

        def record(status: str, text: str = "") -> None:
            elapsed = round((time.monotonic() - started) * 1000)
            self.audit_log.record(name, arguments, status, elapsed, text)

        try:
            async with asyncio.timeout(self.call_timeout):
                result = await self.session.call_tool(name, arguments)
        except TimeoutError:
            record("timeout")
            raise
        except Exception as error:
            record("error", str(error))
            raise

        text = result_text(result)
        if result.is_error:
            record("error", text)
            raise ToolError(f"{name} failed: {text[:500]}")
        record("ok", text)
        return result

    async def navigate(self, url: str):
        return await self.call_tool("browser_navigate", {"url": url})

    async def close(self):
        if self.session:
            try:
                await self.call_tool("browser_close")
            except Exception:
                pass

        if self._exit_stack:
            await self._exit_stack.aclose()

        self.session = None
        self._exit_stack = None

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self.close()


async def navigate_with_mcp(url: str):
    async with MCPClient() as client:
        return await client.navigate(url)


if __name__ == "__main__":
    asyncio.run(navigate_with_mcp(DEFAULT_SMOKE_URL))
