"""Where an axle runs under a car. No Blender here.

An axle joins the middles of its two wheels. Under a body whose bottom line is
below the wheel's middle it keeps just under that line, out of the cabin; under
a higher body it hangs on a strut each side.
"""
from __future__ import annotations

from dataclasses import dataclass

from vehicles.spec import Wheels

__all__ = ['Axle', 'axle']

#: How far under the bottom line a low car's axle runs, metres.
UNDER = 0.02
#: The least drop from the body to the axle that shows, and takes a strut.
SHOWS = 0.05


@dataclass(frozen=True)
class Axle:
    """An axle at height ``z``, ``reach`` out each side of the middle, with struts up to ``strut_top`` where there are any."""

    z: float
    reach: float
    strut_top: float | None


def axle(wheels: Wheels, belly: float) -> Axle:
    """The axle under a body whose underside is ``belly`` high there."""
    z = min(wheels.axle_z, belly - UNDER)
    return Axle(z=z, reach=wheels.track - 0.5 * wheels.width + 0.03, strut_top=belly if belly - z > SHOWS else None)
