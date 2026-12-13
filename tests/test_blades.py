"""The slim lamps and dark panels of a smooth car."""
from __future__ import annotations

import pytest

from tests.test_derive import _fastback, _wagon, _wagon_choices
from vehicles.blades import panels
from vehicles.derive import lamps
from vehicles.era import style
from vehicles.inventory import LIGHTS


def _made():
    spec, choices = _fastback()
    return spec, choices, panels(spec, style(choices))


def test_every_lamp_a_game_switches_has_a_lens_and_the_cluster_parts_stand_down() -> None:
    spec, choices, found = _made()
    lit = [p.light for p in found if p.light]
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
            import numpy as np
            for x in np.linspace(max(min(one.xs), min(other.xs)), min(max(one.xs), max(other.xs)), 30):
                low = max(np.interp(x, one.xs, one.low), np.interp(x, other.xs, other.low))
                high = min(np.interp(x, one.xs, one.high), np.interp(x, other.xs, other.high))
                assert high <= low, '%s lies on %s at %.2f' % (one.name, other.name, x)


def test_a_closed_nose_has_an_air_slot_and_one_with_a_grille_does_not() -> None:
    spec, choices, found = _made()
    assert any(p.name.startswith('slot') for p in found) and any(p.name.startswith('valance') for p in found)
    petrol, choices = _fastback(power='petrol')
    names = [p.name for p in panels(petrol, style(choices))]
    assert not any(n.startswith('slot') for n in names) and any(n.startswith('valance') for n in names)


def test_a_car_of_1979_wears_none() -> None:
    assert panels(_wagon(), style(_wagon_choices())) == []
