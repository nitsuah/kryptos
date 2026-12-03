"""Characterization tests for the recurrence-key check moved into frontier_recurrence."""

from kryptos.k4 import frontier_checks as fc
from kryptos.k4 import frontier_recurrence as fr

FAMILIES = ["vigenere", "beaufort", "variant_beaufort", "quagmire3_kryptos", "quagmire3_beaufort_kryptos"]


def test_testable_orders_for_the_cribs():
    assert fr.recurrence_testable_orders() == [1, 2, 3, 4, 5, 6, 7]


def test_k4_cribs_fit_no_short_recurrence():
    assert fr.recurrence_key(3) == {name: [] for name in FAMILIES}


def test_constant_text_fits_every_family():
    hits = [{"order": 1, "equations": 11}, {"order": 2, "equations": 10}]
    assert fr.recurrence_key(2, "A" * 12, dict.fromkeys(range(12), "A")) == {name: hits for name in FAMILIES}


def test_moved_names_are_reexported():
    assert fc.recurrence_key is fr.recurrence_key
    assert fc.recurrence_testable_orders is fr.recurrence_testable_orders
