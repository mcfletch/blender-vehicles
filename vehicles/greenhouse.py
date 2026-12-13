"""The greenhouse drawn from its windows: the outlines of the glass first, one smooth roof spanning their top edges, and the glass
and pillars standing between those edges and the belt. NumPy alone, so the shape can be checked outside Blender.

Every surface is a grid of ``(x, s, z)`` points, the car's right half for the
walls and the whole width for the windshield, the backlight and the roof.
Neighbouring grids share the points of their common edge, so they weld into one
closed surface:

* the *walls*, one column a station, from the belt up to the A pillar, then the
  roof's edge (the *eave*), then down the back window's edge. Each column is
  split where the side window's outline crosses it: glass below, pillar and
  rail above.
* the *windshield* and the *backlight*, ruled from their foot on the body to
  their header, their side edges lying on the walls' ends.
* the *roof*, spanning the two headers and the two eaves. Its middle follows the
  side view's roof line and it falls away smoothly to each edge.
"""
from __future__ import annotations

import numpy as np

from vehicles.profile import at, catmull
from vehicles.spec import Cabin

__all__ = ['FRONT', 'MIDDLE', 'PILLAR_DEPTH', 'REAR', 'Greenhouse']

#: How thick a window pillar is, from its painted face inward.
PILLAR_DEPTH = 0.05

#: Columns of the walls along the A pillar, under the eave and down the back window's edge; each includes its two ends.
FRONT, MIDDLE, REAR = 17, 41, 21
#: Rows of a wall column in its glass and above it.
_GLASS, _PAINT = 9, 5
#: Columns across the windshield, the backlight and the roof.
_ACROSS = 41


