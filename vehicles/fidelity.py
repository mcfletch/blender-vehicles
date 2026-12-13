"""How far a coarse level of detail's picture departs from the full car's.

The car and each coarse level of it are looked at from :data:`DIRECTIONS`, one
ray to each :data:`CELL` of a grid, and each picture is kept as a
:class:`View`: what the ray met, how far off, what it is made of and which way
it shades. A cell of one view differs when the other has nothing within a cell
of it that is as near, of the same material and shaded the same way. That finds
holes, spikes, a part showing through another and the dark wedges of a folded
surface, and takes no account of an edge that moved by less than a cell. A band
of material a few cells wide can spread over its neighbour within that, so each
material's share of the pictures is compared too.

The comparison is NumPy and needs no Blender; :func:`measure` casts the rays in it.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from vehicles.levels import drawn_at, pixel

__all__ = ['ANGLE', 'CELL', 'DIRECTIONS', 'SHOWS', 'View', 'differing', 'figures', 'measure']

#: The spacing of the rays, in metres.
CELL = 0.02
#: The least a material shows over all the pictures, in square metres, for a change in how much it shows to be judged.
SHOWS = 0.5
#: The most two shading normals may differ, in degrees, and still shade alike.
ANGLE = 45.0
#: Toward the viewer, for each picture: both sides, both ends, above, and the four corners from a little above.
DIRECTIONS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1),
              (1, 1, 0.6), (-1, 1, 0.6), (1, -1, 0.6), (-1, -1, 0.6))


@dataclass
class View:
    """One picture, ``(rows, columns)``: ``depth`` in metres along the ray (``inf`` where it met nothing), the unit shading
    ``normal`` there and the ``material``'s number (-1 where it met nothing)."""

    depth: np.ndarray
    normal: np.ndarray
    material: np.ndarray


def _unmatched(of: View, against: View, tolerance: float, angle: float) -> np.ndarray:
    """The cells of ``of`` that ``against`` has nothing like within one cell."""
    seen = of.material >= 0
    found = np.zeros_like(seen)
    rows, columns = seen.shape
    depth = np.pad(np.where(against.material >= 0, against.depth, np.inf), 1, constant_values=np.inf)
    material = np.pad(against.material, 1, constant_values=-1)
    normal = np.pad(against.normal, ((1, 1), (1, 1), (0, 0)))
    mine = np.where(seen, of.depth, 0.0)
    least = math.cos(math.radians(angle))
    for i in range(3):
        for j in range(3):
            window = slice(i, i + rows), slice(j, j + columns)
            found |= ((material[window] == of.material)
                      & (np.abs(depth[window] - mine) <= tolerance)
                      & (np.einsum('ijk,ijk->ij', normal[window], of.normal) >= least))
    return seen & ~found


def differing(full: View, level: View, tolerance: float, angle: float = ANGLE) -> np.ndarray:
    """The cells where either picture shows something the other has not: ``tolerance`` is how much nearer or further, in
    metres, is still the same surface."""
    return _unmatched(full, level, tolerance, angle) | _unmatched(level, full, tolerance, angle)


def _wide(mask: np.ndarray) -> np.ndarray:
    """``mask`` without what is one cell wide: the line an edge or a thin trim leaves where it has moved a little."""
    core = mask[:-1, :-1] & mask[1:, :-1] & mask[:-1, 1:] & mask[1:, 1:]
    wide = np.zeros_like(mask)
    for i in (0, 1):
        for j in (0, 1):
            wide[i:i + core.shape[0], j:j + core.shape[1]] |= core
    return wide


def _largest_patch(mask: np.ndarray) -> int:
    """The cells in the largest connected patch of ``mask``."""
    left = {(int(i), int(j)) for i, j in zip(*np.nonzero(mask))}
    largest = 0
    while left:
        reached = [left.pop()]
        count = 0
        while reached:
            i, j = reached.pop()
            count += 1
            for near in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if near in left:
                    left.remove(near)
                    reached.append(near)
        largest = max(largest, count)
    return largest


def _recoloured(pairs: Sequence[tuple[View, View]], cell: float) -> float:
    """The most any material's visible cells change over ``pairs``, as a share of those the full car shows, of the materials
    showing :data:`SHOWS` or more."""
    full, level = (np.concatenate([pair[side].material.ravel() for pair in pairs]) for side in (0, 1))
    size = int(max(full.max(), level.max(), 0)) + 1
    was, now = (np.bincount(m[m >= 0], minlength=size) for m in (full, level))
    judged = was * cell ** 2 >= SHOWS
    return float((np.abs(now - was)[judged] / was[judged]).max(initial=0.0))


def figures(pairs: Sequence[tuple[View, View]], tolerance: float, cell: float = CELL) -> dict[str, float]:
    """One level's departure from the full car over its pictures, ``pairs`` of ``(full, level)``, counting what is at least two
    cells wide: ``differs``, the share of the car's picture that departs, and ``patch``, the area in square metres of the largest
    patch of it; and ``recoloured``, the largest share by which a material's visible area changes."""
    masks = [_wide(differing(full, level, tolerance)) for full, level in pairs]
    car = sum(int((full.material >= 0).sum()) for full, _level in pairs)
    return {'differs': round(sum(int(m.sum()) for m in masks) / max(car, 1), 4),
            'patch': round(max((_largest_patch(m) for m in masks), default=0) * cell ** 2, 4),
            'recoloured': round(_recoloured(pairs, cell), 4)}


