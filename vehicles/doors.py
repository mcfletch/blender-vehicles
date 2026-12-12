"""The doors: cut from the body with a shut-line gap, each its own object hinged at its front edge."""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import bpy
import numpy as np
from mathutils import Matrix, Vector

from vehicles.parts import onto_body, side_mirror, tube
from vehicles.profile import Point, at, inset_polygon
from vehicles.scene import Build
from vehicles.solids import apply_boolean, apply_modifiers, copy_object, side_prism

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


def doors(car: Build, body: bpy.types.Object, carried: dict[str, list[bpy.types.Object]]) -> list[bpy.types.Object]:
    """The doors, cut from ``body``, each with its origin on the hinge line so it swings open about its local Z axis. The
    handle, the front door's mirror and the parts in ``carried`` (by the group's end, such as ``rear_left``: the glass and trim
    a door takes with it) are parented to it."""
    spec = car.spec
    apply_modifiers(body)
    made = []
    for side, label in ((-1, 'left'), (1, 'right')):
        x0, x1 = side * 0.70, side * 1.6
        for leaf in leaves(car):
            key = leaf.suffix + label
            opening = side_prism(car, 'cut.door.' + key, leaf.outline, x0, x1, car.mat['paint'])
            panel = side_prism(car, 'cut.doorpanel.' + key, leaf.panel, x0 - side * 0.01, x1, car.mat['paint'])
            grip = onto_body(car, body, leaf.handle, side, 0.012)
            door = copy_object(car, body, car.name('door', key))
            apply_boolean(car, door, panel, 'INTERSECT')
            apply_boolean(car, body, opening, 'DIFFERENCE')
            hinge = Vector((side * at(spec.body.half_width, leaf.hinge_s), car.y(leaf.hinge_s), spec.doors.hinge_z))
            door.data.transform(Matrix.Translation(-hinge))
            door.location = hinge
            handle = tube(car, car.name('door', key, 'handle'), grip, 0.009, car.mat['chrome'])
            mirror = [] if leaf.suffix else side_mirror(car, label, side)
            for part in [handle, *mirror, *carried.get(key, [])]:
                part.parent = door
                part.matrix_parent_inverse = Matrix.Translation(-hinge)
            made.append(door)
    return made
