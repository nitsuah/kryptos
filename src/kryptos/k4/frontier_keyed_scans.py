"""Periodic-key scans over bearing routes, and long keys spelled from the Kryptos vocabulary."""

from __future__ import annotations

import itertools
from collections.abc import Iterable
from typing import Any

import numpy as np

from .crib_constraints import _scan_mappings, crib_letters, families, key_values
from .frontier_bearing import bearing_route_mappings
from .physical_grid import K4


def bearing_route_scan(
    widths: Iterable[int] = range(4, 25),
    periods: Iterable[int] = range(1, 23),
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
    step_deg: float = 1.0,
) -> dict[str, Any]:
    """Bearing routes composed with a periodic key, either layer order.

    ``perm[i]`` is the ciphertext position that holds plaintext letter i.
    """
    plain = plain if plain is not None else crib_letters()
    maps, labels = bearing_route_mappings(len(ciphertext), widths, step_deg)
    positions = sorted(plain)
    cpos = np.array([[m[i] for i in positions] for m in maps], dtype=np.int64)
    return {"mappings": len(maps), **_scan_mappings(cpos, labels, ciphertext, plain, list(periods), keyword, 5)}


def vocabulary_phrase_keys(
    words: Iterable[str] | None = None,
    max_words: int = 3,
    min_len: int = 27,
    max_len: int = 60,
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
) -> dict[str, Any]:
    """Keys longer than the cribs can pin down, spelled by chaining 2-3 Kryptos words.

    A key like PALIMPSESTABSCISSAKRYPTOS repeated with period len(phrase) is fully known, so
    every crib letter checks it directly, at every starting offset. Covers ordered phrases
    of up to ``max_words`` words from ``crib_constraints.KRYPTOS_VOCABULARY`` whose length
    is in [min_len, max_len]. Returns the number of phrases tested and any that fit.
    """
    from .crib_constraints import KRYPTOS_VOCABULARY

    words = sorted({w.upper() for w in (words or KRYPTOS_VOCABULARY)})
    plain = plain if plain is not None else crib_letters()
    fams = {name: (alpha, key_values(alpha, fn, ciphertext, plain)) for name, (alpha, fn) in families(keyword).items()}
    tested, hits = 0, []
    for k in range(2, max_words + 1):
        for combo in itertools.product(words, repeat=k):
            phrase = "".join(combo)
            if not min_len <= len(phrase) <= max_len:
                continue
            tested += 1
            n = len(phrase)
            for name, (alpha, kv) in fams.items():
                kvals = [alpha.index(ch) for ch in phrase]
                for off in range(n):
                    if all(kvals[(i + off) % n] == v for i, v in kv.items()):
                        hits.append({"phrase": phrase, "family": name, "offset": off})
    return {"phrases_tested": tested, "hits": hits}
