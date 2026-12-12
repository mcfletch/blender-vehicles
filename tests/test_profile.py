"""The curves and tables a car is drawn with."""
from __future__ import annotations

import math

import numpy as np
import pytest

from vehicles.profile import Picture, along, arch, at, catmull, inset_polygon, line_at, parted, smooth, superellipse


def test_smooth_is_clamped_and_eased() -> None:
    assert [smooth(t) for t in (-1.0, 0.0, 0.5, 1.0, 2.0)] == [0.0, 0.0, 0.5, 1.0, 1.0]


def test_at_passes_through_its_points_and_holds_its_ends() -> None:
    table = [(0.0, 1.0), (1.0, 3.0), (3.0, 2.0)]
    assert [at(table, x) for x, _ in table] == pytest.approx([1.0, 3.0, 2.0])
    assert at(table, -5.0) == pytest.approx(1.0)
    assert at(table, 9.0) == pytest.approx(2.0)


def test_at_does_not_overshoot_a_table_that_levels_off() -> None:
    table = [(0.0, 0.0), (1.0, 1.0), (2.0, 1.0), (3.0, 1.0)]
    readings = [at(table, x) for x in np.linspace(0.0, 3.0, 61)]
    assert max(readings) <= 1.0 + 1e-12
    assert all(b >= a - 1e-12 for a, b in zip(readings, readings[1:]))


def test_at_is_unchanged_by_converting_pixels_to_metres() -> None:
    picture = Picture(mpp=0.00415, nose_px=46, ground_py=709)
    pixels = [(46, 457), (150, 446), (300, 435), (378, 430), (560, 431)]
    metres = picture.line(pixels)
    for px in (60.0, 222.0, 377.0, 500.0):
        reading_px = at(pixels, px)
        assert at(metres, picture.s(px)) == pytest.approx(picture.z(reading_px), abs=1e-12)


def test_picture_converts_columns_rows_and_lengths() -> None:
    picture = Picture(mpp=0.01, nose_px=100, ground_py=500)
    assert picture.point(150, 400) == pytest.approx((0.5, 1.0))
    assert picture.m(25) == pytest.approx(0.25)
    assert picture.table([(200, 0.7)]) == [(pytest.approx(1.0), 0.7)]


def test_catmull_runs_through_its_points() -> None:
    points = [(0.0, 0.0), (1.0, 1.0), (2.0, 0.0), (3.0, 1.0)]
    curve = catmull(points, per=8)
    assert len(curve) == 3 * 8 + 1
    for k, point in enumerate(points):
        assert curve[k * 8] == pytest.approx(point)


def test_along_spaces_points_evenly_by_length() -> None:
    points = along([(0.0, 0.0), (1.0, 0.0), (1.0, 3.0)], 5)
    assert points == [pytest.approx(p) for p in [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (1.0, 2.0), (1.0, 3.0)]]


def test_line_at_reads_a_straight_line_at_a_height() -> None:
    assert line_at(((1.0, 0.0), (3.0, 2.0)), 1.0) == pytest.approx(2.0)


def test_superellipse_is_a_circle_at_exponent_one_and_squarer_below() -> None:
    for t in np.linspace(0, 2 * math.pi, 13):
        x, y = superellipse(t, 1.0)
        assert math.hypot(x, y) == pytest.approx(1.0)
    x, y = superellipse(math.pi / 4, 0.5)
    assert x == pytest.approx(y)
    assert x > math.cos(math.pi / 4)


def test_arch_runs_from_its_front_foot_over_the_wheel_to_its_rear_foot() -> None:
    outline = arch(1.0, 0.34, 0.42, 0.1, n=9)
    assert outline[0] == pytest.approx((0.58, 0.1))
    assert outline[-1] == pytest.approx((1.42, 0.1))
    assert max(z for _s, z in outline) == pytest.approx(0.76)
    assert [s for s, _z in outline] == sorted(s for s, _z in outline)
    for s, z in outline[1:-1]:
        assert math.hypot(s - 1.0, z - 0.34) == pytest.approx(0.42)


def test_a_polygon_inset_stands_in_from_every_edge_either_way_round() -> None:
    square = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for outline in (square, square[::-1]):
        inner = inset_polygon(outline, 0.1)
        assert sorted((round(s, 6), round(z, 6)) for s, z in inner) == [(0.1, 0.1), (0.1, 0.9), (0.9, 0.1), (0.9, 0.9)]


def test_a_line_is_parted_at_the_shut_lines_with_their_gap() -> None:
    line = [(0.0, 1.0), (1.0, 1.0), (3.0, 3.0)]
    parts = parted(line, [0.5, 2.0], gap=0.1)
    assert [(part[0][0], part[-1][0]) for part in parts] == [(0.0, 0.45), (0.55, 1.95), (2.05, 3.0)]
    assert parts[1][1] == (1.0, 1.0)                    # the line's own points are kept
    assert parts[2][0] == (2.05, 2.05)
