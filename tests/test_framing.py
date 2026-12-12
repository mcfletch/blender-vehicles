"""How far off a camera stands so that the whole car is in the picture."""
from __future__ import annotations

import itertools

import numpy as np
import pytest

from vehicles.framing import distance

#: A car's box: 1.9 wide, 5 long, 1.5 high, about a target 0.75 up.
BOX = np.array(list(itertools.product((-0.95, 0.95), (-2.5, 2.5), (-0.75, 0.75))))


@pytest.mark.parametrize('direction', [(-0.72, 0.62, 0.22), (0.70, -0.62, 0.24), (0.0, 1.0, 0.08)])
def test_every_corner_is_inside_the_picture_and_one_touches_its_margin(direction) -> None:
    d = np.array(direction) / np.linalg.norm(direction)
    right = np.cross((0, 0, 1), d)
    right /= np.linalg.norm(right)
    up = np.cross(d, right)
    far = distance(BOX, direction, lens=70.0, margin=0.05)
    depth = far - BOX @ d
    reach = np.maximum(np.abs(BOX @ right), np.abs(BOX @ up)) / depth * 70.0 / 18.0      # 1 is the picture's edge
    assert reach.max() == pytest.approx(0.95)