class Greenhouse:
    """The cabin spec's surfaces."""

    def __init__(self, cabin: Cabin) -> None:
        self.c = cabin
        self.roof_line = catmull(cabin.roof_line, 16)
        self.eave = catmull(cabin.eave, 16)
        self.window = catmull(cabin.side_window, 16)
        #: s of the A pillar's foot and top, of the eave's rear end and of the back window's rear corner.
        self.a_foot, self.a_top = cabin.a_pillar[0][0], cabin.eave[0][0]
        self.eave_end, self.back_corner = cabin.eave[-1][0], cabin.back_corner
        self.crown_s, self.crown_z = max(self.roof_line, key=lambda point: point[1])

    # -- the curves -------------------------------------------------------

    def eave_z(self, s: float) -> float:
        """The height of the roof's side edge at ``s``, its ends carried level."""
        return float(np.interp(s, [p for p, _ in self.eave], [z for _, z in self.eave]))

    def spine_z(self, s: float) -> float:
        """The roof line's height at ``s``."""
        return float(np.interp(s, [p for p, _ in self.roof_line], [z for _, z in self.roof_line]))

    def wall_top(self, s: float) -> float:
        """The height the wall reaches at ``s``: the A pillar's line, the eave, or the back window's edge."""
        belt = self.c.foot_z
        if s <= self.a_top:
            return float(np.interp(s, [self.a_foot, self.a_top], [belt, self.eave_z(self.a_top)]))
        if s <= self.eave_end:
            return self.eave_z(s)
        return float(np.interp(s, [self.eave_end, self.back_corner], [self.eave_z(self.eave_end), belt]))

    def window_top(self, s: float) -> float:
        """The top of the side window at ``s``; the belt where there is no glass."""
        c, belt = self.c, self.c.foot_z
        s1 = self.window[-1][0]
        behind_pillar = float(np.interp(s - c.pillar_gap, [self.a_foot, self.a_top], [belt, 10.0]))
        if s < self.a_foot + c.pillar_gap or s > s1:
            return belt
        outline = float(np.interp(s, [p for p, _ in self.window], [z for _, z in self.window]))
        return max(min(outline, behind_pillar, self.wall_top(s) - c.rail), belt)

    def x(self, s: float, z: float) -> float:
        """The half-width of the wall at ``(s, z)``: leaning in from the belt to the eave, swelling slightly between."""
        c = self.c
        held = min(max(s, self.a_top), self.eave_end)
        rise = self.eave_z(held) - c.foot_z
        t = min(max((z - c.foot_z) / rise, 0.0), 1.0)
        foot = at(c.belt_half_width, max(s, self.a_top))
        return float(foot + (at(c.eave_half_width, held) - foot) * t + c.bulge * np.sin(np.pi * t))

    def window_span(self) -> tuple[float, float]:
        """The s the side window starts and ends at."""
        return self.a_foot + self.c.pillar_gap, float(self.window[-1][0])

    def pillar_edge(self, pillar: tuple, back: bool, z: float) -> float:
        """``s`` of a pillar's front edge, or its ``back`` edge, at height ``z``."""
        foot, head = pillar[0][int(back)], pillar[1][int(back)]
        rise = self.window_top(head) - self.c.foot_z
        return float(foot + (head - foot) * (z - self.c.foot_z) / rise)

    def pillar_rings(self, pillar: tuple, depth: float) -> list[list[tuple[float, float, float]]]:
        """The right-hand window pillar as cross-sections ``depth`` thick, ``(x, s, z)``, from the belt up into the roof:
        outer front, outer back, inner back and inner front of each."""
        foot = self.c.foot_z
        heads = [self.pillar_edge(pillar, back, self.window_top(pillar[1][int(back)])) for back in (False, True)]
        rings = []
        for t in np.linspace(0.0, 1.0, 10):
            edges = []
            for back, head in zip((False, True), heads):
                z = float(foot + t * (self.window_top(head) + 0.012 - foot))
                s = float(self.pillar_edge(pillar, back, z))
                edges.append((float(self.x(s, z)) + 0.004, s, z))
            front, rear = edges
            rings.append([front, rear, (rear[0] - depth, *rear[1:]), (front[0] - depth, *front[1:])])
        return rings

    def bays(self) -> list[list[tuple[float, float]]]:
        """The outline, ``(s, z)``, of each opening of the side window, front to back, between its pillars: along the belt, up
        the edge behind, back along the window's top and down the edge ahead."""
        belt = self.c.foot_z
        start, end = self.window_span()
        sides = [None, *self.c.pillars, None]
        out = []
        for ahead, behind in zip(sides, sides[1:]):
            def left(z: float, pillar: tuple | None = ahead) -> float:
                return start if pillar is None else self.pillar_edge(pillar, True, z)

            def right(z: float, pillar: tuple | None = behind) -> float:
                return end if pillar is None else self.pillar_edge(pillar, False, z)

            def meets(edge) -> float:
                """Where the slanted ``edge`` comes up to the window's top."""
                s = edge(belt)
                for _ in range(12):
                    s = edge(self.window_top(s))
                return s

            first = start if ahead is None else meets(left)
            last = end if behind is None else meets(right)
            sill = [(s, belt) for s in np.linspace(left(belt), right(belt), 12)]
            top = [(s, self.window_top(s)) for s in np.linspace(last, first, 32)]
            out.append([(float(s), float(z)) for s, z in [*sill, *top]])
        return out

    # -- the grids --------------------------------------------------------

    def stations(self) -> np.ndarray:
        """The s of each wall column."""
        # the columns under the eave crowd towards its ends, where the brows turn the roof down
        ease = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, MIDDLE))
        if self.c.back_plan is None:        # a rounded back turns further under its brow, and takes the columns closer still
            ease = 0.5 * (ease + np.linspace(0, 1, MIDDLE))
        middle = self.a_top + (self.eave_end - self.a_top) * ease
        if self.c.snap_window:
            points = [s for s, _z in self.c.side_window]
            for k in range(1, len(points)):             # an upright edge takes a column each side of it
                if abs(points[k] - points[k - 1]) < 1e-3:
                    points[k - 1], points[k] = points[k] - 0.001, points[k] + 0.001
            taken: set[int] = set()
            for s in points:
                if not self.a_top < s < self.eave_end:
                    continue
                k = min((k for k in range(1, MIDDLE - 1) if k not in taken), key=lambda k: abs(middle[k] - s))
                middle[k] = s
                taken.add(k)
            middle.sort()
        return np.concatenate([np.linspace(self.a_foot, self.a_top, FRONT), middle[1:],
                               np.linspace(self.eave_end, self.back_corner, REAR)[1:]])

    def wall(self) -> tuple[np.ndarray, np.ndarray]:
        """The right wall as two grids, ``[row, column, (x, s, z)]``: the side window, and the pillars and rail above it."""
        belt = self.c.foot_z
        glass, paint = [], []
        for s in self.stations():
            top = self.wall_top(s)
            sill = self.window_top(s)
            glass.append([(self.x(s, z), s, z) for z in np.linspace(belt, sill, _GLASS)])
            paint.append([(self.x(s, z), s, z) for z in np.linspace(sill, top, _PAINT)])
        return np.array(glass).transpose(1, 0, 2), np.array(paint).transpose(1, 0, 2)

    def _back(self, u: float, which: int, plan: float) -> float:
        """How far round from the middle of the back to its corner, 0 to 1, the back window's header (``which`` 0) or foot (1)
        has come at ``u`` across."""
        if self.c.back_plan is None:
            return abs(u) ** plan
        n = self.c.back_plan[which]
        return float(1.0 - max(1.0 - abs(u) ** n, 0.0) ** (1.0 / n))

    def roof_point(self, u: float, v: float) -> tuple[float, float, float]:
        """The roof at ``u`` across (-1 left to 1 right) and ``v`` from the windshield's header to the back window's."""
        c = self.c
        front = c.windshield[1][0] + (self.a_top - c.windshield[1][0]) * abs(u) ** c.header_plan
        rear = c.backlight[1][0] + (self.eave_end - c.backlight[1][0]) * self._back(u, 0, c.header_plan)
        s = front + (rear - front) * v
        held = min(max(s, self.a_top), self.eave_end)
        edge = self.eave_z(held)
        z = edge + (self.middle_z(v) - edge) * max(1 - abs(u) ** c.crown, 0.0) ** c.shoulder
        return u * self.x(held, edge), s, z

    def middle_z(self, v: float) -> float:
        """The roof's centre line at ``v``: the roof line, turned down over a brow behind each header to meet the glass."""
        c = self.c
        front, back = c.windshield[1][0], c.backlight[1][0]
        s = front + (back - front) * v
        z = self.spine_z(s)
        for (foot, header), away in ((c.windshield, 1.0), (c.backlight, -1.0)):
            distance = (s - header[0]) * away
            brow = min(c.brow, 0.5 * (back - front))
            if not 0 <= distance < brow and not abs(distance) < 1e-9:
                continue
            joined_s = header[0] + away * brow
            joined = self.spine_z(joined_s)
            onward = (self.spine_z(joined_s + 0.01 * away) - joined) / 0.01 * brow
            glass = (header[1] - foot[1]) / ((header[0] - foot[0]) * away) * brow
            leaving = min(glass, 3 * max(joined - header[1], 0.0))       # no steeper than keeps the curve rising
            t = max(distance / brow, 0.0)
            z = float((2 * t ** 3 - 3 * t ** 2 + 1) * header[1] + (t ** 3 - 2 * t ** 2 + t) * leaving +
                      (-2 * t ** 3 + 3 * t ** 2) * joined + (t ** 3 - t ** 2) * onward)
        return z

    def across(self) -> np.ndarray:
        """The u of each column of the windshield, the backlight and the roof, closer together towards the sides."""
        return np.sin(np.linspace(-np.pi / 2, np.pi / 2, _ACROSS))

    def roof(self) -> np.ndarray:
        """The roof, ``[row, column, (x, s, z)]``, its rows from the windshield's header to the back window's."""
        s = self.stations()[FRONT - 1:FRONT + MIDDLE - 1]
        return np.array([[self.roof_point(u, (k - self.a_top) / (self.eave_end - self.a_top)) for u in self.across()] for k in s])

    def windshield(self) -> np.ndarray:
        """The windshield, ``[row, column, (x, s, z)]``, its rows from the foot to the header."""
        return self._end(self.c.windshield[0], self.a_foot, self.stations()[:FRONT], 0.0)

    def backlight(self) -> np.ndarray:
        """The back window, ``[row, column, (x, s, z)]``, its rows from the foot to the header."""
        return self._end(self.c.backlight[0], self.back_corner, self.stations()[-REAR:][::-1], 1.0)

    def _end(self, foot: tuple[float, float], corner: float, edge: np.ndarray, v: float) -> np.ndarray:
        """A window at one end: from its foot, ``foot`` in the middle wrapping back to ``corner`` at the sides, to the roof's edge
        at ``v``. ``edge`` is the s of the wall columns its sides lie on, from the foot up."""
        c = self.c
        s0, z0 = foot
        heights = [self.wall_top(s) for s in edge]
        rows = []
        for s_edge, z_edge in zip(edge, heights):
            t = (z_edge - c.foot_z) / (heights[-1] - c.foot_z)
            row = []
            for u in self.across():
                plan = abs(u) ** c.foot_plan if v == 0.0 else self._back(u, 1, c.foot_plan)
                low_s, low_z = s0 + (corner - s0) * plan, z0 + (c.foot_z - z0) * u * u
                _x, high_s, high_z = self.roof_point(u, v)
                s = low_s + (high_s - low_s) * t
                z = low_z + (high_z - low_z) * t
                row.append((u * self.x(s_edge, z_edge), s, z))
            rows.append(row)
        return np.array(rows)

    def glass_s(self, x: float, z: float) -> float:
        """``s`` of the windshield at ``x`` across and height ``z``. Below its foot this is the foot's, above its header the
        header's, and past its side edge the edge's."""
        half = _ACROSS // 2
        profile = np.array([[np.interp(abs(x), row[half:, 0], row[half:, k]) for k in (1, 2)] for row in self.windshield()])
        return float(np.interp(z, profile[:, 1], profile[:, 0]))

    def foot(self) -> list[tuple[float, float, float]]:
        """The right half of the greenhouse's foot, from the middle of the windshield's round to the middle of the back window's."""
        front = self.windshield()[0]
        back = self.backlight()[0]
        glass = self.wall()[0]
        half = _ACROSS // 2
        return [*map(tuple, front[half:]), *map(tuple, glass[0, 1:-1]), *map(tuple, back[half:][::-1])]
