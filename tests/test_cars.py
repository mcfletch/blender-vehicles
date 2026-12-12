"""Every car in cars/: the checks a new car's numbers have to pass before it is built."""
from __future__ import annotations

import importlib
import pathlib

import pytest

from vehicles.greenhouse import Greenhouse
from vehicles.profile import at
from vehicles.roundness import flat
from vehicles.spec import Spec
from vehicles.surface import body_half_width

CARS = sorted(p.parent.name for p in (pathlib.Path(__file__).resolve().parent.parent / 'cars').glob('*/__init__.py'))


@pytest.fixture(params=CARS)
def spec(request: pytest.FixtureRequest) -> Spec:
    return importlib.import_module('cars.' + request.param).SPEC


def test_the_cars_are_found() -> None:
    assert {'coupe50', 'muscle68'} <= set(CARS)


def test_the_drivers_head_clears_the_roof(spec: Spec) -> None:
    _x, s, z = spec.interior.eye()
    roof = Greenhouse(spec.cabin).roof_line
    over = max(rz for rs, rz in roof if abs(rs - s) < 0.1)
    assert over - z >= 0.15, (over, z)


def test_the_wheels_stand_inside_the_body_and_under_their_openings(spec: Spec) -> None:
    w = spec.wheels
    for s, outline in ((w.front_s, w.front_arch), (w.rear_s, w.rear_arch)):
        assert w.track + w.width / 2 <= body_half_width(spec.body, s, w.axle_z) + 0.01
        assert max(z for _s, z in outline) >= w.axle_z + 0.8 * w.radius
        assert min(p for p, _z in outline) < s < max(p for p, _z in outline)


def test_the_sides_stand_well_above_the_sill_and_the_cabin_on_the_belt(spec: Spec) -> None:
    b = spec.body
    for s in (0.05, b.length / 2, b.length - 0.05):
        assert at(b.bottom, s) + 0.3 < min(at(b.shoulder, s), at(b.fender, s))
    assert spec.cabin.foot_z <= at(b.fender, spec.doors.front) + 0.05


def test_the_metal_is_rounded(spec: Spec) -> None:
    assert not flat(spec)
