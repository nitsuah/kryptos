"""Bounded scans for the frontier items that were still unscoped (#332).

- ``myszkowski_scan``: every Myszkowski column pattern with at least one tie (patterns
  without ties are plain columnar, covered elsewhere), composed with a periodic key.
- ``named_running_key_scan``: named texts as a running key after a geometric or columnar
  transposition. Sources include two *declared* per-letter Weltzeituhr traversals of the
  2017 transcription (city initials, and the number of cities on each face).
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from typing import Any

import numpy as np

from .crib_constraints import _columnar_pt_to_ct, _min_violations, _scan_mappings, crib_letters, families
from .physical_grid import K4


def tied_patterns(width: int) -> Iterator[tuple[int, ...]]:
    """Every dense column-rank pattern of ``width`` columns in which two or more columns tie."""

    def grow(prefix: tuple[int, ...], ranks: int) -> Iterator[tuple[int, ...]]:
        if len(prefix) == width:
            if ranks < width:
                yield prefix
            return
        for r in range(ranks):
            yield from grow((*prefix, r), ranks)
        for r in range(ranks + 1):
            yield from grow((*(x + (x >= r) for x in prefix), r), ranks + 1)

    yield from grow((), 0)


def myszkowski_positions(patterns: np.ndarray, positions: np.ndarray, n: int) -> np.ndarray:
    """cpos[pattern, t] = ciphertext index of plaintext position ``positions[t]``."""
    width = patterns.shape[1]
    col_len = np.array([(n - c + width - 1) // width for c in range(width)])
    out = np.empty((len(patterns), len(positions)), dtype=np.int64)
    for t, j in enumerate(positions):
        r, c = divmod(int(j), width)
        same = patterns == patterns[:, [c]]
        out[:, t] = (
            (patterns < patterns[:, [c]]) @ col_len  # whole groups read earlier
            + same @ np.minimum(col_len, r)  # earlier rows of this group
            + (same[:, :c] & (col_len[:c] > r)).sum(axis=1)  # this row, columns to the left
        )
    return out


def myszkowski_scan(
    widths: Iterable[int] = range(3, 9),
    periods: Iterable[int] = range(1, 23),
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
) -> dict[int, Any]:
    """Both layer orders, five families, every period, every tied column pattern."""
    plain = plain if plain is not None else crib_letters()
    positions = np.array(sorted(plain))
    out: dict[int, Any] = {}
    for w in widths:
        patterns = np.array(list(tied_patterns(w)), dtype=np.int8)
        cpos = myszkowski_positions(patterns, positions, len(ciphertext))
        labels = [tuple(map(int, p)) for p in patterns]
        out[w] = {
            "patterns": len(patterns),
            **_scan_mappings(cpos, labels, ciphertext, plain, list(periods), keyword, 5),
        }
    return out


def geometry_positions(positions: np.ndarray, n: int = len(K4)) -> np.ndarray:
    """The phase 6-7 24-column geometric permutations as a position table."""
    from . import reflection
    from .geometry_combined_sweep import DEFAULT_ORDER_NAMES, composed_flat_indices

    rows = []
    for order in DEFAULT_ORDER_NAMES:
        for refl in [*reflection.SHAPE_PRESERVING, *reflection.SHAPE_CHANGING]:
            for offset in range(24):
                for mode in ("trailing", "leading"):
                    flat = composed_flat_indices(order, refl, offset, mode)
                    if len(flat) == n:
                        inverse = {src: i for i, src in enumerate(flat)}
                        rows.append([inverse[int(j)] for j in positions])
    return np.array(rows, dtype=np.int64)


def columnar_positions(width: int, positions: np.ndarray, n: int = len(K4)) -> np.ndarray:
    """Every column order of ``width`` as a position table."""
    import itertools

    perms = np.array(list(itertools.permutations(range(width))), dtype=np.int16)
    start = _columnar_pt_to_ct(width, perms, n)
    return start[:, positions % width] + positions // width


def named_sources() -> dict[str, str]:
    """The named running-key texts, forward and reversed."""
    from kryptos.paths import get_repo_root

    from .cyrillic_projector import CYRILLIC_PROJECTOR_KEYWORDS
    from .k0_morse_keywords import K0_MORSE_KEYWORDS
    from .world_clock_faces_2017 import WORLD_CLOCK_FACES_2017

    config = json.loads((get_repo_root() / "config" / "config.json").read_text(encoding="utf-8"))
    faces = [(face["top"] or ()) + (face["bottom"] or ()) for face in WORLD_CLOCK_FACES_2017.values()]
    initials = "".join(city[0] for face in faces for city in face)
    counts = "".join(chr(ord("A") + len(face)) for face in faces)
    base = {
        "K1_ciphertext": config["ciphertexts"]["K1"],
        "K2_ciphertext": config["ciphertexts"]["K2"],
        "K3_ciphertext": config["ciphertexts"]["K3"],
        "k0_morse_words": "".join(K0_MORSE_KEYWORDS),
        "cyrillic_projector_keywords": "".join(CYRILLIC_PROJECTOR_KEYWORDS),
        # The clock is a ring, so a traversal may start anywhere and wrap.
        "weltzeituhr_2017_initials": initials * 2,
        "weltzeituhr_2017_face_counts": counts * (len(K4) // len(counts) + 2),
    }
    clean = {k: "".join(c for c in v.upper() if "A" <= c <= "Z") for k, v in base.items()}
    return {**clean, **{f"{k}_reversed": v[::-1] for k, v in clean.items()}}


def named_running_key_scan(
    corpus: dict[str, str],
    cpos: np.ndarray,
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
    seed: int = 0,
) -> dict[str, Any]:
    """Best number of the crib key values any source, alignment, offset and mapping reproduces.

    ``control`` is the same scan over a seeded shuffle of each source. An exact key
    scores ``len(plain)``.
    """
    plain = plain if plain is not None else crib_letters()
    positions = np.array(sorted(plain))
    rng = np.random.default_rng(seed)
    best = {"sub_then_trans": 0, "trans_then_sub": 0}
    control = dict(best)
    for alpha, fn in families(keyword).values():
        cipher = np.array([alpha.index(ch) for ch in ciphertext])
        plain_idx = np.array([alpha.index(plain[i]) for i in positions])
        kv = np.vectorize(fn)(cipher[cpos], plain_idx[None, :])
        for text in corpus.values():
            source = np.array([alpha.index(ch) for ch in text])
            shuffled = rng.permutation(source)
            for model in best:
                base = positions[None, :] if model == "sub_then_trans" else cpos
                for start in range(-int(base.min()), len(source) - int(base.max())):
                    for target, values in ((best, source), (control, shuffled)):
                        diff = (kv - values[start + base]) % 26
                        matched = len(positions) - int(_min_violations(diff, np.zeros_like(diff), 1).min())
                        target[model] = max(target[model], matched)
    return {"mappings": len(cpos), "best": best, "control": control}
