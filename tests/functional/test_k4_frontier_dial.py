"""Characterization tests for the dial-key scan moved into frontier_dial."""

from kryptos.k4 import frontier_checks as fc
from kryptos.k4 import frontier_dial as fd


def test_dial_sizes():
    assert list(fd.DIALS.values()) == [12, 24, 60, 360, 720, 1440]


def test_constant_text_is_solved_by_a_still_dial():
    out = fd.dial_key_scan({"d": 12}, "A" * 12, dict.fromkeys(range(12), "A"))
    assert out["vigenere"]["d"][:2] == [
        {"start": 0, "step": 0, "rule": "scaled", "offset": 0},
        {"start": 0, "step": 0, "rule": "mod26", "offset": 0},
    ]
    assert out["quagmire3_beaufort_kryptos"]["d"][0] == {"start": 0, "step": 0, "rule": "scaled", "offset": 14}
    assert [len(v["d"]) for v in out.values()] == [24] * 5


def test_k4_cribs_fit_no_twelve_hour_dial():
    assert [v["d"] for v in fd.dial_key_scan({"d": 12}).values()] == [[]] * 5


def test_moved_names_are_reexported():
    assert fc.dial_key_scan is fd.dial_key_scan
    assert fc.DIALS is fd.DIALS
