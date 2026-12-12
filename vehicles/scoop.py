"""A hood scoop's shape: a mouth facing forward and a back that swells out of the hood and fairs into it rearward. NumPy alone.

Heights are above the hood, which the builder reads under each point, so the
scoop follows whatever hood it stands on.
"""
from __future__ import annotations

import numpy as np

from vehicles.profile import smooth
from vehicles.spec import Scoop

__all__ = ['SUNK', 'ring']

#: How far the scoop's edge lies under the hood, so the two meet in a line rather than a shared face.
SUNK = 0.003


def ring(shape: Scoop, t: float, points: int = 41) -> list[tuple[float, float, float]]:
    """The section across the scoop a share ``t`` of the way from its mouth to its tail, as ``(x, s, height)``.

    Across, the section is flat-topped with steep shoulders at the mouth and
    softens to a low swell at the tail; along, the height holds behind the
    mouth and runs out to nothing with no edge.
    """
    s = shape.front_s + t * (shape.back_s - shape.front_s)
    half = shape.half_width * (1 - shape.narrowing * smooth(t))
    height = shape.height * max(1 - t * t, 0.0) ** 1.5
    shoulder = 0.45 + 1.4 * smooth(t)       # how the section leaves the hood: steep at the mouth, tangent at the tail
    out = []
    for u in np.sin(np.linspace(-np.pi / 2, np.pi / 2, points)):
        out.append((float(u) * half, s, height * float(max(1 - abs(u) ** 4, 0.0)) ** shoulder - SUNK))
    return out
