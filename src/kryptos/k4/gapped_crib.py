"""Crib alignment that allows inserted, dropped or changed letters.

K1 to K3 carry deliberate misspellings, so a solution of K4 may hold a crib with a letter too many or
too few. ``best_gapped_match`` finds the cheapest place where a crib fits into a text.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GappedMatch:
    """``text[start:end]`` turns into the crib with ``edits`` inserted, dropped or changed letters."""

    start: int
    end: int
    edits: int


def best_gapped_match(text: str, crib: str, max_edits: int = 2) -> GappedMatch | None:
    """The match with the fewest edits, or ``None`` when even the best one needs more than ``max_edits``.

    Ties go to the match that ends first, then to the one that starts first.
    """
    if not crib:
        raise ValueError("the crib must not be empty")
    # One row per crib letter: (edits, start) of the best alignment that ends at each text position.
    row = [(0, end) for end in range(len(text) + 1)]
    for i, want in enumerate(crib, start=1):
        new = [(i, 0)]
        for j, have in enumerate(text, start=1):
            change = (row[j - 1][0] + (want != have), row[j - 1][1])
            dropped = (row[j][0] + 1, row[j][1])
            inserted = (new[j - 1][0] + 1, new[j - 1][1])
            new.append(min(change, dropped, inserted))
        row = new
    end = min(range(len(row)), key=lambda j: (row[j][0], j))
    edits, start = row[end]
    return GappedMatch(start, end, edits) if edits <= max_edits else None
