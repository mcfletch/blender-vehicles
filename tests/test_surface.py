"""The lower body's section across the car."""
from __future__ import annotations

import numpy as np
import pytest

from cars.coupe50 import SPEC
from vehicles.profile import at
from vehicles.surface import section

BODY = SPEC.body


def _top_inward(s: float) -> list[tuple[float, float]]:
    """The section's top at ``s`` from the fender crest in to the centre line."""
    half, marks = section(BODY, s)
    return half[marks['crest']:]


def test_section_closes_on_the_centre_line_at_floor_and_crown() -> None:
    for s in np.linspace(0.05, BODY.length - 0.05, 9):
        half, _marks = section(BODY, s)
        assert half[0] == pytest.approx((0.0, at(BODY.bottom, s)))
        assert half[-1] == pytest.approx((0.0, at(BODY.crown, s)))


def test_ahead_of_the_cowl_the_hood_has_its_shut_line_below_the_crest() -> None:
    top = _top_inward(0.7)
    heights = [z for _x, z in top]
    assert min(heights) < heights[0] - 0.015


def test_across_the_cowl_the_top_rises_steadily_from_the_crest_to_the_crown() -> None:
    start, end, blend = BODY.cowl
    for s in np.linspace(start + blend, end - blend, 6):
        heights = [z for _x, z in _top_inward(s)]
        assert all(b >= a - 1e-9 for a, b in zip(heights, heights[1:])), (s, heights)
