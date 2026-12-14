"""A car drawn from its trace and a few choices, held against the one drawn by hand from the same trace."""
from __future__ import annotations

import copy
import importlib
import json
import pathlib

import numpy as np
import pytest

from cars.wagon79 import SPEC as HAND
from vehicles.derive import LID_DROP, Choices, derive, lamps, on_end
from vehicles.greenhouse import Greenhouse
from vehicles.modernise import end_profile
from vehicles.profile import at
from vehicles.roundness import flat
from vehicles.surface import face, hood_end, section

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
    low = {**TRACE, 'lines': {key: [[px, py + 0.25 * max(0, 640 - py)] for px, py in points] for key, points in TRACE['lines'].items()}}
    inside = derive('wagon79', low, _wagon_choices()).interior
    # the dash is at least 0.1 m deep above the 0.385 m the feet need, which a low car's sill leaves it
    assert inside.dash_z - 0.1 >= inside.floor_z + 0.385 - 1e-9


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


def _derived(name: str, **change):
    trace = json.loads((HERE / 'references' / name / 'contours.json').read_text())
    size = dict(length=3.65, wheelbase=2.35, height=1.38)
    choices = _wagon_choices(size=size, **change)
    return derive(name, trace, choices), choices


CARS_TRACED = [('wagon79', {}), ('hatch79', dict(body='hatchback', doors=2, headlamps='rectangular'))]


@pytest.mark.parametrize('name, change', CARS_TRACED)
def test_every_lamp_lies_flat_on_the_body_s_end(name: str, change: dict) -> None:
    spec, choices = _derived(name, **change)
    found = lamps(spec, choices)
    assert {lamp.name for lamp in found} == {'headlamp', 'turn.front', 'turn.rear', 'tail', 'reverse'}
    for lamp in found:
        tail = lamp.end == 'tail'
        corners = [face(spec.body, lamp.x + dx * 0.5 * lamp.width, lamp.z + dz * 0.5 * lamp.height, tail=tail)
                   for dx in (-1, 1) for dz in (-1, 1)]
        assert None not in corners, '%s stands out over the body' % lamp.name
        assert lamp.s == pytest.approx(max(corners) if tail else min(corners)), '%s is buried' % lamp.name
        assert max(corners) - min(corners) <= 0.061, '%s is on a slope' % lamp.name


@pytest.mark.parametrize('name, change', CARS_TRACED)
def test_the_dash_stays_under_the_windshield(name: str, change: dict) -> None:
    spec, _choices = _derived(name, **change)
    assert spec.interior.dash_z + 0.095 <= spec.cabin.windshield[0][1] + 1e-9


def test_a_hatch_s_back_runs_in_one_line_from_the_roof_to_the_tail() -> None:
    spec, _choices = _derived('hatch79', body='hatchback', doors=2)
    foot_s, foot_z = spec.cabin.backlight[0]
    # on the traced line of the tail: (3.42, 0.89) on the pictured car, a few centimetres short of its end
    assert foot_s >= spec.body.length - 0.08
    # its back wall goes down into the body: two surfaces side by side at the belt cut through each other in a ragged line
    assert foot_z <= spec.belt_z - 0.04
    assert at(spec.body.crown, foot_s - 0.03) >= foot_z, 'a gap under the back window'
    assert face(spec.body, 0.0, foot_z - 0.03, tail=True) >= foot_s - 0.02, 'the body stops short of the wall above it'


def test_the_boot_lid_does_not_rise_above_the_back_window_s_foot() -> None:
    spec, _choices = _derived('wagon79', body='saloon')
    for s in np.linspace(spec.cabin.backlight[0][0] + 0.02, spec.body.length - 0.05, 8):
        assert at(spec.body.crown, s) <= spec.cabin.backlight[0][1] + 1e-9


@pytest.mark.parametrize('name, change', CARS_TRACED)
def test_no_lamp_overlaps_another_or_the_tailgate(name: str, change: dict) -> None:
    spec, choices = _derived(name, **change)
    found = lamps(spec, choices)
    for i, one in enumerate(found):
        for other in found[i + 1:]:
            if one.end == other.end:
                apart = max(abs(one.x - other.x) - 0.5 * (one.width + other.width),
                            abs(one.z - other.z) - 0.5 * (one.height + other.height))
                assert apart >= -1e-9, '%s lies on %s' % (one.name, other.name)
        if one.end == 'tail':
            assert one.x - 0.5 * one.width >= spec.doors.tailgate.half_width, '%s crosses the tailgate' % one.name


@pytest.mark.parametrize('name, change', CARS_TRACED)
def test_every_lamp_stands_above_its_bumper(name: str, change: dict) -> None:
    spec, choices = _derived(name, **change)
    for lamp in lamps(spec, choices):
        top = (spec.bumper.rear_z if lamp.end == 'tail' else spec.bumper.front_z) + 0.075
        assert lamp.z - 0.5 * lamp.height >= top - 0.005, '%s is behind the bumper' % lamp.name


