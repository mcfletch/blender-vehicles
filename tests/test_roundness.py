"""How rounded a car's metal is, against the least a pressed panel has."""
from __future__ import annotations

from dataclasses import replace

import pytest

from cars.coupe50 import SPEC
from vehicles.roundness import LEAST, curves, flat
from vehicles.surface import raked, section

BODY = SPEC.body


def test_a_square_body_is_flat_everywhere_it_is_measured() -> None:
    square = replace(BODY, end_round=(0.0, 0.0), plan_round=(0.0, 0.0), end_bow=(0.0, 0.0), shoulder_radius=0.0)
    found = {name for name, _measured, _least, _knob in flat(replace(SPEC, body=square))}
    assert {'nose corners', 'tail corners', 'nose bow', 'tail bow', 'nose top roll'} <= set(found)      # the coupe's deck falls anyway


def test_rounding_shows_in_the_numbers() -> None:
    square = replace(SPEC, body=replace(BODY, end_round=(0.0, 0.0), plan_round=(0.0, 0.0), end_bow=(0.0, 0.0)))
    round_ = replace(SPEC, body=replace(BODY, end_round=(0.1, 0.1), plan_round=(0.2, 0.2), end_bow=(0.06, 0.05)))
    before, after = curves(square), curves(round_)
    for name in ('nose corners', 'tail corners', 'nose bow', 'tail bow', 'nose top roll', 'tail top roll'):
        assert after[name] > before[name] + 0.02, name
    assert set(after) == set(LEAST)


def test_a_bowed_end_sets_its_corners_back_from_its_middle() -> None:
    body = replace(BODY, end_bow=(0.06, 0.04), nose_rake=(), tail_rake=(), rake_length=0.3)
    wide = 0.5 * body.half_width[0][1]
    assert raked(body, 0.0, 0.7, 0.0) == 0.0
    assert 0.0 < raked(body, 0.0, 0.7, wide) < raked(body, 0.0, 0.7, 2 * wide)
    assert raked(body, body.length, 0.7, 2 * wide) < body.length
    assert raked(body, 2.0, 0.7, wide) == 2.0


def test_a_shoulder_radius_rounds_the_section_over_from_side_to_top() -> None:
    sharp, soft = (section(replace(BODY, shoulder_radius=r), 2.0)[0] for r in (0.0, 0.08))
    assert max(x for x, _z in soft) <= max(x for x, _z in sharp)
    crest = section(BODY, 2.0)[1]['crest']
    assert sharp[crest][0] - soft[crest][0] > 0.05
    assert sharp[crest][1] == soft[crest][1]                # the fender's line on the side view stays where it was drawn


def test_a_car_whose_back_window_reaches_the_tail_has_no_lid_to_crown() -> None:
    estate = replace(SPEC, cabin=replace(SPEC.cabin, backlight=((SPEC.body.length - 0.1, 1.0), SPEC.cabin.backlight[1])))
    assert 'lid crown' not in curves(estate)
    assert 'lid crown' in curves(SPEC)


def test_a_wall_that_carries_the_side_up_to_the_roof_is_part_of_its_lean() -> None:
    """A van's body side runs on into the greenhouse wall, so the side leans in all the way to the roof's edge."""
    body = replace(BODY, shoulder_radius=0.0, tumble=(0.45, 0.01, 0.15))
    car = replace(SPEC, body=body)
    assert curves(car)['side lean above'] < LEAST['side lean above'][0]     # the greenhouse stands well in: the body's own lean
    wide = max(x for x, _z in section(body, 0.5 * body.length)[0])
    flush = replace(SPEC.cabin, belt_half_width=[(0.0, wide - 0.015), (9.0, wide - 0.015)],
                    eave_half_width=[(0.0, wide - 0.12), (9.0, wide - 0.12)])
    assert curves(replace(car, cabin=flush))['side lean above'] == pytest.approx(0.12, abs=0.01)


def test_a_body_with_no_hood_shut_line_is_held_to_its_snout() -> None:
    cab = replace(SPEC.cabin, windshield=((0.4, SPEC.cabin.windshield[0][1]), SPEC.cabin.windshield[1]))
    car = replace(SPEC, body=replace(BODY, hood_shut=None), cabin=cab)
    assert 'hood crown' in curves(car)
    # measured ahead of the windshield's foot, not at a share of the length that lies under the glass
    def domed(at_s: float) -> float:
        crown = [(0.0, 0.8), (at_s - 0.1, 0.8), (at_s, 1.0), (at_s + 0.1, 0.8), (5.0, 0.8)]
        return curves(replace(car, body=replace(car.body, crown=crown, fender=[(0.0, 0.8), (5.0, 0.8)])))['hood crown']

    assert domed(0.3) > domed(0.15 * BODY.length) + 0.1
