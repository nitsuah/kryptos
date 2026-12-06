import pytest

from src.kryptos.k4.misspelling_alphabets import (
    MISSPELLING_ALPHABETS,
    build_misspelling_alphabets,
    build_swapped_alphabet,
)


def test_build_swapped_alphabet_single_swap():
    assert build_swapped_alphabet("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [("A", "B")]) == "BACDEFGHIJKLMNOPQRSTUVWXYZ"


def test_build_swapped_alphabet_multiple_swaps():
    assert (
        build_swapped_alphabet("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [("A", "B"), ("C", "D")]) == "BADCEFGHIJKLMNOPQRSTUVWXYZ"
    )


def test_build_swapped_alphabet_no_swaps():
    assert build_swapped_alphabet("ABCDEFGHIJKLMNOPQRSTUVWXYZ", []) == "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def test_build_swapped_alphabet_mock_kryptos():
    source = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
    swaps = [("I", "L")]
    expected = "KRYPTOSABCDEFGHLJIMNQUVWXZ"
    assert build_swapped_alphabet(source, swaps) == expected


def test_build_misspelling_alphabets(monkeypatch):
    mock_known = {
        "KRYPTOS": "KRYPTOSABCDEFGHIJLMNQUVWXZ",
        "PALIMPSEST": "PALIMSETBCDFGHJKNOQRUVWXYZ",
        "ABSCISSA": "ABSCIDEFGHJKLMNOPQRTUVWXYZ",
    }
    monkeypatch.setattr("src.kryptos.k4.misspelling_alphabets.KNOWN_KEYED_ALPHABETS", mock_known)
    result = build_misspelling_alphabets()
    expected_keys = [
        "KRYPTOS_swap_IL",
        "KRYPTOS_swap_AE",
        "KRYPTOS_swap_IL_AE",
        "PALIMPSEST_swap_IL",
        "PALIMPSEST_swap_AE",
        "PALIMPSEST_swap_IL_AE",
        "ABSCISSA_swap_IL",
        "ABSCISSA_swap_AE",
        "ABSCISSA_swap_IL_AE",
    ]
    assert list(result.keys()) == expected_keys
    assert result == {
        "KRYPTOS_swap_IL": "KRYPTOSABCDEFGHLJIMNQUVWXZ",
        "KRYPTOS_swap_AE": "KRYPTOSEBCDAFGHIJLMNQUVWXZ",
        "KRYPTOS_swap_IL_AE": "KRYPTOSEBCDAFGHLJIMNQUVWXZ",
        "PALIMPSEST_swap_IL": "PAILMSETBCDFGHJKNOQRUVWXYZ",
        "PALIMPSEST_swap_AE": "PELIMSATBCDFGHJKNOQRUVWXYZ",
        "PALIMPSEST_swap_IL_AE": "PEILMSATBCDFGHJKNOQRUVWXYZ",
        "ABSCISSA_swap_IL": "ABSCLDEFGHJKIMNOPQRTUVWXYZ",
        "ABSCISSA_swap_AE": "EBSCIDAFGHJKLMNOPQRTUVWXYZ",
        "ABSCISSA_swap_IL_AE": "EBSCLDAFGHJKIMNOPQRTUVWXYZ",
    }


def test_misspelling_alphabets_global():
    assert isinstance(MISSPELLING_ALPHABETS, dict)
    assert len(MISSPELLING_ALPHABETS) == 9
    for key, value in MISSPELLING_ALPHABETS.items():
        assert len(value) == 26
        assert value.isupper()
        assert len(set(value)) == 26  # all unique letters
