"""Tests for gapped_crib_batch module."""

from src.kryptos.k4.gapped_crib import GappedMatch
from src.kryptos.k4.gapped_crib_batch import best_overall_gapped_match, shuffled_control_match_rate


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
    # Use "OCK" and "CLOCK" with max_edits=0 so both match with same edits (0) and same end (5)
    result = best_overall_gapped_match("CLOCK", ["OCK", "CLOCK"], max_edits=0)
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
    rate = shuffled_control_match_rate("XXBERLINXX", ["BERLIN"], max_edits=2, n_shuffles=200, seed=42)
    assert rate < 0.1


def test_shuffled_control_match_rate_no_real_match():
    """No real match gives rate 1.0."""
    rate = shuffled_control_match_rate("XXXXXXXX", ["BERLIN"], max_edits=2, n_shuffles=100, seed=1)
    assert rate == 1.0


def test_shuffled_control_match_rate_invalid_n_shuffles():
    """n_shuffles must be at least 1."""
    try:
        shuffled_control_match_rate("XXBERLINXX", ["BERLIN"], n_shuffles=0)
        assert False, "Expected ValueError"
    except ValueError as e:
        assert "n_shuffles must be at least 1" in str(e)


def test_best_overall_gapped_match_iterator_vs_list():
    """Iterator and list inputs should produce same results."""
    text = "XXBERLINXXCLOCK"
    cribs_list = ["BERLIN", "CLOCK"]
    cribs_iter = iter(cribs_list)

    result_list = best_overall_gapped_match(text, cribs_list, max_edits=2)
    result_iter = best_overall_gapped_match(text, cribs_iter, max_edits=2)

    assert result_list is not None
    assert result_iter is not None
    assert result_list.crib == result_iter.crib
    assert result_list.match == result_iter.match


def test_shuffled_control_match_rate_iterator_vs_list():
    """Iterator and list inputs should produce same shuffle rate."""
    text = "XXBERLINXX"
    cribs_list = ["BERLIN"]
    cribs_iter = iter(cribs_list)

    rate_list = shuffled_control_match_rate(text, cribs_list, max_edits=2, n_shuffles=100, seed=42)
    rate_iter = shuffled_control_match_rate(text, cribs_iter, max_edits=2, n_shuffles=100, seed=42)

    assert rate_list == rate_iter


def test_shuffled_control_match_rate_single_iterator_reused():
    """A single-use iterator is materialized once and reused for all shuffles."""
    rate = shuffled_control_match_rate("AAA", iter(["A"]), max_edits=0, n_shuffles=10, seed=42)
    assert rate == 1.0
