"""Arbitrary monoalphabetic step combined with a periodic key."""

from __future__ import annotations

import random

from .crib_constraints import STANDARD, crib_letters
from .physical_grid import K4


class _PotentialUnionFind:
    """Union-find carrying value differences mod 26: tracks val(x) - val(root)."""

    def __init__(self) -> None:
        self.parent: dict[str, str] = {}
        self.pot: dict[str, int] = {}

    def find(self, x: str) -> tuple[str, int]:
        if x not in self.parent:
            self.parent[x], self.pot[x] = x, 0
            return x, 0
        path = []
        while self.parent[x] != x:
            path.append(x)
            x = self.parent[x]
        root, acc = x, 0
        for node in reversed(path):
            acc = (acc + self.pot[node]) % 26
            self.pot[node] = acc
            self.parent[node] = root
        return root, self.pot[path[0]] if path else 0

    def union(self, a: str, b: str, diff: int) -> bool:
        """Impose val(a) - val(b) = diff. False if it contradicts earlier constraints."""
        ra, pa = self.find(a)
        rb, pb = self.find(b)
        if ra == rb:
            return (pa - pb) % 26 == diff % 26
        # val(a) = pa + v(ra), val(b) = pb + v(rb) -> v(ra) - v(rb) = diff - pa + pb
        self.parent[ra] = rb
        self.pot[ra] = (diff - pa + pb) % 26
        return True


def _alphabet_system_consistent(edges: list[tuple[str, str, int]], letters_prefix: str) -> bool:
    uf = _PotentialUnionFind()
    for a, b, d in edges:
        if not uf.union(a, b, d):
            return False
    # Bijection: two different letters in one component must get different values.
    seen: dict[tuple[str, int], str] = {}
    for a, _b, _d in edges:
        if not a.startswith(letters_prefix):
            continue
        root, pot = uf.find(a)
        other = seen.setdefault((root, pot), a)
        if other != a:
            return False
    return True


def general_alphabet_periodic(
    max_period: int = 26,
    ciphertext: str = K4,
    plain: dict[int, str] | None = None,
) -> dict[str, list[int]]:
    """Periodic key combined with an arbitrary (not keyword-built) alphabet on one side.

    - ``mixed_plain_alphabet``: C = s(P) + k[i mod p], s any bijection. Also covers Beaufort
      and variant forms and any letter-swap or phonetic masking that is letter-for-letter
      consistent, because those are all just a different s.
    - ``mixed_cipher_alphabet``: C = t(P + k[i mod p]) or t(k[i mod p] - P), t any bijection.

    The unknowns are the alphabet's values and the key, linked by difference equations mod
    26 and solved exactly with a union-find. Returns the consistent periods. With 13 distinct
    crib plaintext letters (or 17 ciphertext letters) plus p key slots and 24 equations, the
    test has teeth only for small p; ``testable_periods`` in the result says where.
    """
    plain = plain if plain is not None else crib_letters()
    items = sorted(plain.items())
    ci = {i: STANDARD.index(ciphertext[i]) for i, _ in items}
    pi = {i: STANDARD.index(p) for i, p in items}
    out: dict[str, list[int]] = {
        "mixed_plain_alphabet": [],
        "mixed_cipher_alphabet_add": [],
        "mixed_cipher_alphabet_sub": [],
    }
    for p in range(1, max_period + 1):
        # s(P) - (-k[r]) = C
        edges = [(f"P{plain[i]}", f"K{i % p}", ci[i]) for i, _ in items]
        if _alphabet_system_consistent(edges, "P"):
            out["mixed_plain_alphabet"].append(p)
        # t^-1(C) - k[r] = P
        edges = [(f"C{ciphertext[i]}", f"K{i % p}", pi[i]) for i, _ in items]
        if _alphabet_system_consistent(edges, "C"):
            out["mixed_cipher_alphabet_add"].append(p)
        # t^-1(C) = k[r] - P  ->  t^-1(C) - k[r] = -P
        edges = [(f"C{ciphertext[i]}", f"K{i % p}", -pi[i]) for i, _ in items]
        if _alphabet_system_consistent(edges, "C"):
            out["mixed_cipher_alphabet_sub"].append(p)
    return out


def general_alphabet_control_rate(period: int, trials: int = 200, seed: int = 0) -> float:
    """Share of random ciphertexts (same cribs) that pass ``mixed_plain_alphabet`` at ``period``."""
    rng = random.Random(seed)
    hits = 0
    for _ in range(trials):
        ct = "".join(rng.choice(STANDARD) for _ in range(len(K4)))
        hits += period in general_alphabet_periodic(max_period=period, ciphertext=ct)["mixed_plain_alphabet"]
    return hits / trials
