"""What every car wears, built from its :class:`~vehicles.spec.Trim`: number plates, badges, exhaust pipes and wipers."""
from __future__ import annotations

import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from vehicles.openings import barn_outline, inside, tailgate_outline
from vehicles.parts import lathe, rotation_to, tube
from vehicles.profile import at
from vehicles.scene import Build
from vehicles.solids import box
from vehicles.surface import raked

__all__ = ['trim']


def trim(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """Put ``car``'s plates, badges, exhaust and wipers on. Call once the body's openings are cut and the bumpers are on."""
    spec, t = car.spec, car.spec.trim
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    shell = BVHTree.FromObject(body, graph)
    parts = []
    bumper = spec.bumper
    plate_z = t.plate_z if t.plate_z is not None else bumper.rear_z + 0.15
    badge_z = t.badge_z if t.badge_z is not None else at(spec.body.crown, 0.05) - 0.03
    rear_badge_z = t.rear_badge_z if t.rear_badge_z is not None else plate_z + 0.13
    y = _surface(car, shell, t.plate_x, plate_z, front=False)
    parts += _on_door(car, _plate(car, 'rear', t.plate_x, y - 0.006, plate_z), t.plate_x, plate_z)
    front_z = t.front_plate_z if t.front_plate_z is not None else bumper.front_z - 0.03
    if bumper.split or bumper.integral:            # no bar across the middle: the plate stands on the nose
        front_y = _surface(car, shell, 0.0, front_z, front=True) + 0.01
    else:
        front_y = _foremost(car.collection.objects[car.name('bumper', 'front')], graph) + 0.006
    parts += _plate(car, 'front', 0.0, front_y, front_z)
    for name, x, z, front in (('front', 0.0, badge_z, True), ('rear', t.rear_badge_x, rear_badge_z, False)) if t.badges else ():
        y = _surface(car, shell, x, z, front)
        if front:               # on a grille standing proud of the body, where it lies across one
            y = max(y, _frontmost(car, graph, x, z))
        sign = 1.0 if front else -1.0
        badge = lathe(car, car.name('badge', name), [(0.0, 0.012), (0.03, 0.01), (0.042, 0.004), (0.045, -0.004)],
                      car.mat['chrome'], 40, location=(x, y, z), rotation=rotation_to((0.0, sign, 0.0)))
        parts += [badge] if front else _on_door(car, [badge], x, z)
    _exhaust(car)
    if t.wipers:
        _wipers(car, graph)
    return parts


def _on_door(car: Build, parts: list[bpy.types.Object], x: float, z: float) -> list[bpy.types.Object]:
    """``parts`` at ``(x, z)`` on the tail, given to the barn door or tailgate that stands there so they swing with it."""
    barn = car.spec.doors.barn
    leaves = [('barn_' + label, barn_outline(barn, side, 0.0)) for side, label in ((-1, 'left'), (1, 'right'))] if barn else []
    if car.spec.doors.tailgate is not None:
        leaves.append(('tailgate', tailgate_outline(car.spec)))
    for key, outline in leaves:
        if inside(outline, x, z):
            for part in parts:
                part['group'] = 'door.' + key
    return parts


def _frontmost(car: Build, graph, x: float, z: float) -> float:
    """The ``y`` of the foremost thing of the car seen from ahead about ``(x, z)``, over a badge's height."""
    ahead = car.y(-1.0)
    hits = [bpy.context.scene.ray_cast(graph, (x, ahead, z + dz), (0.0, -1.0, 0.0))[:2]
            for dz in (-0.03, -0.015, 0.0, 0.015, 0.03)]
    return max((where.y for hit, where in hits if hit), default=-math.inf)


def _surface(car: Build, shell: BVHTree, x: float, z: float, front: bool) -> float:
    """Blender Y of the body's surface at ``(x, z)``, seen from ahead or from behind."""
    sign = 1.0 if front else -1.0
    end = car.y(0.0 if front else car.spec.body.length)
    hit = shell.ray_cast(Vector((x, end + sign, z)), Vector((0.0, -sign, 0.0)))[0]
    if hit is None:
        raise ValueError('nothing at x %.2f z %.2f on the %s of the car: move the trim' % (x, z, 'nose' if front else 'tail'))
    return hit.y


def _foremost(ob: bpy.types.Object, graph: bpy.types.Depsgraph) -> float:
    evaluated = ob.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    y = max((evaluated.matrix_world @ v.co).y for v in mesh.vertices if abs(v.co.x) < 0.2)
    evaluated.to_mesh_clear()
    return y


def _plate(car: Build, end: str, middle: float, y: float, z: float) -> list[bpy.types.Object]:
    """A number plate in a chrome frame."""
    half, high = 0.16, 0.055
    edge = [(-half, -high), (half, -high), (half, high), (-half, high)]
    frame = tube(car, car.name('plate', end, 'frame'), [(middle + x, y, z + dz) for x, dz in edge], 0.007, car.mat[car.spec.bright],
                 profile=True, closed=True)
    face = box(car, car.name('plate', end), (middle, y, z), (2 * half, 0.012, 2 * high), car.mat['whitewall'], bevel=0.003)
    return [frame, face]


def _exhaust(car: Build) -> None:
    """A thick-rimmed pipe with a dark bore under the tail at each of ``Trim.exhaust_x``."""
    spec, t = car.spec, car.spec.trim
    length = spec.body.length
    z = t.exhaust_z if t.exhaust_z is not None else at(spec.body.bottom, length - 0.2) - 0.04
    r = t.exhaust_radius
    pipe = [(0.76 * r, -0.13), (0.98 * r, -0.13), (r, 0.11), (0.97 * r, 0.125), (0.85 * r, 0.128), (0.78 * r, 0.12), (0.76 * r, -0.02)]
    for k, x in enumerate(t.exhaust_x):
        where = (x, car.y(raked(spec.body, length, z, x)) + 0.05, z)
        back = rotation_to((0.0, -1.0, 0.0))
        lathe(car, car.name('exhaust', str(k)), pipe, car.mat['chrome'], 40, location=where, rotation=back)
        lathe(car, car.name('exhaust', str(k), 'bore'), [(0.0, -0.02), (0.77 * r, -0.02)], car.mat['dark'], 40, location=where,
              rotation=back)


def _wipers(car: Build, graph: bpy.types.Depsgraph) -> None:
    """An arm and a blade each side, lying parked along the foot of the windshield."""
    glass = car.collection.objects[car.name('glass', 'windshield')]
    pane = BVHTree.FromObject(glass, graph)
    (foot_s, foot_z), (head_s, head_z) = car.spec.cabin.windshield

    def on_glass(x: float, share: float) -> tuple[float, float, float]:
        z = foot_z + share * (head_z - foot_z)
        hit = pane.ray_cast(Vector((x, car.y(foot_s) + 1.0, z)), Vector((0.0, -1.0, 0.0)))[0]
        y = hit.y if hit is not None else car.y(foot_s + share * (head_s - foot_s))
        return x, y + 0.012, z

    for side, pivot in (('left', -0.45), ('right', 0.12)):
        tip = pivot + 0.36
        tube(car, car.name('wiper', side, 'arm'), [on_glass(pivot, 0.03), on_glass(pivot + 0.12, 0.09), on_glass(pivot + 0.2, 0.13)],
             0.006, car.mat[car.spec.bright])
        tube(car, car.name('wiper', side, 'blade'), [on_glass(x, 0.13) for x in (tip - 0.34, tip - 0.17, tip)], 0.007,
             car.mat['rubber'])
