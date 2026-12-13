"""The body's top under the glass."""
from __future__ import annotations

import importlib
from dataclasses import replace

import pytest

from vehicles.surface import section


@pytest.mark.parametrize('over', [0.0, -1e-12, 1e-12])
def test_the_top_under_the_glass_has_no_groove_where_the_crown_is_level_with_the_fenders(over: float) -> None:
    """The two heights are the same number read from two tables, equal to within rounding."""
    body = importlib.import_module('cars.sedan76').SPEC.body
    start, end, blend = body.cowl
    level = replace(body, fender=((0.0, 1.0), (body.length, 1.0)), crown=((0.0, 1.0 + over), (body.length, 1.0 + over)))
    half, marks = section(level, 0.5 * (start + end))
    assert min(z for _x, z in half[marks['crest']:]) >= 1.0 - 1e-9
