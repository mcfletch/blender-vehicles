"""How rounded a car's metal is, against the least a pressed panel has."""
from __future__ import annotations

from dataclasses import replace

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