class _Scene:
    """The triangles of some exported nodes where they stand, to cast rays at."""

    def __init__(self, objects, materials: dict[str, int]) -> None:
        from mathutils.bvhtree import BVHTree

        from vehicles.lod import REMAP

        points, corners, normals, made_of = [], [], [], []
        count = 0
        for ob in objects:
            mesh, world = ob.data, ob.matrix_world
            turn = world.to_3x3()
            mesh.calc_loop_triangles()
            points.extend(world @ v.co for v in mesh.vertices)
            shading = [tuple((turn @ n.vector).normalized()) for n in mesh.corner_normals]
            numbers = []
            for material in mesh.materials:
                key = material.name.split('.', 1)[-1] if material is not None else ''
                numbers.append(materials.setdefault(REMAP.get(key, key), len(materials)))
            for triangle in mesh.loop_triangles:
                corners.append([count + i for i in triangle.vertices])
                normals.append([shading[i] for i in triangle.loops])
                made_of.append(numbers[triangle.material_index] if numbers else 0)
            count += len(mesh.vertices)
        self.tree = BVHTree.FromPolygons(points, corners)
        self.points = np.array(points)
        self.corners = np.array(corners)
        self.normals = np.array(normals)
        self.made_of = np.array(made_of)

    def look(self, middle: np.ndarray, reach: float, direction) -> View:
        """The picture from ``direction``, a grid of parallel rays :data:`CELL` apart over the sphere of ``reach`` about
        ``middle``."""
        from mathutils import Vector
        toward = np.array(direction, 'd')
        toward /= np.linalg.norm(toward)
        across = np.cross(toward, (0.0, 0.0, 1.0)) if abs(toward[2]) < 0.99 else np.array((1.0, 0.0, 0.0))
        across /= np.linalg.norm(across)
        up = np.cross(across, toward)
        half = int(reach / CELL)
        size = 2 * half + 1
        depth = np.full((size, size), np.inf)
        face = np.full((size, size), -1)
        start = middle + toward * (reach + 1.0)
        ahead = Vector(-toward)
        cast = self.tree.ray_cast
        for row in range(size):
            base = start + up * ((row - half) * CELL) - across * (half * CELL)
            for column in range(size):
                _point, _normal, index, distance = cast(base + across * (column * CELL), ahead)
                if index is not None:
                    depth[row, column], face[row, column] = distance, index
        hit = face >= 0
        normal = np.zeros((size, size, 3))
        material = np.full((size, size), -1)
        if hit.any():
            rows, columns = np.nonzero(hit)
            faces = face[hit]
            points = (start + up * ((rows - half) * CELL)[:, None] + across * ((columns - half) * CELL)[:, None]
                      - toward * depth[hit][:, None])
            a, b, c = (self.points[self.corners[faces, k]] for k in range(3))
            normal[hit] = _blend(points, a, b, c, self.normals[faces])
            material[hit] = self.made_of[faces]
        return View(depth, normal, material)


def _blend(points: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray, normals: np.ndarray) -> np.ndarray:
    """The corner ``normals`` of each triangle ``abc`` blended at its point, as smooth shading does, unit length."""
    u, v, w = b - a, c - a, points - a
    uu, uv, vv = (np.einsum('ij,ij->i', x, y) for x, y in ((u, u), (u, v), (v, v)))
    wu, wv = np.einsum('ij,ij->i', w, u), np.einsum('ij,ij->i', w, v)
    over = np.maximum(uu * vv - uv * uv, 1e-18)
    s, t = (vv * wu - uv * wv) / over, (uu * wv - uv * wu) / over
    out = normals[:, 0] * (1 - s - t)[:, None] + normals[:, 1] * s[:, None] + normals[:, 2] * t[:, None]
    return out / np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]


def measure(car) -> list[dict[str, float]]:
    """The :func:`figures` of each coarser level of an exported ``car``, nearest first, against its finest, both seen with only
    the groups drawn at that level's distance."""
    from vehicles.lod import chains

    nodes = chains(car)
    prefix = len(car.spec.prefix) + 1
    every = np.array([ob.matrix_world @ v.co for chain in nodes.values() for ob in chain[:1] for v in ob.data.vertices])
    low, high = every.min(axis=0), every.max(axis=0)
    middle, reach = (low + high) / 2, float(np.linalg.norm(high - low)) / 2
    coverage = car.spec.coverage
    out = []
    for level in range(1, len(car.spec.levels) + 1):
        shown = [chain for key, chain in nodes.items() if drawn_at(key[prefix:], coverage[level])]
        materials: dict[str, int] = {}
        full = _Scene([chain[0] for chain in shown], materials)
        coarse = _Scene([chain[min(level, len(chain) - 1)] for chain in shown], materials)
        pairs = [(full.look(middle, reach, d), coarse.look(middle, reach, d)) for d in DIRECTIONS]
        out.append(figures(pairs, pixel(reach, coverage[level - 1])))
    return out
