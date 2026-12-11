"""Columnar permutation search: hill-climbing and exhaustive."""

from __future__ import annotations

import logging
import random

from kryptos.k4.solver_config import SolverConfig

from .transposition_grid import apply_columnar_permutation_reverse
from .transposition_scoring import score_bigrams, score_combined

# Same logger as before the split, so log configuration by name keeps working.
logger = logging.getLogger("kryptos.k4.transposition_analysis")


def solve_columnar_permutation_multi_start(
    ciphertext: str,
    period: int,
    num_restarts: int = 10,
    max_iterations: int = 5000,
    config: SolverConfig | None = None,
    rng: random.Random | None = None,
) -> tuple[list[int], float]:
    """Solve columnar permutation with multiple random restarts.

    Args:
        ciphertext: Ciphertext to analyze
        period: Known or suspected period
        num_restarts: Number of random restarts
        max_iterations: Max iterations per restart

    Returns:
        (best_permutation, best_score) tuple
    """
    if config is not None:
        if config.sa_num_restarts is not None:
            num_restarts = config.sa_num_restarts
        if config.hc_max_iterations is not None:
            max_iterations = config.hc_max_iterations

    rng_obj = _resolve_rng(rng, config)

    text = "".join(c for c in ciphertext.upper() if c.isalpha())
    global_best_perm = list(range(period))
    global_best_score = float("-inf")

    for _restart in range(num_restarts):
        current_perm = list(range(period))
        rng_obj.shuffle(current_perm)
        current_text = apply_columnar_permutation_reverse(text, period, current_perm)
        current_score = score_combined(current_text)

        best_perm = current_perm[:]
        best_score = current_score
        no_improvement = 0

        for _ in range(max_iterations):
            i, j = rng_obj.sample(range(period), 2)
            new_perm = current_perm[:]
            new_perm[i], new_perm[j] = new_perm[j], new_perm[i]

            new_text = apply_columnar_permutation_reverse(text, period, new_perm)
            new_score = score_combined(new_text)

            if new_score > current_score:
                current_perm = new_perm
                current_score = new_score
                no_improvement = 0
                if current_score > best_score:
                    best_perm = current_perm[:]
                    best_score = current_score
            else:
                no_improvement += 1

            if no_improvement >= 1000:
                break

        if best_score > global_best_score:
            global_best_perm = best_perm
            global_best_score = best_score

    return global_best_perm, global_best_score


def solve_columnar_permutation_exhaustive(
    ciphertext: str,
    period: int,
    target_score: float | None = None,
) -> tuple[list[int], float]:
    """Solve columnar transposition by exhaustively trying all permutations.

    Guaranteed to find optimal solution for small periods (≤6).
    For period 6: 6! = 720 permutations (fast)
    For period 7: 7! = 5,040 permutations (feasible)
    For period 8+: Use SA or multi-start hill-climbing instead

    Args:
        ciphertext: Ciphertext to analyze
        period: Period (should be ≤7 for reasonable performance)
        target_score: Optional early termination threshold

    Returns:
        (best_permutation, best_score) tuple

    Raises:
        ValueError: If period > 8 (too expensive)
    """
    if period > 8:
        raise ValueError(f"Exhaustive search not recommended for period {period} ({period}! permutations)")

    import itertools

    text = "".join(c for c in ciphertext.upper() if c.isalpha())

    best_perm = list(range(period))
    best_score = float("-inf")
    permutations_checked = 0

    for perm in itertools.permutations(range(period)):
        perm_list = list(perm)
        plaintext = apply_columnar_permutation_reverse(text, period, perm_list)
        score = score_combined(plaintext)

        permutations_checked += 1

        if score > best_score:
            best_score = score
            best_perm = perm_list

        if target_score is not None and score >= target_score:
            break

    return best_perm, best_score


def solve_columnar_permutation(ciphertext: str, period: int, max_iterations: int = 10000) -> tuple[list[int], float]:
    rng_obj = random
    text = "".join(c for c in ciphertext.upper() if c.isalpha())

    current_perm = list(range(period))
    rng_obj.shuffle(current_perm)

    current_text = apply_columnar_permutation_reverse(text, period, current_perm)
    current_score = score_bigrams(current_text)

    best_perm = current_perm[:]
    best_score = current_score

    improvements = 0
    no_improvement_count = 0

    for iteration in range(max_iterations):
        neighbor_perm = current_perm[:]
        i, j = rng_obj.sample(range(period), 2)
        neighbor_perm[i], neighbor_perm[j] = neighbor_perm[j], neighbor_perm[i]

        neighbor_text = apply_columnar_permutation_reverse(text, period, neighbor_perm)
        neighbor_score = score_bigrams(neighbor_text)

        if neighbor_score > current_score:
            current_perm = neighbor_perm
            current_score = neighbor_score
            improvements += 1
            no_improvement_count = 0

            if current_score > best_score:
                best_perm = current_perm[:]
                best_score = current_score
        else:
            no_improvement_count += 1

        if no_improvement_count >= 1000:
            current_perm = list(range(period))
            rng_obj.shuffle(current_perm)
            current_text = apply_columnar_permutation_reverse(text, period, current_perm)
            current_score = score_bigrams(current_text)
            no_improvement_count = 0

        if iteration % 1000 == 0 and iteration > 0:
            logger.debug("Iteration %d: best_score=%.4f, improvements=%d", iteration, best_score, improvements)

    logger.info(
        "Permutation solving complete: %d iterations, %d improvements, best_score=%.4f",
        max_iterations,
        improvements,
        best_score,
    )

    return best_perm, best_score


def _resolve_rng(rng: random.Random | None, config: SolverConfig | None) -> random.Random:
    if rng is not None:
        return rng
    if config is not None and config.rng_seed is not None:
        return random.Random(config.rng_seed)
    # Fall back to the module-global random, which duck-types as a Random
    # instance (shuffle/sample/random/randint). Tests monkeypatch this global,
    # so returning a fresh Random() here would change behavior.
    return random  # type: ignore[return-value]
