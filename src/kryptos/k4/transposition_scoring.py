"""Bigram, trigram and dictionary-word scoring for transposition candidates."""

from __future__ import annotations

COMMON_BIGRAMS = {
    "TH": 1.52,
    "HE": 1.28,
    "IN": 0.94,
    "ER": 0.94,
    "AN": 0.82,
    "RE": 0.68,
    "ND": 0.63,
    "AT": 0.59,
    "ON": 0.57,
    "NT": 0.56,
    "HA": 0.56,
    "ES": 0.56,
    "ST": 0.55,
    "EN": 0.55,
    "ED": 0.53,
    "TO": 0.52,
    "IT": 0.50,
    "OU": 0.50,
    "EA": 0.47,
    "HI": 0.46,
}

COMMON_TRIGRAMS = {
    "THE": 1.81,
    "AND": 0.73,
    "ING": 0.72,
    "ENT": 0.42,
    "ION": 0.42,
    "HER": 0.36,
    "FOR": 0.34,
    "THA": 0.33,
    "NTH": 0.33,
    "INT": 0.32,
    "ERE": 0.31,
    "TIO": 0.31,
    "TER": 0.30,
    "EST": 0.28,
    "ERS": 0.28,
    "ATI": 0.26,
    "HAT": 0.26,
    "ATE": 0.25,
    "ALL": 0.25,
    "ETH": 0.24,
    "HIS": 0.35,
    "WAS": 0.26,
    "YOU": 0.24,
    "ITH": 0.24,
    "VER": 0.24,
    "WIT": 0.22,
    "THI": 0.21,
}


def score_bigrams(text: str) -> float:
    text = "".join(c for c in text.upper() if c.isalpha())
    if len(text) < 2:
        return 0.0

    score = 0.0
    for i in range(len(text) - 1):
        bigram = text[i : i + 2]
        score += COMMON_BIGRAMS.get(bigram, 0)

    return score / (len(text) - 1) if len(text) > 1 else 0.0


def score_words(text: str) -> float:
    from kryptos.k4.scoring import WORDLIST

    text = "".join(c for c in text.upper() if c.isalpha())
    if not text:
        return 0.0

    scores = []

    matched = [False] * len(text)
    for word_len in range(7, 2, -1):
        for i in range(len(text) - word_len + 1):
            candidate = text[i : i + word_len]
            if candidate in WORDLIST and not any(matched[i : i + word_len]):
                for j in range(i, i + word_len):
                    matched[j] = True

    window_score = sum(matched) / len(text) if text else 0.0
    scores.append(window_score)

    remaining = text
    matched_chars = 0
    while remaining:
        found = False
        for word_len in range(min(10, len(remaining)), 2, -1):
            if remaining[:word_len] in WORDLIST:
                matched_chars += word_len
                remaining = remaining[word_len:]
                found = True
                break
        if not found:
            remaining = remaining[1:]

    greedy_score = matched_chars / len(text)
    scores.append(greedy_score)

    return max(scores)


def score_combined_with_words(text: str) -> float:
    ngram_score = score_combined(text)
    word_score = score_words(text)

    return 0.7 * ngram_score + 0.3 * word_score


def score_trigrams(text: str) -> float:
    text = "".join(c for c in text.upper() if c.isalpha())
    if len(text) < 3:
        return 0.0

    score = 0.0
    for i in range(len(text) - 2):
        trigram = text[i : i + 3]
        score += COMMON_TRIGRAMS.get(trigram, 0)

    return score / (len(text) - 2) if len(text) > 2 else 0.0


def score_combined(text: str) -> float:
    return score_bigrams(text) * 0.6 + score_trigrams(text) * 0.4
