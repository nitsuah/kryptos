"""Polybius-square hypotheses: Playfair, Four-Square and Bifid."""

from __future__ import annotations

from .hypotheses_base import Candidate


class PlayfairHypothesis:
    def __init__(self, keywords: list[str] | None = None):
        self.keywords = keywords or [
            'KRYPTOS',
            'KRYPTO',
            'ABSCISSA',
            'PALIMPSEST',
            'BERLIN',
            'CLOCK',
            'SCULPTURE',
        ]

    def _build_playfair_grid(self, keyword: str) -> list[list[str]]:
        alphabet = 'ABCDEFGHIKLMNOPQRSTUVWXYZ'
        keyword_clean = ''.join(c for c in keyword.upper() if c in alphabet)

        grid_chars = []
        seen = set()
        for c in keyword_clean:
            if c not in seen:
                grid_chars.append(c)
                seen.add(c)

        for c in alphabet:
            if c not in seen:
                grid_chars.append(c)
                seen.add(c)

        grid = []
        for i in range(0, 25, 5):
            grid.append(list(grid_chars[i : i + 5]))

        return grid

    def _find_in_grid(self, grid: list[list[str]], char: str) -> tuple[int, int]:
        for i, row in enumerate(grid):
            for j, c in enumerate(row):
                if c == char:
                    return (i, j)
        return (0, 0)

    def _playfair_decrypt(self, ciphertext: str, keyword: str) -> str:
        grid = self._build_playfair_grid(keyword)
        ct_clean = ''.join(c if c != 'J' else 'I' for c in ciphertext.upper() if c.isalpha())

        if len(ct_clean) % 2 == 1:
            ct_clean += 'X'

        plaintext = ''
        for i in range(0, len(ct_clean), 2):
            c1, c2 = ct_clean[i], ct_clean[i + 1]
            r1, col1 = self._find_in_grid(grid, c1)
            r2, col2 = self._find_in_grid(grid, c2)

            if r1 == r2:
                plaintext += grid[r1][(col1 - 1) % 5]
                plaintext += grid[r2][(col2 - 1) % 5]
            elif col1 == col2:
                plaintext += grid[(r1 - 1) % 5][col1]
                plaintext += grid[(r2 - 1) % 5][col2]
            else:
                plaintext += grid[r1][col2]
                plaintext += grid[r2][col1]

        return plaintext

    def generate_candidates(self, ciphertext: str, limit: int = 10) -> list[Candidate]:
        from .scoring import combined_plaintext_score

        candidates_list = []

        for keyword in self.keywords:
            plaintext = self._playfair_decrypt(ciphertext, keyword)
            score = combined_plaintext_score(plaintext)

            candidates_list.append(
                Candidate(
                    id=f"playfair_{keyword.lower()}",
                    plaintext=plaintext,
                    key_info={'type': 'playfair', 'keyword': keyword},
                    score=score,
                ),
            )

        candidates_list.sort(key=lambda c: c.score, reverse=True)
        return candidates_list[:limit]


class FourSquareHypothesis:
    def __init__(self, keywords: list[str] | None = None):
        self.keywords = keywords or ['KRYPTOS', 'BERLIN', 'CLOCK', 'ABSCISSA']

    def _build_grid(self, keyword: str) -> list[list[str]]:
        alphabet = 'ABCDEFGHIKLMNOPQRSTUVWXYZ'
        kw = ''.join(c if c != 'J' else 'I' for c in keyword.upper() if c.isalpha())
        chars = []
        seen = set()
        for c in kw + alphabet:
            if c not in seen:
                chars.append(c)
                seen.add(c)
        return [list(chars[i : i + 5]) for i in range(0, 25, 5)]

    def _plain_grid(self) -> list[list[str]]:
        alphabet = 'ABCDEFGHIKLMNOPQRSTUVWXYZ'
        return [list(alphabet[i : i + 5]) for i in range(0, 25, 5)]

    def _find(self, grid: list[list[str]], char: str) -> tuple[int, int]:
        for i, row in enumerate(grid):
            for j, c in enumerate(row):
                if c == char:
                    return (i, j)
        return (0, 0)

    def _decrypt(self, ct: str, key1: str, key2: str) -> str:
        pt_grid = self._plain_grid()
        ct1 = self._build_grid(key1)
        ct2 = self._build_grid(key2)
        text = ''.join(c if c != 'J' else 'I' for c in ct.upper() if c.isalpha())
        if len(text) % 2 == 1:
            text += 'X'
        result = ''
        for i in range(0, len(text), 2):
            r1, c1 = self._find(ct1, text[i])
            r2, c2 = self._find(ct2, text[i + 1])
            result += pt_grid[r1][c2] + pt_grid[r2][c1]
        return result

    def generate_candidates(self, ciphertext: str, limit: int = 10) -> list[Candidate]:
        from kryptos.k4.scoring import combined_plaintext_score

        cands = []
        for i, k1 in enumerate(self.keywords):
            for k2 in self.keywords[i:]:
                pt = self._decrypt(ciphertext, k1, k2)
                score = combined_plaintext_score(pt)
                cands.append(
                    Candidate(
                        id=f"foursquare_{k1.lower()}_{k2.lower()}",
                        plaintext=pt,
                        key_info={'type': 'foursquare', 'key1': k1, 'key2': k2},
                        score=score,
                    ),
                )
        cands.sort(key=lambda c: c.score, reverse=True)
        return cands[:limit]


class BifidHypothesis:
    def __init__(self, keyword: str = 'KRYPTOS', periods: list[int] | None = None):
        self.keyword = keyword
        self.periods = periods or list(range(5, 21))

    def _build_grid(self, keyword: str) -> list[list[str]]:
        alphabet = 'ABCDEFGHIKLMNOPQRSTUVWXYZ'
        kw = ''.join(c if c != 'J' else 'I' for c in keyword.upper() if c.isalpha())
        chars = []
        seen = set()
        for c in kw + alphabet:
            if c not in seen:
                chars.append(c)
                seen.add(c)
        return [list(chars[i : i + 5]) for i in range(0, 25, 5)]

    def _find(self, grid: list[list[str]], char: str) -> tuple[int, int]:
        for i, row in enumerate(grid):
            for j, c in enumerate(row):
                if c == char:
                    return (i, j)
        return (0, 0)

    def _decrypt(self, ct: str, keyword: str, period: int) -> str:
        grid = self._build_grid(keyword)
        text = ''.join(c if c != 'J' else 'I' for c in ct.upper() if c.isalpha())
        coords = [self._find(grid, c) for c in text]

        result = ''
        for chunk_start in range(0, len(coords), period):
            chunk = coords[chunk_start : chunk_start + period]
            n = len(chunk)
            rows = []
            cols = []
            for r, c in chunk:
                rows.append(r)
                cols.append(c)

            for i in range(n):
                result += grid[rows[i]][cols[i]]

        return result

    def generate_candidates(self, ciphertext: str, limit: int = 10) -> list[Candidate]:
        from kryptos.k4.scoring import combined_plaintext_score

        cands = []
        for period in self.periods:
            pt = self._decrypt(ciphertext, self.keyword, period)
            score = combined_plaintext_score(pt)
            cands.append(
                Candidate(
                    id=f"bifid_{self.keyword.lower()}_p{period}",
                    plaintext=pt,
                    key_info={'type': 'bifid', 'keyword': self.keyword, 'period': period},
                    score=score,
                ),
            )
        cands.sort(key=lambda c: c.score, reverse=True)
        return cands[:limit]
