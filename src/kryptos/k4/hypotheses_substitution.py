"""Substitution hypotheses: Caesar/Atbash/reverse, Vigenere, autokey and Berlin Clock Vigenere."""

from __future__ import annotations

from .hypotheses_base import Candidate


class SimpleSubstitutionHypothesis:
    def generate_candidates(self, ciphertext: str, limit: int = 10) -> list[Candidate]:
        ct_clean = ''.join(c for c in ciphertext.upper() if c.isalpha())
        alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        candidates_list = []

        from .scoring import combined_plaintext_score

        for shift in range(26):
            plaintext = ''
            for c in ct_clean:
                idx = alphabet.index(c)
                plaintext += alphabet[(idx - shift) % 26]

            score = combined_plaintext_score(plaintext)

            candidates_list.append(
                Candidate(
                    id=f"caesar_rot{shift}",
                    plaintext=plaintext,
                    key_info={'type': 'caesar', 'shift': shift},
                    score=score,
                ),
            )

        plaintext_atbash = ''
        for c in ct_clean:
            idx = alphabet.index(c)
            plaintext_atbash += alphabet[25 - idx]

        score_atbash = combined_plaintext_score(plaintext_atbash)
        candidates_list.append(
            Candidate(
                id="atbash",
                plaintext=plaintext_atbash,
                key_info={'type': 'atbash'},
                score=score_atbash,
            ),
        )

        plaintext_reverse = ct_clean[::-1]
        score_reverse = combined_plaintext_score(plaintext_reverse)
        candidates_list.append(
            Candidate(
                id="reverse",
                plaintext=plaintext_reverse,
                key_info={'type': 'reverse'},
                score=score_reverse,
            ),
        )

        candidates_list.sort(key=lambda c: c.score, reverse=True)
        return candidates_list[:limit]


class VigenereHypothesis:
    def __init__(
        self,
        min_key_length: int = 1,
        max_key_length: int = 20,
        keys_per_length: int = 10,
        explicit_keywords: list[str] | None = None,
    ):
        """Initialize Vigenère hypothesis.

        Args:
            min_key_length: Minimum key length to test (default: 1)
            max_key_length: Maximum key length to test (default: 20)
            keys_per_length: Number of best keys to test per length (default: 10)
            explicit_keywords: Specific keywords to test (e.g., BERLIN, CLOCK)
        """
        self.min_key_length = min_key_length
        self.max_key_length = max_key_length
        self.keys_per_length = keys_per_length
        self.explicit_keywords = explicit_keywords or []

    def _vigenere_decrypt(self, ciphertext: str, key: str) -> str:
        alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        ct_clean = ''.join(c for c in ciphertext.upper() if c.isalpha())
        plaintext = ''

        for i, c in enumerate(ct_clean):
            ct_idx = alphabet.index(c)
            key_idx = alphabet.index(key[i % len(key)])
            pt_idx = (ct_idx - key_idx) % 26
            plaintext += alphabet[pt_idx]

        return plaintext

    def _find_best_keys_for_length(self, ciphertext: str, key_length: int) -> list[str]:
        alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        ct_clean = ''.join(c for c in ciphertext.upper() if c.isalpha())

        english_freq = {
            'E': 0.127,
            'T': 0.091,
            'A': 0.082,
            'O': 0.075,
            'I': 0.070,
            'N': 0.067,
            'S': 0.063,
            'H': 0.061,
            'R': 0.060,
            'D': 0.043,
            'L': 0.040,
            'C': 0.028,
            'U': 0.028,
            'M': 0.024,
            'W': 0.024,
            'F': 0.022,
            'G': 0.020,
            'Y': 0.020,
            'P': 0.019,
            'B': 0.015,
            'V': 0.010,
            'K': 0.008,
            'J': 0.002,
            'X': 0.002,
            'Q': 0.001,
            'Z': 0.001,
        }

        best_shifts_per_position = []
        for pos in range(key_length):
            column = [ct_clean[i] for i in range(pos, len(ct_clean), key_length)]

            shift_scores = []
            for shift in range(26):
                decrypted = ''.join(alphabet[(alphabet.index(c) - shift) % 26] for c in column)

                freq_counts = {c: 0 for c in alphabet}
                for c in decrypted:
                    freq_counts[c] += 1

                chi_square = 0.0
                total = len(decrypted)
                for c in alphabet:
                    expected = english_freq[c] * total
                    observed = freq_counts[c]
                    if expected > 0:
                        chi_square += ((observed - expected) ** 2) / expected

                shift_scores.append((shift, chi_square))

            shift_scores.sort(key=lambda x: x[1])
            best_shifts_per_position.append([s[0] for s in shift_scores[:3]])

        keys = []

        best_key = ''.join(alphabet[shifts[0]] for shifts in best_shifts_per_position)
        keys.append(best_key)

        for pos in range(min(key_length, 5)):
            if len(best_shifts_per_position[pos]) > 1:
                key_variant = list(best_key)
                key_variant[pos] = alphabet[best_shifts_per_position[pos][1]]
                keys.append(''.join(key_variant))

        return keys[: self.keys_per_length]

    def generate_candidates(self, ciphertext: str, limit: int = 10) -> list[Candidate]:
        from .scoring import combined_plaintext_score

        candidates_list = []

        for keyword in self.explicit_keywords:
            keyword_upper = keyword.upper()
            plaintext = self._vigenere_decrypt(ciphertext, keyword_upper)
            score = combined_plaintext_score(plaintext)

            candidates_list.append(
                Candidate(
                    id=f"vigenere_keyword_{keyword_upper}",
                    plaintext=plaintext,
                    key_info={
                        'type': 'vigenere',
                        'key': keyword_upper,
                        'key_length': len(keyword_upper),
                        'explicit': True,
                    },
                    score=score,
                ),
            )

        for key_length in range(self.min_key_length, self.max_key_length + 1):
            keys = self._find_best_keys_for_length(ciphertext, key_length)

            for key in keys:
                plaintext = self._vigenere_decrypt(ciphertext, key)
                score = combined_plaintext_score(plaintext)

                candidates_list.append(
                    Candidate(
                        id=f"vigenere_len{key_length}_{key}",
                        plaintext=plaintext,
                        key_info={'type': 'vigenere', 'key': key, 'key_length': key_length, 'explicit': False},
                        score=score,
                    ),
                )

        candidates_list.sort(key=lambda c: c.score, reverse=True)
        return candidates_list[:limit]


