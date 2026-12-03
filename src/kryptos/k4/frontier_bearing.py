"""Routes along a compass bearing: cell orders for reading a grid along a bearing."""

from __future__ import annotations

import math
from collections.abc import Iterable
from typing import Any


def bearing_route(n: int, width: int, bearing_deg: float) -> list[int]:
    """Cell order for reading an n-letter text written in rows of ``width`` along a bearing.

    Lines run in the bearing's direction (0 = up the page, 90 = right). Cells are grouped into
    parallel lines by their perpendicular offset (scaled so axis and diagonal bearings give
    rows, columns and diagonals exactly), lines taken left to right across the bearing, each
    line read in the bearing's direction.
    """
    th = math.radians(bearing_deg)
    dx, dy = math.sin(th), -math.cos(th)  # screen coords: row index increases downward
    spacing = max(abs(dx), abs(dy))
    cells = []
    for i in range(n):
        r, c = divmod(i, width)
        along = c * dx + r * dy
        across = -c * dy + r * dx
        cells.append((round(across / spacing), round(along, 6), i))
    return [i for _, _, i in sorted(cells)]


def bearing_route_mappings(
    n: int = 97, widths: Iterable[int] = range(4, 25), step_deg: float = 1.0
) -> tuple[list[list[int]], list[dict[str, Any]]]:
    """Distinct bearing routes (and their inverses) over the widths and bearings given."""
    seen: set[tuple[int, ...]] = set()
    maps, labels = [], []
    deg = 0.0
    bearings = []
    while deg < 360:
        bearings.append(round(deg, 3))
        deg += step_deg
    for w in widths:
        for b in bearings:
            route = bearing_route(n, w, b)
            inv = [0] * n
            for j, i in enumerate(route):
                inv[i] = j
            for direction, perm in (("read_along", inv), ("write_along", route)):
                key = tuple(perm)
                if key in seen:
                    continue
                seen.add(key)
                maps.append(perm)
                labels.append({"width": w, "bearing": b, "direction": direction})
    return maps, labels
