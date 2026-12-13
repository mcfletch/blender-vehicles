"""The undercarriage: what is seen of a car lying on its side or its roof.

A flat belly pan closing the floor between the wheels, with an exhaust, a fuel
tank, a sump, a drive shaft and the axles hung under it. It is very low polygon
(:data:`~vehicles.checks.CHASSIS_BUDGET`), being a surface that is seldom in view. The downward faces of
the body round it take the same dark material.
"""
from __future__ import annotations

import bpy
from mathutils import Vector

from vehicles.parts import rotation_to
from vehicles.profile import at
from vehicles.scene import Build
from vehicles.solids import box, cylinder, loft

__all__ = ['chassis']

#: The sides of a pipe or a shaft.
SIDES = 6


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
    for k, (a, b) in enumerate(zip(elbows, elbows[1:])):
        pipe('exhaust%d' % k, a, b, 0.028, steel)
    pipe('muffler', hung(w.rear_s - 1.0, 0.22, 0.04), hung(w.rear_s - 0.55, 0.22, 0.04), 0.07, steel)
    pipe('shaft', hung(w.front_s + 0.6, 0.0, 0.03), hung(w.rear_s, 0.0, 0.03), 0.035, dark)
    for axle, s in (('front', w.front_s), ('rear', w.rear_s)):
        reach = w.track - 0.5 * w.width
        pipe('axle.' + axle, hung(s, -reach, 0.02), hung(s, reach, 0.02), 0.035, dark)
    block('differential', w.rear_s, 0.0, (0.24, 0.22, 0.09))
    block('sump', w.front_s + 0.15, 0.0, (0.34, 0.5, 0.08))
    block('tank', min(w.rear_s + 0.5, length - 0.45), -0.18, (0.55, 0.36, 0.07))
    for side, label in ((-1, 'left'), (1, 'right')):
        block('rail.' + label, 0.5 * (w.front_s + w.rear_s), side * (between - 0.06), (0.07, w.rear_s - w.front_s, 0.045))

    body.data.materials.append(dark)
    slot = len(body.data.materials) - 1
    for face in body.data.polygons:
        s = min(max(spec.nose_y - face.center.y, 0.0), length)
        overhang = not first <= s <= last                          # where the body rolls up to meet a bumper
        if spec.bumper.integral:        # painted ends curve under as they are: only what lies along the floor is dark
            under = face.normal.z < -0.6 and face.center.z < at(spec.body.bottom, s) + 0.07
        else:
            under = face.normal.z < (-0.4 if overhang else -0.6) and face.center.z < w.axle_z + 0.2
        if under:
            face.material_index = slot
    return parts
