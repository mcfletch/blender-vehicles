"""A convertible's folding top and the windshield frame that stands without it. NumPy alone, so the shapes can be checked
outside Blender.

The raised top is the greenhouse's roof and back window with the quarters below
them down to the door glass and the belt (:mod:`vehicles.greenhouse`), a shell
``SoftTop.thickness`` through. Lowered, the same shell is folded back and forth
in ``SoftTop.folds`` layers forward from the back window's foot, or from
``SoftTop.stow`` behind and below it, its arch, quarters and curve pressed flat. A pose half way stands the layers
up like an accordion over that stack. All three have the same vertices and
faces, so they are the shapes of one mesh: :func:`weights` turns how far up the
top is into the weights of its ``half`` and ``raised`` morph targets.
"""
from __future__ import annotations

import math

import numpy as np

from vehicles.greenhouse import Greenhouse
from vehicles.spec import SoftTop

__all__ = ['LEVELS', 'POSES', 'SoftTopShape', 'frame_mesh', 'weights']

#: The poses the top is made in. ``stowed`` is the mesh as it rests; the others are its morph targets, in this order.
POSES = ('stowed', 'half', 'raised')

#: Each level of detail: spans along each fold, the greenhouse's columns skipped across, and points down each quarter.
LEVELS = ((7, 2, 2), (4, 4, 1), (2, 5, 1), (1, 10, 1))

#: Each folded pose: the rise of its layers running forward and running back, degrees, the share of the raised top's arch
#: and drop it keeps (None: the spec's ``squash``), how many of the spec's ``layer`` lie between layers, and the share of
#: the raised top's curve in plan it keeps and of ``stow``'s depth it is lowered by. Half way it is still out of its well. Stowed, a layer
#: running back falls as much as the one under it rose, so the stack lies flat; half way both rise.
_FOLDED = {'stowed': (3.0, -3.0, None, 1.0, 0.15, 1.0), 'half': (10.0, 10.0, 0.45, 0.5, 0.5, 0.0)}

#: Either side of a fold, the fabric ends this far short of it, so the fold is a narrow band from one layer to the next.
_CREASE = 0.006


def weights(t: float) -> tuple[float, float]:
    """The weights of the ``half`` and ``raised`` targets with the top ``t`` of the way up, 0 stowed to 1 raised."""
    t = min(max(t, 0.0), 1.0)
    return 1.0 - abs(2.0 * t - 1.0), max(2.0 * t - 1.0, 0.0)


