"""Named two-stage hypotheses built from the single-stage ones."""

from __future__ import annotations

from .hypotheses_base import Candidate, CompositeHypothesis
from .hypotheses_polygraphic import PlayfairHypothesis
from .hypotheses_search import BerlinClockTranspositionHypothesis, HillCipher2x2Hypothesis
from .hypotheses_substitution import AutokeyHypothesis, SimpleSubstitutionHypothesis, VigenereHypothesis


class TranspositionThenHillHypothesis(CompositeHypothesis):
    def __init__(
        self,
        transposition_candidates: int = 20,
        hill_limit: int = 1000,
        transposition_widths: list[int] | None = None,
    ):
        """Initialize Transposition→Hill composite.

        Args:
            transposition_candidates: Number of transposition results to test (default: 20)
            hill_limit: Number of Hill candidates per transposition (default: 1000)
            transposition_widths: Column widths to test (default: Berlin Clock periods)
        """
        stage1 = BerlinClockTranspositionHypothesis(widths=transposition_widths)
        stage2 = HillCipher2x2Hypothesis()

        original_generate = stage2.generate_candidates

        def limited_generate(ciphertext: str, limit: int = 10) -> list[Candidate]:
            return original_generate(ciphertext, limit=hill_limit)

        stage2.generate_candidates = limited_generate  # type: ignore[method-assign]

        super().__init__(stage1, stage2, stage1_candidates=transposition_candidates)


class VigenereThenTranspositionHypothesis(CompositeHypothesis):
    def __init__(
        self,
        vigenere_candidates: int = 50,
        transposition_limit: int = 100,
        vigenere_max_key_length: int = 12,
        transposition_widths: list[int] | None = None,
    ):
        """Initialize Vigenère→Transposition composite.

        Args:
            vigenere_candidates: Number of Vigenère results to test (default: 50)
            transposition_limit: Transposition permutations per Vigenère (default: 100)
            vigenere_max_key_length: Max Vigenère key length to test (default: 12)
            transposition_widths: Column widths to test (default: Berlin Clock periods)
        """
        stage1 = VigenereHypothesis(
            min_key_length=1,
            max_key_length=vigenere_max_key_length,
            keys_per_length=5,
            explicit_keywords=['BERLIN', 'CLOCK', 'KRYPTOS'],
        )
        stage2 = BerlinClockTranspositionHypothesis(
            widths=transposition_widths,
            max_perms=transposition_limit,
        )

        super().__init__(stage1, stage2, stage1_candidates=vigenere_candidates)


class SubstitutionThenTranspositionHypothesis(CompositeHypothesis):
    def __init__(
        self,
        transposition_limit: int = 100,
        transposition_widths: list[int] | None = None,
    ):
        """Initialize Substitution→Transposition composite.

        Args:
            transposition_limit: Transposition permutations to test (default: 100)
            transposition_widths: Column widths to test (default: Berlin Clock periods)
        """
        stage1 = SimpleSubstitutionHypothesis()
        stage2 = BerlinClockTranspositionHypothesis(
            widths=transposition_widths,
            max_perms=transposition_limit,
        )

        super().__init__(stage1, stage2, stage1_candidates=28)


class HillThenTranspositionHypothesis(CompositeHypothesis):
    def __init__(
        self,
        hill_candidates: int = 20,
        transposition_limit: int = 100,
        transposition_widths: list[int] | None = None,
    ):
        """Initialize Hill→Transposition composite.

        Args:
            hill_candidates: Number of Hill results to test (default: 20)
            transposition_limit: Transposition permutations per Hill (default: 100)
            transposition_widths: Column widths to test (default: Berlin Clock periods)
        """
        stage1 = HillCipher2x2Hypothesis()
        stage2 = BerlinClockTranspositionHypothesis(
            widths=transposition_widths,
            max_perms=transposition_limit,
        )

        super().__init__(stage1, stage2, stage1_candidates=hill_candidates)


class AutokeyThenTranspositionHypothesis(CompositeHypothesis):
    def __init__(
        self,
        autokey_candidates: int = 30,
        transposition_limit: int = 100,
        transposition_widths: list[int] | None = None,
    ):
        """Initialize Autokey→Transposition composite.

        Args:
            autokey_candidates: Number of Autokey results to test (default: 30)
            transposition_limit: Transposition permutations per Autokey (default: 100)
            transposition_widths: Column widths to test (default: Berlin Clock periods)
        """
        stage1 = AutokeyHypothesis()
        stage2 = BerlinClockTranspositionHypothesis(
            widths=transposition_widths,
            max_perms=transposition_limit,
        )

        super().__init__(stage1, stage2, stage1_candidates=autokey_candidates)


class PlayfairThenTranspositionHypothesis(CompositeHypothesis):
    def __init__(
        self,
        playfair_candidates: int = 25,
        transposition_limit: int = 100,
        transposition_widths: list[int] | None = None,
    ):
        """Initialize Playfair→Transposition composite.

        Args:
            playfair_candidates: Number of Playfair results to test (default: 25)
            transposition_limit: Transposition permutations per Playfair (default: 100)
            transposition_widths: Column widths to test (default: Berlin Clock periods)
        """
        stage1 = PlayfairHypothesis()
        stage2 = BerlinClockTranspositionHypothesis(
            widths=transposition_widths,
            max_perms=transposition_limit,
        )

        super().__init__(stage1, stage2, stage1_candidates=playfair_candidates)


class DoubleTranspositionHypothesis(CompositeHypothesis):
    def __init__(
        self,
        stage1_candidates: int = 20,
        stage2_limit: int = 100,
        stage1_widths: list[int] | None = None,
        stage2_widths: list[int] | None = None,
    ):
        """Initialize Double Transposition composite.

        Args:
            stage1_candidates: Number of first transposition results (default: 20)
            stage2_limit: Second transposition permutations per first (default: 100)
            stage1_widths: Column widths for first stage (default: Berlin Clock periods)
            stage2_widths: Column widths for second stage (default: Berlin Clock periods)
        """
        stage1 = BerlinClockTranspositionHypothesis(widths=stage1_widths)
        stage2 = BerlinClockTranspositionHypothesis(
            widths=stage2_widths,
            max_perms=stage2_limit,
        )

        super().__init__(stage1, stage2, stage1_candidates=stage1_candidates)


class VigenereThenHillHypothesis(CompositeHypothesis):
    def __init__(
        self,
        vigenere_candidates: int = 30,
        hill_limit: int = 500,
        vigenere_max_key_length: int = 12,
    ):
        """Initialize Vigenère→Hill composite.

        Args:
            vigenere_candidates: Number of Vigenère results to test (default: 30)
            hill_limit: Number of Hill candidates per Vigenère (default: 500)
            vigenere_max_key_length: Max Vigenère key length to test (default: 12)
        """
        stage1 = VigenereHypothesis(
            min_key_length=1,
            max_key_length=vigenere_max_key_length,
            keys_per_length=5,
            explicit_keywords=['BERLIN', 'CLOCK', 'KRYPTOS'],
        )
        stage2 = HillCipher2x2Hypothesis()

        original_generate = stage2.generate_candidates

        def limited_generate(ciphertext: str, limit: int = 10) -> list[Candidate]:
            return original_generate(ciphertext, limit=hill_limit)

        stage2.generate_candidates = limited_generate  # type: ignore[method-assign]

        super().__init__(stage1, stage2, stage1_candidates=vigenere_candidates)
