"""Interrupted (disrupted) columnar transposition.

Like a columnar transposition, but the rows have different lengths: row ``i`` stops after the column
that the key reads ``i``-th, and the pattern repeats after one pass over the key. Columns are then read
in key order, from top to bottom, skipping the cells that were never filled.
"""

from __future__ import annotations


def key_order(key: str) -> list[int]:
    """Columns in the order they are read: alphabetical, ties from left to right."""
    return sorted(range(len(key)), key=lambda col: (key[col], col))


def interrupted_cells(n: int, key: str) -> list[tuple[int, int]]:
    """``(row, column)`` of each of ``n`` letters in writing order."""
    if not key:
        raise ValueError("the key must not be empty")
    order = key_order(key)
    cells: list[tuple[int, int]] = []
    row = 0
    while len(cells) < n:
        for col in range(order[row % len(order)] + 1):
            if len(cells) < n:
                cells.append((row, col))
        row += 1
    return cells


def _read_order(n: int, key: str) -> list[int]:
    """Plaintext index of each ciphertext letter."""
    cells = interrupted_cells(n, key)
    rank = {col: i for i, col in enumerate(key_order(key))}
    return sorted(range(n), key=lambda i: (rank[cells[i][1]], cells[i][0]))


def interrupted_encrypt(plaintext: str, key: str) -> str:
    """Write the letters into rows of changing length, then read the columns in key order."""
    return "".join(plaintext[i] for i in _read_order(len(plaintext), key))


def interrupted_decrypt(ciphertext: str, key: str) -> str:
    """Invert :func:`interrupted_encrypt`."""
    out = [""] * len(ciphertext)
    for letter, i in zip(ciphertext, _read_order(len(ciphertext), key), strict=True):
        out[i] = letter
    return "".join(out)
