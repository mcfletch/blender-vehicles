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
from typing import TYPE_CHECKING

import numpy as np

Point = tuple[float, float]
Table = Sequence[Point]

if TYPE_CHECKING:                       # vehicles.spec imports this module
    from vehicles.spec import Grille

__all__ = ['Picture', 'Point', 'Table', 'along', 'arch', 'arch_opening', 'bent_over', 'eased',
           'at', 'catmull', 'grille_bar', 'grille_point', 'grille_reach',
           'inset_polygon', 'line_at', 'parted', 'smooth',
           'superellipse']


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


def inset_polygon(outline: Sequence[Point], d: float) -> list[Point]:
    """``outline``, a closed polygon either way round, with every edge moved ``d`` inwards and the corners mitred."""
    n = len(outline)
    area = sum(outline[i][0] * outline[(i + 1) % n][1] - outline[(i + 1) % n][0] * outline[i][1] for i in range(n))
    inward = 1.0 if area > 0 else -1.0
    edges = []
    for i in range(n):
        (x0, y0), (x1, y1) = outline[i], outline[(i + 1) % n]
        length = math.hypot(x1 - x0, y1 - y0)
        edges.append((-inward * (y1 - y0) / length, inward * (x1 - x0) / length))
    out = []
    for i, (x, y) in enumerate(outline):
        (ax, ay), (bx, by) = edges[i - 1], edges[i]
        k = d / max(1.0 + ax * bx + ay * by, 0.25)           # a very sharp corner is not carried out to a spike
        out.append((x + k * (ax + bx), y + k * (ay + by)))
    return out


def parted(line: Sequence[Point], cuts: Sequence[float], gap: float) -> list[list[Point]]:
    """``line``, ``(s, z)`` with ``s`` ascending, in the pieces between the ``s`` of each of ``cuts``, ``gap`` left at each."""
    ss, zs = [s for s, _z in line], [z for _s, z in line]
    edges = [ss[0]] + [c + side * 0.5 * gap for c in cuts for side in (-1, 1)] + [ss[-1]]
    pieces = []
    for start, end in zip(edges[::2], edges[1::2]):
        if end - start > 1e-6:
            inner = [(s, z) for s, z in line if start < s < end]
            pieces.append([(start, float(np.interp(start, ss, zs))), *inner, (end, float(np.interp(end, ss, zs)))])
    return pieces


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


def grille_point(grille: Grille, u: float, v: float) -> Point:
    """``(x, z)`` of the point of the grille's face ``u`` across and ``v`` up, each from -1 to 1: its top is arched."""
    top = grille.end_z + (grille.top_z - grille.end_z) * (1 - u * u)
    if grille.peak_rise:
        top += grille.peak_rise * min(max((grille.peak + 0.04 - abs(grille.half_width * u)) / 0.04, 0.0), 1.0)
    return grille.half_width * u, grille.foot_z + 0.5 * (v + 1) * (top - grille.foot_z)


def grille_reach(grille: Grille, w: float) -> float:
    """How far a line at ``w`` on one axis of the face runs on the other before the rounded corner: 1 at the middle."""
    return float((1 - abs(w) ** grille.round) ** (1 / grille.round))


def grille_bar(grille: Grille, v: float, radius: float, y: float) -> list[tuple[float, float, float]]:
    """The centre line of the bar at ``v`` up the face, ``y`` forward: a bar over 0.01 m in radius bows 0.025 m forward at
    the middle."""
    end = 0.97 * grille_reach(grille, v)
    bow = 0.025 if radius > 0.01 else 0.0
    points = []
    for u in np.linspace(-end, end, 33 if grille.peak_rise else 9):
        x, z = grille_point(grille, float(u), v)
        points.append((x, y + bow * float(1 - u * u), z))
    return points


def arch_opening(outline: Sequence[Point], bottom: Table) -> list[Point]:
    """The outline a wheel opening is cut with: the arch, rounded, carried straight down at each end to 5 cm under the body's
    ``bottom``. An arch closed above the underside would leave the body below it lying across the wheel."""
    cut = catmull(outline, 6)
    for end, place in ((0, 0), (-1, len(cut) + 1)):
        s, z = cut[end]
        floor = at(bottom, s) - 0.05
        if z > floor:
            cut.insert(place, (s, floor))
    return cut


def bent_over(line: Sequence[Point]) -> list[Point]:
    """``line`` raised wherever it would turn back up, so that along ``s`` its slope only ever falls: the upper side of the
    hull of its points. A hood bends over towards the windshield and has no hollow on the way."""
    out: list[Point] = []
    for s, z in line:
        while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (z - out[-2][1]) - (out[-1][1] - out[-2][1]) * (s - out[-2][0])) >= 0:
            out.pop()
        out.append((s, z))
    return out


def eased(line: Sequence[Point], passes: int = 3) -> list[Point]:
    """``line`` with each of its corners cut ``passes`` times, its two ends where they were: a curve that turns the way the
    line turns, without its kinks."""
    out = list(line)
    for _ in range(passes):
        if len(out) < 3:
            break
        cut = [(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])) for a, b in zip(out, out[1:]) for t in (0.25, 0.75)]
        out = [out[0], *cut[1:-1], out[-1]]
    return out
