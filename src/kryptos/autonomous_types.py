"""Message and state types for the autonomous coordinator (moved verbatim)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from kryptos.agents.ops_director import AgentInsight, AttackProgress


class MessageType(Enum):
    INSIGHT = "insight"
    ALERT = "alert"
    STATUS = "status"
    REQUEST = "request"

    DIRECTIVE = "directive"
    QUERY = "query"
    CONFIG = "config"


@dataclass
class CoordinationMessage:
    msg_type: MessageType
    source: str
    target: str
    timestamp: datetime
    priority: int
    content: dict[str, Any]
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "msg_type": self.msg_type.value,
            "source": self.source,
            "target": self.target,
            "timestamp": self.timestamp.isoformat(),
            "priority": self.priority,
            "content": self.content,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CoordinationMessage:
        return cls(
            msg_type=MessageType(data["msg_type"]),
            source=data["source"],
            target=data["target"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            priority=data["priority"],
            content=data["content"],
            metadata=data.get("metadata", {}),
        )


@dataclass
class AutonomousState:
    session_start: datetime
    total_runtime_hours: float
    coordination_cycles: int
    active_attacks: dict[str, AttackProgress]
    agent_insights: list[AgentInsight]
    strategic_decisions: list[dict[str, Any]]
    k123_patterns_loaded: bool
    web_intel_last_check: datetime | None
    last_ops_decision: datetime | None
    best_score_ever: float
    total_candidates_tested: int
    checkpoints: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_start": self.session_start.isoformat(),
            "total_runtime_hours": self.total_runtime_hours,
            "coordination_cycles": self.coordination_cycles,
            "active_attacks": {
                k: {
                    "attack_type": v.attack_type,
                    "attempts": v.attempts,
                    "best_score": v.best_score,
                    "time_elapsed_hours": v.time_elapsed_hours,
                    "cpu_allocation": v.cpu_allocation,
                    "improvement_rate": v.improvement_rate,
                    "last_improvement": v.last_improvement.isoformat(),
                    "confidence_trend": v.confidence_trend,
                }
                for k, v in self.active_attacks.items()
            },
            "agent_insights": [
                {
                    "agent_name": ins.agent_name,
                    "timestamp": ins.timestamp.isoformat(),
                    "category": ins.category,
                    "description": ins.description,
                    "confidence": ins.confidence,
                    "actionable": ins.actionable,
                    "metadata": ins.metadata,
                }
                for ins in self.agent_insights
            ],
            "strategic_decisions": self.strategic_decisions,
            "k123_patterns_loaded": self.k123_patterns_loaded,
            "web_intel_last_check": self.web_intel_last_check.isoformat() if self.web_intel_last_check else None,
            "last_ops_decision": self.last_ops_decision.isoformat() if self.last_ops_decision else None,
            "best_score_ever": self.best_score_ever,
            "total_candidates_tested": self.total_candidates_tested,
            "checkpoints": self.checkpoints,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AutonomousState:
        return cls(
            session_start=datetime.fromisoformat(data["session_start"]),
            total_runtime_hours=data["total_runtime_hours"],
            coordination_cycles=data["coordination_cycles"],
            active_attacks={
                k: AttackProgress(
                    attack_type=v["attack_type"],
                    attempts=v["attempts"],
                    best_score=v["best_score"],
                    time_elapsed_hours=v["time_elapsed_hours"],
                    cpu_allocation=v["cpu_allocation"],
                    improvement_rate=v["improvement_rate"],
                    last_improvement=datetime.fromisoformat(v["last_improvement"]),
                    confidence_trend=v["confidence_trend"],
                )
                for k, v in data["active_attacks"].items()
            },
            agent_insights=[
                AgentInsight(
                    agent_name=ins["agent_name"],
                    timestamp=datetime.fromisoformat(ins["timestamp"]),
                    category=ins["category"],
                    description=ins["description"],
                    confidence=ins["confidence"],
                    actionable=ins["actionable"],
                    metadata=ins.get("metadata", {}),
                )
                for ins in data["agent_insights"]
            ],
            strategic_decisions=data["strategic_decisions"],
            k123_patterns_loaded=data["k123_patterns_loaded"],
            web_intel_last_check=(
                datetime.fromisoformat(data["web_intel_last_check"]) if data.get("web_intel_last_check") else None
            ),
            last_ops_decision=(
                datetime.fromisoformat(data["last_ops_decision"]) if data.get("last_ops_decision") else None
            ),
            best_score_ever=data["best_score_ever"],
            total_candidates_tested=data["total_candidates_tested"],
            checkpoints=data.get("checkpoints", []),
        )