def test_an_estate_s_back_window_stands_on_its_tail_however_far_ahead_it_was_traced() -> None:
    ahead = {**TRACE['lines'], 'backlight': [[px - 60, py] for px, py in TRACE['lines']['backlight']]}
    size = dict(length=3.65, wheelbase=2.35, height=1.38)
    spec = derive('wagon79', {**TRACE, 'lines': ahead}, _wagon_choices(size=size))
    foot_s, foot_z = spec.cabin.backlight[0]
    end = face(spec.body, 0.0, foot_z - 0.03, tail=True)
    assert end - foot_s <= 0.06, 'the body stands %.2f m out behind the glass' % (end - foot_s)
    assert at(spec.body.crown, foot_s - 0.02) >= foot_z, 'a gap under the back window'


def test_a_boot_lid_is_crowned_between_the_fenders() -> None:
    trace = json.loads((HERE / 'references' / 'sedan76' / 'contours.json').read_text())
    size = dict(length=5.09, wheelbase=2.95, height=1.57)
    spec = derive('sedan76', trace, Choices(body='saloon', doors=4, year=1976, paint='#132447', size=size))
    assert 'lid crown' not in [name for name, *_rest in flat(spec)]


def test_whitewalls_go_by_the_year_unless_the_picture_says() -> None:
    assert _wagon(year=1958).wheels.whitewall and not _wagon(year=1979).wheels.whitewall
    assert _wagon(year=1979, whitewalls=True).wheels.whitewall
    assert not _wagon(year=1958, whitewalls=False).wheels.whitewall


# -- a car of the 2020s ----------------------------------------------------------------------------------------------------

def _smooth(**change):
    """A saloon of the 2020s, electric, drawn from the wagon's trace."""
    choices = _wagon_choices(**{'body': 'saloon', 'year': 2024, 'power': 'electric', 'roof': '#101014', **change})
    return derive('wagon79', TRACE, choices), choices


def test_a_smooth_car_has_no_grille_bumpers_or_pipe_and_says_so() -> None:
    spec, _choices = _smooth()
    assert spec.grille is None and spec.bumper.integral and spec.trim.exhaust_x == () and not spec.trim.badges
    assert set(spec.waived) == {'grille', 'exhaust', 'front badge', 'rear badge', 'front bumper', 'rear bumper'}
    assert (spec.doors.handle_style, spec.mirror, spec.interior.dash_style) == ('flush', 'pod', 'screens')
    assert spec.wheels.hubcap == 'aero' and spec.wheels.rim > 0.7 and spec.cabin.surround == 'rubber'


def test_an_older_car_is_as_it_was_drawn() -> None:
    spec = _wagon()
    assert spec.grille is not None and not spec.bumper.integral and spec.waived == {}
    assert (spec.wheels.rim, spec.doors.handle_style, spec.interior.window_cranks, spec.cabin.surround) == (0.56, 'bar', True, 'chrome')


def test_a_roof_of_its_own_colour() -> None:
    spec, _choices = _smooth()
    assert spec.cabin.roof == 'roof' and spec.colours['roof'][2] < 0.01 and spec.finishes['roof']['rough'] > 0.3
    assert _wagon().cabin.roof == 'paint'


@pytest.mark.parametrize('year', [1979, 2024])
def test_the_crest_read_off_the_hood_rises_to_the_door_without_a_dip(year: int) -> None:
    lines = dict(TRACE['lines'])
    del lines['fender line']
    lines['hood'] = [[px, py + (12 if k == len(lines['hood']) - 2 else 0)] for k, (px, py) in enumerate(lines['hood'])]
    spec = derive('wagon79', {**TRACE, 'lines': lines}, _wagon_choices(year=year))
    heights = [at(spec.body.fender, s) for s in np.arange(0.0, spec.doors.front + 0.3, 0.05)]
    assert np.all(np.diff(heights) >= -1e-9)


@pytest.mark.parametrize('end, station', [('front', 0), ('rear', -1)])
def test_an_end_that_is_its_own_bumper_reaches_down_to_where_the_bumper_was_traced(end: str, station: int) -> None:
    spec, _choices = _smooth()
    outline = TRACE['lines']['nose' if end == 'front' else 'tail'] + TRACE['lines'][end + ' bumper']
    lowest = (TRACE['ground_py'] - max(py for _px, py in outline)) * TRACE['mpp']
    assert spec.body.bottom[station][1] == pytest.approx(max(lowest, 0.2 if end == 'front' else 0.24))


def test_a_smooth_car_s_metal_is_rounded() -> None:
    spec, _choices = _smooth()
    assert flat(spec) == []


