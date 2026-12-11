"""Running key taken from a corpus of sculpture-related texts."""

from __future__ import annotations

import json
import random
from typing import Any

from .crib_core import crib_letters, families, key_values, keyed_alphabet
from .physical_grid import K4


def _best_alignment(text: str, kv: dict[int, int], alpha: str, lo: int, hi: int, allow_offset: bool) -> dict[str, Any]:
    """Best-scoring alignment of ``text`` against the crib key values (optionally with a free constant offset)."""
    best: dict[str, Any] = {"matches": -1}
    for start in range(-lo, len(text) - hi):
        src_vals = [(alpha.index(text[start + i]), k) for i, k in kv.items()]
        if allow_offset:
            counts = [0] * 26
            for sv, k in src_vals:
                counts[(k - sv) % 26] += 1
            b = max(range(26), key=counts.__getitem__)
            m = counts[b]
        else:
            b, m = 0, sum(1 for sv, k in src_vals if sv == k)
        if m > best["matches"]:
            best = {"matches": m, "start": start, "offset": b}
    return best


def running_key_scan(
    corpus: dict[str, str],
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    keyword: str = "KRYPTOS",
    allow_offset: bool = True,
    control_seed: int | None = 0,
) -> dict[str, Any]:
    """key_i = alphabet.index(text[start + i]) (+ b). Reports the best alignment per source and family.

    ``start`` ranges over every alignment that covers all crib positions. An
    exact match needs all 24 crib values. With a free offset ``b``, the best of
    a few hundred alignments of *random* text typically agrees on 7-8, so each
    source also gets ``control_matches``: the same scan over a seeded shuffle
    of its own letters. A real key would sit far above its control.
    """
    plain = plain if plain is not None else crib_letters()
    positions = sorted(plain)
    lo, hi = positions[0], positions[-1]
    out: dict[str, Any] = {}
    for name, (alpha, fn) in families(keyword).items():
        kv = key_values(alpha, fn, ciphertext, plain)
        per_source = {}
        for src_name, raw in corpus.items():
            text = "".join(c for c in raw.upper() if c.isalpha())
            best = _best_alignment(text, kv, alpha, lo, hi, allow_offset)
            best["exact"] = best["matches"] == len(kv)
            best["alignments"] = max(0, len(text) - hi + lo)
            if control_seed is not None:
                shuffled = list(text)
                random.Random(control_seed).shuffle(shuffled)
                best["control_matches"] = _best_alignment("".join(shuffled), kv, alpha, lo, hi, allow_offset)["matches"]
            per_source[src_name] = best
        out[name] = per_source
    return out


def sculpture_corpus() -> dict[str, str]:
    """Texts physically on, or directly tied to, the sculpture. Each is also included reversed."""
    from kryptos.paths import get_repo_root

    from .k0_morse_keywords import K0_MORSE_KEYWORDS
    from .running_key import K3_PLAINTEXT_FULL
    from .vigenere_stress_tests import K1_PLAINTEXT, K2_PLAINTEXT
    from .world_clock_cities import CONFIRMED_CITIES

    cfg = json.loads((get_repo_root() / "config" / "config.json").read_text(encoding="utf-8"))
    cts = {k: "".join(c for c in v.upper() if c.isalpha()) for k, v in cfg["ciphertexts"].items()}
    base = {
        "K1_plaintext": K1_PLAINTEXT,
        "K2_plaintext": K2_PLAINTEXT,
        "K3_plaintext": K3_PLAINTEXT_FULL,
        "K1_K3_plaintext": K1_PLAINTEXT + K2_PLAINTEXT + K3_PLAINTEXT_FULL,
        "K1_ciphertext": cts["K1"],
        "K2_ciphertext": cts["K2"],
        "K3_ciphertext": cts["K3"],
        "K1_K4_ciphertext": cts["K1"] + cts["K2"] + cts["K3"] + cts["K4"],
        "kryptos_tableau_rows": "".join(
            keyed_alphabet("KRYPTOS")[i:] + keyed_alphabet("KRYPTOS")[:i] for i in range(26)
        ),
        "k0_morse_words": "".join(K0_MORSE_KEYWORDS),
        "world_clock_cities": "".join(CONFIRMED_CITIES),
    }
    corpus = dict(base)
    corpus.update({f"{k}_reversed": v[::-1] for k, v in base.items()})
    return corpus
