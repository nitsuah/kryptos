"""Candidate submission gate checks for K4 hypotheses.

This module provides pure, offline checks that any candidate plaintext
must satisfy before being considered for submission. These checks are
necessary but not sufficient conditions; passing them does not grant
permission to submit.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .hypothesis_check import check_hypothesis, crib_verdict
from .hypothesis_ledger import ledger

# Ledger entries that cover a plain keyed Vigenère or Beaufort with a repeating key, and the
# longest period each one rules out (see the entry's ``scope``).
_PERIODIC_ENTRIES = {"direct_periodic": 26}


def ledger_conflicts(key: str) -> list[str]:
    """Ids of ``eliminated`` ledger entries that already rule out this repeating key.

    A conflict on a candidate that otherwise passes means the candidate or the ledger
    is wrong; either way it must not be submitted until that is resolved.
    """
    period = len([char for char in key.upper() if "A" <= char <= "Z"])
    eliminated = {entry["id"] for entry in ledger("eliminated")}
    return [name for name, longest in _PERIODIC_ENTRIES.items() if name in eliminated and 0 < period <= longest]


def attempt_records(path: Path | None = None) -> list[dict[str, object]]:
    """The owner's attempt and submission records; an absent file means none."""
    if path is None:
        from kryptos.paths import get_repo_root

        path = get_repo_root() / "config" / "k4_attempts.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def record_checks(normalised: str, records: list[dict[str, object]]) -> dict[str, bool]:
    """Rule 2 of docs/SUBMISSION_POLICY.md: the attempt is recorded and was not already decided."""
    digest = hashlib.sha256(normalised.encode("ascii")).hexdigest()
    mine = [r for r in records if r.get("candidate_sha256") == digest]
    return {
        "attempt_recorded": any(all(r.get(k) for k in ("method", "parameters", "control")) for r in mine),
        "not_already_submitted": not any(r.get("status") in ("submitted", "rejected") for r in mine),
    }


def check_candidate(
    plaintext: str, family: str, key: str, records: list[dict[str, object]] | None = None
) -> dict[str, object]:
    """Run candidate gate checks on a proposed K4 solution.

    Args:
        plaintext: Proposed plaintext (case-insensitive, non-letters ignored).
        family: Cipher family ("vigenere" or "beaufort").
        key: Candidate key.
        records: Attempt records; defaults to ``config/k4_attempts.json``.

    Returns:
        Dict with:
        - "normalised": uppercase A-Z only version of plaintext
        - "length_ok": True if normalised has exactly 97 letters
        - "cribs": dict from crib_verdict(normalised)
        - "cribs_ok": True if all crib checks pass
        - "reproduces": True if check_hypothesis(family, key) reproduces normalised
        - "ledger_conflicts": eliminated ledger entries that cover the stated method
        - "attempt_recorded", "not_already_submitted": see ``record_checks``
        - "all_checks_pass": True if every check above passes and there is no ledger conflict

    Raises:
        ValueError: If family is unknown (delegated to check_hypothesis).
    """
    # Normalise to uppercase letters only
    normalised = "".join(char for char in plaintext.upper() if "A" <= char <= "Z")

    # Length check: K4 plaintext is 97 letters
    length_ok = len(normalised) == 97

    # Crib checks
    cribs = crib_verdict(normalised)
    cribs_ok = all(cribs.values())

    # Reproduction check
    hypothesis_result = check_hypothesis(family, key)
    reproduces = hypothesis_result["plaintext"] == normalised

    conflicts = ledger_conflicts(key)
    recorded = record_checks(normalised, attempt_records() if records is None else records)

    return {
        "normalised": normalised,
        "length_ok": length_ok,
        "cribs": cribs,
        "cribs_ok": cribs_ok,
        "reproduces": reproduces,
        "ledger_conflicts": conflicts,
        **recorded,
        "all_checks_pass": length_ok and cribs_ok and reproduces and not conflicts and all(recorded.values()),
    }
