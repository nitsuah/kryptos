"""K4 hypothesis protocol and implementations.

A hypothesis generates candidate plaintext/key pairs for evaluation.
Each hypothesis encapsulates a specific cryptanalytic approach (Hill cipher,
transposition with constraints, Berlin Clock Vigenère, etc.).

The implementations live in sibling ``hypotheses_*`` modules; this module re-exports them and
forwards patched names to those modules.
"""

from __future__ import annotations

from dataclasses import dataclass  # noqa: F401
from typing import Protocol  # noqa: F401

from . import hypotheses_base, hypotheses_composites, hypotheses_polygraphic, hypotheses_search, hypotheses_substitution
from ._facade import forward_patches
from .hill_cipher import invertible_2x2_keys  # noqa: F401
from .hill_genetic import genetic_algorithm_hill3x3  # noqa: F401
from .hill_search import score_decryptions  # noqa: F401
from .hypotheses_base import Candidate, CompositeHypothesis, Hypothesis  # noqa: F401
from .hypotheses_composites import (  # noqa: F401
    AutokeyThenTranspositionHypothesis,
    DoubleTranspositionHypothesis,
    HillThenTranspositionHypothesis,
    PlayfairThenTranspositionHypothesis,
    SubstitutionThenTranspositionHypothesis,
    TranspositionThenHillHypothesis,
    VigenereThenHillHypothesis,
    VigenereThenTranspositionHypothesis,
)
from .hypotheses_polygraphic import BifidHypothesis, FourSquareHypothesis, PlayfairHypothesis  # noqa: F401
from .hypotheses_search import (  # noqa: F401
    BerlinClockTranspositionHypothesis,
    HillCipher2x2Hypothesis,
    HillCipher3x3GeneticHypothesis,
)
from .hypotheses_substitution import (  # noqa: F401
    AutokeyHypothesis,
    BerlinClockVigenereHypothesis,
    SimpleSubstitutionHypothesis,
    VigenereHypothesis,
)
from .transposition import search_columnar  # noqa: F401

forward_patches(
    globals(),
    hypotheses_base,
    hypotheses_composites,
    hypotheses_polygraphic,
    hypotheses_search,
    hypotheses_substitution,
)
