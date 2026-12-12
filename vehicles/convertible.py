"""What a car with no roof wears: the windshield's own frame, the padded roll round the cockpit and the folding soft top.

The soft top is one object in the group ``top`` with two shape keys, ``half``
and ``raised``, over its stowed shape (:mod:`vehicles.softtop`); :func:`set_top`
poses it. The export carries them as morph targets, and a game raises and
lowers the top by setting their weights.
"""
from __future__ import annotations

import bpy
import numpy as np
from mathutils import Vector

from vehicles.greenhouse import Greenhouse
from vehicles.parts import tube
from vehicles.scene import Build
from vehicles.softtop import POSES, SoftTopShape, frame_mesh, weights
from vehicles.solids import box, cut, mesh_object, outward, side_prism

__all__ = ['convertible', 'set_top', 'soft_top', 'windshield_frame']


#: The thickness of the lid over a soft top's well.
LID = 0.006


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


def _deck(car: Build, front: float, back: float, half: float) -> np.ndarray:
    """The deck's surface over ``front`` to ``back`` and ``half`` each side, ``[row, column, (x, s, z)]``, read off the body."""
    tub = car.collection.objects[car.name('tub')]
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    rows = []
    for s in np.linspace(front, back, 9):
        row = []
        for x in np.linspace(-half, half, 17):
            start = Vector((float(x), car.y(float(s)), 3.0))
            into = tub.matrix_world.inverted()
            hit, at_, _normal, _index = tub.ray_cast(into @ start, into.to_3x3() @ Vector((0.0, 0.0, -1.0)), depsgraph=graph)
            if not hit:
                raise ValueError('the soft top\'s well runs off the body at s %.2f, x %.2f' % (s, x))
            row.append((float(x), float(s), (tub.matrix_world @ at_).z))
        rows.append(row)
    return np.array(rows)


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
    car.deck = _deck(car, front, back, half)
    top = car.spec.cabin.foot_z + 0.2
    well = box(car, car.name('cut', 'topwell'), (0.0, car.y(0.5 * (front + back)), 0.5 * (floor + top)),
               (2 * half, back - front, top - floor), car.mat['carpet'], bevel=0.02, hidden=True)
    cut(car, car.collection.objects[car.name('tub')], well)


def _lid(car: Build, level: int, floor: float) -> tuple[list, list, list]:
    """The lid over the well, a thin slab the shape of the deck it was cut from: its vertices shut, its vertices dropped
    under the well's ``floor`` for the lowered top to lie over it, its faces and how many of the first of them are its upper
    side. Coarser ``level``s take fewer points."""
    step = 2 ** min(level, 3)
    deck = car.deck[::step, ::step]
    rows, columns = deck.shape[:2]
    upper = deck.reshape(-1, 3)
    shut = np.concatenate([upper, upper - (0.0, 0.0, LID)])
    dropped = shut.copy()
    # under the floor, and under the deck where the body's side lies lower than that
    dropped[:, 2] = np.minimum(floor, np.tile(upper[:, 2], 2)) - 0.03 - LID * (np.arange(len(shut)) >= len(upper))

    def at_(layer: int, r: int, c: int) -> int:
        return layer * rows * columns + r * columns + c

    faces, under = [], []
    for r in range(rows - 1):
        for c in range(columns - 1):
            quad = [at_(0, r, c), at_(0, r, c + 1), at_(0, r + 1, c + 1), at_(0, r + 1, c)]
            faces.append(quad)
            under.append([i + rows * columns for i in quad[::-1]])
    upper_faces = len(faces)
    faces += under
    rim = ([(0, c) for c in range(columns)] + [(r, columns - 1) for r in range(1, rows)]
           + [(rows - 1, c) for c in range(columns - 2, -1, -1)] + [(r, 0) for r in range(rows - 2, 0, -1)])
    for (r0, c0), (r1, c1) in zip(rim, rim[1:] + rim[:1]):
        faces.append([at_(0, r1, c1), at_(0, r0, c0), at_(1, r0, c0), at_(1, r1, c1)])
    return [tuple(v) for v in shut], [tuple(v) for v in dropped], faces, upper_faces


def soft_top(car: Build, level: int = 0, name: str | None = None) -> bpy.types.Object:
    """The soft top at ``level`` of detail, resting stowed, with a shape key for each other pose."""
    shape = SoftTopShape(Greenhouse(car.spec.cabin))
    verts, faces, glazed = shape.mesh(POSES[0], level)

    def place(points: list) -> list:
        return [(x, car.y(s), z) for x, s, z in points]

    canvas = car.mat[shape.top.material]
    poses = {pose: shape.mesh(pose, level)[0] for pose in POSES}
    # the well's lid is part of the top: dropped out of sight while the top lies over it, shut in every other pose
    shut_faces: list = []
    upper = 0                                           # the lid's upper faces, smooth over the deck's curve
    if car.deck is not None:
        floor = float(shape.pose(POSES[0])[0][:, shape.pose(POSES[0])[0].shape[1] // 2, 2].min()) - shape.top.thickness - 0.01
        shut, dropped, shut_faces, upper = _lid(car, level, floor)
        for pose in POSES:
            poses[pose] = poses[pose] + (dropped if pose == POSES[0] else shut)
        shut_faces = [[i + len(verts) for i in f] for f in shut_faces]
    top = mesh_object(car, name or car.name('top'), place(poses[POSES[0]]), faces + shut_faces, canvas)
    top.data.materials.append(car.mat['glass'])
    top.data.materials.append(car.mat['paint'])
    slots = [int(pane) for pane in glazed] + [2] * len(shut_faces)
    smooth = [True] * len(faces) + [False] * len(shut_faces)
    smooth[len(faces):len(faces) + upper] = [True] * upper
    for poly, slot, flowing in zip(top.data.polygons, slots, smooth, strict=True):
        poly.material_index = slot
        poly.use_smooth = flowing
    if shut_faces:
        outward(top)
    top.shape_key_add(name=POSES[0])
    for pose in POSES[1:]:
        key = top.shape_key_add(name=pose, from_mix=False)
        key.data.foreach_set('co', np.array(place(poses[pose]), 'f').ravel())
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
