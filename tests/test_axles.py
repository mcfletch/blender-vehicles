"""Where a car's axles run (:mod:`vehicles.axles`) and how its wheels sit under its sides."""
from __future__ import annotations

import importlib
import os

import pytest

from vehicles.axles import axle
from vehicles.profile import at
from vehicles.spec import Wheels
from vehicles.surface import body_half_width

WHEELS = Wheels(front_s=1.0, rear_s=3.5, axle_z=0.35, radius=0.355, track=0.8, width=0.2,
                front_arch=[(0.6, 0.4), (1.4, 0.4)], rear_arch=[(3.1, 0.4), (3.9, 0.4)])
CARS = sorted(n for n in os.listdir(os.path.join(os.path.dirname(__file__), '..', 'cars'))
              if os.path.isfile(os.path.join(os.path.dirname(__file__), '..', 'cars', n, '__init__.py')))


def test_under_a_high_body_the_axle_runs_at_the_hubs_on_struts() -> None:
    line = axle(WHEELS, belly=0.47)
    assert line.z == pytest.approx(0.35) and line.strut_top == pytest.approx(0.47)


def test_under_a_low_body_the_axle_stays_below_it_with_no_struts() -> None:
    line = axle(WHEELS, belly=0.22)
    assert line.z == pytest.approx(0.20) and line.strut_top is None


def test_the_axle_reaches_into_each_wheel() -> None:
    assert axle(WHEELS, belly=0.3).reach > WHEELS.track - 0.5 * WHEELS.width


@pytest.mark.parametrize('car', CARS)
def test_each_tyre_stands_inside_the_side_of_the_body(car: str) -> None:
    spec = importlib.import_module('cars.' + car).SPEC
    w, body = spec.wheels, spec.body
    for s, arch in ((w.front_s, w.front_arch), (w.rear_s, w.rear_arch)):
        top = max(z for _s, z in arch)
        side = body_half_width(body, s, min(top + 0.02, at(body.fender, s) - 0.05))
        assert side - (w.track + 0.5 * w.width) >= 0.005
