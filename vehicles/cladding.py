"""The outlines of plastic cladding on the side view: a flare round each wheel opening, and the band along the body's foot
between them. NumPy alone; :mod:`vehicles.dressing` builds them."""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from vehicles.profile import Point, catmull

__all__ = ['band', 'flare']

#: Points along a flare.
_ALONG = 64


def flare(arch: Sequence[Point], width: float, foot: float) -> tuple[np.ndarray, np.ndarray]:
    """The inner and outer edges, ``(n, 2)`` of ``(s, z)`` front to back, of a flare ``width`` across round the wheel opening
    ``arch``, its legs carried down to the height ``foot``."""
    path = [(float(s), float(z)) for s, z in catmull(sorted(arch), 6)]
    if path[0][1] > foot:
        path.insert(0, (path[0][0], foot))
    if path[-1][1] > foot:
        path.append((path[-1][0], foot))
    points = np.asarray(path, 'd')
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
    t = np.linspace(0.0, run[-1], _ALONG)
    inner = np.stack([np.interp(t, run, points[:, k]) for k in (0, 1)], axis=1)
    along = np.gradient(inner, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    outer = inner + width * np.stack([-along[:, 1], along[:, 0]], axis=1)
    inner[:, 1], outer[:, 1] = np.maximum(inner[:, 1], foot), np.maximum(outer[:, 1], foot)
    return inner, outer


def band(front: Sequence[Point], rear: Sequence[Point], width: float, foot: float) -> tuple[float, float]:
    """The ``s`` the lower cladding runs between: from the outer edge of the front opening's flare to that of the rear's."""
    lap = 0.01                      # under each flare's edge
    start = float(flare(front, width, foot)[0][:, 0].max()) + width - lap
    end = float(flare(rear, width, foot)[0][:, 0].min()) - width + lap
    return start, end
