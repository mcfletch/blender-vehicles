"""The greenhouse's surfaces: they meet edge to edge, and the roof is one smooth fall from its middle to the windows."""
from __future__ import annotations

import importlib
import pathlib
from dataclasses import replace

import numpy as np
import pytest

from vehicles.greenhouse import FRONT, MIDDLE, REAR, Greenhouse
from vehicles.spec import Spec
from vehicles.surface import section

CARS = sorted(p.parent.name for p in (pathlib.Path(__file__).resolve().parent.parent / 'cars').glob('*/__init__.py'))
HOUSES = pytest.mark.parametrize('spec', [importlib.import_module('cars.' + car).SPEC for car in CARS], ids=lambda spec: spec.name)


@HOUSES
def test_the_windows_side_edges_lie_on_the_walls(spec: Spec) -> None:
    house = Greenhouse(spec.cabin)
    _glass, paint = house.wall()
    assert house.windshield()[:, -1] == pytest.approx(paint[-1, :FRONT], abs=1e-6)
    assert house.backlight()[:, -1] == pytest.approx(paint[-1, -REAR:][::-1], abs=1e-6)


@HOUSES
def test_the_roof_meets_both_headers_and_both_walls(spec: Spec) -> None:
    house = Greenhouse(spec.cabin)
    roof = house.roof()
    _glass, paint = house.wall()
    assert roof[0] == pytest.approx(house.windshield()[-1], abs=1e-6)
    assert roof[-1] == pytest.approx(house.backlight()[-1], abs=1e-6)
    assert roof[:, -1] == pytest.approx(paint[-1, FRONT - 1:FRONT + MIDDLE - 1], abs=1e-6)


@HOUSES
def test_the_roof_falls_from_its_middle_to_each_side_without_a_dip(spec: Spec) -> None:
    roof = Greenhouse(spec.cabin).roof()
    middle = roof.shape[1] // 2
    for row in roof:
        heights = row[middle:, 2]
        assert np.all(np.diff(heights) <= 1e-9)


