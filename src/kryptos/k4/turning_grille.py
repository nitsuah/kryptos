"""Turning (Fleissner) grille: a square mask that is turned 90 degrees clockwise three times.

The holes of the four positions must cover each cell of the square once, so the mask defines one
transposition of up to ``size * size`` letters. A shorter text leaves the last cells in writing
order empty, and those cells are skipped when the square is read out row by row.
"""

from __future__ import annotations

from collections.abc import Iterable

Cell = tuple[int, int]


def rotate_holes(holes: Iterable[Cell], size: int) -> list[Cell]:
    """The holes after one quarter turn clockwise, in reading order."""
    return sorted((col, size - 1 - row) for row, col in holes)


def grille_order(holes: Iterable[Cell], size: int) -> list[int]:
    """Cell index (row-major) of each letter in writing order, over all four positions.

    Raises ``ValueError`` when the four positions do not cover every cell exactly once, which also
    rules out odd sizes: the centre cell never moves.
    """
    current = sorted(holes)
    order: list[int] = []
    for _ in range(4):
        order.extend(row * size + col for row, col in current)
        current = rotate_holes(current, size)
    if sorted(order) != list(range(size * size)):
        raise ValueError("the four positions of the grille must cover each cell exactly once")
    return order


def _order_for(text: str, holes: Iterable[Cell], size: int) -> list[int]:
    order = grille_order(holes, size)
    if len(text) > len(order):
        raise ValueError(f"{len(text)} letters do not fit a {size}x{size} grille")
    return order[: len(text)]


def grille_encrypt(plaintext: str, holes: Iterable[Cell], size: int) -> str:
    """Write the letters through the holes, turning the grille, then read the square row by row."""
    order = _order_for(plaintext, holes, size)
    square = dict(zip(order, plaintext, strict=True))
    return "".join(square[cell] for cell in sorted(square))


def grille_decrypt(ciphertext: str, holes: Iterable[Cell], size: int) -> str:
    """Invert :func:`grille_encrypt`."""
    order = _order_for(ciphertext, holes, size)
    square = dict(zip(sorted(order), ciphertext, strict=True))
    return "".join(square[cell] for cell in order)
