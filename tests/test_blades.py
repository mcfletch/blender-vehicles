"""The slim lamps and dark panels of a smooth car."""
from __future__ import annotations

import math

import numpy as np
import pytest

from tests.test_derive import _smooth, _wagon, _wagon_choices
from vehicles.blades import headlamp_opening, panels
from vehicles.derive import lamps
from vehicles.era import style
from vehicles.inventory import LIGHTS
from vehicles.surface import PAINT_LIP, hood_patch, raked, section


def _made():
    spec, choices = _smooth()
    return spec, choices, panels(spec, style(choices))


def test_every_lamp_a_game_switches_has_a_lens_and_the_cluster_parts_stand_down() -> None:
    spec, choices, found = _made()
    lit = [p.light for p in found if p.light]
    lit += ['%s.%s' % (kind, side) for kind in ('headlamp', 'turn.front') for side in ('left', 'right')]   # the openings'
    assert set(LIGHTS) <= set(lit) and len(lit) == len(set(lit))
    assert lamps(spec, choices) == []


def test_the_two_sides_are_mirror_images_and_the_names_say_which() -> None:
    _spec, _choices, found = _made()
    by_name = {p.name: p for p in found}
    assert len(by_name) == len(found)
    for name, right in by_name.items():
        if '.right' in name:
            left = by_name[name.replace('right', 'left')]
            assert left.xs == pytest.approx([-x for x in right.xs[::-1]])
            assert min(right.xs) >= 0.0 and max(left.xs) <= 0.0


def test_the_strips_stay_on_the_body_s_width_and_have_height() -> None:
    spec, _choices, found = _made()
    half = max(v for _s, v in spec.body.half_width)
    for panel in found:
        assert max(abs(x) for x in panel.xs) <= 0.9 * half, panel.name
        assert all(high > low for low, high in zip(panel.low, panel.high)), panel.name
        assert len(panel.xs) == len(panel.low) == len(panel.high)


def test_no_lens_lies_on_another() -> None:
    _spec, _choices, found = _made()
    lenses = [p for p in found if p.light]
    for i, one in enumerate(lenses):
        for other in lenses[i + 1:]:
            if one.end != other.end:
                continue
            apart_x = max(min(one.xs), min(other.xs)) >= min(max(one.xs), max(other.xs))
            over = min(max(one.high), max(other.high)) - max(min(one.low), min(other.low))
            if apart_x or over <= 0:
                continue
            for x in np.linspace(max(min(one.xs), min(other.xs)), min(max(one.xs), max(other.xs)), 30):
                low = max(np.interp(x, one.xs, one.low), np.interp(x, other.xs, other.low))
                high = min(np.interp(x, one.xs, one.high), np.interp(x, other.xs, other.high))
                assert high <= low, '%s lies on %s at %.2f' % (one.name, other.name, x)


def test_a_closed_nose_has_an_air_slot_and_one_with_a_grille_does_not() -> None:
    spec, choices, found = _made()
    assert any(p.name.startswith('slot') for p in found) and any(p.name.startswith('valance') for p in found)
    petrol, choices = _smooth(power='petrol')
    names = [p.name for p in panels(petrol, style(choices))]
    assert not any(n.startswith('slot') for n in names) and any(n.startswith('valance') for n in names)


def test_a_car_of_1979_wears_none() -> None:
    assert panels(_wagon(), style(_wagon_choices())) == []


def test_a_headlamp_is_an_opening_bounded_by_the_hood_s_own_lines() -> None:
    spec, choices = _smooth()
    lamp = headlamp_opening(spec, style(choices))
    grid = hood_patch(spec.body, lamp.front, lamp.inner_end, lamp.outer_end, cols=9, rows=13)
    assert grid.shape == (9, 13, 3)
    for x, s, z in grid[-1]:                              # its outer side lies along the shut line,
        half, marks = section(spec.body, _station(spec.body, x, s, z, 'lip_in'))
        assert (x, z) == pytest.approx(half[marks['lip_in']], abs=2e-3)
    for x, s, z in grid[0]:                               # and its inner a lip of paint outside the foot of the crease
        half, marks = section(spec.body, _station(spec.body, x, s, z, 'hood_step'))
        assert math.dist((x, z), half[marks['hood_step']]) == pytest.approx(PAINT_LIP, abs=2e-3)
    for x, s, z in grid.reshape(-1, 3):                   # none of it runs up over the crease's step
        half, marks = section(spec.body, _station(spec.body, x, s, z, 'hood_step'))
        assert x >= half[marks['hood_step']][0] - 2e-3
    assert (grid[:, :, 0] > 0).all()                       # the right-hand lamp
    assert grid[-1, -1, 1] > grid[0, -1, 1] + 0.1          # swept back further on its outer side
    assert lamp.depth >= 0.02


def test_a_car_with_other_lamps_has_no_opening_and_blade_lamps_are_not_strips() -> None:
    spec, choices = _smooth(headlamps='rectangular')
    assert headlamp_opening(spec, style(choices)) is None
    assert not any(p.name.startswith(('headlamp', 'turn.front')) for p in _made()[2])


def _station(body, x, s, z, key) -> float:
    """The station whose ``key`` point is drawn at ``(x, s, z)`` once the end is shaped."""
    low, high = 0.0, body.length
    for _ in range(50):
        middle = 0.5 * (low + high)
        half, marks = section(body, middle)
        px, pz = half[marks[key]]
        low, high = (middle, high) if raked(body, middle, pz, px) < s else (low, middle)
    return low
