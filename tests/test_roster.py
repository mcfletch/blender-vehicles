"""What holds for every car in ``cars/``."""
from __future__ import annotations

import importlib
import pathlib

import pytest

CARS_HERE = pathlib.Path(__file__).parents[1] / 'cars'
CARS = sorted(p.parent.name for p in CARS_HERE.glob('*/__init__.py'))


@pytest.mark.parametrize('name', CARS)
def test_the_driver_sits_on_the_left(name: str) -> None:
    """The cars are for North American roads; ``x`` is positive to the right."""
    assert importlib.import_module('cars.' + name).SPEC.interior.driver_x < 0


@pytest.mark.parametrize('name', CARS)
def test_the_fuel_flap_is_the_library_s_one(name: str) -> None:
    """A car has one filler, so no car draws a flap of its own where a loop over both sides would give it two."""
    for source in (CARS_HERE / name).glob('*.py'):
        assert "name('flap'" not in source.read_text(), 'use vehicles.parts.fuel_flap'


@pytest.mark.parametrize('name', CARS)
def test_the_steering_wheel_is_of_the_car_s_time(name: str) -> None:
    """The year is the two digits of the car's name. The horn-ring wheel is for cars to 1966, the padded one for 1967 on."""
    year = int(name[-2:])
    year += 1900 if year >= 30 else 2000
    style = importlib.import_module('cars.' + name).SPEC.interior.wheel_style
    assert style != 'classic' or year < 1967, 'a %d car wants a sport or padded wheel' % year
    assert style != 'padded' or year >= 1967, 'a %d car is too early for a padded wheel' % year
