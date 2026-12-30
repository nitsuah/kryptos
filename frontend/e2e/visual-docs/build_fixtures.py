"""Regenerate fixtures.json for the README screenshots and launch clip from the real code.

Run from the repo root: ``python frontend/e2e/visual-docs/build_fixtures.py``.
No database is used; run history is empty.
"""

from __future__ import annotations

import io
import json
from contextlib import redirect_stdout
from pathlib import Path

from fastapi.testclient import TestClient

from kryptos.api.app import app
from kryptos.cli import main as cli
from kryptos.k4.hypothesis_ledger import ledger_summary

client = TestClient(app)
paths = (
    "/api/attack-vectors",
    "/api/k4/attacks/frontier",
    "/api/k4/attacks/pivot-status",
    "/api/k4/world-clock/hypothesis",
)
fixtures = {path: client.get(path).raise_for_status().json() for path in paths}
fixtures["/api/k4/ledger"] = {**ledger_summary(), "latest_run": None}
fixtures["/api/status"] = {
    "db_enabled": True,
    "table_counts": dict.fromkeys(("campaign_runs", "candidates", "vault_payloads", "strategy_kb"), 0),
    "latest_run": None,
}
fixtures["/api/runs"] = {"db_enabled": True, "count": 0, "runs": []}
fixtures["/api/candidates"] = {"db_enabled": True, "count": 0, "candidates": []}
fixtures["/api/k4/attacks/jobs"] = {"jobs": []}


def run_cli(*args: str, lines: int | None = None) -> dict[str, str]:
    """Real CLI output for the terminal captures."""
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        cli(list(args))
    command = "kryptos " + " ".join(args) + (f" | head -n {lines}" if lines else "")
    return {"command": command, "output": "\n".join(buffer.getvalue().splitlines()[:lines])}


fixtures["cli"] = {
    "ledger": run_cli("ledger", lines=8),
    "sections-decrypt": run_cli("sections-decrypt", "--section", "K3"),
}
out = Path(__file__).with_name("fixtures.json")
out.write_text(json.dumps(fixtures, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
