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
        """Matrix with det=-1 (25 mod 26) is invertible mod 26."""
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
        """Assert the solution rows recorded from the unmoved code."""
        blocks = np.array([[3, 7, 1], [5, 2, 9]], dtype=np.int64)
        targets = np.array([4, 11], dtype=np.int64)
        sols = fc._row_solutions(3, blocks, targets, batch=7)
        expected = [
            [0, 23, 25],
            [1, 9, 16],
            [2, 21, 7],
            [3, 7, 24],
            [4, 19, 15],
            [5, 5, 6],
            [6, 17, 23],
            [7, 3, 14],
            [8, 15, 5],
            [9, 1, 22],
            [10, 13, 13],
            [11, 25, 4],
            [12, 11, 21],
            [13, 23, 12],
            [14, 9, 3],
            [15, 21, 20],
            [16, 7, 11],
            [17, 19, 2],
            [18, 5, 19],
            [19, 17, 10],
            [20, 3, 1],
            [21, 15, 18],
            [22, 1, 9],
            [23, 13, 0],
            [24, 25, 17],
            [25, 11, 8],
        ]
        assert sols.tolist() == expected
        assert np.all((sols @ blocks.T) % 26 == targets)


class TestIdentityAfterMove:
    """After the move, frontier_checks functions are the same objects as frontier_modmath."""

    def test_det_mod_same_object(self):
        assert fc._det_mod is fm._det_mod

    def test_invertible_mod26_same_object(self):
        assert fc._invertible_mod26 is fm._invertible_mod26

    def test_row_solutions_same_object(self):
        assert fc._row_solutions is fm._row_solutions
