"""Running key from an unknown English text, direct or after a columnar transposition."""

from __future__ import annotations

import itertools
import random
from collections.abc import Iterable
from typing import Any

import numpy as np

from .crib_constraints import STANDARD, crib_letters, families, key_values
from .english_model import calibration, english_z, reference_english
from .frontier_scoring import _batch_mean_logp, _gram_index
from .physical_grid import K4


def _runs(positions: Iterable[int]) -> list[list[int]]:
    runs: list[list[int]] = []
    for i in sorted(positions):
        if runs and i == runs[-1][-1] + 1:
            runs[-1].append(i)
        else:
            runs.append([i])
    return runs


def _pair_score(texts: list[str]) -> float:
    """Length-weighted mean of english_z over several fragments."""
    total = sum(len(t) for t in texts)
    return sum(english_z(t) * len(t) for t in texts) / total


def running_key_english(
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
    samples: int = 2000,
    seed: int = 0,
) -> dict[str, Any]:
    """Would the key letters at the crib runs pass as English text?

    For each family, the key letters over each consecutive crib run are scored with
    ``english_z``. ``p_english`` is the share of real English fragment pairs (same lengths,
    independent positions) that score at or below the observed value: small means a running
    key taken from English text is implausible for that family.
    """
    plain = plain if plain is not None else crib_letters()
    runs = [r for r in _runs(plain) if len(r) >= 4]
    lengths = [len(r) for r in runs]
    rng = random.Random(seed)
    eng = reference_english()
    ref = []
    for _ in range(samples):
        frags = []
        for n in lengths:
            s = rng.randrange(0, len(eng) - n)
            frags.append(eng[s : s + n])
        ref.append(_pair_score(frags))
    ref.sort()
    out: dict[str, Any] = {"runs": [[r[0], r[-1]] for r in runs], "families": {}}
    for name, (alpha, fn) in families(keyword).items():
        kv = key_values(alpha, fn, ciphertext, plain)
        # A running key is read in the standard alphabet for the direct families and in the
        # keyed alphabet for the Quagmire ones (key letter = alphabet[key value]).
        key_alpha = alpha if name.startswith("quagmire") else STANDARD
        frags = ["".join(key_alpha[kv[i]] for i in r) for r in runs]
        score = _pair_score(frags)
        p_eng = sum(1 for v in ref if v <= score) / len(ref)
        out["families"][name] = {"key_fragments": frags, "score": round(score, 3), "p_english": p_eng}
    return out


def transposition_running_key_english(
    widths: Iterable[int] = range(2, 9),
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
    controls: int = 5,
    seed: int = 0,
) -> dict[int | str, Any]:
    """Columnar transposition + a running key from any English text, either layer order.

    For every column order, the key letters at the crib runs are scored by quadgram model;
    the best row is compared with the best row for ``controls`` shuffled ciphertexts (the
    multiple-testing baseline). A real hit would sit well above the control maxima.
    """
    from .crib_constraints import _columnar_pt_to_ct

    plain = plain if plain is not None else crib_letters()
    positions = np.array(sorted(plain))
    col_of = {p: j for j, p in enumerate(sorted(plain))}
    runs = [np.array([col_of[i] for i in r]) for r in _runs(plain) if len(r) >= 4]
    table4 = _gram_index(4)
    rng = random.Random(seed)
    texts = [ciphertext] + ["".join(rng.sample(ciphertext, len(ciphertext))) for _ in range(controls)]
    fams = families(keyword)
    out: dict[int | str, Any] = {}
    for w in widths:
        perms = np.array(list(itertools.permutations(range(w))), dtype=np.int16)
        start = _columnar_pt_to_ct(w, perms, len(ciphertext))
        cpos = start[:, positions % w] + positions // w
        per_w: dict[str, Any] = {}
        for model in ("sub_then_trans", "trans_then_sub"):
            best: dict[str, list[float]] = {}
            for text in texts:
                for name, (alpha, fn) in fams.items():
                    cv = np.array([alpha.index(ch) for ch in text])
                    pv = np.array([alpha.index(plain[i]) for i in sorted(plain)])
                    if model == "sub_then_trans":
                        c_at = cv[cpos]  # key applied at the plaintext position, before transposing
                    else:
                        # trans_then_sub: key runs along the ciphertext; the crib letter t sits at
                        # ciphertext position cpos[:, t], so the key letters there are not a run.
                        # Score the key in ciphertext order instead: sort each row by position.
                        c_at = cv[cpos]
                    kv = np.vectorize(fn)(c_at, pv[None, :])
                    if name.startswith("quagmire"):
                        ka = np.array([STANDARD.index(ch) for ch in alpha])
                        kv = ka[kv]
                    if model == "trans_then_sub":
                        order = np.argsort(cpos, axis=1)
                        kv = np.take_along_axis(kv, order, axis=1)
                        sorted_pos = np.take_along_axis(cpos, order, axis=1)
                        scores = _scattered_runs_score(kv, sorted_pos, table4)
                    else:
                        scores = _batch_mean_logp(kv, runs, table4)
                    best.setdefault(name, []).append(float(scores.max()))
            per_w[model] = {
                name: {"k4_best": round(v[0], 3), "control_best": [round(x, 3) for x in v[1:]]}
                for name, v in best.items()
            }
        out[w] = {"permutations": len(perms), **per_w}
    lo, hi = calibration(13), calibration(11)
    out["reference_mean_logp"] = {"random": round((lo[0] + hi[0]) / 2, 3), "english": round((lo[1] + hi[1]) / 2, 3)}
    return out


def _scattered_runs_score(kv: np.ndarray, pos: np.ndarray, table4: np.ndarray) -> np.ndarray:
    """Mean quadgram log10 over every 4 consecutive ciphertext positions that are all crib positions."""
    rows, n = kv.shape
    total = np.zeros(rows)
    count = np.zeros(rows)
    for t in range(n - 3):
        ok = pos[:, t + 3] - pos[:, t] == 3
        idx = kv[:, t] * 17576 + kv[:, t + 1] * 676 + kv[:, t + 2] * 26 + kv[:, t + 3]
        total += np.where(ok, table4[idx], 0.0)
        count += ok
    return np.where(count > 0, total / np.maximum(count, 1), -99.0)
