"""How far off a camera stands so that the whole of a car is in the picture."""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

__all__ = ['SENSOR', 'distance']

#: The width of the camera's sensor, mm; the pictures are square.
SENSOR = 36.0


def distance(points: np.ndarray, direction: Sequence[float], lens: float, margin: float = 0.04) -> float:
    """The distance from the target, along ``direction``, at which a camera of ``lens`` mm looking back at the target has all
    of ``points`` (relative to the target, z up) inside its square picture, with ``margin`` of each half left clear."""
    towards = np.asarray(direction, float) / np.linalg.norm(direction)
    right = np.cross((0.0, 0.0, 1.0), towards)
    right /= np.linalg.norm(right)
    up = np.cross(towards, right)
    half = 0.5 * SENSOR / lens * (1.0 - margin)
    off = np.maximum(np.abs(points @ right), np.abs(points @ up))
    return float(np.max(points @ towards + off / half))
