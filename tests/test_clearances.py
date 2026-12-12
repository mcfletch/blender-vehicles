"""The room round a driver's head and under a car's ends, judged from what the built car measured."""
from __future__ import annotations

import importlib

import pytest

from vehicles.checks import HEAD_RADIUS, judge_clearances

SOUND = {'head': {'clearance': 0.2, 'nearest': 'car.cabin', 'up': None}, 'hang': {'below': 0.03, 'part': 'car.chassis.exhaust2'}}


def _failed(found: dict) -> set[str]:
    return {f.check for f in judge_clearances(found) if not f.ok}


def test_a_car_with_room_passes() -> None:
    assert not _failed(SOUND)


def test_something_inside_the_head_envelope_is_found() -> None:
    crowded = {**SOUND, 'head': {'clearance': HEAD_RADIUS - 0.02, 'nearest': 'car.top', 'up': 0.0}}
    assert _failed(crowded) == {"the driver's head has room"}


def test_an_undercarriage_hanging_below_an_end_is_found() -> None:
    assert _failed({**SOUND, 'hang': {'below': 0.15, 'part': 'car.chassis.tank'}}) == {'nothing hangs below the ends'}


def test_the_head_is_the_one_the_cutaway_shows() -> None:
    inside = importlib.import_module('cars.coupe50').SPEC.interior
    x, s, z = inside.head()
    eye_x, eye_s, eye_z = inside.eye()
    assert (x, s, z) == pytest.approx((eye_x, eye_s + 0.0725, eye_z - 0.02))
    assert HEAD_RADIUS == pytest.approx(0.14)
