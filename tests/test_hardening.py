import asyncio
import json
import sys
from types import SimpleNamespace

import pytest

from playwright_mcp.audit import AuditLog, read_run
from playwright_mcp.mcp_client import (
    MCPClient,
    ToolError,
    ToolNotAllowedError,
)
from playwright_mcp.replay import replay


class StubSession:
    """Stands in for an MCP session with a fixed outcome."""

    def __init__(self, is_error=False, text="", delay=0.0):
        self.result = SimpleNamespace(
            is_error=is_error, content=[SimpleNamespace(text=text)]
        )
        self.delay = delay
        self.calls = []

    async def call_tool(self, name, arguments):
        self.calls.append(name)
        await asyncio.sleep(self.delay)
        return self.result


@pytest.fixture
def log_path(tmp_path):
    return tmp_path / "calls.jsonl"


def client_with(session, log_path, **options):
    client = MCPClient(command="npx", audit_log=AuditLog(log_path), **options)
    client.session = session
    return client


def statuses(log_path):
    return [entry["status"] for entry in read_run(log_path)]


def test_tool_error_raises_and_is_logged(log_path):
    client = client_with(StubSession(is_error=True, text="boom"), log_path)

    with pytest.raises(ToolError, match="boom"):
        asyncio.run(client.navigate("https://example.com"))

    assert statuses(log_path) == ["error"]


def test_slow_call_times_out(log_path):
    client = client_with(StubSession(delay=5), log_path, call_timeout=0.05)

    with pytest.raises(TimeoutError):
        asyncio.run(client.navigate("https://example.com"))

    assert statuses(log_path) == ["timeout"]


def test_silent_server_times_out_at_startup(log_path):
    client = MCPClient(
        command=sys.executable,
        args=["-c", "import time; time.sleep(30)"],
        audit_log=AuditLog(log_path),
        startup_timeout=0.5,
    )

    with pytest.raises(TimeoutError):
        asyncio.run(client.connect())

    assert client.session is None


def test_tool_outside_allowlist_never_reaches_server(log_path):
    session = StubSession()
    client = client_with(session, log_path)

    with pytest.raises(ToolNotAllowedError):
        asyncio.run(client.call_tool("browser_evaluate", {"function": "() => 1"}))

    assert session.calls == []
    assert statuses(log_path) == ["denied"]


def test_server_environment_excludes_secrets(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "not-a-real-key")
    monkeypatch.setenv("PLAYWRIGHT_MCP_SANDBOX", "false")

    env = MCPClient(command="npx").server_params().env

    assert "LLM_API_KEY" not in env
    assert env["PLAYWRIGHT_MCP_SANDBOX"] == "false"


def test_replay_repeats_only_successful_calls(log_path):
    entries = [
        {"tool": "browser_navigate", "arguments": {}, "status": "ok"},
        {"tool": "browser_snapshot", "arguments": {}, "status": "error"},
        {"tool": "browser_close", "arguments": {}, "status": "ok"},
    ]
    session = StubSession()
    client = client_with(session, log_path)

    assert asyncio.run(replay(client, entries)) == ["browser_navigate"]
    assert session.calls == ["browser_navigate"]


def test_log_lines_are_json_with_increasing_sequence(log_path):
    client = client_with(StubSession(), log_path)

    asyncio.run(client.navigate("https://example.com"))
    asyncio.run(client.call_tool("browser_snapshot"))

    lines = [json.loads(line) for line in log_path.read_text().splitlines()]
    assert [line["seq"] for line in lines] == [1, 2]
