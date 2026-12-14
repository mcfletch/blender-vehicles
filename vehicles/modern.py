"""The parts of a smooth modern car, built in Blender: strips laid on the nose and tail (:mod:`vehicles.blades`), flush door
handles and pod mirrors."""
from __future__ import annotations

from collections.abc import Sequence

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from vehicles.blades import Opening, Panel
from vehicles.parts import lathe, rotation_to, tube
from vehicles.profile import Point, at
from vehicles.scene import Build
from vehicles.solids import loft, mesh_object, outward
from vehicles.surface import hood_patch, tumble

__all__ = ['flush_handle', 'headlamp', 'panel', 'pod_mirror']

#: Rows of points up a strip.
ROWS = 5
#: How far a strip's back lies inside the surface it is laid on.
SUNK = 0.004


def _sheet(car: Build, name: str, grid: list[list[tuple[Vector, Vector]]], lift: float,
           material: bpy.types.Material) -> bpy.types.Object:
    """A thin plate on a surface: ``grid`` of ``(point, normal)``, its face ``lift`` off the surface and its edges turned down
    into it. It has no back, which lies inside the body, so that a coarser level cannot fold the face into it."""
    columns, rows = len(grid), len(grid[0])
    front = [p + n * lift for column in grid for p, n in column]
    back = [p - n * SUNK for column in grid for p, n in column]
    n = len(front)
    at_ = lambda c, r: c * rows + r
    faces = []
    for c in range(columns - 1):
        for r in range(rows - 1):
            faces.append([at_(c, r), at_(c + 1, r), at_(c + 1, r + 1), at_(c, r + 1)])
    rim = ([at_(c, 0) for c in range(columns)] + [at_(columns - 1, r) for r in range(1, rows)]
           + [at_(c, rows - 1) for c in range(columns - 2, -1, -1)] + [at_(0, r) for r in range(rows - 2, 0, -1)])
    faces += [[a, b, n + b, n + a] for a, b in zip(rim, [*rim[1:], rim[0]])]
    ob = mesh_object(car, name, front + back, faces, material)
    outward(ob)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def panel(car: Build, tree: BVHTree, shape: Panel) -> bpy.types.Object:
    """``shape`` laid onto the body that ``tree`` holds, seen from its end of the car. Columns that miss the body are left off."""
    nose = shape.end == 'nose'
    start = car.y(0.0) + 1.0 if nose else car.y(car.spec.body.length) - 1.0
    direction = Vector((0.0, -1.0 if nose else 1.0, 0.0))
    grid = []
    for x, low, high in zip(shape.xs, shape.low, shape.high):
        column = []
        for z in np.linspace(low, high, ROWS):
            hit, normal = tree.ray_cast(Vector((x, start, float(z))), direction)[:2]
            if hit is None:
                break
            column.append((hit, normal if normal.dot(direction) < 0 else -normal))
        if len(column) == ROWS:
            grid.append(column)
    if len(grid) < 2:
        raise ValueError('nothing of the %s for %s to lie on' % (shape.end, shape.name))
    material = car.mat[car.light(shape.light, shape.material)] if shape.light else car.mat[shape.material]
    return _sheet(car, car.name(*shape.name.split('.')), grid, shape.lift, material)


def headlamp(car: Build, tree: BVHTree, opening: Opening, side: int) -> bpy.types.Object:
    """A headlamp let into the hood of the body that ``tree`` holds: in a dark housing two projectors and a bright line along
    the crease, under a cover flush with the metal whose amber front is the turn signal and the rest clear.
    Returns the solid to cut from the body for it."""
    label = 'right' if side > 0 else 'left'
    patch = hood_patch(car.spec.body, opening.front, opening.inner_end, opening.outer_end, cols=13, rows=25)
    surface = [[tree.find_nearest(Vector((side * x, car.y(float(s)), z)))[0] for x, s, z in column] for column in patch]
    grid = _with_normals(surface)

    def plate(part: str, columns: slice, rows: slice, lift: float, material: bpy.types.Material) -> None:
        _sheet(car, car.name(*part.split('.')), [column[rows] for column in grid[columns]], lift, material)

    floor = 0.006 - opening.depth
    plate('headlamp.%s.housing' % label, slice(None, None, 2), slice(None, None, 3), floor, car.mat['housing'])    # dark: coarser
    plate('headlamp.%s.strip' % label, slice(1, 3), slice(6, -2), floor + 0.012, car.mat['chrome'])
    for k, (column, row) in enumerate(((5, 14), (9, 17))):
        point, normal = grid[column][row]
        _projector(car, car.name('headlamp', label, 'projector%d' % k), point - normal * 0.022, normal)
    plate('turn.front.%s.lens' % label, slice(None), slice(None, 5), -0.0015,
          car.mat[car.light('turn.front.%s' % label, 'lens_amber')])
    plate('headlamp.%s.lens' % label, slice(None), slice(4, None), -0.0015,
          car.mat[car.light('headlamp.%s' % label, 'lens_smoke')])
    return _prism(car, 'cut.headlamp.%s' % label, grid, 0.03, opening.depth)


def _projector(car: Build, name: str, centre: Vector, facing: Vector) -> None:
    """A headlamp's projector: a round lens in a bright ring, looking along ``facing``."""
    turn = rotation_to(facing)
    lathe(car, name + '.ring', [(0.022, 0.0), (0.028, 0.012), (0.034, 0.008), (0.035, -0.004)], car.mat['chrome'], 20,
          location=centre, rotation=turn)
    lathe(car, name + '.lens', [(0.0, 0.016), (0.012, 0.013), (0.023, 0.004)], car.mat['lens_clear'], 20, location=centre,
          rotation=turn)


