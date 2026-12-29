"""Re-issue the successful tool calls of a logged run.

Usage: python -m playwright_mcp.replay audit/calls.jsonl [run_id]
"""

from __future__ import annotations

import asyncio
import sys
from typing import Any

from playwright_mcp.audit import read_run
from playwright_mcp.mcp_adapter import SMOKE_TOOLS
from playwright_mcp.mcp_client import MCPClient


async def replay(client: MCPClient, entries: list[dict[str, Any]]) -> list[str]:
    """Call each logged tool again. Stops at the first failure.

    The client's allowlist still applies, so a log file cannot widen it.
    """
    replayed = []
    for entry in entries:
        # close() sends browser_close itself.
        if entry["status"] != "ok" or entry["tool"] == "browser_close":
            continue
        await client.call_tool(entry["tool"], entry["arguments"])
        replayed.append(entry["tool"])
    return replayed


async def replay_file(path: str, run_id: str | None = None) -> list[str]:
    entries = read_run(path, run_id)
    async with MCPClient(allowed_tools=SMOKE_TOOLS) as client:
        return await replay(client, entries)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    print("Replayed:", ", ".join(asyncio.run(replay_file(*sys.argv[1:]))))