class SoftTopShape:
    """The soft top of ``house``'s cabin."""

    def __init__(self, house: Greenhouse) -> None:
        cabin = house.c
        if cabin.open_top is None or cabin.open_top.soft_top is None:
            raise ValueError('the cabin has no soft top: set Cabin.open_top')
        self.house = house
        self.top: SoftTop = cabin.open_top.soft_top
        roof, back = house.roof(), house.backlight()[::-1]
        #: The top surface from the windshield's header to the back window's foot, one row across the car at a time.
        self.dense = np.concatenate([roof, back[1:]])
        self.roof_rows = len(roof)
        line = self.dense[:, self.dense.shape[1] // 2, 1:]
        steps = np.hypot(*np.diff(line, axis=0).T)
        #: Each row's distance along the middle of the fabric from the back window's foot.
        self.run = np.concatenate([np.cumsum(steps[::-1])[::-1], [0.0]])
        self.length = float(self.run[0])

    def _rows(self, spans: int) -> tuple[np.ndarray, np.ndarray]:
        """The distances of a level's rows from the foot, header first, and the fold each row belongs to."""
        folds = self.top.folds
        each = self.length / folds
        runs, fold = [], []
        for k in range(folds):
            low = k * each + (_CREASE if k else 0.0)
            high = (k + 1) * each - (_CREASE if k < folds - 1 else 0.0)
            runs += list(np.linspace(low, high, spans + 1))
            fold += [k] * (spans + 1)
        return np.array(runs[::-1]), np.array(fold[::-1])

    def _raised(self, level: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """The raised top's outer surface at ``level`` as ``[row, column, (x, s, z)]``, with each row's distance along the
        fabric, its fold and each column's share across (beyond 1 on the quarters)."""
        spans, skip, drops = LEVELS[level]
        house, belt = self.house, self.house.c.foot_z
        runs, fold = self._rows(spans)
        dense = self.dense
        across = dense.shape[1]
        rows = np.empty((len(runs), across, 3))
        for column in range(across):
            for axis in range(3):
                rows[:, column, axis] = np.interp(runs, self.run[::-1], dense[::-1, column, axis])
        rows = rows[:, ::skip]
        flaps = []
        for edge in rows[:, -1]:
            x, s, z = (float(v) for v in edge)
            glass = house.window_top(s)
            foot = glass if glass > belt + 1e-4 else belt - 0.03
            foot = min(foot, z - 0.012)
            heights = np.linspace(z, foot, drops + 1)[1:]
            # as far out as the wall stands there, never pinching in from the edge it hangs from
            flaps.append([(max(house.x(s, h), x), s, h) for h in heights])
        right = np.array(flaps)
        left = right[:, ::-1] * np.array((-1.0, 1.0, 1.0))
        shares = house.across()[::skip]
        u = np.concatenate([np.full(drops, -2.0), shares, np.full(drops, 2.0)])
        return np.concatenate([left, rows, right], axis=1), runs, fold, u

    def _inward(self, surface: np.ndarray) -> np.ndarray:
        """``surface`` moved ``thickness`` towards the inside of the car along each point's normal."""
        down_rows = np.gradient(surface, axis=0)
        across = np.gradient(surface, axis=1)
        normal = np.cross(across, down_rows)
        normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-9)
        middle = np.array((0.0, float(surface[..., 1].mean()), self.house.c.foot_z))
        out = np.sum(normal * (surface - middle), axis=2)
        normal[out < 0] *= -1.0
        return surface - self.top.thickness * normal

    def pose(self, name: str, level: int = 0) -> tuple[np.ndarray, np.ndarray]:
        """The outer and inner surfaces in the pose ``name``, each ``[row, column, (x, s, z)]``."""
        raised, runs, fold, _u = self._raised(level)
        if name == 'raised':
            return raised, self._inward(raised)
        forward, back, keep, lift, curve, sunk = _FOLDED[name]
        keep = self.top.squash if keep is None else keep
        middle = raised.shape[1] // 2
        line = raised[:, middle, 1:]                                    # (s, z) along the middle, header first
        ahead = -np.gradient(line, axis=0)
        ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
        up = np.stack([ahead[:, 1], -ahead[:, 0]], axis=1)              # out of the car from the fabric
        offset = raised[..., 1:] - line[:, None, :]
        along = runs[:, None] + curve * np.sum(offset * ahead[:, None, :], axis=2)
        out = np.sum(offset * up[:, None, :], axis=2)

        each = self.length / self.top.folds
        aft, down = self.top.stow
        start = self.dense[-1, self.dense.shape[1] // 2, 1:] + (aft, -sunk * down)  # where it is fastened
        outer = raised.copy()
        for k in range(self.top.folds):
            turn = math.radians(back if k % 2 else 180.0 - forward)
            direction = np.array((math.cos(turn), math.sin(turn)))
            upward = np.array((-direction[1], direction[0])) * (1.0 if direction[0] >= 0 else -1.0)
            rows = fold == k
            outer[rows, :, 1:] = (start + (along[rows] - k * each)[..., None] * direction
                                  + (keep * out[rows])[..., None] * upward)
            start = start + each * direction + np.array((0.0, lift * self.top.layer))
        inner = outer - np.array((0.0, 0.0, self.top.thickness))
        return outer, inner

    def mesh(self, name: str, level: int = 0) -> tuple[list, list, list[bool]]:
        """The closed shell in the pose ``name`` as vertices ``(x, s, z)``, faces and, for each face, whether it is the rear
        window's glass."""
        outer, inner = self.pose(name, level)
        _raised, runs, _fold, u = self._raised(level)
        rows, columns = outer.shape[:2]
        verts = [tuple(float(c) for c in v) for v in np.concatenate([outer.reshape(-1, 3), inner.reshape(-1, 3)])]
        half, low, high = self.top.window
        roof_end = float(self.run[self.roof_rows - 1])                   # the back window's header
        faces: list = []
        glazed: list[bool] = []

        def at_(layer: int, r: int, c: int) -> int:
            return layer * rows * columns + r * columns + c

        for r in range(rows - 1):
            share = 0.5 * (runs[r] + runs[r + 1]) / roof_end
            for c in range(columns - 1):
                pane = bool(low <= share <= high and max(abs(u[c]), abs(u[c + 1])) <= half + 0.05)
                quad = [at_(0, r, c), at_(0, r, c + 1), at_(0, r + 1, c + 1), at_(0, r + 1, c)]
                faces.append(quad)
                faces.append([i + rows * columns for i in quad[::-1]])
                glazed += [pane, pane]
        rim = ([(0, c) for c in range(columns)] + [(r, columns - 1) for r in range(1, rows)]
               + [(rows - 1, c) for c in range(columns - 2, -1, -1)] + [(r, 0) for r in range(rows - 2, 0, -1)])
        for (r0, c0), (r1, c1) in zip(rim, rim[1:] + rim[:1]):
            faces.append([at_(0, r1, c1), at_(0, r0, c0), at_(1, r0, c0), at_(1, r1, c1)])
            glazed.append(False)
        return verts, faces, glazed


def _resample(points: np.ndarray, n: int) -> np.ndarray:
    """``n`` points evenly along the polyline ``points``, ``(k, 3)``, leaving out its last."""
    run = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    t = np.linspace(0.0, run[-1], n, endpoint=False)
    return np.stack([np.interp(t, run, points[:, k]) for k in range(3)], axis=1)


def frame_mesh(house: Greenhouse, width: float, depth: float, lap: float = 0.015) -> tuple[list, list]:
    """The windshield's frame as one solid ring, vertices ``(x, s, z)`` and faces: a chamfered section ``width`` across the
    glass's plane and ``depth`` through it, swept round the pane, ``lap`` of its width outside the glass."""
    pane = house.windshield()
    foot, right, header, left = pane[0], pane[:, -1], pane[-1][::-1], pane[:, 0][::-1]
    path = np.concatenate([_resample(edge, n) for edge, n in ((foot, 32), (right, 20), (header, 32), (left, 20))])
    centre = path.mean(axis=0)
    c = 0.25 * min(width, depth)
    hw, hd = 0.5 * width, 0.5 * depth
    section = [(hw, hd - c), (hw - c, hd), (-hw + c, hd), (-hw, hd - c), (-hw, -hd + c), (-hw + c, -hd), (hw - c, -hd),
               (hw, -hd + c)]
    verts: list = []
    for k, p in enumerate(path):
        tangent = path[(k + 1) % len(path)] - path[k - 1]
        tangent /= np.linalg.norm(tangent)
        inward = centre - p
        inward -= np.dot(inward, tangent) * tangent
        inward /= np.linalg.norm(inward)
        through = np.cross(tangent, inward)
        middle = p + inward * (hw - lap)
        verts += [tuple(float(v) for v in middle + a * inward + b * through) for a, b in section]
    m, n = len(section), len(path)
    faces = [[k * m + j, ((k + 1) % n) * m + j, ((k + 1) % n) * m + (j + 1) % m, k * m + (j + 1) % m]
             for k in range(n) for j in range(m)]
    return verts, faces
