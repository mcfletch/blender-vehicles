"""A tailgate: the tail's skin below the belt cut into a panel hinged at the roof's edge, the opening behind it, and the load
area that opening shows.

The gate is one group, ``door.tailgate``: the panel of the body's skin, which
carries its origin on the hinge, and what :mod:`vehicles.cabin` takes of the
greenhouse for it, its window and the frame round that.
"""
from __future__ import annotations

from dataclasses import replace

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from vehicles.greenhouse import Greenhouse
from vehicles.loadbay import load_floor
from vehicles.openings import BOX_OVER, tailgate_hinge, tailgate_outline, wheel_box
from vehicles.panels import split, thicken
from vehicles.parts import tube
from vehicles.profile import at, inset_polygon
from vehicles.scene import Build
from vehicles.solids import apply_boolean, box, copy_object, front_prism
from vehicles.surface import face

__all__ = ['load_area', 'tailgate']

#: How far behind the rear seats' hip points the load floor starts: behind the foot of their backs.
BEHIND_SEATS = 0.3


def _skin(car: Build, body: bpy.types.Object) -> bpy.types.Object:
    """A copy of the faces of ``body`` that make the outside of its tail: all that looks neither forward nor down, behind the
    foot of the back window."""
    spec, c = car.spec, car.spec.cabin
    row = Greenhouse(c).backlight()[0]
    foot = row[row.shape[0] // 2:]                 # (x, s, z) from the middle to the right corner
    floor = c.foot_z - c.skirt                     # the floor the greenhouse's cut leaves, which the skirt covers
    skin = copy_object(car, body, car.name('cut', 'tailskin'))
    bm = bmesh.new()
    bm.from_mesh(skin.data)
    bm.normal_update()

    def outside(f: bmesh.types.BMFace) -> bool:
        centre, normal = f.calc_center_median(), f.normal
        behind = spec.nose_y - centre.y > float(np.interp(abs(centre.x), foot[:, 0], foot[:, 1])) - 0.003
        cut_floor = normal.z > 0.9 and abs(centre.z - floor) < 0.01
        return behind and not cut_floor and normal.y < 0.3 and normal.z > -0.5            # +Y is toward the nose

    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not outside(f)], context='FACES')
    bm.to_mesh(skin.data)
    bm.free()
    return skin


def tailgate(car: Build, body: bpy.types.Object, carried: list[bpy.types.Object]) -> bpy.types.Object:
    """Cut the tailgate from ``body`` and open the body behind it, the gate's origin on its hinge line, so it swings about its
    local X axis. Its handle and the parts in ``carried`` are parented to it."""
    spec = car.spec
    gate, length = spec.doors.tailgate, spec.body.length
    assert gate is not None
    outline = tailgate_outline(spec)
    skin = _skin(car, body)
    door = split(car, skin, car.name('door', 'tailgate'), inset_polygon(outline, spec.doors.gap), lambda p: (p.x, p.z),
                 lambda q: Vector((q[0], car.y(length), q[1])), Vector((0.0, 1.0, 0.0)))
    bpy.data.objects.remove(skin, do_unlink=True)
    if door is None:
        raise ValueError('no tail skin inside the tailgate: Tailgate.sill_z is above the body')
    thicken(door, gate.depth, car.mat['paint'], level=True)
    opening = front_prism(car, 'cut.door.tailgate', outline, spec.interior.span[1] - 0.2, length + 0.3, car.mat['paint'])
    apply_boolean(car, body, opening, 'DIFFERENCE')

    s, z = tailgate_hinge(spec)
    hinge = Vector((0.0, car.y(s), z))
    door.data.transform(Matrix.Translation(-hinge))
    door.location = hinge
    parts = list(carried)
    handle_z = gate.handle_z if gate.handle_z is not None else spec.cabin.foot_z - 0.12
    at_s = face(spec.body, 0.0, handle_z, tail=True)
    if at_s is not None:
        y = car.y(at_s) - 0.018
        parts.append(tube(car, car.name('door', 'tailgate', 'handle'), [(-0.06, y, handle_z), (0.06, y, handle_z)], 0.011,
                          car.mat[spec.bright], profile=True))
    for part in parts:
        part.parent = door
        part.matrix_parent_inverse = Matrix.Translation(-hinge)
    return door


def load_area(car: Build) -> list[bpy.types.Object]:
    """Behind the rear seats of a car with a tailgate, a floor to the tail, boxed over the wheels, and its front edge closed
    down to the cabin's floor; where a rear wheel's opening reaches ahead of that edge, its box carries on beside the seat. The
    ``interior`` group. A car with a load bay has its own."""
    spec, inside = car.spec, car.spec.interior
    gate = spec.doors.tailgate
    if gate is None or spec.bay is not None:
        return []
    floor_z = gate.floor_z if gate.floor_z is not None else gate.sill_z - 0.012
    start = inside.seats[-1] + BEHIND_SEATS
    # to just inside the tail's skin, under the sill
    tail = face(spec.body, 0.0, floor_z, tail=True)
    end = (tail if tail is not None else spec.body.length - 0.1) - 0.04
    half = min(inside.half_width - 0.004, *(at(spec.body.half_width, float(s)) - 0.06 for s in np.linspace(start, end, 9)))
    boxed = replace(spec, interior=replace(inside, wheel_boxes=True, half_width=half + 0.004))
    parts = [load_floor(car, car.name('load', 'floor'), boxed, floor_z, start, end, (), car.mat['carpet'])]
    low = inside.floor_z
    parts.append(box(car, car.name('load', 'front'), (0.0, car.y(start + 0.008), 0.5 * (low + floor_z)),
                     (2 * half, 0.016, floor_z - low), car.mat['carpet'], bevel=0.004))
    front = min(s for s, _z in spec.wheels.rear_arch) - BOX_OVER
    over = wheel_box(boxed, spec.wheels.rear_s)
    if over is not None and front < start and over[1] < half:
        top, inner = over
        for side, label in ((-1, 'left'), (1, 'right')):
            parts.append(box(car, car.name('load', 'arch', label),
                             (side * 0.5 * (inner + half), car.y(0.5 * (front + start + 0.01)), 0.5 * (low + top)),
                             (half - inner, start + 0.01 - front, top - low), car.mat['carpet'], bevel=0.02))
    for part in parts:
        part['group'] = 'interior'
    return parts
