"""The greenhouse's plan: the roof's centre line and the side glass's top drawn from a cabin spec, and the cabin's outline seen
from above at any height. NumPy alone, so the shape can be checked outside Blender."""
from __future__ import annotations

import math

import numpy as np

from vehicles.profile import Point, catmull, line_at, smooth, superellipse
from vehicles.spec import Cabin

__all__ = ['Greenhouse']

#: The least room kept between the slices' front and rear corners, in metres.
_CORNER_ROOM = 0.00415
#: The least share of a slice's length its front corner stands behind the front end.
_CORNER_SHARE = 0.08


class Greenhouse:
    """The cabin spec's curves, drawn: the roof's centre line and the side glass's top, and where each crosses a height."""

    def __init__(self, cabin: Cabin) -> None:
        self.c = cabin
        self.roof = catmull(cabin.roof_line)
        self.side_glass_top = catmull(cabin.side_glass_top)
        self.apex = int(np.argmax([z for _, z in self.roof]))
        self.crown_z = self.roof[self.apex][1]

    def roof_ends(self, z: float) -> tuple[float, float]:
        """Where the roof's centre line crosses height ``z``: (front s, back s)."""
        front = self.roof[:self.apex + 1]
        back = self.roof[self.apex:][::-1]
        return (float(np.interp(z, [p for _, p in front], [s for s, _ in front])),
                float(np.interp(z, [p for _, p in back], [s for s, _ in back])))

    def taper(self, s: float) -> float:
        """How much narrower the greenhouse is at ``s`` than at the doors: it draws in behind the door glass, so the C pillars
        stand inboard of the rear fenders' crest."""
        c = self.c
        return 1.0 - c.taper * smooth((s - c.taper_from) / c.taper_length)

    def slice(self, z: float, counts: tuple[int, int, int] = (16, 12, 14)) -> list[Point]:
        """The cabin's plan outline at height ``z``, from the middle of the windshield round the right side to the middle of the
        backlight, as ``(x, s)``: a superellipse quarter at each end, the side straight between them."""
        c = self.c
        nf, ns, nr = counts
        q = min((z - c.foot_z) / (self.crown_z - c.foot_z), 1.0)
        w = c.half_width * (1 - c.tumblehome * q) * max(1 - q ** c.round, 0.0) ** (1 / c.round)
        front, back = self.roof_ends(z)
        corner = line_at(c.a_pillar, min(z, c.drip_z)) + c.corner_offset
        rear_corner = back - c.rear_corner_inset
        corner = min(corner, 0.5 * (front + rear_corner) - _CORNER_ROOM)
        # near the crown the roof's front end runs back past the A pillar's line; the corner stays behind it or the front folds
        corner = max(corner, front + _CORNER_SHARE * (back - front))
        rear_corner = min(max(rear_corner, corner + 2 * _CORNER_ROOM), back)
        corner = min(corner, rear_corner)
        e = 2.0 / c.plan_round
        pts = [(w * math.sin(t) ** e, front + (corner - front) * (1 - math.cos(t) ** e)) for t in np.linspace(0, math.pi / 2, nf + 1)]
        pts += [(w * self.taper(s), s) for s in np.linspace(corner, rear_corner, ns + 1)[1:-1]]
        wr = w * self.taper(rear_corner)
        pts += [(wr * math.sin(t) ** e, back + (rear_corner - back) * (1 - math.cos(t) ** e)) for t in np.linspace(math.pi / 2, 0, nr + 1)]
        return pts

    def backlight_outline(self, z_foot: float, z_top: float, n: int = 40) -> list[Point]:
        """``(x, z)`` of the backlight seen from behind: straight below its foot, a rounded arch above it narrowing to the top."""
        w0, w1 = self.c.backlight_half_width
        k = self.c.backlight_round
        arch = []
        for t in np.linspace(0, math.pi, n):
            u, v = superellipse(t, k)
            q = abs(v)
            arch.append((u * (w0 + (w1 - w0) * q), z_foot + q * (z_top - z_foot)))
        return [(-w0, z_foot - 0.5), (w0, z_foot - 0.5)] + arch
