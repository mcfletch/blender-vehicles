"""The doors: cut from the body with a shut-line gap, each its own object hinged at its front edge."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from vehicles.parts import onto_body, side_mirror, tube
from vehicles.profile import Point, at
from vehicles.scene import Build
from vehicles.solids import apply_boolean, apply_modifiers, copy_object, side_prism

__all__ = ['door_outline', 'doors']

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


def doors(car: Build, body: bpy.types.Object, carried: dict[str, list[bpy.types.Object]]) -> list[bpy.types.Object]:
    """The two doors, cut from ``body``, each with its origin on the hinge line so it swings open about its local Z axis. The
    handle, the mirror and the parts in ``carried`` (the door glass and its chrome) are parented to it."""
    spec = car.spec
    apply_modifiers(body)
    made = []
    for side, label in ((-1, 'left'), (1, 'right')):
        x0, x1 = side * 0.70, side * 1.6
        opening = side_prism(car, 'cut.door.' + label, door_outline(car, 0.0), x0, x1, car.mat['paint'])
        panel = side_prism(car, 'cut.doorpanel.' + label, door_outline(car, spec.doors.gap), x0 - side * 0.01, x1, car.mat['paint'])
        grip = onto_body(car, body, spec.doors.handle, side, 0.012)
        door = copy_object(car, body, car.name('door', label))
        apply_boolean(car, door, panel, 'INTERSECT')
        apply_boolean(car, body, opening, 'DIFFERENCE')
        hinge = Vector((side * at(spec.body.half_width, spec.doors.hinge_s), car.y(spec.doors.hinge_s), spec.doors.hinge_z))
        door.data.transform(Matrix.Translation(-hinge))
        door.location = hinge
        handle = tube(car, car.name('door', label, 'handle'), grip, 0.009, car.mat['chrome'])
        for part in [handle, *side_mirror(car, label, side), *carried.get(label, [])]:
            part.parent = door
            part.matrix_parent_inverse = Matrix.Translation(-hinge)
        made.append(door)
    return made
