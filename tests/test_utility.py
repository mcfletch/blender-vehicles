"""A sport utility, and the parts of its period, drawn from a trace and the choices alone."""
from __future__ import annotations

import pytest

from tests import test_greenhouse as roofs
from vehicles.derive import Choices, derive, lamps
from vehicles.profile import at
from vehicles.surface import face

#: A side picture of a four-door sport utility: a near-upright tail, and no deck to trace.
TRACE = {'mpp': 0.0049, 'nose_px': 40, 'ground_py': 727, 'lines': {
    'roof': [[470, 384], [520, 380], [600, 379], [700, 379], [800, 379], [880, 380], [905, 382]],
    'windshield': [[337, 468], [370, 440], [400, 414], [428, 394], [450, 384]],
    'backlight': [[913, 468], [918, 420], [906, 388]],
    'side window': [[402, 470], [422, 428], [446, 402], [480, 393], [530, 391], [640, 388], [725, 390], [900, 388], [912, 468]],
    'belt': [[400, 480], [650, 479], [900, 478]],
    'hood': [[63, 518], [100, 500], [160, 490], [220, 481], [320, 468]],
    'nose': [[63, 520], [62, 546], [64, 568]],
    'tail': [[930, 400], [948, 440], [958, 478], [965, 520], [968, 565]],
    'sill': [[330, 636], [560, 636], [690, 640]],
    'fender line': [[70, 512], [200, 526], [300, 530]],
    'front arch': [[125, 640], [140, 600], [165, 570], [212, 556], [255, 562], [282, 590], [300, 625]],
    'rear arch': [[698, 630], [712, 596], [740, 566], [782, 555], [822, 560], [850, 582], [862, 622]],
    'front bumper': [[46, 574], [40, 598], [44, 620]],
    'rear bumper': [[988, 572], [993, 596], [988, 616]]}}

SIZE = dict(length=4.60, wheelbase=2.80, height=1.72)


def _choices(**change) -> Choices:
    return Choices(**{'body': 'utility', 'doors': 4, 'year': 1990, 'paint': '#1e4a3a', 'size': SIZE,
                      'headlamps': 'rectangular', **change})


def _car(**change):
    return derive('suv90', TRACE, _choices(**change))


def test_a_utility_has_its_cladding_rails_alloys_and_tailgate() -> None:
    spec = _car()
    assert spec.doors.tailgate is not None and spec.body.trunk_shut is None
    assert spec.cladding is not None and spec.wheels.hubcap == 'alloy' and spec.wheels.whitewall is None
    assert spec.rack is not None and spec.rack.material == 'trim'
    assert spec.rack.front > spec.cabin.windshield[1][0] and spec.rack.back < spec.cabin.backlight[1][0]


def test_an_estate_has_none_of_them_unless_asked() -> None:
    plain = _car(body='estate', year=1979)
    assert (plain.cladding, plain.rack, plain.wheels.hubcap) == (None, None, 'dish')
    asked = _car(body='estate', cladding=True, rails=True, wheels='alloy')
    assert asked.cladding is not None and asked.rack is not None and asked.wheels.hubcap == 'alloy'


def test_the_lower_cladding_stops_below_the_door_handles_and_above_the_sill() -> None:
    spec = _car()
    sill = at(spec.body.bottom, 0.5 * spec.body.length)
    assert sill + 0.2 < spec.cladding.top_z < spec.doors.handle[0][1] - 0.2


def test_the_parts_are_of_the_car_s_years() -> None:
    old, new = _car(body='estate', year=1979), _car(body='estate', year=1990)
    assert (old.bright, old.mirror, old.grille.finish, old.grille.surround) == ('chrome', 'round', 'chrome', 'chrome')
    assert (old.cabin.surround, old.cabin.a_pillar_radius) == ('chrome', 0.016)
    assert (new.bright, new.mirror, new.grille.finish, new.grille.surround) == ('plastic', 'box', 'trim', 'trim')
    assert (new.cabin.surround, new.cabin.a_pillar_radius) == ('rubber', None)
    assert new.bumper.material == 'trim' and 'seat' in new.colours and 'seat' not in old.colours
    assert (old.interior.dash, new.interior.dash) == ('paint', 'interior')


