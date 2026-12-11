"""Grid operations: columnar permutation both ways, and grid rotations and flips."""

from __future__ import annotations

from .transposition_scoring import score_combined


def apply_columnar_permutation_encrypt(plaintext: str, period: int, permutation: list[int]) -> str:
    text = "".join(c for c in plaintext.upper() if c.isalpha())
    rows = (len(text) + period - 1) // period

    grid = []
    idx = 0
    for _ in range(rows):
        row = []
        for _ in range(period):
            if idx < len(text):
                row.append(text[idx])
                idx += 1
            else:
                row.append("")
        grid.append(row)

    ciphertext = []
    for col_idx in permutation:
        for row in grid:
            if col_idx < len(row) and row[col_idx]:
                ciphertext.append(row[col_idx])

    return "".join(ciphertext)


def apply_columnar_permutation_reverse(ciphertext: str, period: int, permutation: list[int]) -> str:
    text = "".join(c for c in ciphertext.upper() if c.isalpha())
    n = len(text)

    base_len = n // period
    extra = n % period
    col_lengths = [base_len + (1 if i < extra else 0) for i in range(period)]

    columns = []
    pos = 0
    for i in permutation:
        col_len = col_lengths[i]
        columns.append((i, text[pos : pos + col_len]))
        pos += col_len

    columns.sort(key=lambda x: x[0])
    column_texts = [col for _, col in columns]

    plaintext = []
    max_len = max(len(col) for col in column_texts)
    for row in range(max_len):
        for col in column_texts:
            if row < len(col):
                plaintext.append(col[row])

    return "".join(plaintext)


def apply_rotation(text: str, width: int, rotation_type: str) -> str:
    if not text:
        return text

    height = (len(text) + width - 1) // width

    grid = []
    idx = 0
    for _ in range(height):
        row = []
        for _ in range(width):
            if idx < len(text):
                row.append(text[idx])
                idx += 1
            else:
                row.append(" ")
        grid.append(row)

    if rotation_type == "identity":
        pass

    elif rotation_type == "90cw":
        grid = [[grid[height - 1 - j][i] for j in range(height)] for i in range(width)]

    elif rotation_type == "90ccw":
        grid = [[grid[j][width - 1 - i] for j in range(height)] for i in range(width)]

    elif rotation_type == "180":
        grid = [[grid[height - 1 - i][width - 1 - j] for j in range(width)] for i in range(height)]

    elif rotation_type == "flip_h":
        grid = [row[::-1] for row in grid]

    elif rotation_type == "flip_v":
        grid = grid[::-1]

    result = "".join("".join(row) for row in grid)
    return result.rstrip()


def test_all_rotations(ciphertext: str, period: int, top_n: int = 3) -> list[tuple[str, float, str]]:
    rotations = ["identity", "90cw", "90ccw", "180", "flip_h", "flip_v"]
    results = []

    for rot_type in rotations:
        rotated = apply_rotation(ciphertext, period, rot_type)
        score = score_combined(rotated)
        preview = rotated[:50]
        results.append((rot_type, score, preview))

    results.sort(key=lambda x: x[1], reverse=True)
    return results[:top_n]
