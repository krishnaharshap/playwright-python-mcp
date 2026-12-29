# Playwright Python MCP

This repository demonstrates a Python test client driving browser automation through the official Playwright MCP server over stdio.

```text
GitHub Actions -> Python MCP Client --stdio--> Playwright MCP server (@playwright/mcp) -> Browser automation

```

## What Runs

- `playwright_mcp/mcp_client.py` starts `@playwright/mcp` with `npx` and keeps the stdio session alive.
- `playwright_mcp/mcp_adapter.py` performs a smoke flow against Playwright's public TodoMVC demo, then evaluates `document.title`.
- `tests/test_example.py` verifies the Python client is wired to the Playwright MCP stdio command and tool names.
- `tests/test_mcp_integration.py` is an opt-in live smoke test that launches the real MCP server and browser.
- `.github/workflows/ci.yml` installs the pinned Python and MCP server versions and Chrome for Testing, then runs the full test suite.

## Project Structure

```plaintext
playwright-python-mcp/
│
├── .github/
│   └── workflows/
│       └── ci.yml                    # GitHub Actions CI workflow
│
├── playwright_mcp/                   # Python MCP client implementation
│   ├── __init__.py
│   ├── config.py                     # Default smoke-test URL/text and config
│   ├── mcp_adapter.py                # MCP smoke flow and evaluation logic
│   └── mcp_client.py                 # Starts @playwright/mcp over stdio
│
├── tests/                            # Pytest test cases
│   ├── test_example.py               # Unit/test wiring for MCP stdio client
│   └── test_mcp_integration.py       # Opt-in live Playwright MCP smoke test
│
├── requirements.txt                  # Pinned Python dependencies
├── pytest.ini                        # Pytest configuration and default options
├── README.md                         # Project overview, setup, and CI usage
├── main.py                           # Optional manual runner/demo entry point
├── LICENSE                           # MIT
└── report.html                       # Generated HTML test report artifact (CI output, not tracked)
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
| `PLAYWRIGHT_MCP_SMOKE_URL` | Page the smoke test opens |
| `PLAYWRIGHT_MCP_SMOKE_TITLE_TEXT` | Text the page title must contain |
| `PLAYWRIGHT_MCP_EXECUTABLE_PATH` | Use an already installed browser (read by the server) |
| `PLAYWRIGHT_MCP_SANDBOX` | Set to `false` only in a container that runs as root (read by the server) |

The default smoke URL is `https://demo.playwright.dev/todomvc/`, a public demo app for Playwright automation examples.

## GitHub Actions

The CI workflow runs on pushes and pull requests to `main`:

1. Checks out the repository.
2. Sets up Python 3.11 and installs `requirements.txt`.
3. Sets up Node 20.
4. Installs Chrome for Testing through the pinned `@playwright/mcp`.
5. Runs pytest, including the live smoke, and uploads `report.html`.

## License

MIT. See [LICENSE](LICENSE).
