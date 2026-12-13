"""The room over the occupants' heads (:func:`vehicles.headroom.headroom`)."""
from __future__ import annotations

import importlib
import math
import os

import pytest

from vehicles.headroom import (
    ADULT_EYE,
    HEAD_HALF,
    HEADREST_BEHIND,
    HEADREST_UP,
    LINING,
    SEAT_BACK,
    headrest_shift,
    headroom,
    least,
    over,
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
