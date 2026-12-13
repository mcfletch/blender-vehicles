"""The driver's fit in the cabin and the cabin's fit in the car: judged from what the built car measured, and the figure and glass
the parts are placed by."""
from __future__ import annotations

import importlib
import math
import pathlib
from dataclasses import replace

import pytest

from vehicles.driver import LEG_SPREAD, RIM_SECTION, THIGH_RADIUS, figure, segment_distance, wheel_hub
from vehicles.fit import faults
from vehicles.greenhouse import Greenhouse
from vehicles.spec import Spec

CARS = sorted(p.parent.name for p in (pathlib.Path(__file__).resolve().parent.parent / 'cars').glob('*/__init__.py'))
EVERY_CAR = pytest.mark.parametrize('spec', [importlib.import_module('cars.' + car).SPEC for car in CARS], ids=lambda spec: spec.name)

SOUND = {'blocked': [], 'solid_glass': [], 'through_glass': {}, 'through_door': {}, 'column_gap': 0.0, 'wheel_legs': 0.02,
         'pedals_astray': []}


def _failed(found: dict) -> set[str]:
    return {check for check, holds, _measured, _fix in faults(found) if not holds}


def test_a_cabin_that_fits_passes() -> None:
    assert not _failed(SOUND)


@pytest.mark.parametrize('fault, check', [
    ({'blocked': [['dash', 12]]}, 'the driver sees the road'),
    ({'solid_glass': ['car.glass']}, 'the driver sees the road'),
    ({'through_glass': {'visor.left': 8}}, 'nothing inside stands through the glass'),
    ({'through_door': {'doorcard.left': 4}}, 'nothing inside stands through a door'),
    ({'wheel_legs': -0.012}, "the wheel is clear of the driver's legs"),
    ({'column_gap': 0.08}, 'the column reaches the wheel'),
    ({'pedals_astray': [['pedal.brake', 0.17, 0.04]]}, "the pedals are at the driver's feet"),
])
def test_each_fault_is_found(fault: dict, check: str) -> None:
    assert _failed({**SOUND, **fault}) == {check}


def test_the_distance_to_a_segment_is_to_its_nearest_point() -> None:
    assert segment_distance((1.0, 1.0), (0.0, 0.0), (2.0, 0.0)) == pytest.approx(1.0)
    assert segment_distance((5.0, 4.0), (0.0, 0.0), (2.0, 0.0)) == pytest.approx(5.0)


@EVERY_CAR
def test_the_rim_of_the_wheel_clears_the_thighs(spec: Spec) -> None:
    inside = spec.interior
    body = figure(inside)
    x, s, z = wheel_hub(inside)
    assert (x, s) == (inside.driver_x, inside.wheel_s) and z >= inside.wheel_z
    flat = math.radians(90.0 - inside.wheel_tilt)
    for k in range(36):
        a = math.tau * k / 36
        point = (x + inside.wheel_radius * math.cos(a), s - inside.wheel_radius * math.sin(a) * math.sin(flat),
                 z + inside.wheel_radius * math.sin(a) * math.cos(flat))
        for side in (-LEG_SPREAD, LEG_SPREAD):
            hip, knee = ((x + side, joint[1], joint[2]) for joint in (body.hip, body.knee))
            assert segment_distance(point, hip, knee) >= THIGH_RADIUS + RIM_SECTION


def test_a_low_wheel_is_raised() -> None:
    inside = importlib.import_module('cars.coupe50').SPEC.interior
    low = replace(inside, wheel_z=figure(inside).hip[2] + 0.08)        # through the legs
    assert wheel_hub(low)[2] > low.wheel_z


@EVERY_CAR
def test_the_glass_of_a_windshield_runs_back_towards_its_sides(spec: Spec) -> None:
    house = Greenhouse(spec.cabin)
    (foot_s, foot_z), (head_s, head_z) = spec.cabin.windshield
    assert house.glass_s(0.0, foot_z) == pytest.approx(foot_s, abs=1e-3)
    assert house.glass_s(0.0, head_z) == pytest.approx(head_s, abs=1e-3)
    assert house.glass_s(0.0, foot_z - 0.5) == pytest.approx(foot_s, abs=1e-3)
    middle = house.glass_s(0.0, spec.cabin.foot_z + 0.05)
    assert house.glass_s(0.5, spec.cabin.foot_z + 0.05) > middle
    assert house.glass_s(-0.5, spec.cabin.foot_z + 0.05) == house.glass_s(0.5, spec.cabin.foot_z + 0.05)
