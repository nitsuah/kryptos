"""Dictionary-scale keyed alphabets (Quagmire I-IV) with a periodic key."""

from __future__ import annotations

import logging
from collections.abc import Iterable
from typing import Any

import numpy as np

from .crib_core import STANDARD, crib_letters, keyed_alphabet
from .crib_transposition import _period_survivors
from .physical_grid import K4

# Same logger as before the split, so log configuration by name keeps working.
logger = logging.getLogger("kryptos.k4.crib_constraints")


def dictionary_source() -> tuple[str, list[str]]:
    """(source name, words): the MIT ``english-words`` package (web2 + GCIDE, ~260k usable words)
    if installed, otherwise the small built-in scoring list, with a logged warning."""
    try:
        from english_words import get_english_words_set

        words = get_english_words_set(["web2", "gcide"], alpha=True, lower=False)
        source = "english-words:web2+gcide"
    except ImportError:
        from .scoring import WORDLIST

        logger.warning(
            "english-words not installed; dictionary scan falls back to the %d-word scoring list", len(WORDLIST)
        )
        words = set(WORDLIST)
        source = "kryptos.k4.scoring.WORDLIST (fallback)"
    return source, sorted({w.upper() for w in words if len(w) >= 3 and w.isalpha()})


def dictionary_words(min_len: int = 3) -> list[str]:
    """English words for keyword tests (see :func:`dictionary_source`)."""
    return [w for w in dictionary_source()[1] if len(w) >= min_len]


def keyword_alphabet_scan(
    words: Iterable[str],
    periods: Iterable[int] = range(1, 27),
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    max_examples: int = 10,
) -> dict[str, Any]:
    """Periodic Quagmire I/II/III with *every* word as the alphabet keyword (direct, no transposition).

    - Quagmire I:   plain alphabet keyed, cipher alphabet standard.
    - Quagmire II:  plain standard, cipher keyed.
    - Quagmire III: both keyed with the same keyword (K1/K2's construction).

    Words that produce the same keyed alphabet are tested once. Phases 1-7
    tried about 30 hand-picked keywords; this covers a dictionary.
    """
    plain = plain if plain is not None else crib_letters()
    positions = np.array(sorted(plain))
    c_letters = [ciphertext[i] for i in positions]
    p_letters = [plain[i] for i in positions]
    by_alphabet: dict[str, str] = {}
    for w in words:
        by_alphabet.setdefault(keyed_alphabet(w), w.upper())
    alphabets = list(by_alphabet)
    if not alphabets:
        return {"alphabets": 0, "words": 0}
    idx = np.array([[a.index(ch) for ch in STANDARD] for a in alphabets], dtype=np.int16)  # letter -> position
    c_std = np.array([STANDARD.index(ch) for ch in c_letters])
    p_std = np.array([STANDARD.index(ch) for ch in p_letters])
    c_key = idx[:, c_std]
    p_key = idx[:, p_std]
    variants = {
        "quagmire1": (c_std[None, :] - p_key) % 26,
        "quagmire2": (c_key - p_std[None, :]) % 26,
        "quagmire3": (c_key - p_key) % 26,
    }
    out: dict[str, Any] = {"alphabets": len(alphabets), "words": sum(1 for _ in by_alphabet.values())}
    for name, kv in variants.items():
        per_period = {}
        for p in periods:
            slots = np.broadcast_to(positions % p, kv.shape)
            ok = _period_survivors(kv.astype(np.int64), slots)
            per_period[p] = {
                "survivors": int(ok.sum()),
                "examples": [by_alphabet[alphabets[i]] for i in np.flatnonzero(ok)[:max_examples]],
                "equality_constraints": int(len(positions) - len(np.unique(positions % p))),
            }
        out[name] = per_period
    return out


KRYPTOS_VOCABULARY: list[str] = sorted({
    "KRYPTOS", "PALIMPSEST", "ABSCISSA", "BERLIN", "CLOCK", "SHADOW", "SANBORN", "SCHEIDT",
    "LODESTONE", "COMPASS", "WELTZEITUHR", "URANIA", "LANGLEY", "NORTHEAST", "LAYERTWO",
    "EAST", "IQLUSION", "UNDERGRUUND", "DESPARATLY", "ILLUSION", "UNDERGROUND", "LUCID",
    "MEMORY", "VIRTUALLY", "INVISIBLE", "DIGETAL", "INTERPRETATION", "POSITION", "SHADOWFORCES",
    "WEBSTER", "EGYPT", "CARTER", "TUTANKHAMUN", "ALEXANDERPLATZ", "MENGENLEHREUHR", "WALL",
    "NOVEMBER", "CIA", "LANGLEYVIRGINIA", "MAGNETIC", "NEEDLE", "BURIED", "ENIGMA"
})  # fmt: skip


