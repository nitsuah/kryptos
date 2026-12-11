"""Alphabets, cipher families and the key values the cribs force: the base of the crib engine."""

from __future__ import annotations

from collections.abc import Callable

from .keystream_validator import K4_CRIBS
from .physical_grid import K4

STANDARD = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

KeyFn = Callable[[int, int], int]


def keyed_alphabet(keyword: str) -> str:
    """Keyword letters first (deduplicated), then the rest of A-Z, as on the Kryptos tableau."""
    seen: list[str] = []
    for c in keyword.upper() + STANDARD:
        if c.isalpha() and c not in seen:
            seen.append(c)
    return "".join(seen)


def families(keyword: str = "KRYPTOS") -> dict[str, tuple[str, KeyFn]]:
    """Cipher families as (alphabet, key_value(cipher_index, plain_index))."""
    ka = keyed_alphabet(keyword)
    tag = keyword.lower()
    return {
        "vigenere": (STANDARD, lambda c, p: (c - p) % 26),
        "beaufort": (STANDARD, lambda c, p: (c + p) % 26),
        "variant_beaufort": (STANDARD, lambda c, p: (p - c) % 26),
        f"quagmire3_{tag}": (ka, lambda c, p: (c - p) % 26),
        f"quagmire3_beaufort_{tag}": (ka, lambda c, p: (c + p) % 26),
    }


def crib_letters(cribs: dict[str, tuple[str, int]] | None = None) -> dict[int, str]:
    """0-indexed position -> known plaintext letter."""
    cribs = cribs if cribs is not None else K4_CRIBS
    out: dict[int, str] = {}
    for word, start in cribs.values():
        for i, ch in enumerate(word):
            out[start + i] = ch
    return out


def key_values(alphabet: str, fn: KeyFn, ciphertext: str = K4, plain: dict[int, str] | None = None) -> dict[int, int]:
    """Key value at each crib position for one family: fn(cipher index, plain index) in ``alphabet``."""
    plain = plain if plain is not None else crib_letters()
    return {i: fn(alphabet.index(ciphertext[i]), alphabet.index(p)) for i, p in sorted(plain.items())}


def _offset_consistent(pairs: list[tuple[int, int]]) -> int | None:
    """Given (source_value, key_value) pairs, return the constant b with key = source + b, if one exists."""
    if not pairs:
        return None
    b = (pairs[0][1] - pairs[0][0]) % 26
    return b if all((k - s) % 26 == b for s, k in pairs) else None


def monoalphabetic_conflicts(ciphertext: str = K4, plain: dict[int, str] | None = None) -> dict[str, list[str]]:
    """Plaintext letters that repeat in the cribs but map to more than one ciphertext letter.

    A fixed monoalphabetic substitution (no transposition) maps each plaintext letter to one
    ciphertext letter, so any entry here rules it out. K4 has 8.
    """
    plain = plain if plain is not None else crib_letters()
    seen: dict[str, set[str]] = {}
    for i, p in plain.items():
        seen.setdefault(p, set()).add(ciphertext[i])
    return {p: sorted(cs) for p, cs in sorted(seen.items()) if len(cs) > 1}
