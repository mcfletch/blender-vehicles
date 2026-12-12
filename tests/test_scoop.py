"""The hood scoop's sections."""
from __future__ import annotations

import pytest

from vehicles.scoop import SUNK, ring
from vehicles.spec import Scoop

SHAPE = Scoop(front_s=0.8, back_s=1.6, half_width=0.3, height=0.08)


def test_the_mouth_stands_its_full_height_in_the_middle() -> None:
    middle = ring(SHAPE, 0.0)[20]
    assert middle == pytest.approx((0.0, 0.8, 0.08 - SUNK), abs=1e-9)


def test_the_edges_and_the_tail_lie_in_the_hood() -> None:
    for t in (0.0, 0.3, 0.7):
        section = ring(SHAPE, t)
        assert section[0][2] == pytest.approx(-SUNK) and section[-1][2] == pytest.approx(-SUNK)
    assert max(h for _x, _s, h in ring(SHAPE, 1.0)) == pytest.approx(-SUNK)


def test_it_falls_and_narrows_steadily_towards_the_tail() -> None:
    sections = [ring(SHAPE, k / 10) for k in range(11)]
    heights = [s[20][2] for s in sections]
    widths = [s[-1][0] for s in sections]
    assert all(b <= a for a, b in zip(heights, heights[1:]))
    assert all(b <= a for a, b in zip(widths, widths[1:]))
