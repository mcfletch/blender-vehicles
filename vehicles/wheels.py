"""The shape of an alloy wheel's spokes and of a tyre's sidewall. NumPy alone; :mod:`vehicles.parts` builds the wheel."""
from __future__ import annotations

import math

import numpy as np

__all__ = ['TREAD_SHARE', 'sidewall', 'spoke']


#: Where the sidewall turns into the tread, as a share of the tyre's radius.
TREAD_SHARE = 0.94
#: The sidewall's stations on a rim of 0.56 of the radius.
_NARROW = (0.56, 0.58, 0.66, 0.74, 0.84, 0.9, TREAD_SHARE)


def sidewall(rim: float) -> list[float]:
    """The radii, as shares of the tyre's, at which the sidewall of a tyre on a rim of share ``rim`` is drawn."""
    scale = (TREAD_SHARE - rim) / (TREAD_SHARE - _NARROW[0])
    return [rim + (share - _NARROW[0]) * scale for share in _NARROW]


def spoke(rim: float, turn: float) -> tuple[np.ndarray, list[list[int]]]:
    """One spoke of a wheel of rim radius ``rim``, pointing ``turn`` radians round the axle from +X: its vertices, ``(n, 3)``
    with Z out along the axle, and its faces, turned outward. It tapers from the hub to the rim and leans in as it goes."""
    #: (share of the rim's radius, half-width as a share of it, height of the face out along the axle)
    stations = ((0.2, 0.16, 0.103), (0.55, 0.11, 0.096), (0.98, 0.095, 0.088))
    thick = 0.024
    verts = []
    for share, half, z in stations:
        x, y = share * rim, half * rim
        verts += [(x, -y, z), (x, y, z), (x, y, z - thick), (x, -y, z - thick)]
    faces = []
    for k in range(len(stations) - 1):
        a, b = 4 * k, 4 * (k + 1)
        for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)):
            faces.append([a + i, b + i, b + j, a + j])
    last = 4 * (len(stations) - 1)
    faces += [[0, 1, 2, 3], [last + 3, last + 2, last + 1, last]]
    c, s = math.cos(turn), math.sin(turn)
    turned = np.asarray(verts, 'd') @ np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])
    return turned, faces
