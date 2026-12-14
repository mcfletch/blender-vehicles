"""The lower body's section across the car."""
from __future__ import annotations

import importlib
from dataclasses import replace

import numpy as np
import pytest

from cars.coupe50 import SPEC
from vehicles.profile import at
from vehicles.surface import cap_cuts, face, raked, section, stations

BODY = SPEC.body


def _top_inward(s: float) -> list[tuple[float, float]]:
    """The section's top at ``s`` from the fender crest in to the centre line."""
    half, marks = section(BODY, s)
    return half[marks['crest']:]


def test_section_closes_on_the_centre_line_at_floor_and_crown() -> None:
    for s in np.linspace(0.1, BODY.length - 0.1, 9):
        half, _marks = section(BODY, s)
        assert half[0] == pytest.approx((0.0, at(BODY.bottom, s)))
        assert half[-1] == pytest.approx((0.0, at(BODY.crown, s)))


def test_ahead_of_the_cowl_the_hood_has_its_shut_line_below_the_crest() -> None:
    top = _top_inward(0.7)
    heights = [z for _x, z in top]
    assert min(heights) < heights[0] - 0.015


def test_across_the_cowl_the_top_rises_steadily_from_the_crest_to_the_crown() -> None:
    start, end, blend = BODY.cowl
    for s in np.linspace(start + blend, end - blend, 6):
        heights = [z for _x, z in _top_inward(s)]
        assert all(b >= a - 1e-9 for a, b in zip(heights, heights[1:])), (s, heights)


def _extent(body, s: float) -> tuple[float, float, float]:
    half, _marks = section(body, s)
    return max(x for x, _z in half), min(z for _x, z in half), max(z for _x, z in half)


def test_a_rounded_end_pulls_the_section_in_from_every_side() -> None:
    square = replace(BODY, end_round=(0.0, 0.0), plan_round=(0.0, 0.0))
    rounded = replace(BODY, end_round=(0.08, 0.10), plan_round=(0.15, 0.12))
    for s, radius, plan in ((0.0, 0.08, 0.15), (BODY.length, 0.10, 0.12)):
        width, floor, top = _extent(square, s)
        width_in, floor_in, top_in = _extent(rounded, s)
        assert top - top_in == pytest.approx(radius, abs=0.005)
        assert floor_in - floor == pytest.approx(radius, abs=0.005)
        assert width - width_in == pytest.approx(plan, abs=0.02)


def test_a_rounded_end_leaves_the_middle_of_the_car_alone() -> None:
    rounded = replace(BODY, end_round=(0.08, 0.10), plan_round=(0.15, 0.12))
    assert section(rounded, 2.0) == section(replace(BODY, end_round=(0.0, 0.0), plan_round=(0.0, 0.0)), 2.0)


def test_stations_run_nose_to_tail_and_crowd_into_a_rounded_end() -> None:
    rounded = replace(BODY, end_round=(0.08, 0.0), plan_round=(0.0, 0.0))
    s = stations(rounded)
    steps = np.diff(s)
    assert s[0] == 0.0 and s[-1] == pytest.approx(BODY.length)
    assert steps.min() > 0.001
    assert steps[0] < 0.3 * BODY.length / BODY.stations
    assert np.count_nonzero(s < 0.08) >= 8


def test_the_fender_crest_holds_its_line_past_the_a_pillar() -> None:
    along = np.arange(0.4, 3.0, 0.05)
    across = []
    for s in along:
        half, marks = section(BODY, s)
        across.append(half[marks['crest']][0])
    assert np.abs(np.diff(across)).max() < 0.012


def test_a_raked_end_sets_the_low_part_of_the_nose_and_tail_back() -> None:
    body = replace(BODY, nose_rake=((0.45, 0.10), (0.55, 0.0)), tail_rake=((0.45, 0.07), (0.55, 0.0)), rake_length=0.3)
    assert raked(body, 0.0, 0.40) == pytest.approx(0.10)
    assert raked(body, 0.0, 0.50) == pytest.approx(0.05)
    assert raked(body, 0.0, 0.60) == 0.0
    assert raked(body, body.length, 0.40) == pytest.approx(body.length - 0.07)
    assert raked(body, 2.0, 0.40) == 2.0
    along = [raked(body, s, 0.40) for s in np.linspace(0.0, body.length, 400)]
    assert all(b > a for a, b in zip(along, along[1:]))


def _crosses(a, b, c, d) -> bool:
    turn = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0


@pytest.mark.parametrize('car', ['coupe50', 'muscle68'])
def test_no_section_of_the_body_crosses_itself(car: str) -> None:
    body = importlib.import_module('cars.' + car).SPEC.body
    crossed = []
    for s in stations(body):
        half, _marks = section(body, float(s))
        ring = half + [(-x, z) for x, z in reversed(half[1:-1])]
        n = len(ring)
        if any(_crosses(ring[i], ring[(i + 1) % n], ring[j], ring[(j + 1) % n])
               for i in range(n) for j in range(i + 2, n) if i or j != n - 1):
            crossed.append(round(float(s), 3))
    assert not crossed


def test_the_face_of_an_end_is_further_in_towards_a_rounded_corner() -> None:
    body = replace(BODY, plan_round=(0.2, 0.2), end_bow=(0.05, 0.05), end_round=(0.0, 0.0))
    for tail, inward in ((False, 1.0), (True, -1.0)):
        end = BODY.length if tail else 0.0
        middle, corner = face(body, 0.0, 0.8, tail), face(body, 0.95 * at(body.half_width, end), 0.8, tail)
        assert middle == pytest.approx(end, abs=0.005)
        assert inward * (corner - middle) > 0.05


def test_the_face_is_none_beside_the_car() -> None:
    assert face(BODY, 2.0, 0.6) is None


def test_the_grid_closing_an_end_is_fine_just_under_its_top() -> None:
    cuts = cap_cuts(0.2, 0.7, -0.8, 0.8, fine=True)
    rows = sorted(value for axis, value, _above in cuts if axis == 2)
    steps = np.diff(rows)
    assert steps[np.array(rows[1:]) > 0.7 - 0.05].max() <= 0.0051        # the band under the top
    assert steps[np.array(rows[1:]) < 0.6].min() >= 0.0199               # coarse below, for the triangles
    columns = [(value, above) for axis, value, above in cuts if axis == 0]
    fine = sorted(value for value, _above in columns)
    assert np.diff(fine).max() <= 0.0101                                 # halved in the band
    assert all(above == pytest.approx(0.64) for _value, above in columns if above > -np.inf)


def test_an_end_under_its_own_bumpers_has_an_even_coarse_grid() -> None:
    cuts = cap_cuts(0.2, 0.7, -0.8, 0.8)
    assert all(above == -np.inf for _axis, _value, above in cuts)
    axes = [axis for axis, _value, _above in cuts]
    assert axes == sorted(axes)                  # the columns, then the rows: the order sets the mesh's
    for axis in (0, 2):
        assert np.diff([value for a, value, _above in cuts if a == axis]).min() >= 0.0199
