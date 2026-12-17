"""Machine-readable ledger of K4 hypothesis families and how firmly each is settled.

The narrative docs (K4_ACTIVE_RESEARCH.md, K4_CAPABILITY_TABLE.md) are written
for people. This module is the same picture as data, for the API
(``GET /api/k4/ledger``) and any frontend that wants to draw a coverage map.

Tiers:

- ``eliminated``: exhaustive over the stated parameter range. Checked against the
  24 crib letters, with a positive-control test proving the check can find a
  planted solution.
- ``statistical``: ruled out by statistical evidence (e.g. index of coincidence)
  rather than an exhaustive check. Very unlikely, not impossible.
- ``sampled_null``: specific parameter choices were decrypted and scored, and none
  matched. That rules out those choices only, not the family.
- ``open``: not yet tested in a way that covers the family.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from kryptos.k4.hypothesis_ledger_data import LEDGER

Tier = Literal["eliminated", "statistical", "sampled_null", "open"]
TIERS: tuple[Tier, ...] = ("eliminated", "statistical", "sampled_null", "open")


def ledger(tier: Tier | None = None) -> list[dict[str, Any]]:
    """Copies of the ledger entries, optionally filtered to one tier."""
    return [dict(e) for e in LEDGER if tier is None or e["tier"] == tier]


def ledger_markdown() -> str:
    """The ledger as Markdown tables, one per tier (``kryptos ledger``)."""
    titles = {
        "eliminated": "Eliminated (exhaustive, with a positive control)",
        "statistical": "Statistical (no signal against controls)",
        "sampled_null": "Sampled null (specific keys only)",
        "open": "Open",
    }
    parts = []
    for tier in TIERS:
        rows = ledger(tier)
        if not rows:
            continue
        parts.append(f"### {titles[tier]}\n\n| Family | Scope | Evidence | Module |\n|---|---|---|---|")
        for e in rows:
            cells = [e["family"], e["scope"] or "-", e["evidence"] or "-", f"`{e['module']}`" if e["module"] else "-"]
            parts.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
        parts.append("")
    return "\n".join(parts)


def latest_run(artifact_path: str | Path | None = None) -> dict[str, Any] | None:
    """Headline numbers from the most recent crib-constraint suite run, if its artifact exists.

    Reads ``K4_CRIB_CONSTRAINTS_NULL.json`` (written by ``kryptos crib-constraints`` and the
    P21 API job) from the working directory unless a path is given; with no explicit path and
    no local file, falls back to the newest run stored in Neon (``kryptos.k4.run_store``).
    """
    from .crib_constraints import DEFAULT_ARTIFACT_PATH

    path = Path(artifact_path or DEFAULT_ARTIFACT_PATH)
    data = None
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = None
    if data is None and artifact_path is None:
        from .run_store import load_latest

        data = load_latest()
    if data is None:
        return None

    def low_period_survivors(block: dict[str, Any]) -> int:
        return sum(
            n
            for model in ("sub_then_trans", "trans_then_sub")
            for fam in block.get(model, {}).values()
            for p, n in fam.items()
            if int(p) <= 22
        )

    return {
        "timestamp": data.get("timestamp"),
        "run_params": data.get("run_params", {}),
        "columnar_survivors_period_le_22": sum(
            low_period_survivors(b) for b in data.get("columnar_period", {}).values()
        ),
        "geometry_survivors_period_le_22": low_period_survivors(data.get("geometry_period", {})),
        "running_key_exact_matches": sum(
            1 for fam in data.get("running_key", {}).values() for v in fam.values() if v.get("exact")
        ),
    }


def ledger_summary(artifact_path: str | Path | None = None) -> dict[str, Any]:
    """Per-tier counts, every entry, and the latest suite run (if any), as served by ``GET /api/k4/ledger``."""
    return {
        "counts": {t: sum(1 for e in LEDGER if e["tier"] == t) for t in TIERS},
        "entries": ledger(),
        "latest_run": latest_run(artifact_path),
    }


__all__ = ["LEDGER", "TIERS", "latest_run", "ledger", "ledger_markdown", "ledger_summary"]
