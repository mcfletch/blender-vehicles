"""What holds for every car in ``cars/``."""
from __future__ import annotations

import importlib
import pathlib

import pytest

CARS = sorted(p.parent.name for p in (pathlib.Path(__file__).parents[1] / 'cars').glob('*/__init__.py'))


@pytest.mark.parametrize('name', CARS)
def test_the_driver_sits_on_the_left(name: str) -> None:
    """The cars are for North American roads; ``x`` is positive to the right."""
    assert importlib.import_module('cars.' + name).SPEC.interior.driver_x < 0