def test_an_end_that_is_its_own_bumper_follows_its_traced_outline() -> None:
    made = end_profile([(0.07, 0.76), (0.01, 0.55), (0.0, 0.5), (0.3, 0.25)], 0.0)
    assert made[0] == (0.25, 0.1) and made[-1] == (0.76, 0.07)
    for z, back in ((0.5, 0.0), (0.55, 0.01)):
        assert at(made, z) == pytest.approx(back, abs=0.012)
    spec, _choices = _smooth()
    assert spec.body.nose_rake and spec.body.tail_rake
    assert spec.body.bottom[0][1] < spec.body.crown[0][1] - 0.3


def test_a_painted_end_curves_one_way_with_no_hollow_and_no_kink() -> None:
    # a nose with a step traced between the bumper's foot and its face, at 0.41
    made = end_profile([(0.07, 0.76), (0.03, 0.69), (0.005, 0.59), (0.005, 0.48), (0.027, 0.41), (0.009, 0.28), (0.064, 0.22)], 0.0)
    z, back = (np.array(v) for v in zip(*made))
    turns = np.diff(np.diff(back) / np.diff(z))
    assert (turns >= -1e-6).all()
    assert turns.max() < 0.35
    assert at(made, 0.41) <= 0.01


def test_a_windshield_foot_traced_under_the_hood_is_set_on_it() -> None:
    low = copy.deepcopy(TRACE)
    foot = max(low['lines']['windshield'], key=lambda point: point[1])
    foot[1] += 8                                            # 3 cm down the picture
    spec = derive('wagon79', low, _wagon_choices())
    s, z = spec.cabin.windshield[0]
    assert at(spec.body.crown, s) - z <= 0.004


def test_every_hood_is_pressed_flatter_in_its_years_and_curved_outside_them() -> None:
    flat_one, curved = _wagon(year=1979).body.hood_form, _wagon(year=2024).body.hood_form
    assert flat_one.flat < curved.flat and _wagon(year=1950).body.hood_form == curved
    assert _wagon(hood='curved').body.hood_form == curved
    ridged = _wagon(hood='ridged')
    assert ridged.body.hood_form.ridge > 0 and ridged.grille.peak > 0 and ridged.grille.peak_rise > 0
    assert ridged.grille.top_z + ridged.grille.peak_rise < at(ridged.body.crown, 0.1)


def test_a_creased_car_s_nose_has_a_sharp_top_edge_and_a_curved_one_s_does_not() -> None:
    assert _derived('wagon79', body='saloon', year=1975)[0].body.nose_edge
    assert not _derived('wagon79', body='saloon', year=2020)[0].body.nose_edge


@pytest.mark.parametrize('car', ['sedan76', 'compact84'])
def test_the_wings_beside_a_boot_lid_stand_no_more_than_its_crown_below_it(car: str) -> None:
    body = importlib.import_module('cars.' + car).SPEC.body
    foot = importlib.import_module('cars.' + car).SPEC.cabin.backlight[0][0]
    for s in np.linspace(foot + 0.05, body.length - 0.25, 6):
        assert at(body.crown, s) - at(body.fender, s) <= LID_DROP + 0.01


@pytest.mark.parametrize('car', ['hatch79', 'compact84'])
def test_a_crease_pressed_in_the_side_stays_below_the_top_of_the_wing(car: str) -> None:
    spec = importlib.import_module('cars.' + car).SPEC
    assert spec.swages
    for s, z in spec.swages[0]:
        assert z <= at(spec.body.fender, s) - 0.015


def test_a_small_hatch_has_a_flat_hood_and_a_black_grille_tall_enough_to_see() -> None:
    spec = importlib.import_module('cars.hatch79').SPEC
    form, grille = spec.body.hood_form, spec.grille
    assert not form.ridge and not grille.peak and form.flat <= 0.15 and form.drop <= 0.008
    assert grille.top_z - grille.foot_z >= 0.085
    assert grille.finish == 'trim' and grille.surround == 'plastic'
    assert spec.trim.badge_z == pytest.approx(0.5 * (grille.foot_z + grille.top_z))      # no room for it above the grille


DERIVED = ['compact84', 'coupe72', 'evsedan24', 'hatch79', 'sedan76', 'suv90']


@pytest.mark.parametrize('car', DERIVED)
def test_the_hood_s_edge_and_creases_run_from_the_nose_to_the_windshield_with_no_divot(car: str) -> None:
    body = importlib.import_module('cars.' + car).SPEC.body
    along = np.linspace(0.2, hood_end(body) - 0.05, 24)
    sections = [section(body, float(s)) for s in along]
    for line in ('groove', 'hood_crease'):
        heights = [half[marks[line]][1] for half, marks in sections if line in marks]
        if heights:
            slopes = np.diff(heights) / np.diff(along)
            # a line may bend over, getting less steep; it does not turn back up
            assert max(slopes[k] - slopes[:k + 1].min() for k in range(len(slopes))) <= 0.1, line


@pytest.mark.parametrize('car', DERIVED)
def test_a_crease_pressed_along_the_side_is_long_enough_to_draw(car):
    for line in importlib.import_module('cars.' + car).SPEC.swages:
        assert len(line) > 1 and line[-1][0] - line[0][0] >= 0.4
