"""Characterization tests for the bearing-route helpers moved into frontier_bearing (#386)."""

from kryptos.k4 import frontier_bearing as fb
from kryptos.k4 import frontier_checks as fc


def test_bearing_route_exact_orders():
    assert fc.bearing_route(12, 4, 0) == [8, 4, 0, 9, 5, 1, 10, 6, 2, 11, 7, 3]
    assert fc.bearing_route(12, 4, 45) == [0, 4, 1, 8, 5, 2, 9, 6, 3, 10, 7, 11]
    assert fc.bearing_route(12, 4, 90) == list(range(12))


def test_bearing_route_is_a_permutation():
    for bearing in (0, 45, 90, 137, 270):
        assert sorted(fc.bearing_route(97, 8, bearing)) == list(range(97))


def test_bearing_route_mappings_small_grid():
    maps, labels = fc.bearing_route_mappings(n=12, widths=[3, 4], step_deg=90.0)
    assert len(maps) == len(labels) == 6
    assert labels[0] == {"width": 3, "bearing": 0.0, "direction": "read_along"}
    assert maps[0] == [3, 7, 11, 2, 6, 10, 1, 5, 9, 0, 4, 8]
    assert len({tuple(m) for m in maps}) == 6


def test_moved_names_are_reexported():
    assert fc.bearing_route is fb.bearing_route
    assert fc.bearing_route_mappings is fb.bearing_route_mappings
