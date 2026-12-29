"""Append-only JSONL log of MCP tool calls."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

DEFAULT_AUDIT_PATH = "audit/calls.jsonl"
MAX_RESULT_CHARS = 2000


class AuditLog:
    """One run's tool calls. Runs share a file and differ by run_id."""

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path or os.getenv("MCP_AUDIT_LOG", DEFAULT_AUDIT_PATH))
        self.run_id = uuid4().hex
        self._seq = 0

    def record(
        self,
        tool: str,
        arguments: dict[str, Any],
        status: str,
        duration_ms: int = 0,
        result: str = "",
    ) -> None:
        self._seq += 1
        entry = {
            "time": datetime.now(timezone.utc).isoformat(),
            "run_id": self.run_id,
            "seq": self._seq,
            "tool": tool,
            "arguments": arguments,
            "status": status,
            "duration_ms": duration_ms,
            "result": result[:MAX_RESULT_CHARS],
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(entry, default=str) + "\n")


def read_run(path: str | Path, run_id: str | None = None) -> list[dict[str, Any]]:
    """Return one run's entries in order. Without run_id, return the latest run."""
    with Path(path).open(encoding="utf-8") as log:
        entries = [json.loads(line) for line in log if line.strip()]
    if not entries:
        raise ValueError(f"no entries in {path}")

    wanted = run_id or entries[-1]["run_id"]
    run = [entry for entry in entries if entry["run_id"] == wanted]
    if not run:
        raise ValueError(f"run {wanted} is not in {path}")
    return sorted(run, key=lambda entry: entry["seq"])
