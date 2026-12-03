"""Linear-recurrence keys: which recurrence orders stay consistent with the cribs."""

from __future__ import annotations

from .crib_constraints import _solvable_mod_prime, crib_letters, families, key_values
from .physical_grid import K4


def recurrence_key(
    max_order: int = 7,
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
) -> dict[str, list[dict[str, int]]]:
    """K[i] = c1*K[i-1] + ... + cn*K[i-n] + d (mod 26), any coefficients, any primer.

    Every window of n+1 consecutive crib positions gives one linear equation in the n+1
    unknowns (c1..cn, d). K4's two crib runs (13 and 11 letters) give 24 - 2n equations, so
    orders up to 7 are overdetermined. Solvable over Z26 iff solvable over GF(2) and GF(13).
    Returns the (order, equations) pairs that stay consistent.
    """
    plain = plain if plain is not None else crib_letters()
    out: dict[str, list[dict[str, int]]] = {}
    for name, (alpha, fn) in families(keyword).items():
        kv = key_values(alpha, fn, ciphertext, plain)
        hits = []
        for n in range(1, max_order + 1):
            rows, rhs = [], []
            for i in kv:
                if all(i - j in kv for j in range(1, n + 1)):
                    rows.append([kv[i - j] for j in range(1, n + 1)] + [1])
                    rhs.append(kv[i])
            if len(rows) <= n + 1:
                continue
            if _solvable_mod_prime(rows, rhs, 2) and _solvable_mod_prime(rows, rhs, 13):
                hits.append({"order": n, "equations": len(rows)})
        out[name] = hits
    return out


def recurrence_testable_orders(plain: dict[int, str] | None = None, max_order: int = 12) -> list[int]:
    """Orders with more equations than unknowns for these crib positions."""
    plain = plain if plain is not None else crib_letters()
    pos = set(plain)
    return [
        n for n in range(1, max_order + 1) if sum(1 for i in pos if all(i - j in pos for j in range(1, n + 1))) > n + 1
    ]
