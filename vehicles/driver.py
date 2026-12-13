"""The body in the driver's seat, as the cabin is laid out and judged round it. No Blender here.

Points are ``(x, s, z)``. The figure is what the ``cutaway`` view draws, what
the pedals are placed for (:mod:`vehicles.interior`) and what the gate holds the
wheel and the pedals to (:mod:`vehicles.fit`).
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from vehicles.spec import Interior

__all__ = ['LEG_SPREAD', 'RIM_SECTION', 'THIGH_RADIUS', 'Figure', 'figure', 'segment_distance', 'wheel_hub']

#: How far each leg's middle is to the side of the driver's, and how thick a thigh is from its middle, metres.
LEG_SPREAD, THIGH_RADIUS = 0.11, 0.07
#: The thickest rim's half-section, and the room left between a rim and a thigh, metres.
RIM_SECTION, RIM_ROOM = 0.018, 0.006

Point = tuple[float, float, float]


@dataclass(frozen=True)
class Figure:
    """A seated adult's joints on the car's centre line of the driver: the legs are ``LEG_SPREAD`` either side of it."""

    hip: Point
    shoulder: Point
    knee: Point
    heel: Point
    toe: Point


def figure(inside: Interior) -> Figure:
    """The driver sitting in ``inside``."""
    lean = math.radians(inside.recline)
    x = inside.driver_x
    hip_s, hip_z = inside.chest() + 0.13, inside.floor_z + inside.seat_height + 0.17
    heel_s, heel_z = inside.dash_s - 0.12, inside.floor_z + 0.1
    return Figure(hip=(x, hip_s, hip_z), shoulder=(x, hip_s + 0.56 * math.sin(lean), hip_z + 0.56 * math.cos(lean)),
                  knee=(x, hip_s - 0.42, hip_z + 0.07), heel=(x, heel_s, heel_z), toe=(x, heel_s - 0.13, heel_z + 0.02))


def segment_distance(point: Sequence[float], a: Sequence[float], b: Sequence[float]) -> float:
    """The distance from ``point`` to the segment from ``a`` to ``b``."""
    along = [q - p for p, q in zip(a, b)]
    share = sum((c - p) * d for c, p, d in zip(point, a, along)) / sum(d * d for d in along)
    share = min(max(share, 0.0), 1.0)
    return math.dist(point, [p + share * d for p, d in zip(a, along)])


def wheel_hub(inside: Interior) -> Point:
    """The steering wheel's hub: at ``Interior.wheel_s`` and ``wheel_z``, or as much higher as keeps the rim off the thighs."""
    body = figure(inside)
    flat = math.radians(90.0 - inside.wheel_tilt)
    legs = [[(x, s, z) for _x, s, z in (body.hip, body.knee)] for x in (inside.driver_x - LEG_SPREAD, inside.driver_x + LEG_SPREAD)]
    around = [math.tau * k / 72 for k in range(72)]
    z = inside.wheel_z
    while True:
        rim = [(inside.driver_x + inside.wheel_radius * math.cos(a), inside.wheel_s - inside.wheel_radius * math.sin(a) * math.sin(flat),
                z + inside.wheel_radius * math.sin(a) * math.cos(flat)) for a in around]
        if all(segment_distance(p, *leg) >= THIGH_RADIUS + RIM_SECTION + RIM_ROOM for p in rim for leg in legs):
            return inside.driver_x, inside.wheel_s, z
        z += 0.005
