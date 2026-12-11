"""Keys with arithmetic structure: autokey, linear, progressive, digit and two stacked periodic keys."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .crib_core import _offset_consistent, crib_letters, families, key_values, keyed_alphabet
from .physical_grid import K4


def ciphertext_autokey(
    ciphertext: str = K4, plain: dict[int, str] | None = None, keyword: str = "KRYPTOS", min_constraints: int = 2
) -> dict[str, Any]:
    """key_i = alphabet.index(C[i-lag]) + b. Positions i < lag use an unknown primer and are skipped."""
    plain = plain if plain is not None else crib_letters()
    out: dict[str, Any] = {}
    for name, (alpha, fn) in families(keyword).items():
        kv = key_values(alpha, fn, ciphertext, plain)
        survivors, weak = [], []
        for lag in range(1, len(ciphertext)):
            pairs = [(alpha.index(ciphertext[i - lag]), k) for i, k in kv.items() if i - lag >= 0]
            b = _offset_consistent(pairs)
            if b is None:
                continue
            (survivors if len(pairs) >= min_constraints else weak).append(
                {"lag": lag, "offset": b, "constraints": len(pairs)}
            )
        out[name] = {"survivors": survivors, "untestable_lags": [w["lag"] for w in weak]}
    return out


def plaintext_autokey(
    ciphertext: str = K4, plain: dict[int, str] | None = None, keyword: str = "KRYPTOS", min_constraints: int = 2
) -> dict[str, Any]:
    """key_i = alphabet.index(P[i-lag]) + b, testable only where both i and i-lag are crib positions."""
    plain = plain if plain is not None else crib_letters()
    out: dict[str, Any] = {}
    for name, (alpha, fn) in families(keyword).items():
        kv = key_values(alpha, fn, ciphertext, plain)
        survivors, weak = [], []
        for lag in range(1, len(ciphertext)):
            pairs = [(alpha.index(plain[i - lag]), k) for i, k in kv.items() if (i - lag) in plain]
            b = _offset_consistent(pairs)
            if b is None:
                continue
            (survivors if len(pairs) >= min_constraints else weak).append(
                {"lag": lag, "offset": b, "constraints": len(pairs)}
            )
        out[name] = {"survivors": survivors, "untestable_lags": [w["lag"] for w in weak]}
    return out


def linear_key(ciphertext: str = K4, plain: dict[int, str] | None = None, keyword: str = "KRYPTOS") -> dict[str, Any]:
    """key_i = (a*i + b) mod 26 for any a, b."""
    plain = plain if plain is not None else crib_letters()
    out: dict[str, Any] = {}
    for name, (alpha, fn) in families(keyword).items():
        kv = key_values(alpha, fn, ciphertext, plain)
        out[name] = [
            {"a": a, "b": b} for a in range(26) for b in range(26) if all((a * i + b) % 26 == k for i, k in kv.items())
        ]
    return out


def progressive_key(
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
    periods: Iterable[int] = range(1, 27),
) -> dict[str, list[dict[str, int]]]:
    """Progressive key: key_i = K[i mod p] + d * floor(i / p). d = 0 is the plain periodic key."""
    plain = plain if plain is not None else crib_letters()
    out: dict[str, list[dict[str, int]]] = {}
    for name, (alpha, fn) in families(keyword).items():
        kv = key_values(alpha, fn, ciphertext, plain)
        hits = []
        for p in periods:
            for d in range(26):
                slots: dict[int, int] = {}
                if all(
                    slots.setdefault(i % p, (k - d * (i // p)) % 26) == (k - d * (i // p)) % 26 for i, k in kv.items()
                ):
                    hits.append({"period": p, "step": d})
        out[name] = hits
    return out


def digit_key(
    keywords: Iterable[str], ciphertext: str = K4, plain: dict[int, str] | None = None
) -> dict[str, dict[str, Any]]:
    """Gronsfeld / Gromark keys use digits 0-9. On a keyed alphabet every crib shift must then be <= 9.

    Tests both directions (cipher - plain, plain - cipher) for each keyword alphabet.
    """
    plain = plain if plain is not None else crib_letters()
    out: dict[str, dict[str, Any]] = {}
    for kw in keywords:
        alpha = keyed_alphabet(kw)
        for direction, fn in (("c_minus_p", lambda c, p: (c - p) % 26), ("p_minus_c", lambda c, p: (p - c) % 26)):
            vals = list(key_values(alpha, fn, ciphertext, plain).values())
            out[f"{kw}:{direction}"] = {
                "viable": max(vals) <= 9,
                "max_shift": max(vals),
                "digits_ok": sum(v <= 9 for v in vals),
            }
    return out


def _solvable_mod_prime(rows: list[list[int]], rhs: list[int], q: int) -> bool:
    """Is the linear system rows · x = rhs solvable over GF(q)? (Gaussian elimination.)"""
    m = [[v % q for v in r] + [b % q] for r, b in zip(rows, rhs, strict=True)]
    ncols = len(rows[0]) if rows else 0
    piv_row = 0
    for col in range(ncols):
        pr = next((r for r in range(piv_row, len(m)) if m[r][col]), None)
        if pr is None:
            continue
        m[piv_row], m[pr] = m[pr], m[piv_row]
        inv = pow(m[piv_row][col], q - 2, q)
        m[piv_row] = [(v * inv) % q for v in m[piv_row]]
        for r in range(len(m)):
            if r != piv_row and m[r][col]:
                f = m[r][col]
                m[r] = [(a - f * b) % q for a, b in zip(m[r], m[piv_row], strict=True)]
        piv_row += 1
    return all(any(r[:-1]) or r[-1] == 0 for r in m)


def double_periodic_consistency(
    max_period: int = 20,
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
) -> dict[str, list[tuple[int, int]]]:
    """Key = A[i mod p1] + B[i mod p2] (two stacked periodic keys, e.g. PALIMPSEST + ABSCISSA).

    Exhaustive over *every* pair of keys with those lengths, not a keyword list: the 24
    crib key values give 24 linear equations in p1 + p2 unknowns, solvable over Z26 iff
    solvable over GF(2) and GF(13). Returns the (p1, p2) pairs, 1 <= p1 < p2 <= max_period,
    that stay consistent. Pairs with p1 + p2 near 24 have too few equations to mean much.
    """
    plain = plain if plain is not None else crib_letters()
    out: dict[str, list[tuple[int, int]]] = {}
    for name, (alpha, fn) in families(keyword).items():
        kv = key_values(alpha, fn, ciphertext, plain)
        hits = []
        for p1 in range(1, max_period + 1):
            for p2 in range(p1 + 1, max_period + 1):
                rows, rhs = [], []
                for i, k in kv.items():
                    row = [0] * (p1 + p2)
                    row[i % p1] = 1
                    row[p1 + i % p2] = 1
                    rows.append(row)
                    rhs.append(k)
                if _solvable_mod_prime(rows, rhs, 2) and _solvable_mod_prime(rows, rhs, 13):
                    hits.append((p1, p2))
        out[name] = hits
    return out
