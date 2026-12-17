"""Test k4 scoring_stats functions are re-exported and behave correctly."""

import unittest

from kryptos.k4 import scoring, scoring_stats


class TestK4ScoringStats(unittest.TestCase):
    def test_same_objects(self):
        # Each name in scoring is the same object as in scoring_stats
        self.assertIs(scoring.index_of_coincidence, scoring_stats.index_of_coincidence)
        self.assertIs(scoring.vowel_ratio, scoring_stats.vowel_ratio)
        self.assertIs(scoring.letter_coverage, scoring_stats.letter_coverage)
        self.assertIs(scoring.letter_entropy, scoring_stats.letter_entropy)
        self.assertIs(scoring.repeating_bigram_fraction, scoring_stats.repeating_bigram_fraction)

    def test_index_of_coincidence_value(self):
        self.assertEqual(scoring.index_of_coincidence("AAAA"), 1.0)

    def test_vowel_ratio_value(self):
        self.assertEqual(scoring.vowel_ratio("AEBC"), 0.5)

    def test_letter_coverage_value(self):
        self.assertEqual(scoring.letter_coverage("ABC"), 3 / 26)

    def test_letter_entropy_value(self):
        self.assertEqual(scoring.letter_entropy("AABB"), 1.0)

    def test_repeating_bigram_fraction_value(self):
        self.assertEqual(scoring.repeating_bigram_fraction(""), 0.0)


if __name__ == "__main__":
    unittest.main()
