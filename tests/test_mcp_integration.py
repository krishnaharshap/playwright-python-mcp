import os
import asyncio
import subprocess

import pytest

from playwright_mcp.audit import AuditLog, read_run
from playwright_mcp.config import DEFAULT_SMOKE_TITLE_TEXT, DEFAULT_SMOKE_URL
from playwright_mcp.mcp_adapter import run_mcp_test_flow
from playwright_mcp.mcp_client import result_text
from playwright_mcp.replay import replay_file


def _node_major_version():
    try:
        completed = subprocess.run(
            ["node", "--version"],
            capture_output=True,
            check=True,
            text=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError):
        return 0

    version = completed.stdout.strip().lstrip("v")
    try:
        return int(version.split(".", 1)[0])
    except ValueError:
        return 0


@pytest.mark.skipif(
    os.getenv("RUN_PLAYWRIGHT_MCP_INTEGRATION") != "1",
    reason="live Playwright MCP stdio smoke is opt-in",
)
def test_mcp_integration(tmp_path, monkeypatch):
    if _node_major_version() < 20:
        pytest.skip("@playwright/mcp requires Node.js 20+ for this smoke")

    log_path = tmp_path / "calls.jsonl"
    result = asyncio.run(run_mcp_test_flow(DEFAULT_SMOKE_URL, AuditLog(log_path)))
    assert DEFAULT_SMOKE_TITLE_TEXT in result_text(result)

    logged = read_run(log_path)
    assert [entry["status"] for entry in logged] == ["ok", "ok", "ok"]

    monkeypatch.setenv("MCP_AUDIT_LOG", str(tmp_path / "replay.jsonl"))
    replayed = asyncio.run(replay_file(str(log_path)))
    assert replayed == ["browser_navigate", "browser_evaluate"]