def _with_normals(points: list[list[Vector]]) -> list[list[tuple[Vector, Vector]]]:
    """Each point of a grid on the body with the grid's own normal there, outward: smoother than the faces' under it."""
    columns, rows = len(points), len(points[0])
    out = []
    for c in range(columns):
        column = []
        for r in range(rows):
            across = points[min(c + 1, columns - 1)][r] - points[max(c - 1, 0)][r]
            along = points[c][min(r + 1, rows - 1)] - points[c][max(r - 1, 0)]
            normal = across.cross(along).normalized()
            column.append((points[c][r], normal if normal.y + normal.z > 0 else -normal))
        out.append(column)
    return out


def _prism(car: Build, name: str, grid: list[list[tuple[Vector, Vector]]], above: float, below: float) -> bpy.types.Object:
    """A closed solid over a patch of the surface, ``above`` it and ``below``, for a boolean to cut; its faces are dark."""
    columns, rows = len(grid), len(grid[0])
    verts = [p + n * above for column in grid for p, n in column] + [p - n * below for column in grid for p, n in column]
    half = columns * rows
    at_ = lambda c, r: c * rows + r
    quads = [[at_(c, r), at_(c + 1, r), at_(c + 1, r + 1), at_(c, r + 1)]
             for c in range(columns - 1) for r in range(rows - 1)]
    faces = quads + [[half + i for i in quad[::-1]] for quad in quads]
    rim = ([at_(c, 0) for c in range(columns)] + [at_(columns - 1, r) for r in range(1, rows)]
           + [at_(c, rows - 1) for c in range(columns - 2, -1, -1)] + [at_(0, r) for r in range(rows - 2, 0, -1)])
    faces += [[b, a, half + a, half + b] for a, b in zip(rim, [*rim[1:], rim[0]])]
    ob = mesh_object(car, name, verts, faces, car.mat['housing'])
    outward(ob)
    ob.hide_viewport = ob.hide_render = True
    ob['own_walls'] = True
    return ob


def flush_handle(car: Build, tree: BVHTree, name: str, line: Sequence[Point], side: int) -> list[bpy.types.Object]:
    """A door handle level with the skin: a painted plate along ``line``, ``(s, z)`` on the side view, over a dark one a little
    larger that shows round it. ``name`` is the painted plate's; the dark one is ``name`` and ``line``."""
    first, last = line[0], line[-1]

    def plate(label: str, grow: float, lift: float, material: bpy.types.Material) -> bpy.types.Object:
        grid = []
        for t in np.linspace(0.0, 1.0, 12):
            s = first[0] + (last[0] - first[0]) * t + grow * (2 * t - 1)
            middle = first[1] + (last[1] - first[1]) * t
            half = 0.019 * min(1.0, 0.55 + 6.0 * min(t, 1.0 - t)) + grow
            column = []
            for z in np.linspace(middle - half, middle + half, ROWS):
                hit, normal = tree.ray_cast(Vector((side * 2.0, car.y(float(s)), float(z))), Vector((-side, 0.0, 0.0)))[:2]
                if hit is None:
                    raise ValueError('no skin for the handle %s' % name)
                column.append((hit, normal if normal.x * side > 0 else -normal))
            grid.append(column)
        return _sheet(car, label, grid, lift, material)

    return [plate(name, 0.0, 0.005, car.mat['paint']), plate(name + '.line', 0.006, 0.0025, car.mat['dark'])]


def pod_mirror(car: Build, label: str, side: int) -> list[bpy.types.Object]:
    """A streamlined mirror housing on a short stalk at the front of the door top, its glass facing back along the car."""
    spec = car.spec
    s = spec.doors.mirror_s
    edge = at(spec.body.half_width, s) * tumble(spec.body, 1.0) - 0.02
    belt = spec.belt_z
    middle = Vector((side * (edge + 0.12), car.y(s), belt + 0.085))
    shade = car.mat['plastic' if spec.bright == 'plastic' else 'paint']

    def ring(ahead: float, wide: float, tall: float) -> list[Vector]:
        out = []
        for a in np.linspace(0.0, 2 * np.pi, 24, endpoint=False):
            u, v = np.cos(a), np.sin(a)
            u, v = np.sign(u) * abs(u) ** 0.6, np.sign(v) * abs(v) ** 0.6
            out.append(middle + Vector((float(0.5 * wide * u), float(ahead), float(0.5 * tall * v))))
        return out

    head = loft(car, car.name('mirror', label, 'head'),
                [ring(-0.035, 0.175, 0.092), ring(0.0, 0.18, 0.096), ring(0.045, 0.14, 0.072), ring(0.068, 0.07, 0.036)], shade)
    for poly in head.data.polygons:
        poly.use_smooth = True
    glass = mesh_object(car, car.name('mirror', label, 'glass'), ring(-0.038, 0.155, 0.074), [list(range(24))],
                        car.mat['reflector'])
    stalk = tube(car, car.name('mirror', label, 'stalk'),
                 [(side * edge, car.y(s - 0.02), belt + 0.006), (side * (edge + 0.03), car.y(s), belt + 0.045),
                  (side * (edge + 0.07), car.y(s), belt + 0.06)], 0.016, shade)
    return [stalk, head, glass]
