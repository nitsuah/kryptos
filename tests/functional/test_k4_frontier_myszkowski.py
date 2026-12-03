"""Tests for frontier_myszkowski."""

from __future__ import annotations

import random

from kryptos.k4.frontier_myszkowski import myszkowski_period_scan, myszkowski_read_order
from kryptos.k4.myszkowski import myszkowski_encrypt


def test_myszkowski_encrypt_fixed_vector():
    """Fixed vector from brief: myszkowski_encrypt("ABCDEFGHIJKL", "APPLE") == "AFKEJDIBCGHL"."""
    plaintext = "ABCDEFGHIJKL"
    keyword = "APPLE"
    ct = myszkowski_encrypt(plaintext, keyword)
    assert ct == "AFKEJDIBCGHL"

    # Verify read order produces same result
    order = myszkowski_read_order(len(plaintext), keyword)
    reconstructed = "".join(plaintext[i] for i in order)
    assert reconstructed == "AFKEJDIBCGHL"


def test_myszkowski_period_scan_metadata():
    """Test metadata fields in period scan result."""
    result = myszkowski_period_scan("APPLE", periods=range(1, 5))
    assert result["keyword"] == "APPLE"
    assert result["width"] == 5  # APPLE has 5 letters
    assert result["periods"] == [1, 2, 3, 4]
    assert result["truncated"] is False
    assert result["status"] == "complete"


def test_myszkowski_period_scan_sub_then_trans_planted():
    """Planted sub_then_trans: Vigenere with key [3,11,19,7] then Myszkowski with APPLE."""
    # Create plaintext of at least 60 uppercase letters
    plaintext = "ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHIJ"
    assert len(plaintext) >= 60

    # Vigenere encryption with key [3, 11, 19, 7]
    vigenere_key = [3, 11, 19, 7]
    vigenere_ct = ""
    for i, ch in enumerate(plaintext):
        k = vigenere_key[i % len(vigenere_key)]
        vigenere_ct += chr((ord(ch) - ord("A") + k) % 26 + ord("A"))

    # Then Myszkowski encrypt
    ciphertext = myszkowski_encrypt(vigenere_ct, "APPLE")

    # First 24 letters as known plaintext
    plain = {i: plaintext[i] for i in range(24)}

    result = myszkowski_period_scan("APPLE", periods=range(1, 5), ciphertext=ciphertext, plain=plain)

    # Period 4 should be consistent with key {0: 3, 1: 11, 2: 19, 3: 7} under sub_then_trans
    vigenere_result = result["results"]["sub_then_trans"]["vigenere"][4]
    assert vigenere_result["consistent"] is True
    assert vigenere_result["key"] == {0: 3, 1: 11, 2: 19, 3: 7}


def test_myszkowski_period_scan_trans_then_sub_planted():
    """Planted trans_then_sub: Myszkowski with APPLE then Vigenere with key [3,11,19,7]."""
    # Create plaintext of at least 60 uppercase letters
    plaintext = "ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHIJ"
    assert len(plaintext) >= 60

    # First Myszkowski encrypt
    myszkowski_ct = myszkowski_encrypt(plaintext, "APPLE")

    # Then Vigenere with key [3, 11, 19, 7]
    vigenere_key = [3, 11, 19, 7]
    ciphertext = ""
    for i, ch in enumerate(myszkowski_ct):
        k = vigenere_key[i % len(vigenere_key)]
        ciphertext += chr((ord(ch) - ord("A") + k) % 26 + ord("A"))

    # First 24 letters as known plaintext
    plain = {i: plaintext[i] for i in range(24)}

    result = myszkowski_period_scan("APPLE", periods=range(1, 5), ciphertext=ciphertext, plain=plain)

    # Period 4 should be consistent with key {0: 3, 1: 11, 2: 19, 3: 7} under trans_then_sub
    vigenere_result = result["results"]["trans_then_sub"]["vigenere"][4]
    assert vigenere_result["consistent"] is True
    assert vigenere_result["key"] == {0: 3, 1: 11, 2: 19, 3: 7}


def test_myszkowski_period_scan_shuffled_control():
    """Shuffled control should not be consistent."""
    # Create plaintext of at least 60 uppercase letters
    plaintext = "ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHIJ"

    # Vigenere encryption with key [3, 11, 19, 7]
    vigenere_key = [3, 11, 19, 7]
    vigenere_ct = ""
    for i, ch in enumerate(plaintext):
        k = vigenere_key[i % len(vigenere_key)]
        vigenere_ct += chr((ord(ch) - ord("A") + k) % 26 + ord("A"))

    # Then Myszkowski encrypt
    ciphertext = myszkowski_encrypt(vigenere_ct, "APPLE")

    # Shuffle the ciphertext
    shuffled = list(ciphertext)
    random.Random(123).shuffle(shuffled)
    shuffled_ct = "".join(shuffled)

    # First 24 letters as known plaintext
    plain = {i: plaintext[i] for i in range(24)}

    result = myszkowski_period_scan("APPLE", periods=range(1, 5), ciphertext=shuffled_ct, plain=plain)

    # The shuffled version should NOT be consistent at period 4
    vigenere_result = result["results"]["sub_then_trans"]["vigenere"][4]
    assert vigenere_result["consistent"] is False
