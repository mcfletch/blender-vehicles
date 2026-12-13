"""A car drawn from its trace and a few choices, held against the one drawn by hand from the same trace."""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pytest

from cars.wagon79 import SPEC as HAND
from vehicles.derive import Choices, derive, on_end
from vehicles.greenhouse import Greenhouse
from vehicles.profile import at
from vehicles.surface import section

HERE = pathlib.Path(__file__).resolve().parents[1]
TRACE = json.loads((HERE / 'references' / 'wagon79' / 'contours.json').read_text())
SIZE = dict(length=4.95, wheelbase=2.95, height=1.55)


def _wagon_choices(**change) -> Choices:
    return Choices(**{'body': 'estate', 'doors': 4, 'year': 1979, 'paint': '#5a1020', 'size': SIZE, **change})


def _wagon(**change):
    return derive('wagon79', TRACE, _wagon_choices(**change))


def test_the_wheels_are_where_the_arches_were_traced() -> None:
    wheels, hand = _wagon().wheels, HAND.wheels
    assert (wheels.front_s, wheels.rear_s) == pytest.approx((hand.front_s, hand.rear_s), abs=0.05)
    assert wheels.radius == pytest.approx(hand.radius, abs=0.02)


def test_the_body_and_glass_come_out_close_to_the_hand_drawn_car() -> None:
    spec = _wagon()
    assert spec.body.length == pytest.approx(HAND.body.length, abs=0.06)
    assert spec.belt_z == pytest.approx(HAND.belt_z, abs=0.02)
    for mine, theirs in ((spec.cabin.windshield, HAND.cabin.windshield), (spec.cabin.a_pillar, HAND.cabin.a_pillar),
                         (spec.cabin.backlight, HAND.cabin.backlight)):
        for a, b in zip(mine, theirs):
            assert a == pytest.approx(b, abs=0.1)
    for s in (1.6, 2.5, 3.5):
        assert at(spec.body.fender, s) == pytest.approx(at(HAND.body.fender, s), abs=0.05)
        assert at(spec.body.half_width, s) == pytest.approx(at(HAND.body.half_width, s), abs=0.06)


def test_the_crest_stays_by_the_belt_under_the_windows_whatever_the_trace_says() -> None:
    spec = _wagon()
    for s in (spec.doors.front + 0.1, spec.doors.rear - 0.1):
        assert spec.belt_z - 0.05 <= at(spec.body.fender, s) <= spec.belt_z


def test_the_seats_and_controls_are_placed_for_a_driver() -> None:
    inside, hand = _wagon().interior, HAND.interior
    assert inside.seats == pytest.approx(hand.seats, abs=0.2) and len(inside.seats) == 2
    assert inside.dash_s == pytest.approx(hand.dash_s, abs=0.15)
    assert inside.wheel_s < inside.seats[0] and inside.floor_z + inside.seat_height < inside.wheel_z < inside.dash_z


def test_the_year_chooses_what_is_of_its_time() -> None:
    old, new = _wagon(year=1958).interior, _wagon(year=1979).interior
    assert (old.wheel_style, old.headrests) == ('classic', False)
    assert (new.wheel_style, new.headrests) == ('padded', True)


def test_the_kind_of_body_decides_the_doors_and_the_tail() -> None:
    estate, saloon = _wagon(), _wagon(body='saloon')
    assert estate.doors.tailgate is not None and estate.body.trunk_shut is None and estate.doors.second is not None
    assert saloon.doors.tailgate is None and saloon.body.trunk_shut is not None
    assert _wagon(doors=2).doors.second is None


def test_the_paint_is_given_as_the_colour_seen() -> None:
    red, green, blue, alpha = _wagon(paint='#ff8000').colours['paint']
    assert (red, alpha) == (1.0, 1.0) and green == pytest.approx(0.216, abs=0.002) and blue == 0.0


def test_a_missing_line_is_named() -> None:
    lines = {k: v for k, v in TRACE['lines'].items() if k != 'front arch'}
    with pytest.raises(ValueError, match='front arch'):
        derive('wagon79', {**TRACE, 'lines': lines}, Choices(body='estate', doors=4, year=1979, paint='#ffffff', size=SIZE))


