"""The doors: cut from the body with a shut-line gap, each its own object hinged at its front edge."""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from vehicles.greenhouse import PILLAR_DEPTH, Greenhouse
from vehicles.parts import onto_body, side_mirror, tube
from vehicles.profile import Point, at, inset_polygon
from vehicles.scene import Build
from vehicles.solids import apply_boolean, apply_modifiers, copy_object, loft, side_prism

__all__ = ['Door', 'door_outline', 'doors', 'leaves']

#: Which way the outline's lower corners turn: +1 rounds the corners at the foot of the door.
CORNER_TURN = 1.0


def door_outline(car: Build, inset: float) -> list[Point]:
    """The door's outline on the side view, ``(s, z)``, brought in by ``inset`` all round below the belt: its front edge leans
    forward from the A pillar's foot at the belt down to the sill, and its lower corners are rounded."""
    d, belt = car.spec.doors, car.spec.belt_z
    f, ff, r, b, t, c = d.front + inset, d.front_foot + inset, d.rear - inset, d.bottom_z + inset, d.top_z, d.corner
    arc = lambda cs, cz, a0: [(cs + c * math.cos(a), cz + CORNER_TURN * c * math.sin(a)) for a in np.linspace(a0, a0 + math.pi / 2, 7)]
    top_front = f + (f - ff) * (t - belt) / (belt - b)
    return [(top_front, t)] + arc(ff + c, b + c, math.pi) + arc(r - c, b + c, math.pi * 1.5)[1:] + [(r, t)]


@dataclass(frozen=True)
class Door:
    """One door of each side: its name's end, its opening's outline and the same brought in by the shut line's gap, its hinge's
    ``s`` and the line of its handle."""

    suffix: str                       # '' for the front door, 'rear_' for the rear: the group is 'door.<suffix><side>'
    outline: list[Point]
    panel: list[Point]
    hinge_s: float
    handle: Sequence[Point]


def leaves(car: Build) -> list[Door]:
    """The doors of one side, front first."""
    d = car.spec.doors
    out = [Door('', door_outline(car, 0.0), door_outline(car, d.gap), d.hinge_s, d.handle)]
    if d.second is not None:
        outline = list(d.second.outline)
        out.append(Door('rear_', outline, inset_polygon(outline, d.gap), d.second.hinge_s, d.second.handle))
    return out


def _crossings(outline: Sequence[tuple[float, float]], z: float) -> list[float]:
    """The s at which the side-view ``outline`` crosses the height ``z``."""
    return [s0 + (s1 - s0) * (z - z0) / (z1 - z0)
            for (s0, z0), (s1, z1) in zip(outline, [*outline[1:], outline[0]]) if (z0 <= z) != (z1 <= z)]


