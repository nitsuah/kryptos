"""Columnar permutation search by simulated annealing, single and multi-start."""

from __future__ import annotations

import inspect
import random
from typing import Any

from kryptos.k4.solver_config import SolverConfig

from .transposition_grid import apply_columnar_permutation_reverse
from .transposition_scoring import score_combined
from .transposition_solvers import _resolve_rng


def solve_columnar_permutation_simulated_annealing(
    ciphertext: str,
    period: int,
    max_iterations: int = 150000,
    initial_temp: float = 50.0,
    cooling_rate: float = 0.9995,
    config: SolverConfig | None = None,
    rng: random.Random | None = None,
    seed_perm: list[int] | None = None,
) -> tuple[list[int], float]:
    """Solve columnar transposition using simulated annealing.

    Simulated annealing accepts worse solutions with decreasing probability,
    helping escape local optima better than hill-climbing.

    Args:
        ciphertext: Ciphertext to analyze
        period: Known or suspected period
        max_iterations: Maximum iterations
        initial_temp: Starting temperature (higher = more exploration)
        cooling_rate: Temperature decay factor per iteration (0.99-0.999)
        seed_perm: Optional starting permutation (e.g. seeded from K3's known
            width/rotation pattern). When provided, the search starts here
            instead of from a random shuffle, so a strong prior converges
            faster and cannot do worse than the seed's score. Must be a
            permutation of ``range(period)``.

    Returns:
        (best_permutation, best_score) tuple
    """
    import math

    if config is not None:
        if config.sa_max_iterations is not None:
            max_iterations = config.sa_max_iterations
        if config.sa_initial_temp is not None:
            initial_temp = config.sa_initial_temp
        if config.sa_cooling_rate is not None:
            cooling_rate = config.sa_cooling_rate

    rng_obj = _resolve_rng(rng, config)

    text = "".join(c for c in ciphertext.upper() if c.isalpha())

    if seed_perm is not None:
        if sorted(seed_perm) != list(range(period)):
            raise ValueError(f"seed_perm must be a permutation of range({period})")
        current_perm = list(seed_perm)
    else:
        current_perm = list(range(period))
        rng_obj.shuffle(current_perm)

    current_text = apply_columnar_permutation_reverse(text, period, current_perm)
    current_score = score_combined(current_text)

    best_perm = current_perm[:]
    best_score = current_score

    temperature = initial_temp

    for _ in range(max_iterations):
        neighbor_perm = current_perm[:]
        i, j = rng_obj.sample(range(period), 2)
        neighbor_perm[i], neighbor_perm[j] = neighbor_perm[j], neighbor_perm[i]

        neighbor_text = apply_columnar_permutation_reverse(text, period, neighbor_perm)
        neighbor_score = score_combined(neighbor_text)

        delta = neighbor_score - current_score

        if delta > 0:
            current_perm = neighbor_perm
            current_score = neighbor_score

            if current_score > best_score:
                best_perm = current_perm[:]
                best_score = current_score
        else:
            acceptance_prob = math.exp(delta / temperature) if temperature > 0 else 0

            if rng_obj.random() < acceptance_prob:
                current_perm = neighbor_perm
                current_score = neighbor_score

        temperature *= cooling_rate

        if temperature < 0.01:
            break

    return best_perm, best_score


def solve_columnar_permutation_simulated_annealing_multi_start(
    ciphertext: str,
    period: int,
    num_restarts: int = 10,
    max_iterations: int = 100000,
    initial_temp: float = 50.0,
    cooling_rate: float = 0.9995,
    config: SolverConfig | None = None,
    rng: random.Random | None = None,
    seed_perm: list[int] | None = None,
) -> tuple[list[int], float]:
    """Solve columnar transposition with multiple simulated annealing runs.

    Args:
        ciphertext: Ciphertext to analyze
        period: Known or suspected period
        num_restarts: Number of independent SA runs
        max_iterations: Iterations per run
        initial_temp: Starting temperature
        cooling_rate: Temperature decay factor
        seed_perm: Optional starting permutation for the first restart (e.g.
            seeded from K3's known width/rotation pattern); remaining restarts
            use random starts as usual.

    Returns:
        (best_permutation, best_score) tuple across all runs
    """
    if config is not None:
        if config.sa_num_restarts is not None:
            num_restarts = config.sa_num_restarts
        if config.sa_max_iterations is not None:
            max_iterations = config.sa_max_iterations
        if config.sa_initial_temp is not None:
            initial_temp = config.sa_initial_temp
        if config.sa_cooling_rate is not None:
            cooling_rate = config.sa_cooling_rate

    rng_obj = _resolve_rng(rng, config)

    best_perm: list[int] = list(range(period))
    best_score = float("-inf")

    for restart_idx in range(num_restarts):
        # Seed the first restart from the supplied permutation (if any) using
        # the modern keyword signature directly; subsequent restarts fall
        # through to the signature-adapting path below for random starts.
        if restart_idx == 0 and seed_perm is not None:
            perm, score = solve_columnar_permutation_simulated_annealing(
                ciphertext,
                period,
                max_iterations,
                initial_temp,
                cooling_rate,
                config,
                rng_obj,
                seed_perm=seed_perm,
            )
            if score > best_score:
                best_score = score
                best_perm = perm
            continue

        # Call the SA solver. Tests may monkeypatch the solver with a
        # replacement that accepts fewer positional args (legacy tests use
        # a 5-arg lambda). Inspect the callable's signature and adapt the
        # argument list to avoid TypeError from mismatched positional args.
        solver = solve_columnar_permutation_simulated_annealing

        try:
            sig = inspect.signature(solver)
            params = [
                p
                for p in sig.parameters.values()
                if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
            ]
            accepts_varargs = any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in sig.parameters.values())
        except (ValueError, TypeError):
            sig = None
            params = []
            accepts_varargs = False

        # Prefer calling with the full, modern signature when supported.
        args: tuple[Any, ...]
        if accepts_varargs or len(params) >= 7:
            args = (ciphertext, period, max_iterations, initial_temp, cooling_rate, config, rng_obj)
        elif len(params) >= 5:
            args = (ciphertext, period, max_iterations, initial_temp, cooling_rate)
        else:
            # Fallback minimal args (ciphertext, period)
            args = (ciphertext, period)

        try:
            # Dynamic dispatch: arity is resolved at runtime from the (possibly
            # monkeypatched) solver's signature, so mypy can't verify the unpack.
            perm, score = solver(*args)  # type: ignore[arg-type]
        except TypeError:
            # As a last resort, try the 5-arg form then re-raise if it still fails.
            perm, score = solver(ciphertext, period, max_iterations, initial_temp, cooling_rate)

        if score > best_score:
            best_score = score
            best_perm = perm

    return best_perm, best_score
