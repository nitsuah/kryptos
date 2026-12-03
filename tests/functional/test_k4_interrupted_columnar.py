"""Tests for interrupted columnar transposition (K4)."""

import pytest

from src.kryptos.k4.interrupted_columnar import interrupted_cells, interrupted_decrypt, interrupted_encrypt, key_order


class TestKeyOrder:
    def test_key_order_cab(self) -> None:
        assert key_order("CAB") == [1, 2, 0]

    def test_key_order_abba(self) -> None:
        assert key_order("ABBA") == [0, 3, 1, 2]


class TestInterruptedCells:
    def test_interrupted_cells_9_cab(self) -> None:
        assert interrupted_cells(9, "CAB") == [
            (0, 0),
            (0, 1),
            (1, 0),
            (1, 1),
            (1, 2),
            (2, 0),
            (3, 0),
            (3, 1),
            (4, 0),
        ]

    def test_interrupted_cells_empty_key_raises(self) -> None:
        with pytest.raises(ValueError, match="must not be empty"):
            interrupted_cells(3, "")


class TestInterruptedEncrypt:
    def test_interrupted_encrypt_abcdefghi_cab(self) -> None:
        assert interrupted_encrypt("ABCDEFGHI", "CAB") == "BDHEACFGI"

    def test_interrupted_encrypt_wearediscovered_zebra(self) -> None:
        assert interrupted_encrypt("WEAREDISCOVERED", "ZEBRA") == "EASREIOEREWDCVD"


class TestInterruptedDecrypt:
    def test_interrupted_decrypt_roundtrip_cab(self) -> None:
        key = "CAB"
        for t in ["", "A", "ABCDEFG", "A" * 97]:
            assert interrupted_decrypt(interrupted_encrypt(t, key), key) == t

    def test_interrupted_decrypt_roundtrip_kryptos(self) -> None:
        key = "KRYPTOS"
        for t in ["", "A", "ABCDEFG", "A" * 97]:
            assert interrupted_decrypt(interrupted_encrypt(t, key), key) == t

    def test_interrupted_decrypt_roundtrip_abscissa(self) -> None:
        key = "ABSCISSA"
        for t in ["", "A", "ABCDEFG", "A" * 97]:
            assert interrupted_decrypt(interrupted_encrypt(t, key), key) == t

    def test_interrupted_decrypt_roundtrip_a(self) -> None:
        key = "A"
        for t in ["", "A", "ABCDEFG", "A" * 97]:
            assert interrupted_decrypt(interrupted_encrypt(t, key), key) == t
