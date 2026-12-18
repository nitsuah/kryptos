"""Demo module for OpsStrategicDirector.

Provides a standalone demonstration of the OPS v2.0 Strategic Director
without requiring LLM API keys. Uses rule-based logic only.
"""

from __future__ import annotations

from datetime import datetime

from kryptos.agents.ops_director_types import AgentInsight


def demo_ops_director():
    from kryptos.agents.ops_director import OpsStrategicDirector

    print("=" * 80)
    print("OPS v2.0 STRATEGIC DIRECTOR DEMO")
    print("=" * 80)
    print()

    ops = OpsStrategicDirector(llm_provider="local", model="rule-based")

    ops.update_attack_progress("hill_3x3", attempts=1_000_000, best_score=0.15)
    ops.update_attack_progress("vigenere_period_14", attempts=500_000, best_score=0.28)

    ops.register_agent_insight(
        AgentInsight(
            agent_name="SPY",
            timestamp=datetime.now(),
            category="pattern",
            description="Found rhyme pattern in candidate #1247",
            confidence=0.85,
            actionable=True,
            metadata={"candidate_id": 1247},
        ),
    )

    ops.register_agent_insight(
        AgentInsight(
            agent_name="LINGUIST",
            timestamp=datetime.now(),
            category="linguistic",
            description="Detected iambic meter in candidate #1247",
            confidence=0.78,
            actionable=True,
        ),
    )

    print("📊 Analyzing current situation...")
    decision = ops.analyze_situation(force_decision=True)

    if decision:
        print(f"\n🎯 STRATEGIC DECISION: {decision.action.value.upper()}")
        print(f"Reasoning: {decision.reasoning}")
        print(f"Confidence: {decision.confidence:.2f}")
        print(f"Success Criteria: {decision.success_criteria}")
        print()

    print("\n" + "=" * 80)
    print("📈 DAILY REPORT")
    print("=" * 80)
    report = ops.generate_daily_report()
    print(report)
