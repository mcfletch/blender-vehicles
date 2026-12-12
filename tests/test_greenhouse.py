"""The greenhouse's plan slices."""
from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from cars.coupe50 import SPEC
from vehicles.greenhouse import Greenhouse

HOUSE = Greenhouse(SPEC.cabin)


def _heights() -> np.ndarray:
    return np.linspace(SPEC.cabin.foot_z, HOUSE.crown_z, 30)


def test_each_slice_runs_from_the_windshield_back_to_the_backlight_without_doubling_back() -> None:
    for z in _heights():
        s = [p[1] for p in HOUSE.slice(z)]
        assert all(b >= a - 1e-9 for a, b in zip(s, s[1:])), z


def test_each_slice_is_no_wider_than_the_cabin_and_narrows_towards_the_crown() -> None:
    widths = [max(x for x, _s in HOUSE.slice(z)) for z in _heights()]
    assert widths[0] == pytest.approx(SPEC.cabin.half_width, rel=0.02)
    assert all(b <= a + 1e-9 for a, b in zip(widths, widths[1:]))


def test_roof_ends_meet_at_the_crown() -> None:
    front, back = HOUSE.roof_ends(HOUSE.crown_z)
    assert front == pytest.approx(back)


def test_a_pillar_line_ahead_of_the_roof_leaves_the_slices_front_corner_behind_its_front() -> None:
    (s0, z0), (s1, z1) = SPEC.cabin.a_pillar
    house = Greenhouse(dataclasses.replace(SPEC.cabin, a_pillar=((s0 - 0.5, z0), (s1 - 0.5, z1))))
    for z in _heights():
        s = [p[1] for p in house.slice(z)]
        assert all(b >= a - 1e-9 for a, b in zip(s, s[1:])), z