@HOUSES
def test_the_roof_line_has_one_crown(spec: Spec) -> None:
    roof = Greenhouse(spec.cabin).roof()
    heights = roof[:, roof.shape[1] // 2, 2]
    peak = int(np.argmax(heights))
    assert np.all(np.diff(heights[:peak + 1]) >= -1e-9) and np.all(np.diff(heights[peak:]) <= 1e-9)


@HOUSES
def test_the_side_glass_stays_under_the_roof_and_above_the_belt(spec: Spec) -> None:
    house = Greenhouse(spec.cabin)
    for s in house.stations():
        top = house.window_top(s)
        assert spec.cabin.foot_z <= top <= max(house.wall_top(s), spec.cabin.foot_z) + 1e-9


@HOUSES
def test_the_wall_leans_in_from_belt_to_eave(spec: Spec) -> None:
    house = Greenhouse(spec.cabin)
    s = 0.5 * (house.a_top + house.eave_end)
    assert house.x(s, spec.cabin.foot_z) > house.x(s, house.wall_top(s))


def _outer_x(half: list, z: float) -> float | None:
    """The outermost x of a half section at height ``z``, or None above or below it."""
    segments = zip(half, half[1:])
    xs = [x0 + (x1 - x0) * (z - z0) / (z1 - z0) for (x0, z0), (x1, z1) in segments if z0 != z1 and min(z0, z1) <= z <= max(z0, z1)]
    return max(xs, default=None)


@HOUSES
def test_the_body_stands_outside_the_foot_of_the_side_windows(spec: Spec) -> None:
    """A body side that grazes the greenhouse's foot is shaved through by the cut under it."""
    house = Greenhouse(spec.cabin)
    close = []
    for s in np.arange(house.a_foot + 0.05, spec.cabin.back_corner - 0.3, 0.05):
        if house.window_top(s) <= spec.cabin.foot_z:        # a blind wall may stand flush with the body: there is no glass
            continue
        half, _marks = section(spec.body, s)
        for drop in (0.03, 0.06, 0.10):
            x = _outer_x(half, spec.cabin.foot_z - drop)
            if x is not None and x < house.x(s, spec.cabin.foot_z) + 0.022:
                close.append((round(float(s), 2), drop, round(x, 3), round(house.x(s, spec.cabin.foot_z), 3)))
    assert not close


@HOUSES
def test_the_roof_turns_down_into_the_windshield_over_its_brow(spec: Spec) -> None:
    house = Greenhouse(spec.cabin)
    header_s, header_z = spec.cabin.windshield[1]
    foot_s, foot_z = spec.cabin.windshield[0]
    glass = (header_z - foot_z) / (header_s - foot_s)
    middle = house.roof()[:, house.roof().shape[1] // 2]
    slopes = np.diff(middle[:, 2]) / np.diff(middle[:, 1])
    within = slopes[middle[:-1, 1] < header_s + spec.cabin.brow]
    assert within[0] > 0.6 * glass                  # it leaves the header nearly along the glass
    assert len(within) >= 4
    assert np.all(np.diff(within) <= 0.05)          # and turns steadily over to the roof


def _top(half: list, x: float) -> float:
    """The highest point of a half section at ``x`` from the middle."""
    segments = zip(half, half[1:])
    zs = [z0 + (z1 - z0) * (x - x0) / (x1 - x0) for (x0, z0), (x1, z1) in segments if x0 != x1 and min(x0, x1) <= x <= max(x0, x1)]
    return max(zs, default=0.0)


@HOUSES
def test_the_end_windows_stand_above_the_metal_at_their_foot(spec: Spec) -> None:
    """A hood or deck higher than the glass foot comes through the glass as a saw-toothed edge."""
    house = Greenhouse(spec.cabin)
    through = []
    for name, pane in (('windshield', house.windshield()), ('backlight', house.backlight())):
        for x, s, z in pane[0]:
            over = _top(section(spec.body, s)[0], abs(x)) - z
            if over > 0.004:
                through.append((name, round(float(x), 2), round(float(s), 2), round(float(over), 3)))
    assert not through


def test_pillars_part_the_side_window_into_bays() -> None:
    cabin = next(importlib.import_module('cars.' + car).SPEC.cabin for car in CARS)
    house = Greenhouse(cabin)
    start, end = house.window_span()
    middle = 0.5 * (start + end)
    slanted = ((middle - 0.02, middle + 0.06), (middle - 0.12, middle - 0.04))      # at the belt, and at the window's top
    bays = Greenhouse(replace(cabin, pillars=(slanted,))).bays()
    assert len(bays) == 2
    front, rear = bays
    foot = cabin.foot_z
    assert max(s for s, z in front if z == foot) == pytest.approx(middle - 0.02)
    assert min(s for s, z in rear if z == foot) == pytest.approx(middle + 0.06)
    top = max(z for _s, z in front)
    assert max(s for s, z in front if z > top - 0.02) < middle - 0.06        # leaning forward as it rises
    for bay in bays:
        assert all(foot <= z <= house.window_top(s) + 1e-9 for s, z in bay)


def test_a_pillar_is_a_solid_section_from_the_belt_into_the_roof() -> None:
    cabin = importlib.import_module('cars.wagon79').SPEC.cabin
    g = Greenhouse(cabin)
    rings = g.pillar_rings(cabin.pillars[0], depth=0.05)
    heights = [ring[0][2] for ring in rings]
    assert heights[0] == pytest.approx(cabin.foot_z) and heights == sorted(heights)
    assert heights[-1] > g.window_top(rings[-1][0][1])
    for front_out, back_out, back_in, front_in in rings:
        assert front_out[1] < back_out[1]
        assert front_out[0] - front_in[0] == pytest.approx(0.05)
        assert back_out[0] - back_in[0] == pytest.approx(0.05)


@pytest.mark.parametrize('car', CARS)
def test_side_glass_is_curved_from_the_belt_to_its_top(car: str) -> None:
    cabin = importlib.import_module('cars.' + car).SPEC.cabin
    house = Greenhouse(cabin)
    start, end = house.window_span()
    s = 0.5 * (start + end)
    foot, top = cabin.foot_z, house.window_top(s)
    chord = 0.5 * (house.x(s, foot) + house.x(s, top))
    assert house.x(s, 0.5 * (foot + top)) - chord > 0.015


def test_a_snapped_window_keeps_a_column_at_each_corner_of_its_top() -> None:
    cabin = importlib.import_module('cars.coupe50').SPEC.cabin
    plain, snapped = Greenhouse(cabin), Greenhouse(replace(cabin, snap_window=True))
    assert len(snapped.stations()) == len(plain.stations())
    assert np.all(np.diff(snapped.stations()) > 0)
    inner = [s for s, _z in cabin.side_window if snapped.a_top < s < snapped.eave_end]
    for s in inner:
        assert np.min(np.abs(snapped.stations() - s)) < 1e-9, s


def test_the_tail_may_be_rounded_in_plan_apart_from_the_windshield() -> None:
    cabin = importlib.import_module('cars.coupe50').SPEC.cabin
    plain, rounder = Greenhouse(cabin), Greenhouse(replace(cabin, back_plan=(2.0, 2.0)))
    assert rounder.windshield() == pytest.approx(plain.windshield())
    u = 0.6
    header = cabin.backlight[1][0]
    assert abs(rounder.roof_point(u, 1.0)[1] - header) > abs(plain.roof_point(u, 1.0)[1] - header)
    assert rounder.backlight()[-1] == pytest.approx(rounder.roof()[-1], abs=1e-6)


def test_a_rounded_back_turns_into_the_walls() -> None:
    cabin = importlib.import_module('cars.coupe50').SPEC.cabin
    row = Greenhouse(replace(cabin, back_plan=(4.0, 4.0))).backlight()[0]
    (inner_x, inner_s, _), (x, s, _) = row[-2], row[-1]
    assert abs(s - inner_s) > 2 * abs(x - inner_x)       # all but running fore and aft where it meets the side
    assert s == pytest.approx(cabin.back_corner)


def test_a_window_ending_upright_has_a_column_either_side_of_its_edge() -> None:
    cabin = importlib.import_module('cars.fullvan75').SPEC.cabin
    house = Greenhouse(cabin)
    end = cabin.side_window[-1][0]
    stations = house.stations()
    inner, outer = max(s for s in stations if s < end), min(s for s in stations if s > end)
    assert outer - inner < 0.005
    assert house.window_top(inner) > cabin.foot_z + 0.3 and house.window_top(outer) == cabin.foot_z
