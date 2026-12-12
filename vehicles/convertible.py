"""What a car with no roof wears: the windshield's own frame, the padded roll round the cockpit and the folding soft top.

The soft top is one object in the group ``top`` with two shape keys, ``half``
and ``raised``, over its stowed shape (:mod:`vehicles.softtop`); :func:`set_top`
poses it. The export carries them as morph targets, and a game raises and
lowers the top by setting their weights.
"""
from __future__ import annotations

import bpy
import numpy as np

from vehicles.greenhouse import Greenhouse
from vehicles.parts import tube
from vehicles.scene import Build
from vehicles.softtop import POSES, SoftTopShape, frame_mesh, weights
from vehicles.solids import box, cut, mesh_object, outward, side_prism

__all__ = ['convertible', 'set_top', 'soft_top', 'windshield_frame']


def windshield_frame(car: Build, g: Greenhouse) -> bpy.types.Object:
    """The frame that holds an open car's windshield up, a solid ring round the glass."""
    spec = g.c.open_top
    verts, faces = frame_mesh(g, spec.frame_width, spec.frame_depth)
    frame = mesh_object(car, car.name('frame', 'windshield'), [(x, car.y(s), z) for x, s, z in verts], faces,
                        car.mat[spec.frame_material])
    outward(frame)
    for poly in frame.data.polygons:
        poly.use_smooth = True
    return frame


def _coaming(car: Build, g: Greenhouse, radius: float) -> bpy.types.Object:
    """A padded roll along the cockpit's edge: from each door's rear edge back and round behind the seats."""
    rear = car.spec.doors.rear - 0.02
    half = [p for p in g.foot() if p[1] >= rear]
    loop = [*half, *[(-x, s, z) for x, s, z in half[-2::-1]]]
    ob = tube(car, car.name('coaming'), [(x, car.y(s), z) for x, s, z in loop], radius, car.mat['interior'], profile=True)
    ob['group'] = 'interior'
    return ob


def _bulkhead(car: Build) -> None:
    """The wall behind the seats of an open car, where their backs do not hide what lies beyond them: from the floor, ahead
    of the rear wheel's opening, leaning back with the seats to the rear of the cockpit."""
    inside, wheels = car.spec.interior, car.spec.wheels
    start, end = inside.span
    ahead = min(min(s for s, _z in wheels.rear_arch), inside.seats[-1] + 0.45) - 0.02
    ahead = min(ahead, end - 0.05)
    floor, top = inside.floor_z, inside.cut_top
    profile = [(ahead, floor), (ahead, floor + 0.08), (end - 0.04, top), (end, top), (end, floor)]
    wall = side_prism(car, car.name('bulkhead'), profile, -inside.half_width, inside.half_width, car.mat['carpet'])
    wall.hide_viewport = wall.hide_render = False
    wall['group'] = 'interior'


def _well(car: Build, g: Greenhouse) -> None:
    """The well a lowered top lies in: cut down into the deck behind the cockpit's padded edge, sized to the folded stack
    and lined with carpet."""
    shape = SoftTopShape(g)
    stowed = shape.pose(POSES[0])[0]
    open_top = car.spec.cabin.open_top
    front = max(float(stowed[..., 1].min()) - 0.02, car.spec.cabin.backlight[0][0] + open_top.coaming + 0.01)
    back = float(stowed[..., 1].max()) + 0.02
    floor = float(stowed[:, stowed.shape[1] // 2, 2].min()) - shape.top.thickness - 0.01
    half = float(np.abs(stowed[..., 0]).max()) + 0.015
    top = car.spec.cabin.foot_z + 0.2
    well = box(car, car.name('cut', 'topwell'), (0.0, car.y(0.5 * (front + back)), 0.5 * (floor + top)),
               (2 * half, back - front, top - floor), car.mat['carpet'], bevel=0.02, hidden=True)
    cut(car, car.collection.objects[car.name('tub')], well)


def soft_top(car: Build, level: int = 0, name: str | None = None) -> bpy.types.Object:
    """The soft top at ``level`` of detail, resting stowed, with a shape key for each other pose."""
    shape = SoftTopShape(Greenhouse(car.spec.cabin))
    verts, faces, glazed = shape.mesh(POSES[0], level)

    def place(points: list) -> list:
        return [(x, car.y(s), z) for x, s, z in points]

    canvas = car.mat[shape.top.material]
    top = mesh_object(car, name or car.name('top'), place(verts), faces, canvas)
    top.data.materials.append(car.mat['glass'])
    for poly, pane in zip(top.data.polygons, glazed, strict=True):
        poly.material_index = int(pane)
        poly.use_smooth = True
    top.shape_key_add(name=POSES[0])
    for pose in POSES[1:]:
        key = top.shape_key_add(name=pose, from_mix=False)
        key.data.foreach_set('co', np.array(place(shape.mesh(pose, level)[0]), 'f').ravel())
        key.value = 0.0                                 # the top rests down until it is posed
    top['group'] = 'top'
    return top


def set_top(car: Build, up: float) -> None:
    """Pose the car's soft top ``up`` of the way up, 0 stowed to 1 raised. A car without one is left as it is."""
    top = car.collection.objects.get(car.name('top'))
    if top is None:
        return
    for name, weight in zip(POSES[1:], weights(up), strict=True):
        top.data.shape_keys.key_blocks[name].value = weight
    bpy.context.view_layer.update()


def convertible(car: Build) -> None:
    """The bulkhead, the cockpit's padded edge, the soft top and its well of an open car, each where its spec asks for one.
    A car with a roof gets nothing."""
    spec = car.spec.cabin.open_top
    if spec is None:
        return
    g = Greenhouse(car.spec.cabin)
    _bulkhead(car)
    if spec.coaming:
        _coaming(car, g, spec.coaming)
    if spec.soft_top is not None:
        if spec.soft_top.stow[1] > 0:
            _well(car, g)
        soft_top(car)
