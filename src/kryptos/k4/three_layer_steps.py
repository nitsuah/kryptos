"""Single-layer decrypt steps and clock-state ordering (moved verbatim)."""

from __future__ import annotations

from typing import Any

from .berlin_clock import enumerate_clock_shift_sequences, full_berlin_clock_shifts

STANDARD = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _mono_subst_decrypt(text: str, alphabet: str) -> str:
    """Undo a monoalphabetic substitution that encrypted standard→alphabet."""
    out: list[str] = []
    for c in text.upper():
        if c.isalpha() and c in alphabet:
            out.append(STANDARD[alphabet.index(c)])
        else:
            out.append(c)
    return "".join(out)


def _vigenere_decrypt_std(text: str, shifts: list[int]) -> str:
    """Standard Vigenère decrypt: subtract clock shifts mod 26."""
    out: list[str] = []
    pos = 0
    n = len(shifts)
    for c in text.upper():
        if c.isalpha():
            out.append(STANDARD[(STANDARD.index(c) - shifts[pos % n]) % 26])
            pos += 1
        else:
            out.append(c)
    return "".join(out)


def _build_clock_sequence(
    priority_times: list[str],
    clock_step_seconds: int,
) -> list[dict[str, Any]]:
    """Priority CIA timestamps first, then remaining hourly states (no duplicates)."""
    from datetime import time as dtime

    def _parse(ts: str) -> dict[str, Any]:
        h, m, s = (int(x) for x in ts.split(":"))
        t = dtime(h, m, s)
        shifts = full_berlin_clock_shifts(t)
        return {"time": ts, "shifts": shifts, "priority": True}

    priority = [_parse(ts) for ts in priority_times]
    priority_set = {ts for ts in priority_times}

    full = enumerate_clock_shift_sequences(step_seconds=clock_step_seconds)
    rest = [
        {"time": e["time"], "shifts": e["shifts"], "priority": False} for e in full if e["time"] not in priority_set
    ]
    return priority + rest
