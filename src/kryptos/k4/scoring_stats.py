"""Letter-statistics helpers for K4 scoring (stateless, no config deps)."""

from __future__ import annotations

import math
from collections import Counter


def index_of_coincidence(text: str) -> float:
    letters = [c for c in text.upper() if c.isalpha()]
    n = len(letters)
    if n < 2:
        return 0.0
    counts = Counter(letters)
    num = sum(v * (v - 1) for v in counts.values())
    den = n * (n - 1)
    return num / den if den else 0.0


def vowel_ratio(text: str) -> float:
    letters = [c for c in text.upper() if c.isalpha()]
    if not letters:
        return 0.0
    vowels = set("AEIOUY")
    vcount = sum(1 for c in letters if c in vowels)
    return vcount / len(letters)


def letter_coverage(text: str) -> float:
    letters = {c for c in text.upper() if c.isalpha()}
    return len(letters) / 26.0


def letter_entropy(text: str) -> float:
    letters = [c for c in text.upper() if c.isalpha()]
    n = len(letters)
    if n == 0:
        return 0.0
    counts = Counter(letters)
    ent = 0.0
    for v in counts.values():
        p = v / n
        ent -= p * math.log2(p)
    return ent


def repeating_bigram_fraction(text: str) -> float:
    seq = "".join(c for c in text.upper() if c.isalpha())
    if len(seq) < 2:
        return 0.0
    bigrams = [seq[i : i + 2] for i in range(len(seq) - 2 + 1)]
    counts = Counter(bigrams)
    repeats = sum(v for v in counts.values() if v > 1)
    return repeats / len(bigrams)


def trigram_entropy(text: str) -> float:
    seq = "".join(c for c in text.upper() if c.isalpha())
    if len(seq) < 3:
        return 0.0
    trigrams = [seq[i : i + 3] for i in range(len(seq) - 3 + 1)]
    counts = Counter(trigrams)
    n = sum(counts.values())
    ent = 0.0
    for v in counts.values():
        p = v / n
        ent -= p * math.log2(p)
    return ent


def bigram_gap_variance(text: str) -> float:
    seq = "".join(c for c in text.upper() if c.isalpha())
    if len(seq) < 4:
        return 0.0
    positions: dict[str, list[int]] = {}
    for i in range(len(seq) - 2 + 1):
        gram = seq[i : i + 2]
        positions.setdefault(gram, []).append(i)
    gap_vars: list[float] = []
    for _gram, pos_list in positions.items():
        if len(pos_list) < 2:
            continue
        gaps = [pos_list[i + 1] - pos_list[i] for i in range(len(pos_list) - 1)]
        if not gaps:
            continue
        mean_gap = sum(gaps) / len(gaps)
        var = sum((g - mean_gap) ** 2 for g in gaps) / len(gaps)
        gap_vars.append(var)
    if not gap_vars:
        return 0.0
    return sum(gap_vars) / len(gap_vars)
