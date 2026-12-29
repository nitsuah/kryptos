"""File and word-list loaders used by :mod:`kryptos.k4.scoring` (moved verbatim)."""

from __future__ import annotations

import json
from pathlib import Path

# Used when the data files are missing.
_FALLBACK_LETTER_FREQ: dict[str, float] = {
    "E": 12.702,
    "T": 9.056,
    "A": 8.167,
    "O": 7.507,
    "N": 6.749,
    "I": 6.966,
    "S": 6.327,
    "R": 5.987,
    "H": 6.094,
    "L": 4.025,
    "D": 4.253,
    "C": 2.782,
    "U": 2.758,
    "M": 2.406,
    "F": 2.228,
    "Y": 1.974,
    "W": 2.360,
    "G": 2.015,
    "P": 1.929,
    "B": 1.492,
    "V": 0.978,
    "K": 0.772,
    "X": 0.150,
    "J": 0.153,
    "Q": 0.095,
    "Z": 0.074,
}

_FALLBACK_WORDS: set[str] = {
    "THE",
    "AND",
    "YOU",
    "THAT",
    "FOR",
    "WITH",
    "HAVE",
    "THIS",
    "FROM",
    "CLOCK",
    "BERLIN",
    "TIME",
    "CODE",
    "DATA",
    "NEXT",
    "OVER",
    "PART",
    "TEXT",
}


def _load_letter_freq(path: str) -> dict[str, float]:
    freq: dict[str, float] = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split("\t")
                if len(parts) != 2:
                    continue
                letter, val = parts
                if len(letter) == 1 and letter.isalpha():
                    freq[letter.upper()] = float(val)
    except FileNotFoundError:
        pass
    return freq


def _load_ngrams(path: str) -> dict[str, float]:
    grams: dict[str, float] = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split("\t")
                if len(parts) != 2:
                    continue
                gram, val = parts
                gram = gram.upper()
                if gram.isalpha():
                    grams[gram] = float(val)
    except FileNotFoundError:
        return {}
    return grams


def _load_config_cribs(path: str) -> list[str]:
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
            cribs = data.get("cribs", [])
            return [c.upper() for c in cribs if isinstance(c, str)]
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _load_wordlist(path: str) -> set[str]:
    words: set[str] = set()
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                w = line.strip().upper()
                if len(w) >= 3 and w.isalpha():
                    words.add(w)
    except FileNotFoundError:
        pass
    return words


def _dictionary_words(min_len: int = 4) -> set[str]:
    """English words of ``min_len``+ letters from the MIT ``english-words`` package, if installed.

    ``data/wordlist.txt`` has never existed in this repo, so until 2026-09-28 ``WORDLIST``
    was only the 18 fallback words above. Calibrated on K1-K3 plaintext against
    frequency-matched random text (97-letter windows): English/random separation of
    ``wordlist_hit_rate`` is 1.55 with the 18 words, 1.85 with all 3+ letter words
    (too many obscure 3-letter words hit random text) and 1.91 with 4+ letter words.
    """
    try:
        from english_words import get_english_words_set
    except ImportError:
        return set()
    return {w.upper() for w in get_english_words_set(["web2", "gcide"], alpha=True) if len(w) >= min_len}


def _ngram_floor(path: str) -> float | None:
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("# floor"):
                    return float(line.split("\t")[1])
    except (FileNotFoundError, ValueError, IndexError):
        return None
    return None


def load_cribs_from_file(path: str | Path) -> list[str]:
    try:
        p = Path(path)
    except (TypeError, ValueError):
        return []
    if not p.exists():
        return []
    cribs: list[str] = []
    try:
        with p.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split("\t")
                token = parts[0].strip().upper() if parts else ""
                if token.isalpha() and len(token) >= 3:
                    cribs.append(token)
    except (OSError, UnicodeDecodeError):
        return []
    return cribs
