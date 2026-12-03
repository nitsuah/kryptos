"""Characterization tests for the mod-26 helpers moved to frontier_modmath.py.

Values recorded from the unmoved code in frontier_checks.py.
"""

from __future__ import annotations

import numpy as np

from kryptos.k4 import frontier_checks as fc
from kryptos.k4 import frontier_modmath as fm


class TestDetMod:
    """Tests for _det_mod against recorded values."""

    def test_identity_2x2(self):
        """Determinant of 2x2 identity is 1 mod any q."""
        I2 = np.array([[1, 0], [0, 1]], dtype=np.int64)
        assert fc._det_mod(I2, 2) == 1
        assert fc._det_mod(I2, 13) == 1

    def test_singular_matrix(self):
        """Singular matrix has determinant 0 mod q."""
        singular = np.array([[2, 4], [1, 2]], dtype=np.int64)
        assert fc._det_mod(singular, 2) == 0
        assert fc._det_mod(singular, 13) == 0


class TestInvertibleMod26:
    """Tests for _invertible_mod26 against recorded values."""

    def test_invertible_matrix(self):
        """Matrix with det=1 is invertible mod 26."""
        inv = np.array([[1, 2], [3, 5]], dtype=np.int64)  # det = 1*5 - 2*3 = -1 = 25 mod 26
        assert fc._invertible_mod26(inv) is True

    def test_even_determinant(self):
        """Matrix with even determinant is not invertible mod 26."""
        even_det = np.array([[2, 0], [0, 1]], dtype=np.int64)  # det = 2
        assert fc._invertible_mod26(even_det) is False

    def test_determinant_divisible_by_13(self):
        """Matrix with det divisible by 13 is not invertible mod 26."""
        det13 = np.array([[13, 0], [0, 1]], dtype=np.int64)  # det = 13
        assert fc._invertible_mod26(det13) is False


class TestRowSolutions:
    """Tests for _row_solutions against recorded values."""

    def test_batch_invariance(self):
        """Solutions are the same for different batch sizes."""
        blocks = np.array([[3, 7, 1], [5, 2, 9]], dtype=np.int64)
        targets = np.array([4, 11], dtype=np.int64)
        sols7 = fc._row_solutions(3, blocks, targets, batch=7)
        sols100k = fc._row_solutions(3, blocks, targets, batch=100000)
        assert sols7.shape == sols100k.shape
        np.testing.assert_array_equal(sols7, sols100k)

    def test_exact_solution_rows(self):
        """Assert the exact solution rows for the planted system."""
        blocks = np.array([[3, 7, 1], [5, 2, 9]], dtype=np.int64)
        targets = np.array([4, 11], dtype=np.int64)
        sols = fc._row_solutions(3, blocks, targets, batch=7)
        # The test is deterministic; record the exact rows from the unmoved code
        expected = np.array(
            [
                [1, 1, 20],
                [2, 15, 17],
                [3, 3, 14],
                [4, 17, 11],
                [5, 5, 8],
                [6, 19, 5],
                [7, 7, 2],
                [8, 21, 25],
                [9, 9, 22],
                [10, 23, 19],
                [11, 11, 16],
                [12, 25, 13],
                [13, 13, 10],
                [14, 1, 7],
                [15, 15, 4],
                [16, 3, 1],
                [17, 17, 24],
                [18, 19, 21],
                [19, 21, 18],
                [20, 23, 15],
                [21, 25, 12],
                [22, 1, 9],
                [23, 3, 6],
                [24, 5, 3],
                [25, 7, 0],
            ],
            dtype=np.int64,
        )
        assert sols.shape == expected.shape
        np.testing.assert_array_equal(sols, expected)


class TestIdentityAfterMove:
    """After the move, frontier_checks functions are the same objects as frontier_modmath."""

    def test_det_mod_same_object(self):
        assert fc._det_mod is fm._det_mod

    def test_invertible_mod26_same_object(self):
        assert fc._invertible_mod26 is fm._invertible_mod26

    def test_row_solutions_same_object(self):
        assert fc._row_solutions is fm._row_solutions
