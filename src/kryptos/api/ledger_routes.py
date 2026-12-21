"""K4 hypothesis ledger API: what has been ruled out, how, and how firmly.

``GET /api/k4/ledger`` returns every family with its tier (``eliminated``,
``statistical``, ``sampled_null``, ``open``), scope, evidence, and the module and test behind it.
``?tier=`` filters to one tier. Data lives in :mod:`kryptos.k4.hypothesis_ledger`.
"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from kryptos.api.security import require_api_token
from kryptos.k4.hypothesis_ledger import TIERS, ledger, ledger_summary


def create_ledger_router() -> APIRouter:
    """Build the ``/api/k4/ledger`` router."""
    router = APIRouter(prefix="/api/k4/ledger", tags=["k4-ledger"], dependencies=[Depends(require_api_token)])

    @router.get("")
    def get_ledger(
        tier: Literal["eliminated", "statistical", "sampled_null", "open"] | None = Query(
            None, description="eliminated | statistical | sampled_null | open"
        ),
    ) -> dict[str, Any]:
        """Return the full ledger summary, or one tier's entries when ``tier`` is given (422 if unknown)."""
        if tier is None:
            return ledger_summary()
        if tier not in TIERS:
            raise HTTPException(status_code=422, detail=f"Unknown tier '{tier}'. Use one of {list(TIERS)}")
        return {"tier": tier, "entries": ledger(tier)}

    return router
