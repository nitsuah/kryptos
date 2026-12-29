"""The ``AttackSpec`` record (moved verbatim)."""

from __future__ import annotations

from dataclasses import dataclass

from kryptos.provenance.attack_log import AttackParameters


@dataclass
class AttackSpec:
    parameters: AttackParameters
    priority: float
    source: str
    rationale: str
    tags: list[str]

    def fingerprint(self) -> str:
        return self.parameters.fingerprint()
