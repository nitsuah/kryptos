"""Batch gapped crib matching for K4 length-changing masking.

Finds the best gapped alignment among multiple cribs in a text, and tests
significance against shuffled controls.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Iterable

from .gapped_crib import GappedMatch, best_gapped_match


@dataclass(frozen=True)
class BestOverallMatch:
    """Best gapped match among multiple cribs.

    Attributes:
        crib: The crib string that matched.
        match: The GappedMatch with position and edit count.
    """

    crib: str
    match: GappedMatch


def best_overall_gapped_match(
    text: str,
    cribs: Iterable[str],
    max_edits: int = 2,
) -> BestOverallMatch | None:
    """Return the best gapped match across all cribs, or None if none within max_edits.

    Chooses the match with fewest edits. Ties broken by earliest end, then earliest start.
    """
    best: BestOverallMatch | None = None
    best_key: tuple[int, int, int] | None = None  # (edits, end, start)

    for crib in cribs:
        match = best_gapped_match(text, crib, max_edits)
        if match is None:
            continue
        key = (match.edits, match.end, match.start)
        if best_key is None or key < best_key:
            best_key = key
            best = BestOverallMatch(crib=crib, match=match)

    return best


def shuffled_control_match_rate(
    text: str,
    cribs: Iterable[str],
    max_edits: int = 2,
    n_shuffles: int = 1000,
    seed: int = 42,
) -> float:
    """Fraction of shuffled texts that produce a match as good or better than the real text.

    A lower rate means the real match is more significant.
    """
    if n_shuffles < 1:
        raise ValueError("n_shuffles must be at least 1")

    cribs_tuple = tuple(cribs)
    real = best_overall_gapped_match(text, cribs_tuple, max_edits)
    if real is None:
        return 1.0  # no real match, nothing significant

    real_key = (real.match.edits, real.match.end, real.match.start)
    rng = random.Random(seed)
    better_or_equal = 0

    for _ in range(n_shuffles):
        chars = list(text)
        rng.shuffle(chars)
        shuffled = "".join(chars)
        match = best_overall_gapped_match(shuffled, cribs_tuple, max_edits)
        if match is not None:
            key = (match.match.edits, match.match.end, match.match.start)
            if key <= real_key:
                better_or_equal += 1

    return better_or_equal / n_shuffles


__all__ = [
    "BestOverallMatch",
    "best_overall_gapped_match",
    "shuffled_control_match_rate",
]
