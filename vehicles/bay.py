"""The shape of a van's load bay: the bulkhead's outline inside the walls and the roof. NumPy alone."""
from __future__ import annotations

import numpy as np

from vehicles.greenhouse import Greenhouse
from vehicles.profile import Point
from vehicles.spec import Spec

__all__ = ['LINING', 'STIFFENER', 'back_at', 'bulkhead_outline', 'roof_at', 'stiffener_stations']

#: How far inside the painted skin the load bay's linings and bulkhead stand.
LINING = 0.025
#: Half the fore-and-aft width of an upright or a roof bow.
STIFFENER = 0.035


def roof_at(house: Greenhouse, x: float, s: float) -> float:
    """The height of the roof at ``(x, s)`` behind the windows' headers."""
    c = house.c
    edge, middle = house.eave_z(s), house.spine_z(s)
    share = min(abs(x) / house.x(s, edge), 1.0)
    return float(edge + (middle - edge) * max(1 - share ** c.crown, 0.0) ** c.shoulder)


def back_at(house: Greenhouse, x: float, z: float) -> float:
    """The ``s`` of the back window, or the panel in its place, at ``x`` across and height ``z``."""
    grid = house.backlight()
    right = grid[:, grid.shape[1] // 2:]
    columns = right.shape[1]
    widths = [float(right[:, c, 0].mean()) for c in range(columns)]
    along = [float(np.interp(z, right[:, c, 2], right[:, c, 1])) for c in range(columns)]
    return float(np.interp(abs(x), widths, along))


def stiffener_stations(spec: Spec, count: int) -> list[float]:
    """The ``s`` of ``count`` uprights or bows, evenly from behind the bulkhead to the last that fits under the roof ahead of the
    back of the shell."""
    bay, house = spec.bay, Greenhouse(spec.cabin)
    assert bay is not None
    first, last = bay.bulkhead_s + 0.12, bay.end_s - 0.1
    for _ in range(3):          # the roof, and so the height the back is read at, depends on the station itself
        wide = house.x(last, house.eave_z(last)) - LINING
        room = min(back_at(house, x, roof_at(house, x, last) - LINING) for x in np.linspace(0.0, wide, 9))
        last = min(last, room - STIFFENER - 0.01)
    return [float(s) for s in np.linspace(first, last, max(count, 2))]


def bulkhead_outline(spec: Spec) -> list[Point]:
    """The bulkhead seen from behind, ``(x, z)``, clockwise from the foot of its right side: up the inside of the body to the
    belt, up the greenhouse's wall to the eave, over the roof and down the left side."""
    bay, house = spec.bay, Greenhouse(spec.cabin)
    assert bay is not None
    s, belt = bay.bulkhead_s, spec.cabin.foot_z
    edge = house.eave_z(s)
    half = min(spec.interior.half_width, house.x(s, belt)) - 0.004
    right = [(half, bay.floor_z), (half, belt - 0.02)]
    right += [(float(house.x(s, z)) - LINING, float(z)) for z in np.linspace(belt, edge, 8)]
    widest = house.x(s, edge) - LINING
    right += [(float(x), roof_at(house, x, s) - LINING - 0.01) for x in np.linspace(widest - 0.01, 0.02, 12)]
    return right + [(-x, z) for x, z in reversed(right)]
