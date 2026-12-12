"""The curves and tables a car is drawn with, in NumPy alone.

A car is drawn in metres: ``s`` along the car from the front of the body,
increasing rearward, and ``z`` above the ground. A table is a list of ``(s,
value)`` points read with :func:`at`; a line on the side view is a list of
``(s, z)`` points. Nothing here imports Blender, so the drawing can be checked
and tested outside it.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

Point = tuple[float, float]
Table = Sequence[Point]

__all__ = ['Picture', 'Point', 'Table', 'along', 'arch', 'at', 'catmull', 'line_at', 'smooth', 'superellipse']


def smooth(t: float) -> float:
    """``t`` clamped to 0..1 and eased in and out (smoothstep)."""
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def at(table: Table, x: float) -> float:
    """``table`` read at ``x`` along a monotone cubic through its points.

    The curve is smooth and does not overshoot between points, so a table that
    rises and levels off stays level. ``x`` outside the table reads its end
    value. The reading is unchanged by scaling or shifting either axis, which is
    what lets a table traced in picture pixels be converted to metres point by
    point.
    """
    xs, vs = (np.asarray(c, 'd') for c in zip(*table))
    x = min(max(float(x), xs[0]), xs[-1])
    k = int(np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2))
    h = np.diff(xs)
    d = np.diff(vs) / h
    m = np.empty_like(vs)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    t = (x - xs[k]) / h[k]
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return float(h00 * vs[k] + h10 * h[k] * m[k] + h01 * vs[k + 1] + h11 * h[k] * m[k + 1])


def catmull(points: Sequence[Point], per: int = 12) -> list[Point]:
    """A smooth curve through ``points`` as ``per`` points a span (uniform Catmull-Rom, ends repeated)."""
    pts = [points[0], *points, points[-1]]
    out: list[Point] = []
    for k in range(1, len(pts) - 2):
        p0, p1, p2, p3 = (np.asarray(pts[k + j], 'd') for j in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, per, endpoint=False):
            p = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            out.append((float(p[0]), float(p[1])))
    out.append((float(points[-1][0]), float(points[-1][1])))
    return out


def along(points: Sequence[Point], n: int) -> list[Point]:
    """``n`` points evenly spaced along the polyline ``points``."""
    pts = np.asarray(points, 'd')
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    t = np.linspace(0.0, run[-1], n)
    return [(float(a), float(b)) for a, b in zip(np.interp(t, run, pts[:, 0]), np.interp(t, run, pts[:, 1]))]


def arch(s: float, z: float, radius: float, foot: float, n: int = 13) -> list[Point]:
    """A wheel opening on the side view: straight up from ``foot`` ahead of the wheel centre ``(s, z)``, over it on a circle of
    ``radius`` in ``n`` points, and straight down to ``foot`` behind it."""
    over = [(s - radius * math.cos(t), z + radius * math.sin(t)) for t in np.linspace(0.0, math.pi, n)]
    return [(s - radius, foot), *over, (s + radius, foot)]


def line_at(line: tuple[Point, Point], z: float) -> float:
    """``s`` where the straight line through the two ``(s, z)`` points of ``line`` is at height ``z``."""
    (s0, z0), (s1, z1) = line
    return s0 + (s1 - s0) * (z - z0) / (z1 - z0)


def superellipse(t: float, exponent: float) -> Point:
    """The point at angle ``t`` of the unit superellipse ``|x|^n + |y|^n = 1``, with ``n`` = 2 / ``exponent``.

    ``exponent`` 1 is a circle; smaller values square the corners off.
    """
    c, s = math.cos(t), math.sin(t)
    return math.copysign(abs(c) ** exponent, c), math.copysign(abs(s) ** exponent, s)


@dataclass(frozen=True)
class Picture:
    """A side view a car was traced from: metres a pixel, and the pixel column of the nose and row of the ground.

    Picture rows count down from the top, so a row converts to a height above
    the ground with its sign turned over.
    """

    mpp: float
    nose_px: float
    ground_py: float

    def s(self, px: float) -> float:
        """Metres behind the nose of picture column ``px``."""
        return (px - self.nose_px) * self.mpp

    def z(self, py: float) -> float:
        """Metres above the ground of picture row ``py``."""
        return (self.ground_py - py) * self.mpp

    def m(self, pixels: float) -> float:
        """``pixels`` as a length in metres."""
        return pixels * self.mpp

    def point(self, px: float, py: float) -> Point:
        return self.s(px), self.z(py)

    def line(self, points: Sequence[Point]) -> list[Point]:
        """``(px, py)`` points as ``(s, z)``."""
        return [self.point(px, py) for px, py in points]

    def table(self, points: Sequence[Point]) -> list[Point]:
        """``(px, value)`` points as ``(s, value)``: a table whose values are not heights."""
        return [(self.s(px), value) for px, value in points]
