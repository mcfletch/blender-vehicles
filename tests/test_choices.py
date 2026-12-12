"""What a car states for itself and never takes by default: its fittings, and the size its type is."""
from __future__ import annotations

import importlib

import pytest

from tests.test_roster import CARS
from vehicles.checks import judge_size
from vehicles.spec import Interior

CHOICES = ('seat_style', 'upholstery', 'headrests', 'wheel_style', 'shifter', 'pedals')


@pytest.mark.parametrize('choice', CHOICES)
def test_an_interior_is_not_made_without_its_choices(choice: str) -> None:
    stated = dict(seat_style='bench', upholstery='vinyl', headrests=True, wheel_style='classic', shifter='column', pedals=2)
    del stated[choice]
    with pytest.raises(TypeError, match=choice):
        Interior(span=(1, 3), cut_top=1, half_width=0.8, seats=(2,), dash_s=1.2, dash_z=1, wheel_s=1.5, wheel_z=0.9, **stated)


@pytest.mark.parametrize('name', CARS)
def test_every_car_states_the_size_of_its_type(name: str) -> None:
    assert set(importlib.import_module('cars.' + name).SIZE) == {'length', 'wheelbase', 'height'}


def test_a_car_of_its_types_size_passes() -> None:
    type_ = {'length': 4.5, 'wheelbase': 2.7, 'height': 1.5}
    assert all(f.ok for f in judge_size({'length': 4.6, 'wheelbase': 2.66, 'height': 1.45}, type_))


@pytest.mark.parametrize('measure', ['length', 'wheelbase', 'height'])
def test_a_car_more_than_a_twentieth_off_its_types_size_fails(measure: str) -> None:
    type_ = {'length': 4.5, 'wheelbase': 2.7, 'height': 1.5}
    built = {**type_, measure: type_[measure] * 0.9}
    assert [f.check for f in judge_size(built, type_) if not f.ok] == ['the car is as %s as its type' % {
        'length': 'long', 'wheelbase': 'long in the wheelbase', 'height': 'tall'}[measure]]


def test_a_car_with_no_size_stated_fails() -> None:
    assert [f.ok for f in judge_size({'length': 4.5, 'wheelbase': 2.7, 'height': 1.5}, None)] == [False]