def _posts(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """Behind each shut line between two doors, the post of the body they close against, one solid from the floor to the
    roof. Below the belt its outer face is just inside the doors' skin and its inner face outboard of their trim; its head
    sweeps inboard to the foot of the side window, and above that it is the window pillar."""
    spec, inside, c = car.spec, car.spec.interior, car.spec.cabin
    window = Greenhouse(c)
    sill = c.foot_z - 0.16              # where the sweep to the window starts
    made = []
    found = leaves(car)
    for k, ahead in enumerate(found[:-1]):
        pillar = c.pillars[k] if k < len(c.pillars) else None
        for side, label in ((-1, 'left'), (1, 'right')):
            rings = []
            for z in [*np.linspace(inside.floor_z - 0.02, sill, 12, endpoint=False), *np.linspace(sill, c.foot_z, 7)]:
                shut = max(_crossings(ahead.outline, min(max(z, spec.doors.bottom_z + 0.05), spec.doors.top_z - 0.05)))
                sweep = min(max((z - sill) / (c.foot_z - sill), 0.0), 1.0)
                sweep = sweep * sweep * (3.0 - 2.0 * sweep)
                corners = []
                for back, ds in enumerate((-0.045, 0.045)):
                    hit = onto_body(car, body, [(shut + ds, z)], side, 0.0)
                    skin = abs(hit[0][0]) if hit else at(spec.body.half_width, shut)
                    s = shut + ds
                    if pillar is not None:
                        s += sweep * (window.pillar_edge(pillar, bool(back), c.foot_z) - s)
                    head = float(window.x(s, c.foot_z)) + 0.004
                    outer = skin - 0.018
                    inner = min(inside.half_width + 0.015, skin - 0.05)
                    outer += sweep * (head - outer)
                    inner += sweep * (head - PILLAR_DEPTH - inner)
                    corners.append([(side * x, car.y(s), z) for x in (outer, inner)])
                (front_out, front_in), (back_out, back_in) = corners
                rings.append([front_out, back_out, back_in, front_in])
            if pillar is not None:             # its first section is the head already made
                rings += [[(side * x, car.y(s), z) for x, s, z in ring] for ring in window.pillar_rings(pillar, PILLAR_DEPTH)[1:]]
            post = loft(car, car.name('post', '%d' % k, label), rings, car.mat['paint'])
            if c.roof != 'paint':
                post.data.materials.append(car.mat[c.roof])
                for face in post.data.polygons:
                    face.material_index = int(face.center.z > c.foot_z)
            made.append(post)
    return made


def _rail(car: Build, body: bpy.types.Object, leaf: Door, side: int, key: str) -> bpy.types.Object:
    """The top of a door: a solid from its skin in to the foot of its window, which the glass and its frame stand on."""
    c = car.spec.cabin
    window = Greenhouse(c)
    start, end = window.window_span()
    spans = _crossings(leaf.outline, c.foot_z - 0.03)
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    rings = []
    for s in np.linspace(max(min(spans), start) + 0.006, min(max(spans), end) - 0.006, 16):
        glass = float(window.x(s, c.foot_z))
        hit = tree.ray_cast(Vector((side * (glass + 0.06), car.y(s), c.foot_z + 0.3)), Vector((0, 0, -1)))[0]
        skin = min((hit.z if hit is not None else c.foot_z - 0.03) - 0.012, c.foot_z - 0.012)
        section = ((glass - 0.012, c.foot_z + 0.004), (glass + 0.012, c.foot_z + 0.004), (glass + 0.06, skin),
                   (glass + 0.045, skin - 0.035), (glass - 0.012, c.foot_z - 0.03))
        rings.append([(side * x, car.y(s), z) for x, z in section])
    return loft(car, car.name('door', key, 'rail'), rings, car.mat['paint'])


def _shut_gap(car: Build, body: bpy.types.Object, ahead: Door, behind: Door, x0: float, x1: float) -> None:
    """Take from ``body`` the blade of skin left between the openings of two neighbouring doors, so the shut line between
    them shows the post."""
    spec = car.spec
    heights = [float(z) for z in np.linspace(spec.doors.bottom_z + 0.005, spec.doors.top_z - 0.005, 9)]
    front = [(max(_crossings(ahead.outline, z)) - 0.003, z) for z in heights]
    back = [(min(_crossings(behind.outline, z)) + 0.003, z) for z in heights]
    opening = side_prism(car, 'cut.shut.%s' % behind.suffix, front + back[::-1], x0, x1, car.mat['paint'])
    apply_boolean(car, body, opening, 'DIFFERENCE')


def doors(car: Build, body: bpy.types.Object, carried: dict[str, list[bpy.types.Object]]) -> list[bpy.types.Object]:
    """The doors, cut from ``body``, each with its origin on the hinge line so it swings open about its local Z axis. The
    handle, the front door's mirror and the parts in ``carried`` (by the group's end, such as ``rear_left``: the glass and trim
    a door takes with it) are parented to it."""
    spec = car.spec
    apply_modifiers(body)
    made = []
    _posts(car, body)                   # while the body's sides are whole, to stand the posts just inside them
    for side, label in ((-1, 'left'), (1, 'right')):
        # from just inside the hollowed cabin's wall: any further out leaves a sheet of the body across the doorway
        x0, x1 = side * min(0.70, spec.interior.half_width - 0.08), side * 1.6
        for leaf in leaves(car):
            key = leaf.suffix + label
            opening = side_prism(car, 'cut.door.' + key, leaf.outline, x0, x1, car.mat['paint'])
            panel = side_prism(car, 'cut.doorpanel.' + key, leaf.panel, x0 - side * 0.01, x1, car.mat['paint'])
            grip = onto_body(car, body, leaf.handle, side, 0.012)
            door = copy_object(car, body, car.name('door', key))
            apply_boolean(car, door, panel, 'INTERSECT')
            rail = _rail(car, body, leaf, side, key)
            apply_boolean(car, body, opening, 'DIFFERENCE')
            hinge = Vector((side * at(spec.body.half_width, leaf.hinge_s), car.y(leaf.hinge_s), spec.doors.hinge_z))
            door.data.transform(Matrix.Translation(-hinge))
            door.location = hinge
            handle = tube(car, car.name('door', key, 'handle'), grip, 0.009, car.mat['chrome'])
            mirror = [] if leaf.suffix else side_mirror(car, label, side)
            for part in [handle, rail, *mirror, *carried.get(key, [])]:
                part.parent = door
                part.matrix_parent_inverse = Matrix.Translation(-hinge)
            made.append(door)
        for ahead, behind in zip(leaves(car), leaves(car)[1:]):
            _shut_gap(car, body, ahead, behind, x0, x1)
    return made
