"""Positive controls for the bounded frontier scans (#332)."""

from __future__ import annotations

import numpy as np

from kryptos.k4 import frontier_scoped as fs
from kryptos.k4.crib_constraints import crib_letters
from kryptos.k4.frontier_myszkowski import myszkowski_read_order

ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
PLAIN = ("THEQUICKBROWNFOXJUMPSOVERTHELAZYDOG" * 3)[:97]


def _vigenere(text: str, key: list[int]) -> str:
    return "".join(ALPHA[(ALPHA.index(c) + key[i % len(key)]) % 26] for i, c in enumerate(text))


def _cribs() -> dict[int, str]:
    return {i: PLAIN[i] for i in crib_letters()}


def test_myszkowski_positions_match_the_cipher():
    positions = np.arange(97)
    cpos = fs.myszkowski_positions(np.array([[1, 0, 2, 1, 0]]), positions, 97)[0]
    order = myszkowski_read_order(97, "BACBA")
    assert [order[c] for c in cpos] == list(range(97))


def test_myszkowski_scan_finds_a_planted_key():
    keyed = _vigenere(PLAIN, [3, 7, 11, 2, 19])
    ciphertext = "".join(keyed[i] for i in myszkowski_read_order(97, "BACBA"))
    result = fs.myszkowski_scan(widths=[5], periods=[5], ciphertext=ciphertext, plain=_cribs())
    assert (1, 0, 2, 1, 0) in result[5]["sub_then_trans"]["vigenere"][5]["examples"]
    assert fs.myszkowski_scan(widths=[5], periods=[5])[5]["sub_then_trans"]["vigenere"][5]["survivors"] == 0


def test_named_running_key_scan_finds_a_planted_key():
    source = fs.named_sources()["K3_ciphertext"]
    keyed = _vigenere(PLAIN, [ALPHA.index(c) for c in source[5:102]])
    positions = np.array(sorted(crib_letters()))
    cpos = fs.columnar_positions(4, positions)
    # Encrypt with column order (0, 1, 2, 3): read the four columns in turn.
    ciphertext = "".join(keyed[c::4] for c in range(4))
    result = fs.named_running_key_scan({"k3": source}, cpos, ciphertext=ciphertext, plain=_cribs())
    assert result["best"]["sub_then_trans"] == 24
    assert result["control"]["sub_then_trans"] < 24
