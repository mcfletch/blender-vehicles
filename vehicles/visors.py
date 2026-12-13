"""Where a sun visor is stowed: flat against the headliner behind the windshield's header. No Blender here."""
from __future__ import annotations

import math
from dataclasses import dataclass

from vehicles.bay import roof_at
from vehicles.greenhouse import Greenhouse

__all__ = ['DEPTH', 'THICK', 'Stowed', 'stowed']

#: A visor's size from front to back and through, metres.
DEPTH, THICK = 0.11, 0.015
#: From the roof's skin in to the lining's face, and the air between that and a stowed visor.
LINING, AIR = 0.012, 0.002


@dataclass(frozen=True)
class Stowed:
    """The middle of a visor's front and back edges, ``(s, z)``."""

    front: tuple[float, float]
    back: tuple[float, float]

    @property
    def tilt(self) -> float:
        """The angle its front edge stands above its back one, radians."""
        return math.atan2(self.front[1] - self.back[1], self.back[0] - self.front[0])


def stowed(house: Greenhouse, inner: float, outer: float) -> Stowed:
    """The visor reaching from ``inner`` to ``outer`` across the car, from 3 cm behind the header (further back where the side
    eaves begin later, or a wrapped windshield runs back at ``outer``), just under the lining at whichever of its ends the roof
    is lowest, and no higher anywhere along its depth where the roof sags between its front and back edges."""
    header_s, header_z = house.c.windshield[1]
    # behind where the side eaves begin too: ahead of that the roof is still turning down to the header
    start = max(header_s + 0.03, house.a_top + 0.04, house.glass_s(outer, header_z) + 0.02)

    def under(s: float) -> float:
        return min(roof_at(house, x, s) for x in (inner, outer)) - LINING - AIR - 0.5 * THICK

    front, back = under(start), under(start + DEPTH)
    sag = max(0.0, *(front + f * (back - front) - under(start + f * DEPTH) for f in (0.25, 0.5, 0.75)))
    return Stowed((start, front - sag), (start + DEPTH, back - sag))
