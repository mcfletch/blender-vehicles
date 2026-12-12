"""The picture of woodgrain."""
from __future__ import annotations

import numpy as np

from vehicles.wood import grain


def test_the_grain_runs_along_the_picture_and_its_ends_meet() -> None:
    pixels = grain(256, 64)
    assert pixels.shape == (64, 256, 4) and pixels.min() >= 0.0 and pixels.max() <= 1.0
    across, down = (np.abs(np.diff(pixels[..., 0], axis=axis)).mean() for axis in (1, 0))
    assert across < 0.6 * down                               # lines along the width
    assert np.abs(pixels[:, 0] - pixels[:, -1]).mean() < 2 * across + 0.05
