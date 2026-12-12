"""The shape of an upholstered cushion: one contoured surface, padded, bolstered and sewn in shallow channels."""
from __future__ import annotations

import numpy as np
import pytest

from vehicles.upholstery import CHANNEL, padding


def _top(rings: np.ndarray, station: int, x: float) -> float:
    """The height of the upper face of the section at ``station`` above ``x``."""
    ring = rings[station]
    upper = ring[:int(np.argmax(ring[:, 0])) + 1]      # a section runs across its face first, then back underneath
    return float(np.interp(x, upper[:, 0], upper[:, 2]))


def test_a_cushion_fills_the_size_asked_of_it() -> None:
    rings = padding(0.5, 0.48, 0.12, bolster=0.05)
    assert np.ptp(rings[..., 0]) == pytest.approx(0.5, abs=0.005)
    assert np.ptp(rings[..., 1]) == pytest.approx(0.48, abs=0.005)
    assert rings[..., 2].min() == pytest.approx(-0.06, abs=0.002)


def test_the_sides_stand_above_the_middle_by_the_bolster() -> None:
    rings = padding(0.5, 0.48, 0.12, bolster=0.05)
    mid = len(rings) // 2
    assert _top(rings, mid, 0.205) - _top(rings, mid, 0.0) == pytest.approx(0.05, abs=0.012)
    assert _top(rings, mid, 0.249) < _top(rings, mid, 0.205)      # and roll over at the edge


def test_channels_are_shallow_creases_in_the_one_surface() -> None:
    sewn = padding(0.5, 0.48, 0.12, channels=5)
    mid = len(sewn) // 2
    xs = np.linspace(-0.12, 0.12, 400)
    heights = np.array([_top(sewn, mid, x) for x in xs])
    dips = (heights[1:-1] < heights[:-2]) & (heights[1:-1] < heights[2:])
    assert dips.sum() >= 3
    assert heights.max() - heights.min() <= CHANNEL + 0.004


def test_the_two_sides_are_alike_and_the_ends_rounded() -> None:
    rings = padding(0.5, 0.48, 0.12, bolster=0.04, channels=5)
    mid = len(rings) // 2
    for x in (0.03, 0.11, 0.2):
        assert _top(rings, mid, x) == pytest.approx(_top(rings, mid, -x), abs=1e-6)
    assert _top(rings, 0, 0.0) < _top(rings, mid, 0.0)
    assert np.ptp(rings[0][:, 0]) < np.ptp(rings[mid][:, 0])
