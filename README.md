# Playwright Python MCP

A Python client that drives a browser through the Playwright MCP server over stdio.

```text
GitHub Actions -> Python MCP Client --stdio--> Playwright MCP server (@playwright/mcp) -> Browser automation

```

## Project Structure

```plaintext
playwright_mcp/
  mcp_client.py     starts the server, enforces limits, calls tools
  mcp_adapter.py    smoke flow: open a page and read its title
  audit.py          JSONL log of tool calls
  replay.py         re-runs a logged run
  config.py         smoke URL and expected title
tests/              unit tests and one opt-in live test
main.py             runs the smoke flow by hand
```

## Prerequisites

- Python 3.11+
- Node.js 20+
- Git

## Pinned versions

| Component | Version | Set in |
|---|---|---|
| `@playwright/mcp` | 0.0.88 | `DEFAULT_MCP_PACKAGE` in `playwright_mcp/mcp_client.py` |
| `mcp` (Python SDK) | 2.4.1 | `requirements.txt` |
| `pytest`, `pytest-html` | 9.2.0, 4.2.0 | `requirements.txt` |

## Local Setup

macOS or Linux:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
npx -y @playwright/mcp@0.0.88 install-browser chrome-for-testing
```

Windows (PowerShell):

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
npx -y @playwright/mcp@0.0.88 install-browser chrome-for-testing
```

## Running

Unit tests (no browser needed):

```bash
python -m pytest
```

Live MCP smoke on macOS or Linux:

```bash
RUN_PLAYWRIGHT_MCP_INTEGRATION=1 python -m pytest tests/test_mcp_integration.py
```

Live MCP smoke on Windows:

```powershell
$env:RUN_PLAYWRIGHT_MCP_INTEGRATION = "1"
python -m pytest tests/test_mcp_integration.py
```

Manual flow:

```bash
python main.py
```

## Configuration

The client starts this stdio command by default:

```text
npx -y @playwright/mcp@0.0.88 --headless --browser chrome --isolated
```

| Environment variable | Purpose |
|---|---|
| `PLAYWRIGHT_MCP_COMMAND` | Replace the `npx` executable |
| `MCP_AUDIT_LOG` | Write the audit log to another file |
| `PLAYWRIGHT_MCP_SMOKE_URL` | Page the smoke test opens |
| `PLAYWRIGHT_MCP_SMOKE_TITLE_TEXT` | Text the page title must contain |
| `PLAYWRIGHT_MCP_EXECUTABLE_PATH` | Use an already installed browser (read by the server) |
| `PLAYWRIGHT_MCP_SANDBOX` | Set to `false` only in a container that runs as root (read by the server) |

The default smoke URL is `https://demo.playwright.dev/todomvc/`, a public demo app for Playwright automation examples.

## Safety controls

| Control | Behaviour |
|---|---|
| Tool errors | A failed tool call raises `ToolError` |
| Timeouts | 120 s to start the server, 30 s per call |
| Environment | The server gets browser, proxy and npm settings, not your API keys |
| Tool allowlist | `browser_navigate`, `browser_snapshot`, `browser_close` by default. The smoke flow also allows `browser_evaluate` |
| Audit log | One JSON line per call in `audit/calls.jsonl`, including refused calls |

The log stores arguments in full, so do not pass real credentials to a tool.

Re-run the successful calls of the latest run:

```bash
python -m playwright_mcp.replay audit/calls.jsonl
```

## GitHub Actions

The CI workflow runs on pushes and pull requests to `main`:

1. Checks out the repository.
2. Sets up Python 3.11 and installs `requirements.txt`.
3. Sets up Node 20.
4. Installs Chrome for Testing through the pinned `@playwright/mcp`.
5. Runs pytest, including the live smoke, and uploads `report.html`.

## License

MIT. See [LICENSE](LICENSE).
