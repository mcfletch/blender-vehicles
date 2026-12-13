"""The undercarriage: what is seen of a car lying on its side or its roof.

A flat belly pan closing the floor between the wheels, with an exhaust, a fuel
tank, a sump, a drive shaft and the axles hung under it. It is very low polygon
(:data:`~vehicles.checks.CHASSIS_BUDGET`), being a surface that is seldom in view. The downward faces of
the body round it take the same dark material.
"""
from __future__ import annotations

from collections.abc import Callable

import bmesh
import bpy
from mathutils import Vector

from vehicles.axles import axle
from vehicles.parts import rotation_to
from vehicles.profile import at
from vehicles.scene import Build
from vehicles.solids import box, cylinder, loft

__all__ = ['chassis']

#: The sides of a pipe or a shaft.
SIDES = 6

#: The share of an edge near its end within which the underside's edge goes through that end.
SNAP = 0.25


def chassis(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """Hang the undercarriage under ``car`` and darken the underside of ``body``. Call before the doors are cut from it."""
    spec, w = car.spec, car.spec.wheels
    dark, steel = car.mat['underside'], car.mat['steel']
    length = spec.body.length
    between = w.track - 0.5 * w.width - 0.08              # the pan's half-width where a wheel is beside it

    openings = [s for arch in (w.front_arch, w.rear_arch) for s, _z in arch]
    first = min(w.front_s - w.radius, *openings)                  # the pan runs over both wheel openings
    last = min(max(w.rear_s + w.radius, *openings, spec.interior.span[1] + 0.15), length - 0.22)    # and under all the floor

    def belly(s: float) -> float:
        """The height things are hung from at ``s``: the body's bottom line, and under the floor where there is cabin floor above."""
        line = at(spec.body.bottom, s)
        ahead, behind = spec.interior.span
        return min(line, spec.interior.floor_z - 0.035) if max(first, ahead) <= s <= min(last, behind) else line

    def half(s: float) -> float:
        by_wheel = any(abs(s - axle) < w.radius + 0.08 for axle in (w.front_s, w.rear_s))
        return between if by_wheel else max(between, at(spec.body.half_width, s) - 0.09)

    steps = [edge for axle in (w.front_s, w.rear_s) for edge in (axle - w.radius - 0.08, axle + w.radius + 0.08)]
    steps += spec.interior.span                               # where the pan steps between the floor and the body's line
    stations = sorted({first, last, 0.5 * (first + last),
                       *(s + d for s in steps for d in (-0.005, 0.005) if first < s + d < last)})
    rings = [[(x, car.y(s), belly(s) + z) for x, z in
              ((-half(s), 0.0), (half(s), 0.0), (half(s), 0.012), (-half(s), 0.012))] for s in stations]
    parts = [loft(car, car.name('chassis', 'pan'), rings, dark)]

    def hung(s: float, x: float, drop: float) -> Vector:
        return Vector((x, car.y(s), belly(s) - drop))

    def pipe(name: str, start: Vector, end: Vector, radius: float, material: bpy.types.Material) -> None:
        parts.append(cylinder(car, car.name('chassis', name), radius, (end - start).length, tuple(0.5 * (start + end)),
                              rotation_to(tuple(end - start)), material, segments=SIDES))

    def block(name: str, s: float, x: float, size: tuple[float, float, float]) -> None:
        """A box under ``belly``, ``size[2]`` deep but no deeper than that under the body's bottom line anywhere along it."""
        along = [s + d * 0.5 * size[1] for d in (-1, 0, 1)]
        top = max(belly(a) for a in along)
        if along[0] < spec.interior.span[1] and along[-1] > spec.interior.span[0]:       # under the cabin's floor, not through it
            top = min(top, spec.interior.floor_z - 0.008)
        bottom = max(top - size[2], max(at(spec.body.bottom, a) for a in along) - size[2])
        high = max(top - bottom, 0.012)
        parts.append(box(car, car.name('chassis', name), (x, car.y(s), top - 0.5 * high), (size[0], size[1], high), dark, bevel=0.0))

    elbows = (hung(w.front_s + 0.35, 0.22, 0.03), hung(w.rear_s - 0.6, 0.22, 0.03), hung(w.rear_s + 0.45, 0.42, 0.03),
              hung(length - 0.14, 0.42, 0.02))
    if 'exhaust' not in spec.waived:        # an electric car has none
        for k, (a, b) in enumerate(zip(elbows, elbows[1:])):
            pipe('exhaust%d' % k, a, b, 0.028, steel)
        pipe('muffler', hung(w.rear_s - 1.0, 0.22, 0.04), hung(w.rear_s - 0.55, 0.22, 0.04), 0.07, steel)
    lines = {end: axle(w, belly(s)) for end, s in (('front', w.front_s), ('rear', w.rear_s))}
    pipe('shaft', hung(w.front_s + 0.6, 0.0, 0.03), Vector((0.0, car.y(w.rear_s), lines['rear'].z)), 0.035, dark)
    for end, s in (('front', w.front_s), ('rear', w.rear_s)):
        line = lines[end]
        pipe('axle.' + end, Vector((-line.reach, car.y(s), line.z)), Vector((line.reach, car.y(s), line.z)), 0.045, dark)
        if line.strut_top is not None:
            for side, label in ((-1, 'left'), (1, 'right')):
                x = side * (line.reach - 0.14)
                pipe('strut.%s.%s' % (end, label), Vector((x, car.y(s), line.z)), Vector((x, car.y(s), line.strut_top)),
                     0.04, dark)
    if lines['rear'].strut_top is None:
        block('differential', w.rear_s, 0.0, (0.24, 0.22, 0.09))
    else:
        parts.append(box(car, car.name('chassis', 'differential'), (0.0, car.y(w.rear_s), lines['rear'].z), (0.24, 0.22, 0.18),
                         dark, bevel=0.0))
    block('sump', w.front_s + 0.15, 0.0, (0.34, 0.5, 0.08))
    block('tank', min(w.rear_s + 0.5, length - 0.45), -0.18, (0.55, 0.36, 0.07))
    for side, label in ((-1, 'left'), (1, 'right')):
        block('rail.' + label, 0.5 * (w.front_s + w.rear_s), side * (between - 0.06), (0.07, w.rear_s - w.front_s, 0.045))

    body.data.materials.append(dark)

    def overhang(co: Vector) -> bool:
        """Whether ``co`` is past the ends of the pan, where the body rolls up to meet a bumper."""
        return not first <= min(max(spec.nose_y - co.y, 0.0), length) <= last

    def lit(co: Vector, normal: Vector) -> float:
        """Below 0 where the body is part of the underside: facing down, and no higher than a little over the axles. Painted
        ends that are the bumpers curve under as they are, so there only what lies along the floor is."""
        if spec.bumper.integral:
            s = min(max(spec.nose_y - co.y, 0.0), length)
            return max(normal.z + 0.6, co.z - (at(spec.body.bottom, s) + 0.07))
        return max(normal.z + (0.4 if overhang(co) else 0.6), co.z - (w.axle_z + 0.2))

    # the edge of the dark is in view under the ends, so the faces it crosses there are divided along it
    _split_where(body.data, lit, len(body.data.materials) - 1, overhang)
    return parts


def _split_where(mesh: bpy.types.Mesh, value: Callable[[Vector, Vector], float], slot: int,
                 divide: Callable[[Vector], bool]) -> None:
    """Give the material ``slot`` to the part of ``mesh`` where ``value``, of a point and the surface's normal there, is below 0.
    Where ``divide`` holds of both ends of an edge ``value`` changes sign along, the faces are divided along the line, so the
    material's edge runs smoothly over them; elsewhere a face takes the material of most of it."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    values = {v: value(v.co, v.normal) for v in bm.verts}
    for edge in list(bm.edges):
        a, b = edge.verts
        if values[a] * values[b] >= 0 or not (divide(a.co) and divide(b.co)):
            continue
        share = values[a] / (values[a] - values[b])
        if min(share, 1.0 - share) < SNAP:          # near enough an end that the line goes through it
            values[a if share < 0.5 else b] = 0.0
            continue
        _new, vert = bmesh.utils.edge_split(edge, a, share)
        values[vert] = 0.0
    for face in list(bm.faces):
        on = [v for v in face.verts if values[v] == 0.0]
        if len(on) == 2 and any(values[v] < 0 for v in face.verts) and any(values[v] > 0 for v in face.verts) \
                and bm.edges.get(on) is None:
            _face, loop = bmesh.utils.face_split(face, *on)
            loop.edge.smooth = True
    for face in bm.faces:
        if sum(values[v] for v in face.verts) < 0:
            face.material_index = slot
    bm.to_mesh(mesh)
    bm.free()
