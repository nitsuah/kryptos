"""Dial keys (clock face, compass, 24-hour ring) that advance a fixed step per letter."""

from __future__ import annotations

import numpy as np

from .crib_constraints import crib_letters, families, key_values
from .physical_grid import K4

DIALS: dict[str, int] = {
    "12-hour face": 12,
    "24-hour ring (Weltzeituhr)": 24,
    "minutes / seconds": 60,
    "compass degrees": 360,
    "12-hour face in minutes": 720,
    "24-hour ring in minutes": 1440,
}


def dial_key_scan(
    dials: dict[str, int] | None = None,
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
) -> dict[str, dict[str, list[dict[str, int | str]]]]:
    """Key read from a dial that advances ``step`` positions per letter from ``start``.

    Reading at letter i: r = (start + step * i) mod N. Two rules turn a reading into a key value:
    ``scaled`` = floor(r * 26 / N) + b and ``mod26`` = r + b (mod 26), with any offset b.
    Exhaustive over every start, step and offset for each dial size N.
    """
    dials = dials if dials is not None else DIALS
    plain = plain if plain is not None else crib_letters()
    pos = np.array(sorted(plain), dtype=np.int64)
    out: dict[str, dict[str, list[dict[str, int | str]]]] = {}
    for name, (alpha, fn) in families(keyword).items():
        kv = np.array([v for _, v in sorted(key_values(alpha, fn, ciphertext, plain).items())], dtype=np.int64)
        hits: dict[str, list[dict[str, int | str]]] = {}
        for label, n in dials.items():
            found: list[dict[str, int | str]] = []
            steps = np.arange(n, dtype=np.int64)
            for start in range(n):
                r = (start + steps[:, None] * pos[None, :]) % n  # (steps, cribs)
                for rule in ("scaled", "mod26"):
                    v = (r * 26) // n if rule == "scaled" else r % 26
                    diff = (kv[None, :] - v) % 26
                    ok = np.all(diff == diff[:, :1], axis=1)
                    for s in np.flatnonzero(ok)[:5]:
                        found.append({"start": start, "step": int(s), "rule": rule, "offset": int(diff[s, 0])})
            hits[label] = found
        out[name] = hits
    return out