class AutokeyHypothesis:
    def __init__(self, primers: list[str] | None = None):
        self.primers = primers or [
            'KRYPTOS',
            'BERLIN',
            'CLOCK',
            'ABSCISSA',
            'PALIMPSEST',
            'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
        ]

    def _autokey_decrypt(self, ciphertext: str, primer: str) -> str:
        alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        ct_clean = ''.join(c for c in ciphertext.upper() if c.isalpha())
        plaintext = ''

        for i, c in enumerate(ct_clean):
            key_stream = primer + plaintext
            if i < len(key_stream):
                key_char = key_stream[i]
            else:
                key_char = 'A'

            ct_idx = alphabet.index(c)
            key_idx = alphabet.index(key_char)
            pt_idx = (ct_idx - key_idx) % 26
            plaintext += alphabet[pt_idx]

        return plaintext

    def generate_candidates(self, ciphertext: str, limit: int = 10) -> list[Candidate]:
        from .scoring import combined_plaintext_score

        candidates_list = []

        for primer in self.primers:
            primer_upper = primer.upper()
            plaintext = self._autokey_decrypt(ciphertext, primer_upper)
            score = combined_plaintext_score(plaintext)

            candidates_list.append(
                Candidate(
                    id=f"autokey_{primer_upper}",
                    plaintext=plaintext,
                    key_info={'type': 'autokey', 'primer': primer_upper},
                    score=score,
                ),
            )

        candidates_list.sort(key=lambda c: c.score, reverse=True)
        return candidates_list[:limit]


class BerlinClockVigenereHypothesis:
    def __init__(self, hours: list[int] | None = None):
        self.hours = hours or list(range(24))

    def _berlin_clock_vigenere_decrypt(self, ciphertext: str, hour: int) -> str:
        from datetime import time

        from kryptos.k4.berlin_clock import full_berlin_clock_shifts

        t = time(hour, 0, 0)
        shifts = full_berlin_clock_shifts(t)

        alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        ct_clean = ''.join(c for c in ciphertext.upper() if c.isalpha())
        plaintext = ''

        for i, c in enumerate(ct_clean):
            ct_idx = alphabet.index(c)
            shift = shifts[i % len(shifts)]
            pt_idx = (ct_idx - shift) % 26
            plaintext += alphabet[pt_idx]

        return plaintext

    def generate_candidates(self, ciphertext: str, limit: int = 10):
        from kryptos.k4.hypotheses import Candidate
        from kryptos.k4.scoring import combined_plaintext_score

        candidates_list = []

        for hour in self.hours:
            plaintext = self._berlin_clock_vigenere_decrypt(ciphertext, hour)
            score = combined_plaintext_score(plaintext)

            candidates_list.append(
                Candidate(
                    id=f'berlin_clock_vig_h{hour:02d}',
                    plaintext=plaintext,
                    key_info={'type': 'berlin_clock_vigenere', 'hour': hour},
                    score=score,
                ),
            )

        candidates_list.sort(key=lambda c: c.score, reverse=True)
        return candidates_list[:limit]
