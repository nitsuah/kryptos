"""Columnar and geometric transpositions composed with a periodic key, exact or with tolerated errors."""

from __future__ import annotations

import itertools
import logging
import random
from collections.abc import Iterable
from typing import Any

import numpy as np

from .crib_core import crib_letters, families
from .physical_grid import K4

# Same logger as before the split, so log configuration by name keeps working.
logger = logging.getLogger("kryptos.k4.crib_constraints")


def _columnar_pt_to_ct(width: int, perms: np.ndarray, n: int) -> np.ndarray:
    """For a columnar transposition (write rows of ``width``, read columns in ``perm`` order),
    return start-of-column offsets, shape (len(perms), width). Plaintext position j = r*width + c
    lands at ciphertext position start[c] + r. Column lengths match
    ``transposition_analysis.apply_columnar_permutation_encrypt``.
    """
    col_len = np.array([(n - c + width - 1) // width for c in range(width)])
    count = len(perms)
    rank = np.empty_like(perms)
    rank[np.arange(count)[:, None], perms] = np.arange(width, dtype=perms.dtype)
    lens_in_order = col_len[perms]
    starts_by_rank = np.concatenate(
        [np.zeros((count, 1), dtype=np.int64), np.cumsum(lens_in_order, axis=1)[:, :-1]], axis=1
    )
    return np.take_along_axis(starts_by_rank, rank.astype(np.int64), axis=1)


def _period_survivors(key: np.ndarray, slots: np.ndarray) -> np.ndarray:
    """Rows where equal slots always carry equal key values."""
    ks = np.sort(slots * 26 + key, axis=1)
    ss = np.sort(slots, axis=1)
    return (np.diff(ks, axis=1) != 0).sum(1) == (np.diff(ss, axis=1) != 0).sum(1)


def _min_violations(key: np.ndarray, slots: np.ndarray, period: int, chunk: int = 20_000) -> np.ndarray:
    """Per row: the fewest crib letters to discard so that equal slots carry equal key values.

    0 means the row is exactly consistent; 1 means it is consistent if one crib letter
    is wrong (a deliberate error, a masking step, a misread plate).
    """
    rows_total, n = key.shape
    out = np.empty(rows_total, dtype=np.int16)
    width = period * 26
    for start in range(0, rows_total, chunk):
        k = np.asarray(key[start : start + chunk], dtype=np.int64)
        sl = np.asarray(slots[start : start + chunk], dtype=np.int64)
        rows = k.shape[0]
        idx = (np.arange(rows)[:, None] * width + sl * 26 + k).ravel()
        counts = np.bincount(idx, minlength=rows * width).reshape(rows, period, 26)
        out[start : start + rows] = n - counts.max(axis=2).sum(axis=1)
    return out


def _scan_mappings(
    cpos: np.ndarray,
    labels: list[Any],
    ciphertext: str,
    plain: dict[int, str],
    periods: Iterable[int],
    keyword: str,
    max_examples: int,
    tolerance: int = 0,
) -> dict[str, Any]:
    """cpos[row, t] = ciphertext position holding crib letter t under mapping ``row``.

    With ``tolerance`` > 0, each period also reports ``min_violations`` (best row) and
    ``within_tolerance`` (rows needing at most ``tolerance`` discarded crib letters).
    """
    positions = np.array(sorted(plain))
    letters = [plain[i] for i in sorted(plain)]
    result: dict[str, Any] = {}
    for model in ("sub_then_trans", "trans_then_sub"):
        per_family: dict[str, Any] = {}
        for name, (alpha, fn) in families(keyword).items():
            cvals = np.array([alpha.index(ch) for ch in ciphertext])[cpos]
            pvals = np.array([alpha.index(ch) for ch in letters])
            kv = np.vectorize(fn)(cvals, pvals) if cvals.size else cvals
            per_period = {}
            for p in periods:
                # sub_then_trans: key applied at plaintext position; trans_then_sub: at ciphertext position.
                slots = np.broadcast_to(positions % p, cpos.shape) if model == "sub_then_trans" else cpos % p
                ok = _period_survivors(kv, slots)
                equalities = int(len(positions) - len(np.unique(positions % p))) if model == "sub_then_trans" else None
                per_period[p] = {
                    "survivors": int(ok.sum()),
                    "examples": [labels[i] for i in np.flatnonzero(ok)[:max_examples]],
                    "equality_constraints": equalities,
                }
                if tolerance:
                    viol = _min_violations(kv, slots, p)
                    per_period[p]["min_violations"] = int(viol.min())
                    per_period[p]["within_tolerance"] = int((viol <= tolerance).sum())
            per_family[name] = per_period
        result[model] = per_family
    return result


def columnar_period_scan(
    widths: Iterable[int] = range(2, 9),
    periods: Iterable[int] = range(1, 27),
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
    max_examples: int = 5,
    tolerance: int = 0,
) -> dict[int, Any]:
    """Every column order of every width, both layer orders, every period, every family."""
    plain = plain if plain is not None else crib_letters()
    positions = np.array(sorted(plain))
    periods = list(periods)
    out: dict[int, Any] = {}
    for w in widths:
        perms = np.array(list(itertools.permutations(range(w))), dtype=np.int16)
        start = _columnar_pt_to_ct(w, perms, len(ciphertext))
        cpos = start[:, positions % w] + positions // w
        labels = [list(map(int, p)) for p in perms] if len(perms) <= 50_000 else _LazyLabels(perms)
        out[w] = {
            "permutations": len(perms),
            **_scan_mappings(cpos, labels, ciphertext, plain, periods, keyword, max_examples, tolerance),
        }
        logger.info("columnar width %d: %d permutations scanned", w, len(perms))
    return out


class _LazyLabels:
    def __init__(self, perms: np.ndarray):
        """Wrap a large permutation array; labels are built on demand."""
        self._perms = perms

    def __getitem__(self, i: int) -> list[int]:
        """Column order ``i`` as a plain list of ints."""
        return list(map(int, self._perms[i]))


def geometry_period_scan(
    periods: Iterable[int] = range(1, 27),
    keyword: str = "KRYPTOS",
    max_examples: int = 5,
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    tolerance: int = 0,
) -> dict[str, Any]:
    """The phase 6-7 24-column geometric permutations (trailing/leading remainder, all 24 rotations)."""
    from . import reflection
    from .geometry_combined_sweep import DEFAULT_ORDER_NAMES, composed_flat_indices

    plain = plain if plain is not None else crib_letters()
    positions = sorted(plain)
    rows, labels = [], []
    for order in DEFAULT_ORDER_NAMES:
        for refl in [*reflection.SHAPE_PRESERVING, *reflection.SHAPE_CHANGING]:
            for offset in range(24):
                for mode in ("trailing", "leading"):
                    flat = composed_flat_indices(order, refl, offset, mode)
                    if len(flat) != len(ciphertext):
                        continue
                    # apply_inverse puts ciphertext[i] at pre-transposition position flat[i].
                    inv = {src: i for i, src in enumerate(flat)}
                    rows.append([inv[j] for j in positions])
                    labels.append({"order": order, "reflection": refl, "offset": offset, "remainder": mode})
    cpos = np.array(rows, dtype=np.int64)
    return {
        "mappings": len(rows),
        **_scan_mappings(cpos, labels, ciphertext, plain, list(periods), keyword, max_examples, tolerance),
    }


def tolerance_study(
    widths: Iterable[int] = range(2, 9),
    periods: Iterable[int] = range(1, 23),
    tolerance: int = 2,
    controls: int = 3,
    seed: int = 0,
    include_geometry: bool = True,
) -> dict[str, Any]:
    """Allow up to ``tolerance`` wrong crib letters and compare K4 with shuffled-ciphertext controls.

    Sanborn has used deliberate errors before (IQLUSION, DESPARATLY, the K2 "X"). An exact
    check would reject the true method if one crib letter were affected, so this reports
    how many (transposition, period, family) rows get within ``tolerance`` errors, for K4
    and for ``controls`` random reshuffles of K4's own letters. K4 well above its controls
    would be a signal; within their range is chance.

    2026-09-28 run (widths 2-9, periods 1-22, tolerance 2, 4 controls): columnar 368 rows vs
    controls 249-365; geometric 325 vs 250-430. Rerun with 15 controls: columnar 368 vs 206-563
    (6 of 15 at or above), geometric 325 vs 250-449 (12 of 15). Nothing below period 16 came within 2 errors.
    """
    periods = list(periods)
    widths = list(widths)

    def count(ct: str) -> dict[str, int]:
        out = {"columnar": 0, "geometry": 0}
        for r in columnar_period_scan(widths=widths, periods=periods, ciphertext=ct, tolerance=tolerance).values():
            for model in ("sub_then_trans", "trans_then_sub"):
                out["columnar"] += sum(v["within_tolerance"] for per in r[model].values() for v in per.values())
        if include_geometry:
            g = geometry_period_scan(periods=periods, ciphertext=ct, tolerance=tolerance)
            for model in ("sub_then_trans", "trans_then_sub"):
                out["geometry"] += sum(v["within_tolerance"] for per in g[model].values() for v in per.values())
        return out

    real = count(K4)
    ctl = []
    for i in range(controls):
        letters = list(K4)
        random.Random(seed + i).shuffle(letters)
        ctl.append(count("".join(letters)))
    return {
        "tolerance": tolerance,
        "widths": widths,
        "periods": [periods[0], periods[-1]],
        "k4": real,
        "controls": ctl,
        "above_all_controls": {k: real[k] > max(c[k] for c in ctl) for k in real},
    }
