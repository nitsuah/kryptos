"""Type definitions for OpsStrategicDirector."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class StrategyAction(Enum):
    CONTINUE = "continue"
    BOOST = "boost"
    REDUCE = "reduce"
    PIVOT = "pivot"
    STOP = "stop"
    START_NEW = "start_new"
    EMERGENCY_STOP = "emergency_stop"


@dataclass
class AttackProgress:
    attack_type: str
    attempts: int
    best_score: float
    time_elapsed_hours: float
    cpu_allocation: float
    improvement_rate: float
    last_improvement: datetime
    confidence_trend: list[float]


@dataclass
class AgentInsight:
    agent_name: str
    timestamp: datetime
    category: str
    description: str
    confidence: float
    actionable: bool
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class StrategicDecision:
    timestamp: datetime
    action: StrategyAction
    reasoning: str
    affected_attacks: list[str]
    resource_changes: dict[str, float]
    success_criteria: str
    review_in_hours: float
    confidence: float
