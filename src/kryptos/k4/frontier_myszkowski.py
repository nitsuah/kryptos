"""Myszkowski transposition frontier for K4 crib constraints."""

from __future__ import annotations

from .crib_constraints import crib_letters, families
from .myszkowski import keyword_to_myszkowski_groups
from .physical_grid import K4


def myszkowski_read_order(n: int, keyword: str) -> list[int]:
    """Plaintext index read at each ciphertext position for Myszkowski transposition."""
    groups = keyword_to_myszkowski_groups(keyword)
    w = len(groups)
    if w == 0:
        return list(range(n))
    return sorted(range(n), key=lambda i: (groups[i % w], i // w, i % w))


def myszkowski_period_scan(
    transposition_keyword: str,
    periods: range = range(1, 23),
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    alphabet_keyword: str = "KRYPTOS",
) -> dict:
    """Scan periods against K4 cribs for Myszkowski transposition in both layer orders."""
    plain = plain if plain is not None else crib_letters()
    ct_pos = {i: j for j, i in enumerate(myszkowski_read_order(len(ciphertext), transposition_keyword))}

    results: dict = {"sub_then_trans": {}, "trans_then_sub": {}}

    for model in ("sub_then_trans", "trans_then_sub"):
        for name, (alpha, fn) in families(alphabet_keyword).items():
            results[model][name] = {}
            for p in periods:
                slots: dict[int, int] = {}
                consistent = True
                for i, letter in plain.items():
                    j = ct_pos[i]
                    k = fn(alpha.index(ciphertext[j]), alpha.index(letter))
                    slot = i % p if model == "sub_then_trans" else j % p
                    if slot in slots:
                        if slots[slot] != k:
                            consistent = False
                            break
                    else:
                        slots[slot] = k

                if consistent:
                    results[model][name][p] = {"consistent": True, "key": slots}
                else:
                    results[model][name][p] = {"consistent": False, "key": None}

    survivors = sum(
        1 for model in results.values() for fam in model.values() for res in fam.values() if res["consistent"]
    )

    return {
        "keyword": transposition_keyword,
        "width": len(keyword_to_myszkowski_groups(transposition_keyword)),
        "periods": list(periods),
        "survivors": survivors,
        "truncated": False,
        "status": "complete",
        "results": results,
    }
