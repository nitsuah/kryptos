"""
Unit tests for K4 turning grille functions.
"""

import unittest

from kryptos.k4.turning_grille import grille_decrypt, grille_encrypt, grille_order, rotate_holes


class TestK4TurningGrille(unittest.TestCase):
    """Test cases for K4 turning grille functions."""

    def test_rotate_holes(self):
        """Test rotating holes 90 degrees clockwise."""
        holes = [(0, 0), (0, 1)]
        result = rotate_holes(holes, 4)
        self.assertEqual(result, [(0, 3), (1, 3)])

    def test_grille_order_valid(self):
        """Test grille_order with a valid 4x4 grille."""
        holes = [(0, 0), (1, 3), (2, 2), (3, 1)]
        result = grille_order(holes, 4)
        expected = [0, 7, 10, 13, 3, 4, 9, 14, 2, 5, 8, 15, 1, 6, 11, 12]
        self.assertEqual(result, expected)

    def test_grille_encrypt_full(self):
        """Test grille_encrypt with full 16-letter text."""
        holes = [(0, 0), (1, 3), (2, 2), (3, 1)]
        plaintext = "ABCDEFGHIJKLMNOP"
        result = grille_encrypt(plaintext, holes, 4)
        self.assertEqual(result, "AMIEFJNBKGCOPDHL")

    def test_grille_encrypt_partial(self):
        """Test grille_encrypt with partial text (10 letters)."""
        holes = [(0, 0), (1, 3), (2, 2), (3, 1)]
        plaintext = "ABCDEFGHIJ"
        result = grille_encrypt(plaintext, holes, 4)
        self.assertEqual(result, "AIEFJBGCDH")

    def test_grille_encrypt_decrypt_roundtrip(self):
        """Test encrypt/decrypt roundtrip for all prefixes of KRYPTOSBERLINCLK."""
        holes = [(0, 0), (1, 3), (2, 2), (3, 1)]
        full_text = "KRYPTOSBERLINCLK"
        for i in range(len(full_text) + 1):
            t = full_text[:i]
            encrypted = grille_encrypt(t, holes, 4)
            decrypted = grille_decrypt(encrypted, holes, 4)
            self.assertEqual(decrypted, t, f"Failed for prefix length {i}: {t}")

    def test_grille_order_invalid_duplicate_coverage(self):
        """Test grille_order raises ValueError when cells aren't covered exactly once."""
        # Two holes that don't cover all cells
        holes = [(0, 0), (0, 3)]
        with self.assertRaises(ValueError) as cm:
            grille_order(holes, 4)
        self.assertIn("cover each cell exactly once", str(cm.exception))

    def test_grille_order_invalid_odd_size(self):
        """Test grille_order raises ValueError for odd size (center cell never moves)."""
        holes = [(0, 0)]
        with self.assertRaises(ValueError) as cm:
            grille_order(holes, 3)
        self.assertIn("cover each cell exactly once", str(cm.exception))

    def test_grille_encrypt_too_long(self):
        """Test grille_encrypt raises ValueError when text exceeds grille capacity."""
        holes = [(0, 0), (1, 3), (2, 2), (3, 1)]
        plaintext = "A" * 17
        with self.assertRaises(ValueError) as cm:
            grille_encrypt(plaintext, holes, 4)
        self.assertIn("17 letters do not fit a 4x4 grille", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
