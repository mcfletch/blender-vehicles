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
    """The visor reaching from ``inner`` to ``outer`` across the car, from 3 cm behind the header (further where a wrapped
    windshield runs back at ``outer``), each edge just under the lining at whichever of its ends the roof is lowest."""
    header_s, header_z = house.c.windshield[1]
    start = max(header_s + 0.03, house.glass_s(outer, header_z) + 0.02)

    def under(s: float) -> float:
        return min(roof_at(house, x, s) for x in (inner, outer)) - LINING - AIR - 0.5 * THICK

    return Stowed((start, under(start)), (start + DEPTH, under(start + DEPTH)))
