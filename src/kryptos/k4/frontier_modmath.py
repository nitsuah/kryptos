"""Mod-26 linear-algebra helpers shared by Hill-cipher searches."""

from __future__ import annotations

import itertools

import numpy as np


def _det_mod(m: np.ndarray, q: int) -> int:
    a = [[int(x) % q for x in row] for row in m]
    n, det = len(a), 1
    for c in range(n):
        p = next((r for r in range(c, n) if a[r][c]), None)
        if p is None:
            return 0
        if p != c:
            a[c], a[p] = a[p], a[c]
            det = -det
        det = det * a[c][c] % q
        inv = pow(a[c][c], q - 2, q)
        for r in range(c + 1, n):
            f = a[r][c] * inv % q
            a[r] = [(x - f * y) % q for x, y in zip(a[r], a[c], strict=True)]
    return det % q


def _invertible_mod26(m: np.ndarray) -> bool:
    return _det_mod(m, 2) != 0 and _det_mod(m, 13) != 0


def _row_solutions(n: int, blocks_c: np.ndarray, targets: np.ndarray, batch: int = 100_000) -> np.ndarray:
    """All rows x in Z26^n with blocks_c @ x == targets (mod 26), by exhaustive search.

    Candidates are enumerated in batches of ``batch`` rows, so memory stays bounded for any n.
    """
    sols = []
    for first in range(26):
        tails = itertools.product(range(26), repeat=n - 1)
        while True:
            chunk = list(itertools.islice(tails, batch))
            if not chunk:
                break
            grid = np.array(chunk, dtype=np.int64).reshape(len(chunk), n - 1)
            x = np.concatenate([np.full((len(grid), 1), first), grid], axis=1)
            ok = np.all((x @ blocks_c.T) % 26 == targets[None, :], axis=1)
            sols.append(x[ok])
    return np.concatenate(sols) if sols else np.zeros((0, n), dtype=np.int64)
