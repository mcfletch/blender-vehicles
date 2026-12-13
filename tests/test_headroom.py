"""The room over the occupants' heads (:func:`vehicles.headroom.headroom`)."""
from __future__ import annotations

import importlib
import math
import os
from dataclasses import replace

import pytest

from vehicles.headroom import (
    ADULT_EYE,
    HEAD_HALF,
    HEADREST_BEHIND,
    HEADREST_UP,
    LEAST,
    LEG_ROOM,
    LINING,
    SEAT_BACK,
    headrest_shift,
    headroom,
    least,
    over,
    seat_for_heads,
)

CARS = os.path.join(os.path.dirname(__file__), '..', 'cars')
BUILT = sorted(n for n in os.listdir(CARS) if os.path.isfile(os.path.join(CARS, n, '__init__.py')))


@pytest.mark.parametrize('row', (0, 1), ids=('front', 'back'))
@pytest.mark.parametrize('car', BUILT)
def test_a_seated_adult_s_head_clears_the_roof_and_the_window(car: str, row: int) -> None:
    spec = importlib.import_module('cars.' + car).SPEC
    room = headroom(spec, row)
    assert room is None or room >= least(spec, row)


@pytest.mark.parametrize('car', BUILT)
def test_the_driver_is_an_adult_and_the_whole_head_is_under_the_roof(car: str) -> None:
    spec = importlib.import_module('cars.' + car).SPEC
    inside = spec.interior
    _x, s, z = inside.head()
    assert inside.eye_height >= ADULT_EYE
    assert z + HEAD_HALF <= over(spec.cabin, s) - LINING - 0.02


@pytest.mark.parametrize('car', BUILT)
def test_a_headrest_stands_close_behind_the_driver_s_head(car: str) -> None:
    inside = importlib.import_module('cars.' + car).SPEC.interior
    if inside.headrests:
        along = inside.back_height + HEADREST_UP
        pad = inside.seats[0] + SEAT_BACK + along * math.sin(math.radians(inside.recline)) - headrest_shift(inside)
        assert pad - inside.head()[1] <= HEADREST_BEHIND + 0.01


def test_a_derived_back_seat_that_cannot_go_lower_moves_forward_under_the_roof() -> None:
    spec = importlib.import_module('cars.sedan76').SPEC
    inside = spec.interior
    front, back = inside.seats
    pushed = replace(spec, interior=replace(inside, seats=(front, back + 0.3), rear_drop=0.0, seat_height=0.09))
    assert headroom(pushed, 1) < LEAST[1]
    seated = seat_for_heads(pushed, sill=inside.floor_z, lowest=0.09)
    assert headroom(seated, 1) >= LEAST[1]
    assert seated.interior.seats[1] - front >= LEG_ROOM
