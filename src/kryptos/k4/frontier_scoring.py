"""N-gram tables and English scoring helpers shared by the frontier checks."""

from __future__ import annotations

import numpy as np

from .crib_constraints import STANDARD
from .english_model import english_z, reference_english


def _gram_index(n: int = 4) -> np.ndarray:
    """Dense log10 table over all 26**n grams (unseen grams get the floor)."""
    from .english_model import table

    grams, floor = table(n)
    arr = np.full(26**n, floor, dtype=np.float32)
    for g, v in grams.items():
        idx = 0
        for ch in g:
            idx = idx * 26 + STANDARD.index(ch)
        arr[idx] = v
    return arr


def _batch_mean_logp(vals: np.ndarray, runs: list[np.ndarray], table4: np.ndarray) -> np.ndarray:
    """Mean quadgram log10 probability per row, over the given column runs."""
    total = np.zeros(vals.shape[0], dtype=np.float64)
    count = 0
    for cols in runs:
        v = vals[:, cols].astype(np.int64)
        idx = v[:, :-3] * 17576 + v[:, 1:-2] * 676 + v[:, 2:-1] * 26 + v[:, 3:]
        total += table4[idx].sum(axis=1)
        count += idx.shape[1]
    return total / count


def _noncrib_text(text: str, plain: dict[int, str]) -> str:
    return "".join(ch for i, ch in enumerate(text) if i not in plain)


def _safe_english_z(text: str) -> float | None:
    """``english_z`` of the letters, or None when the length is outside its calibrated range."""
    s = "".join(c for c in text.upper() if c.isalpha())
    if len(s) < 4 or len(s) >= len(reference_english()):
        return None
    return english_z(s)
