"""Tests for gapped_crib_batch module."""

import pytest

from src.kryptos.k4.gapped_crib_batch import (
    BestOverallMatch,
    best_overall_gapped_match,
    shuffled_control_match_rate,
)
from src.kryptos.k4.gapped_crib import GappedMatch


def test_best_overall_gapped_match_single_crib():
    """Single crib matches with zero edits."""
    result = best_overall_gapped_match("XXBERLINXX", ["BERLIN"], max_edits=2)
    assert result is not None
    assert result.crib == "BERLIN"
    assert result.match == GappedMatch(start=2, end=8, edits=0)


def test_best_overall_gapped_match_multiple_cribs_first_wins():
    """When multiple cribs match with same edits, earliest end wins."""
    result = best_overall_gapped_match("XXBERLINXXCLOCK", ["BERLIN", "CLOCK"], max_edits=2)
    assert result is not None
    assert result.crib == "BERLIN"
    assert result.match == GappedMatch(start=2, end=8, edits=0)


def test_best_overall_gapped_match_multiple_cribs_earliest_start():
    """When same edits and end, earliest start wins."""
    result = best_overall_gapped_match("CLOCKXXBERLIN", ["BERLIN", "CLOCK"], max_edits=2)
    assert result is not None
    assert result.crib == "CLOCK"
    assert result.match == GappedMatch(start=0, end=5, edits=0)


def test_best_overall_gapped_match_no_match():
    """No crib matches within max_edits returns None."""
    result = best_overall_gapped_match("XXXXXXXX", ["BERLIN", "CLOCK"], max_edits=2)
    assert result is None


def test_best_overall_gapped_match_empty_cribs():
    """Empty cribs list returns None."""
    result = best_overall_gapped_match("BERLIN", [], max_edits=2)
    assert result is None


def test_shuffled_control_match_rate_significant():
    """Real match is significant (low shuffle rate)."""
    rate = shuffled_control_match_rate(
        "XXBERLINXX", ["BERLIN"], max_edits=2, n_shuffles=200, seed=42
    )
    assert rate < 0.1


def test_shuffled_control_match_rate_no_real_match():
    """No real match gives rate 1.0."""
    rate = shuffled_control_match_rate(
        "XXXXXXXX", ["BERLIN"], max_edits=2, n_shuffles=100, seed=1
    )
    assert rate == 1.0