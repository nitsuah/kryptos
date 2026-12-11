"""Transposition cipher analysis and key recovery.

Implements period detection and permutation solving for columnar transposition
ciphers, critical for K3-style attacks and likely K4 composite methods.

The code lives in sibling ``transposition_*`` modules; this module re-exports it and forwards
patched names to those modules.
"""

from __future__ import annotations

import inspect  # noqa: F401
import logging
import random  # noqa: F401
from collections import Counter  # noqa: F401
from typing import Any  # noqa: F401

from kryptos.k4.solver_config import SolverConfig  # noqa: F401

from . import (
    transposition_annealing,
    transposition_demo,
    transposition_grid,
    transposition_period,
    transposition_scoring,
    transposition_solvers,
)
from ._facade import forward_patches
from .transposition_annealing import (  # noqa: F401
    solve_columnar_permutation_simulated_annealing,
    solve_columnar_permutation_simulated_annealing_multi_start,
)
from .transposition_demo import test_period_detection, test_permutation_solver
from .transposition_grid import (  # noqa: F401
    apply_columnar_permutation_encrypt,
    apply_columnar_permutation_reverse,
    apply_rotation,
    test_all_rotations,
)
from .transposition_period import (  # noqa: F401
    ENGLISH_IC,
    calculate_ioc,
    detect_period_by_brute_force,
    detect_period_by_repeated_sequences,
    detect_period_combined,
    detect_transposition_period,
)
from .transposition_scoring import (  # noqa: F401
    COMMON_BIGRAMS,
    COMMON_TRIGRAMS,
    score_bigrams,
    score_combined,
    score_combined_with_words,
    score_trigrams,
    score_words,
)
from .transposition_solvers import (  # noqa: F401
    _resolve_rng,
    solve_columnar_permutation,
    solve_columnar_permutation_exhaustive,
    solve_columnar_permutation_multi_start,
)

logger = logging.getLogger(__name__)

forward_patches(
    globals(),
    transposition_annealing,
    transposition_demo,
    transposition_grid,
    transposition_period,
    transposition_scoring,
    transposition_solvers,
)


if __name__ == "__main__":
    test_period_detection()
    test_permutation_solver()