@pytest.mark.parametrize('tail', [False, True])
def test_a_lamp_asked_for_above_the_end_is_brought_down_onto_it(tail: bool) -> None:
    body = _wagon().body
    s, z = on_end(body, 0.6, 1.4, tail)
    assert z < 1.1 and (body.length - s if tail else s) < 0.25
    assert on_end(body, 0.6, 0.65, tail)[1] == pytest.approx(0.65)


@pytest.mark.parametrize('sloppy', [0, -12])
def test_paint_is_left_round_the_side_window_however_closely_it_was_traced(sloppy: int) -> None:
    lines = dict(TRACE['lines'])
    lines['side window'] = [[px, py + sloppy] for px, py in lines['side window']] + [[970, 474]]     # to the roof, and the back glass
    cabin = derive('wagon79', {**TRACE, 'lines': lines}, _wagon_choices()).cabin
    (s0, z0), (s1, z1) = cabin.backlight
    for s, z in cabin.side_window:
        assert z <= at(cabin.roof_line, s) - 0.079 or s < cabin.roof_line[0][0]
        assert s <= s0 + (s1 - s0) * (z - z0) / (z1 - z0) - 0.059
    assert cabin.a_pillar[1][1] <= cabin.windshield[1][1] - 0.01
    assert cabin.windshield[1][0] < cabin.eave[0][0] + 0.001 and cabin.eave[-1][0] <= s1


def test_a_bumper_traced_along_its_top_or_down_its_face_sits_at_the_same_height() -> None:
    along = {**TRACE['lines'], 'front bumper': [[24, 575], [40, 575], [60, 575]]}
    down = {**TRACE['lines'], 'front bumper': [[24, 575], [24, 592], [26, 610]]}
    heights = [derive('wagon79', {**TRACE, 'lines': lines}, _wagon_choices()).bumper.front_z for lines in (along, down)]
    assert heights[0] == pytest.approx(heights[1], abs=0.03)


def test_the_dash_stays_above_the_driver_s_shins_in_a_low_car() -> None:
    low = {**TRACE, 'lines': {key: [[px, py + 0.45 * max(0, 640 - py)] for px, py in points] for key, points in TRACE['lines'].items()}}
    inside = derive('wagon79', low, _wagon_choices()).interior
    assert inside.dash_z - 0.22 >= inside.floor_z + 0.38 - 1e-9


@pytest.mark.parametrize('name, choices', [('wagon79', dict(body='estate', doors=4)), ('hatch79', dict(body='hatchback', doors=2))])
def test_what_the_library_asks_of_every_car_holds_for_a_derived_one(name: str, choices: dict) -> None:
    trace = json.loads((HERE / 'references' / name / 'contours.json').read_text())
    spec = derive(name, trace, _wagon_choices(size=dict(length=3.65, wheelbase=2.35, height=1.38), **choices))
    heights = Greenhouse(spec.cabin).roof()[:, Greenhouse(spec.cabin).roof().shape[1] // 2, 2]
    peak = int(np.argmax(heights))
    assert np.all(np.diff(heights[:peak + 1]) >= -1e-9) and np.all(np.diff(heights[peak:]) <= 1e-9), 'one crown'
    body = spec.body
    for s in np.linspace(0.05, body.length - 0.05, 12):
        assert at(body.bottom, s) + 0.3 < min(at(body.shoulder, s), at(body.fender, s)), 'the sides stand above the sill'
    house = Greenhouse(spec.cabin)
    for s in np.arange(house.a_foot + 0.05, spec.cabin.back_corner - 0.3, 0.05):
        half, _marks = section(body, s)
        for drop in (0.03, 0.06, 0.1):
            widths = [x0 + (x1 - x0) * (spec.cabin.foot_z - drop - z0) / (z1 - z0) for (x0, z0), (x1, z1) in zip(half, half[1:])
                      if z0 != z1 and min(z0, z1) <= spec.cabin.foot_z - drop <= max(z0, z1)]
            assert not widths or max(widths) >= house.x(s, spec.cabin.foot_z) + 0.022, 'the body clears the glass'