def quagmire4_scan(
    words: Iterable[str],
    anchor_words: Iterable[str] = KRYPTOS_VOCABULARY,
    periods: Iterable[int] = range(1, 23),
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    max_examples: int = 10,
) -> dict[str, Any]:
    """Quagmire IV: plain alphabet keyed by one word, cipher alphabet by another, periodic key.

    A full dictionary x dictionary scan is ~5e10 pairs, so one side is drawn from
    ``anchor_words`` (Kryptos vocabulary) and the other from ``words`` (e.g. the dictionary),
    in both assignments. Returns survivors per period for each assignment.
    """
    plain = plain if plain is not None else crib_letters()
    positions = np.array(sorted(plain))
    c_std = [ciphertext[i] for i in positions]
    p_std = [plain[i] for i in positions]
    by_alpha: dict[str, str] = {}
    for w in words:
        by_alpha.setdefault(keyed_alphabet(w), w.upper())
    alphabets = list(by_alpha)
    idx = np.array([[a.index(ch) for ch in STANDARD] for a in alphabets], dtype=np.int64)
    c_all = idx[:, [STANDARD.index(ch) for ch in c_std]]  # (N, 24) cipher-letter positions in each alphabet
    p_all = idx[:, [STANDARD.index(ch) for ch in p_std]]
    result: dict[str, Any] = {"alphabets": len(alphabets), "anchors": 0}
    anchors = sorted({keyed_alphabet(w): w.upper() for w in anchor_words}.items())
    result["anchors"] = len(anchors)
    for role in ("anchor_plain", "anchor_cipher"):
        per_period: dict[int, dict[str, Any]] = {p: {"survivors": 0, "examples": []} for p in periods}
        for a_alpha, a_word in anchors:
            a_idx = np.array([a_alpha.index(ch) for ch in STANDARD])
            if role == "anchor_plain":
                kv = (c_all - a_idx[[STANDARD.index(ch) for ch in p_std]][None, :]) % 26
            else:
                kv = (a_idx[[STANDARD.index(ch) for ch in c_std]][None, :] - p_all) % 26
            for p in periods:
                ok = _period_survivors(kv, np.broadcast_to(positions % p, kv.shape))
                hits = np.flatnonzero(ok)
                per_period[p]["survivors"] += int(hits.size)
                room = max_examples - len(per_period[p]["examples"])
                per_period[p]["examples"] += [(a_word, by_alpha[alphabets[h]]) for h in hits[:room]]
        result[role] = per_period
    return result


def quagmire4_dictionary_scan(
    words: Iterable[str],
    periods: Iterable[int] = range(1, 23),
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
    max_examples: int = 10,
) -> dict[str, Any]:
    """Quagmire IV with *both* keywords from ``words`` (e.g. the full dictionary), exactly.

    For a period p, crib positions i, j in the same key slot force
    CA(c_i) - CA(c_j) = PA(p_i) - PA(p_j) (mod 26), where CA / PA are positions in the cipher
    and plain alphabets. So every cipher alphabet is indexed by its difference vector over
    those pairs, and every plain alphabet looks up the vector it requires. That replaces
    ~N^2 pair checks with ~2N hash operations per period.
    """
    plain = plain if plain is not None else crib_letters()
    positions = sorted(plain)
    by_alpha: dict[str, str] = {}
    for w in words:
        by_alpha.setdefault(keyed_alphabet(w), w.upper())
    alphabets = list(by_alpha)
    idx = np.array([[a.index(ch) for ch in STANDARD] for a in alphabets], dtype=np.int16)
    out: dict[str, Any] = {"alphabets": len(alphabets), "pairs_covered": len(alphabets) ** 2}
    per_period: dict[int, dict[str, Any]] = {}
    for p in periods:
        groups: dict[int, list[int]] = {}
        for i in positions:
            groups.setdefault(i % p, []).append(i)
        pairs = [(g[k], g[k + 1]) for g in groups.values() for k in range(len(g) - 1)]
        if not pairs:
            per_period[p] = {"constraints": 0, "survivors": len(alphabets) ** 2, "examples": []}
            continue
        ca = np.array([STANDARD.index(ciphertext[i]) for i, _ in pairs])
        cb = np.array([STANDARD.index(ciphertext[j]) for _, j in pairs])
        pa = np.array([STANDARD.index(plain[i]) for i, _ in pairs])
        pb = np.array([STANDARD.index(plain[j]) for _, j in pairs])
        c_vec = ((idx[:, ca] - idx[:, cb]) % 26).astype(np.uint8)
        p_vec = ((idx[:, pa] - idx[:, pb]) % 26).astype(np.uint8)
        index: dict[bytes, list[int]] = {}
        for r, row in enumerate(c_vec):
            index.setdefault(row.tobytes(), []).append(r)
        count, examples = 0, []
        for r, row in enumerate(p_vec):
            hits = index.get(row.tobytes())
            if hits:
                count += len(hits)
                for h in hits[: max(0, max_examples - len(examples))]:
                    examples.append((by_alpha[alphabets[r]], by_alpha[alphabets[h]]))
        per_period[p] = {"constraints": len(pairs), "survivors": count, "examples": examples}
    out["periods"] = per_period
    return out
