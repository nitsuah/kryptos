"""Q-hint converters mixed into ``AttackGenerator`` (moved verbatim)."""

from __future__ import annotations

from typing import Any

from kryptos.pipeline.attack_spec import AttackSpec
from kryptos.provenance.attack_log import AttackParameters
from kryptos.research.q_patterns import TranspositionHint, VigenereMetrics


class HintConverters:
    """Turn Q-research hints into ``AttackSpec`` lists."""

    def _vigenere_hints_to_attacks(
        self,
        metrics: VigenereMetrics,
        ciphertext: str,
    ) -> list[AttackSpec]:
        """Convert Vigenère metrics to attack specifications."""
        attacks = []

        for key_length in metrics.key_length_candidates[:5]:
            ic_value = metrics.ic_values.get(key_length, 0.0)
            priority = metrics.confidence * 0.6 + min(ic_value / 0.067, 1.0) * 0.4

            params = AttackParameters(
                cipher_type="vigenere",
                key_or_params={"key_length": key_length, "method": "kasiski"},
                additional_params={"ic_value": ic_value},
            )

            attacks.append(
                AttackSpec(
                    parameters=params,
                    priority=priority,
                    source="q_research",
                    rationale=f"Vigenère key length {key_length} from Kasiski/IC analysis (IC={ic_value:.4f})",
                    tags=["vigenere", "q_hint", f"key_len_{key_length}"],
                ),
            )

        return attacks

    def _transposition_hints_to_attacks(
        self,
        hints: list[TranspositionHint],
        ciphertext: str,
    ) -> list[AttackSpec]:
        """Convert transposition hints to attack specifications."""
        attacks = []

        for hint in hints[:10]:
            params = AttackParameters(
                cipher_type="transposition",
                key_or_params={"method": hint.method, "period": hint.period},
                additional_params={"evidence": hint.evidence},
            )

            attacks.append(
                AttackSpec(
                    parameters=params,
                    priority=hint.confidence * 0.9,
                    source="q_research",
                    rationale=f"Transposition {hint.method} period {hint.period}: {hint.evidence}",
                    tags=["transposition", "q_hint", hint.method],
                ),
            )

        return attacks

    def _strategies_to_attacks(
        self,
        strategies: dict[str, Any],
        ciphertext: str,
    ) -> list[AttackSpec]:
        """Convert strategy suggestions to attack specifications."""
        attacks = []

        for category, details in strategies.items():
            priority = details.get("priority", 0.0)

            if priority < 0.3:
                continue

            methods = details.get("methods", [])

            for method in methods[:3]:
                params = self._parse_strategy_method(category, method, ciphertext)

                if params:
                    cipher_tag = params.cipher_type
                    tags = [category, "strategy", method]
                    if cipher_tag not in tags:
                        tags.insert(0, cipher_tag)

                    attacks.append(
                        AttackSpec(
                            parameters=params,
                            priority=priority * 0.8,
                            source="q_research",
                            rationale=f"Strategy suggestion: {category}/{method}",
                            tags=tags,
                        ),
                    )

        return attacks

    def _parse_strategy_method(
        self,
        category: str,
        method: str,
        ciphertext: str,
    ) -> AttackParameters | None:
        """Parse strategy method string into AttackParameters."""
        if category == "polyalphabetic" and method.startswith("vigenere_k"):
            try:
                key_length = int(method.split("_k")[1])
                return AttackParameters(
                    cipher_type="vigenere",
                    key_or_params={"key_length": key_length, "method": "strategy"},
                )
            except (IndexError, ValueError):
                return None

        elif category == "substitution":
            return AttackParameters(
                cipher_type="substitution",
                key_or_params={"method": method},
            )

        elif category == "transposition":
            return AttackParameters(
                cipher_type="transposition",
                key_or_params={"method": method, "period": 0},
            )

        elif category == "hybrid":
            parts = method.split("_then_")
            if len(parts) == 2:
                return AttackParameters(
                    cipher_type="hybrid",
                    key_or_params={"first": parts[0], "second": parts[1]},
                )

        return None