def test_the_colour_of_the_plastic_is_a_choice() -> None:
    assert _car(trim='#000000').colours['trim'] == (0.0, 0.0, 0.0, 1.0)
    assert 0.03 < _car().colours['trim'][0] < 0.15          # a dark grey when not said


def test_a_utility_s_tyres_leave_room_under_their_arches() -> None:
    spec = _car()
    crown = max(z for _s, z in spec.wheels.front_arch)
    assert crown - 2 * spec.wheels.radius == pytest.approx(0.1, abs=0.03)
    half = at(spec.body.half_width, spec.wheels.front_s)
    assert half - 0.03 <= spec.wheels.track + 0.5 * spec.wheels.width <= half + 0.01


@pytest.mark.parametrize('body', ['utility', 'estate'])
def test_with_no_deck_traced_the_back_window_follows_the_tail(body: str) -> None:
    spec = _car(body=body)
    (foot_s, foot_z), (head_s, _head_z) = spec.cabin.backlight
    assert foot_s >= spec.body.length - 0.1, 'a shelf of body behind the back window'
    assert foot_z <= spec.belt_z - 0.02
    assert head_s < foot_s - 0.08, 'the tail leans in as it rises'


def test_the_bumpers_reach_the_wheel_openings() -> None:
    spec = _car()
    assert spec.bumper.wrap[0] == pytest.approx(min(s for s, _z in spec.wheels.front_arch), abs=0.08)
    assert spec.bumper.wrap[1] == pytest.approx(max(s for s, _z in spec.wheels.rear_arch), abs=0.08)


def test_the_tail_lamps_of_a_tall_car_stand_from_the_bumper_to_the_belt() -> None:
    choices = _choices()
    spec = derive('suv90', TRACE, choices)
    rear = [lamp for lamp in lamps(spec, choices) if lamp.end == 'tail']
    top = max(lamp.z + 0.5 * lamp.height for lamp in rear)
    foot = min(lamp.z - 0.5 * lamp.height for lamp in rear)
    assert top >= spec.belt_z - 0.11 and top - foot >= 0.3
    assert min(lamp.x - 0.5 * lamp.width for lamp in rear) >= spec.doors.tailgate.half_width


@pytest.mark.parametrize('year', [1979, 1990])
def test_every_lamp_lies_on_the_end_clear_of_the_bumper_and_the_grille(year: int) -> None:
    choices = _choices(year=year)
    spec = derive('suv90', TRACE, choices)
    found = lamps(spec, choices)
    half_bar = max(z for _x, z in spec.bumper.section)
    for i, lamp in enumerate(found):
        tail = lamp.end == 'tail'
        corners = [face(spec.body, lamp.x + dx * 0.5 * lamp.width, lamp.z + dz * 0.5 * lamp.height, tail=tail)
                   for dx in (-1, 1) for dz in (-1, 1)]
        assert None not in corners, lamp.name
        assert lamp.z - 0.5 * lamp.height >= (spec.bumper.rear_z if tail else spec.bumper.front_z) + half_bar - 0.011, lamp.name
        if not tail:
            assert lamp.x - 0.5 * lamp.width >= spec.grille.half_width, lamp.name
        for other in found[i + 1:]:
            if other.end == lamp.end:
                assert max(abs(lamp.x - other.x) - 0.5 * (lamp.width + other.width),
                           abs(lamp.z - other.z) - 0.5 * (lamp.height + other.height)) >= -1e-9, (lamp.name, other.name)


@pytest.mark.parametrize('check', [roofs.test_the_roof_falls_from_its_middle_to_each_side_without_a_dip,
                                   roofs.test_the_roof_line_has_one_crown,
                                   roofs.test_the_roof_turns_down_into_the_windshield_over_its_brow],
                         ids=['falls to the sides', 'one crown', 'brow'])
def test_the_roof_is_sound_where_the_trace_brings_the_glass_up_to_it(check) -> None:
    check(_car())


def test_the_back_window_s_header_is_no_lower_than_the_roof_s_edge() -> None:
    cabin = _car().cabin
    assert cabin.backlight[1][1] >= cabin.eave[-1][1]
