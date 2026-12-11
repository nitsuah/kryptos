"""The hypothesis protocol, its candidate record, and two-stage chaining."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(slots=True)
class Candidate:
    id: str
    plaintext: str
    key_info: dict
    score: float


class Hypothesis(Protocol):
    def generate_candidates(self, ciphertext: str, limit: int = 10) -> list[Candidate]: ...


class CompositeHypothesis:
    def __init__(self, stage1: Hypothesis, stage2: Hypothesis, stage1_candidates: int = 20):
        self.stage1 = stage1
        self.stage2 = stage2
        self.stage1_candidates = stage1_candidates

    def generate_candidates(self, ciphertext: str, limit: int = 10) -> list[Candidate]:
        stage1_results = self.stage1.generate_candidates(ciphertext, limit=self.stage1_candidates)

        all_candidates = []
        for s1_candidate in stage1_results:
            stage2_results = self.stage2.generate_candidates(s1_candidate.plaintext, limit=10)

            for s2_candidate in stage2_results:
                composite_id = f"composite_{s1_candidate.id}__then__{s2_candidate.id}"

                composite_key_info = {
                    'stage1': {
                        'id': s1_candidate.id,
                        'key': s1_candidate.key_info,
                        'score': s1_candidate.score,
                    },
                    'stage2': {
                        'id': s2_candidate.id,
                        'key': s2_candidate.key_info,
                        'score': s2_candidate.score,
                    },
                    'transformation_chain': [s1_candidate.id, s2_candidate.id],
                }

                final_score = s2_candidate.score

                all_candidates.append(
                    Candidate(
                        id=composite_id,
                        plaintext=s2_candidate.plaintext,
                        key_info=composite_key_info,
                        score=final_score,
                    ),
                )

        all_candidates.sort(key=lambda c: c.score, reverse=True)
        return all_candidates[:limit]
