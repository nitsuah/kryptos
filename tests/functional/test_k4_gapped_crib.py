"""Tests for gapped_crib module."""

import pytest

from src.kryptos.k4.gapped_crib import GappedMatch, best_gapped_match


class TestBestGappedMatch:
    """Tests for best_gapped_match function."""

    def test_exact_match(self):
        """Exact match with no edits."""
        result = best_gapped_match("XXBERLINXX", "BERLIN")
        assert result == GappedMatch(start=2, end=8, edits=0)

    def test_inserted_letter(self):
        """One letter inserted in text (dropped from crib perspective)."""
        result = best_gapped_match("XXBERLLINXX", "BERLIN")
        assert result == GappedMatch(start=2, end=9, edits=1)

    def test_dropped_letter(self):
        """One letter dropped from text (inserted from crib perspective)."""
        result = best_gapped_match("XXBERINXX", "BERLIN")
        assert result == GappedMatch(start=2, end=7, edits=1)

    def test_changed_letter(self):
        """One letter changed."""
        result = best_gapped_match("XXBERKINXX", "BERLIN")
        assert result == GappedMatch(start=2, end=8, edits=1)

    def test_no_match_exceeds_max_edits(self):
        """No match within max_edits."""
        result = best_gapped_match("XXXXXXXX", "BERLIN")
        assert result is None

    def test_tie_goes_to_earliest_end_then_start(self):
        """Multiple matches - tie goes to earliest end then earliest start."""
        result = best_gapped_match("BERLINBERLIN", "BERLIN")
        assert result == GappedMatch(start=0, end=6, edits=0)

    def test_underground_misspelling(self):
        """Example with missing 'O' in UNDERGROUND."""
        result = best_gapped_match("UNDERGRUUND", "UNDERGROUND")
        assert result == GappedMatch(start=0, end=11, edits=1)

    def test_empty_crib_raises(self):
        """Empty crib raises ValueError."""
        with pytest.raises(ValueError, match="must not be empty"):
            best_gapped_match("ABC", "")
