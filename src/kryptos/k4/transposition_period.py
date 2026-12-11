"""Period detection: index of coincidence, repeated sequences and trial decryption."""

from __future__ import annotations

import logging
from collections import Counter
from typing import Any

from .transposition_grid import apply_columnar_permutation_reverse
from .transposition_solvers import solve_columnar_permutation_multi_start

# Same logger as before the split, so log configuration by name keeps working.
logger = logging.getLogger("kryptos.k4.transposition_analysis")


ENGLISH_IC = 0.0667


def calculate_ioc(text: str) -> float:
    text = "".join(c for c in text.upper() if c.isalpha())
    n = len(text)

    if n < 2:
        return 0.0

    counts = Counter(text)

    numerator = sum(count * (count - 1) for count in counts.values())
    denominator = n * (n - 1)

    return numerator / denominator if denominator > 0 else 0.0


def detect_transposition_period(ciphertext: str, max_period: int = 30) -> list[tuple[int, float]]:
    text = "".join(c for c in ciphertext.upper() if c.isalpha())
    n = len(text)

    if n < 20:
        logger.warning("Text too short for period detection (need 20+, got %d)", n)
        return []

    period_scores = []

    for period in range(2, min(max_period + 1, n // 2)):
        columns = [text[i::period] for i in range(period)]

        column_ics = [calculate_ioc(col) for col in columns if len(col) >= 2]

        if not column_ics:
            continue

        avg_ic = sum(column_ics) / len(column_ics)

        lengths = [len(col) for col in columns]
        length_variance = max(lengths) - min(lengths)

        variance_penalty = length_variance * 0.01

        score = avg_ic - variance_penalty

        period_scores.append((period, score))

        logger.debug("Period %d: avg_IC=%.4f, lengths=%s, score=%.4f", period, avg_ic, lengths, score)

    period_scores.sort(key=lambda x: x[1], reverse=True)

    return period_scores


def detect_period_by_repeated_sequences(ciphertext: str, min_length: int = 3) -> dict[int, int]:
    text = "".join(c for c in ciphertext.upper() if c.isalpha())
    n = len(text)

    sequences: dict[str, list[int]] = {}

    for length in range(min_length, min(10, n // 3)):
        for i in range(n - length):
            seq = text[i : i + length]
            if seq not in sequences:
                sequences[seq] = []
            sequences[seq].append(i)

    distances: list[int] = []
    for positions in sequences.values():
        if len(positions) >= 2:
            for i in range(len(positions) - 1):
                distances.append(positions[i + 1] - positions[i])

    if not distances:
        return {}

    factors: dict[int, int] = {}
    for d in distances:
        for f in range(2, min(d + 1, 31)):
            if d % f == 0:
                factors[f] = factors.get(f, 0) + 1

    return factors


def detect_period_combined(ciphertext: str, max_period: int = 30) -> list[tuple[int, float, str]]:
    results: dict[int, dict[str, Any]] = {}

    ioc_scores = detect_transposition_period(ciphertext, max_period)
    for period, score in ioc_scores[:10]:
        if period not in results:
            results[period] = {"ioc": 0, "kasiski": 0}
        results[period]["ioc"] = score

    kasiski_factors = detect_period_by_repeated_sequences(ciphertext)
    max_kasiski = max(kasiski_factors.values()) if kasiski_factors else 1
    for period, count in kasiski_factors.items():
        if period <= max_period:
            if period not in results:
                results[period] = {"ioc": 0, "kasiski": 0}
            results[period]["kasiski"] = count / max_kasiski if max_kasiski > 0 else 0

    combined: list[tuple[int, float, str]] = []
    for period, scores in results.items():
        ioc_score = scores.get("ioc", 0)
        kasiski_score = scores.get("kasiski", 0)

        confidence = (ioc_score * 0.9) + (kasiski_score * 0.1)

        if ioc_score > kasiski_score:
            method = "ioc"
        elif kasiski_score > 0:
            method = "kasiski"
        else:
            method = "ioc"

        combined.append((period, confidence, method))

    combined.sort(key=lambda x: x[1], reverse=True)

    return combined


def detect_period_by_brute_force(
    ciphertext: str,
    min_period: int = 2,
    max_period: int = 20,
    top_n: int = 5,
) -> list[tuple[int, float, str]]:
    """Detect period by trying all periods and ranking by decryption quality.

    More compute-intensive but more reliable than IOC/Kasiski.

    Args:
        ciphertext: Ciphertext to analyze
        min_period: Minimum period to test
        max_period: Maximum period to test
        top_n: Return top N results

    Returns:
        List of (period, score, plaintext_preview) tuples
    """
    results = []

    for period in range(min_period, max_period + 1):
        perm, score = solve_columnar_permutation_multi_start(ciphertext, period, num_restarts=5, max_iterations=2000)

        penalty = 1.0
        for divisor in range(2, period):
            if period % divisor == 0:
                penalty *= 0.95

        adjusted_score = score * penalty

        text = "".join(c for c in ciphertext.upper() if c.isalpha())
        decrypted = apply_columnar_permutation_reverse(text, period, perm)
        preview = decrypted[:50]

        results.append((period, adjusted_score, preview))

    results.sort(key=lambda x: x[1], reverse=True)
    return results[:top_n]
