"""Wide columnar transpositions + periodic key, searched exactly by backtracking."""

from __future__ import annotations

import itertools
from collections.abc import Iterable
from typing import Any

from .crib_constraints import crib_letters, families
from .english_model import english_z, reference_english
from .frontier_scoring import _noncrib_text
from .physical_grid import K4


def _columnar_backtrack(
    width: int,
    period: int,
    model: str,
    alpha: str,
    fn: Any,
    ciphertext: str,
    plain: dict[int, str],
    max_solutions: int,
) -> tuple[list[list[int]], int, bool]:
    """Column orders consistent with a periodic key, found by depth-first search.

    Columns are placed in reading order; placing a column fixes the ciphertext position of
    every crib letter in it, so its key value and key slot are known and checked at once.
    Returns (orders, nodes visited, truncated).
    """
    n = len(ciphertext)
    col_len = [(n - c + width - 1) // width for c in range(width)]
    cribs_in = [
        [(j // width, j, alpha.index(p)) for j, p in sorted(plain.items()) if j % width == c] for c in range(width)
    ]
    cidx = [alpha.index(ch) for ch in ciphertext]
    slots: dict[int, int] = {}
    used = [False] * width
    order: list[int] = []
    found: list[list[int]] = []
    nodes = 0
    sub_first = model == "sub_then_trans"

    def rec(offset: int) -> bool:
        nonlocal nodes
        nodes += 1
        if len(order) == width:
            found.append(list(order))
            return len(found) >= max_solutions
        for c in range(width):
            if used[c]:
                continue
            added = []
            ok = True
            for r, j, pv in cribs_in[c]:
                cp = offset + r
                k = fn(cidx[cp], pv)
                s = j % period if sub_first else cp % period
                have = slots.get(s)
                if have is None:
                    slots[s] = k
                    added.append(s)
                elif have != k:
                    ok = False
                    break
            if ok:
                used[c] = True
                order.append(c)
                if rec(offset + col_len[c]):
                    return True
                used[c] = False
                order.pop()
            for s in added:
                del slots[s]
        return False

    truncated = rec(0)
    return found, nodes, truncated


def _best_columnar_decrypt_z(
    order: list[int],
    width: int,
    period: int,
    model: str,
    alpha: str,
    fn: Any,
    ciphertext: str,
    plain: dict[int, str],
    max_missing: int = 2,
) -> float | None:
    """Best ``english_z`` over every full key consistent with a surviving column order.

    Key slots the cribs don't reach (at most ``max_missing``) are enumerated over all 26
    values each. Works for both layer orders. None if too many slots are free, or if the
    non-crib text is too short or too long for ``english_z``.
    """
    n = len(ciphertext)
    col_len = [(n - c + width - 1) // width for c in range(width)]
    start, off = {}, 0
    for c in order:
        start[c], off = off, off + col_len[c]
    pos = [start[i % width] + i // width for i in range(n)]  # plaintext i -> ciphertext position
    key: dict[int, int] = {}
    for i, ch in plain.items():
        slot = i % period if model == "sub_then_trans" else pos[i] % period
        key[slot] = fn(alpha.index(ciphertext[pos[i]]), alpha.index(ch))
    missing = [s for s in range(period) if s not in key]
    if len(missing) > max_missing:
        return None
    noncrib_len = sum(i not in plain for i in range(n))
    if noncrib_len < 4 or noncrib_len >= len(reference_english()):
        return None  # outside the range english_z is calibrated for
    inverse = {(cv, fn(cv, pv)): pv for cv in range(26) for pv in range(26)}
    cvals = [alpha.index(ch) for ch in ciphertext]
    best = -9.0
    for fill in itertools.product(range(26), repeat=len(missing)):
        full = dict(key)
        full.update(zip(missing, fill, strict=True))
        text = "".join(
            alpha[inverse[(cvals[pos[i]], full[i % period if model == "sub_then_trans" else pos[i] % period])]]
            for i in range(n)
        )
        best = max(best, english_z(_noncrib_text(text, plain)))
    return best


def wide_columnar_scan(
    widths: Iterable[int] = range(10, 13),
    periods: Iterable[int] = range(1, 23),
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
    max_solutions: int = 20_000,
) -> dict[int, Any]:
    """Columnar widths beyond brute force (10! and up) + periodic key, either order, exactly.

    Depth-first search over column orders with crib-key pruning; gives the same survivors as
    ``crib_constraints.columnar_period_scan`` where both run. Survivors are decrypted under every
    full key consistent with the cribs (up to two unreached key slots enumerated) and scored with
    ``english_z``: a real solution reads as English (about 1), chance survivors as noise.
    """
    plain = plain if plain is not None else crib_letters()
    out: dict[int, Any] = {}
    for w in widths:
        per_model: dict[str, Any] = {}
        for model in ("sub_then_trans", "trans_then_sub"):
            per_family: dict[str, Any] = {}
            for name, (alpha, fn) in families(keyword).items():
                per_period = {}
                for p in periods:
                    orders, nodes, truncated = _columnar_backtrack(
                        w, p, model, alpha, fn, ciphertext, plain, max_solutions
                    )
                    entry: dict[str, Any] = {"survivors": len(orders), "nodes": nodes, "truncated": truncated}
                    if orders:
                        scores = [
                            z
                            for z in (
                                _best_columnar_decrypt_z(o, w, p, model, alpha, fn, ciphertext, plain)
                                for o in orders[:500]
                            )
                            if z is not None
                        ]
                        if scores:
                            entry["best_english_z"] = round(max(scores), 3)
                            entry["decrypted"] = len(scores)
                    if orders:
                        entry["examples"] = orders[:3]
                    per_period[p] = entry
                per_family[name] = per_period
            per_model[model] = per_family
        out[w] = per_model
    return out
