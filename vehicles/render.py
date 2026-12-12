"""The views a car is checked in: the reference cameras where a car was traced from pictures, and a standard set for every car."""
from __future__ import annotations

import contextlib
import json
import math
import os
from collections.abc import Iterator

import bpy
from mathutils import Matrix, Vector

from vehicles.convertible import set_top
from vehicles.lod import groups
from vehicles.parts import tube
from vehicles.scene import Build

__all__ = ['CLOSEUPS', 'TOPS', 'VIEWS', 'render_closeups', 'render_edges', 'render_levels', 'render_views']

#: The standard views: name, direction from the car to the camera, and the lens, mm.
VIEWS = (('front34', (-0.72, 0.62, 0.22), 70.0), ('rear34', (0.70, -0.62, 0.24), 70.0), ('front', (0.0, 1.0, 0.08), 85.0),
         ('rear', (0.0, -1.0, 0.1), 85.0), ('top', (0.0, 0.0001, 1.0), 50.0), ('cockpit', None, 24.0))


#: The views a part is judged in: a toy-like grille, tail or seat shows here and not in the views of the whole car.
CLOSEUPS = ('close_nose', 'close_tail', 'close_dash', 'close_seats', 'cutaway', 'doors_open', 'underside')


#: A convertible's top, down, half way and up: from the side, from behind and above, and from ahead.
TOPS = tuple('%s_%s' % (view, pose) for view in ('topside', 'toprear', 'topfront') for pose in ('down', 'half', 'up'))


def _camera(car: Build, name: str) -> bpy.types.Object:
    data = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    ob = bpy.data.objects.get(name) or bpy.data.objects.new(name, data)
    if ob.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(ob)
    data.type, data.shift_x, data.shift_y, data.sensor_fit = 'PERSP', 0.0, 0.0, 'HORIZONTAL'
    return ob


def _aim(ob: bpy.types.Object, eye: Vector, target: Vector) -> None:
    ob.location = eye
    ob.rotation_euler = (target - eye).to_track_quat('-Z', 'Y').to_euler()


def _shoot(path: str) -> None:
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


@contextlib.contextmanager
def _fill(at_: Vector, watts: float, size: float) -> Iterator[None]:
    """A soft light at ``at_``, facing the middle of the car's floor, for as long as the block runs: for the places the studio's
    lights do not reach. No light for 0 watts."""
    if not watts:
        yield
        return
    data = bpy.data.lights.new('fill', 'AREA')
    data.energy, data.size = watts, size
    ob = bpy.data.objects.new('fill', data)
    bpy.context.scene.collection.objects.link(ob)
    _aim(ob, at_, Vector((0.0, at_.y, 0.45)))
    try:
        yield
    finally:
        bpy.data.objects.remove(ob)
        bpy.data.lights.remove(data)


def render_views(car: Build, directory: str, references: str | None = None, size: int = 1024) -> list[str]:
    """Render the car's views into ``directory`` and return their paths.

    Where ``references`` names a directory holding ``cameras.json`` (the
    cameras fitted to a car's reference pictures, ``tools/camfit.py``), those
    views are rendered first as ``view<k>.png``, and ``side.png`` is an
    orthographic side view at the reference side picture's scale. Every car gets
    the :data:`VIEWS`, framed on its length, and a view from the driver's seat.
    """
    from vehicles.interior import driver_eye
    scene = bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.film_transparent = True
    os.makedirs(directory, exist_ok=True)
    spec = car.spec
    written = []
    middle = Vector((0.0, 0.0, 0.72))
    cameras = os.path.join(references, 'cameras.json') if references else None
    if cameras and os.path.exists(cameras):
        with open(cameras) as handle:
            fitted = json.load(handle)
        for key, d in fitted.items():
            if key == 'side':
                continue
            cam = _camera(car, 'cam.view%s' % key)
            cam.matrix_world = Matrix.Translation(Vector(d['loc'])) @ Matrix(d['rot']).to_4x4()
            cam.data.lens = d['lens']
            scene.camera = cam
            _shoot(os.path.join(directory, 'view%s.png' % key))
            written.append(scene.render.filepath)
        side = fitted.get('side')
        if side:
            cam = _camera(car, 'cam.side')
            cam.data.type, cam.data.ortho_scale = 'ORTHO', side['ortho_scale']
            cam.location = Vector(side['loc'])
            cam.rotation_euler = (math.pi / 2, 0.0, -math.pi / 2)
            scene.camera = cam
            _shoot(os.path.join(directory, 'side.png'))
            written.append(scene.render.filepath)
    reach = 0.5 * spec.body.length
    for name, direction, lens in VIEWS:
        cam = _camera(car, 'cam.' + name)
        cam.data.lens = lens
        if direction is None:
            eye = driver_eye(car)
            _aim(cam, eye, eye + Vector((0.0, 1.0, -0.12)))
        else:
            d = Vector(direction).normalized()
            distance = reach * lens / 18.0 * (0.6 if name in ('front', 'rear') else 1.0)
            _aim(cam, middle + d * distance, middle)
        scene.camera = cam
        _shoot(os.path.join(directory, name + '.png'))
        written.append(scene.render.filepath)
    return written


def render_levels(car: Build, directory: str, count: int, show) -> list[str]:
    """Render each level of detail from the front three-quarter view, as ``level<k>.png``. ``show(car, k)`` shows level ``k``."""
    scene = bpy.context.scene
    cam = _camera(car, 'cam.front34')
    scene.camera = cam
    written = []
    for k in range(count):
        show(car, k)
        _shoot(os.path.join(directory, 'level%d.png' % k))
        written.append(scene.render.filepath)
    return written


def render_closeups(car: Build, directory: str) -> list[str]:
    """Render each of :data:`CLOSEUPS` into ``directory`` and return their paths."""
    from vehicles.interior import driver_eye
    scene = bpy.context.scene
    spec = car.spec
    nose, tail = car.y(0.0), car.y(spec.body.length)
    inside = spec.interior
    eye = driver_eye(car)
    dash = Vector((-0.15, car.y(inside.dash_s), inside.dash_z - 0.05))
    shots = {
        'close_nose': (Vector((0.9, nose + 2.0, 0.95)), Vector((0.05, nose, 0.62)), 70.0),
        'close_tail': (Vector((-0.9, tail - 2.0, 1.05)), Vector((-0.05, tail, 0.68)), 70.0),
        'close_dash': (Vector((0.1, eye.y - 0.2, eye.z + 0.02)), dash, 22.0),
        'close_seats': (Vector((0.35, dash.y - 0.12, inside.dash_z + 0.16)), Vector((-0.2, car.y(inside.seats[0]), 0.6)), 18.0),
    }
    written = []
    for name in shots:
        position, target, lens = shots[name]
        cam = _camera(car, 'cam.' + name)
        cam.data.lens, cam.data.clip_start = lens, 0.02
        _aim(cam, position, target)
        scene.camera = cam
        inside_view = name in ('close_dash', 'close_seats')
        with _fill(Vector((0.0, car.y(inside.seats[0]), inside.dash_z + 0.28)), 12.0 if inside_view else 0.0, 0.5):
            _shoot(os.path.join(directory, name + '.png'))
        written.append(scene.render.filepath)
    with _fill(Vector((-3.0, car.y(inside.seats[0]), 1.6)), 90.0, 1.5):
        set_top(car, 1.0)           # the head has to clear a raised top
        written.append(_cutaway(car, directory))
        set_top(car, 0.0)
    written.append(_doors_open(car, directory))
    written.append(_underside(car, directory))
    if car.collection.objects.get(car.name('top')) is not None:
        written += _tops(car, directory)
    return written


def _tops(car: Build, directory: str) -> list[str]:
    """Each of :data:`TOPS`: the soft top down, half way and up."""
    middle = Vector((0.0, car.y(0.5 * car.spec.body.length), 0.75))
    reach = car.spec.body.length
    views = {'topside': (Vector((-1.0, 0.0, 0.06)), 62.0), 'toprear': (Vector((-0.62, -0.66, 0.42)), 62.0),
             'topfront': (Vector((-0.62, 0.68, 0.36)), 62.0)}
    written = []
    for name in TOPS:
        view, pose = name.rsplit('_', 1)
        direction, lens = views[view]
        cam = _camera(car, 'cam.' + view)
        cam.data.lens = lens
        _aim(cam, middle + direction.normalized() * reach * lens / 34.0, middle)
        bpy.context.scene.camera = cam
        set_top(car, {'down': 0.0, 'half': 0.5, 'up': 1.0}[pose])
        path = os.path.join(directory, name + '.png')
        _shoot(path)
        written.append(path)
    set_top(car, 0.0)
    return written


def _doors_open(car: Build, directory: str) -> str:
    """The left side with every door swung open, from the front quarter: what stands in the way in, how thick each edge is and
    what the doors leave behind show only here."""
    found = groups(car)
    moved = []
    for key, group in found.items():
        if group.kind != 'door' or not key.endswith('left'):
            continue
        hinge = group.pivot.translation
        swing = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(-55.0), 4, 'Z') @ Matrix.Translation(-hinge)
        # a part parented to another of the group follows it
        roots = [ob for ob in group.parts if ob.parent not in group.parts]
        bpy.context.view_layer.update()
        for ob in roots:
            moved.append((ob, ob.matrix_world.copy()))
            ob.matrix_world = swing @ ob.matrix_world
    middle = car.y(0.5 * (car.spec.wheels.front_s + car.spec.wheels.rear_s))
    cam = _camera(car, 'cam.doors')
    cam.data.lens = 55.0
    _aim(cam, Vector((-5.0, middle + 2.6, 2.1)), Vector((-0.6, middle, 0.7)))
    bpy.context.scene.camera = cam
    path = os.path.join(directory, 'doors_open.png')
    _shoot(path)
    for ob, was in moved:
        ob.matrix_world = was
    return path


def _underside(car: Build, directory: str) -> str:
    """The car from straight below, nose to the left: what a car on its side or its roof shows."""
    cam = _camera(car, 'cam.underside')
    cam.data.type, cam.data.ortho_scale = 'ORTHO', 1.08 * car.spec.body.length
    cam.location = Vector((0.0, car.y(0.5 * car.spec.body.length), -10.0))
    cam.rotation_euler = (math.pi, 0.0, math.pi / 2)
    bpy.context.scene.camera = cam
    path = os.path.join(directory, 'underside.png')
    with _fill(Vector((-1.2, car.y(0.5 * car.spec.body.length), -1.6)), 250.0, 3.0):
        _shoot(path)
    return path


def render_edges(car: Build, directory: str, references: str) -> list[str]:
    """Render the side view with every part its own flat colour and outlined, as ``edges.png``: the picture traced lines are
    measured against, where paint on paint and a white roof on white still show their edges. Where the traced lines have a
    ``top`` picture, a convertible's is rendered again with its top raised, at that picture's scale, as ``edges_top.png``."""
    traced = os.path.join(references, 'contours.json')
    if not os.path.exists(traced):
        return []
    with open(traced) as handle:
        d = json.load(handle)
    written = [_edges(car, os.path.join(directory, 'edges.png'), references, d)]
    if 'top' in d:
        set_top(car, 1.0)
        written.append(_edges(car, os.path.join(directory, 'edges_top.png'), references, {**d, **d['top']}))
        set_top(car, 0.0)
    return written


def _edges(car: Build, path: str, references: str, d: dict) -> str:
    """One outlined side view into ``path``, framed as the picture ``d`` names, at its scale."""
    picture = bpy.data.images.load(os.path.join(references, d['picture']))
    width, height = picture.size
    mpp = d['mpp']
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = width, height
    cam = _camera(car, 'cam.side')
    cam.data.type, cam.data.ortho_scale = 'ORTHO', max(width, height) * mpp
    cam.data.sensor_fit = 'AUTO'
    cam.location = Vector((-10.0, car.y((width / 2 - d['nose_px']) * mpp), (d['ground_py'] - height / 2) * mpp))
    cam.rotation_euler = (math.pi / 2, 0.0, -math.pi / 2)
    scene.camera = cam
    engine = scene.render.engine
    scene.render.engine = 'BLENDER_WORKBENCH'
    shading = scene.display.shading
    shading.light, shading.color_type = 'STUDIO', 'RANDOM'
    shading.show_object_outline, shading.show_cavity = True, True
    shading.cavity_type = 'BOTH'
    _shoot(path)
    scene.render.engine = engine
    return path


def _driver(car: Build) -> list[bpy.types.Object]:
    """A seated figure in tubes, for judging the seat, the wheel and the footwell against a body. Rendered, never exported."""
    inside = car.spec.interior
    lean = math.radians(inside.recline)
    seat = inside.floor_z + inside.seat_height + 0.08
    x = inside.driver_x
    at_ = lambda s, z, dx=0.0: (x + dx, car.y(s), z)
    hip = (inside.chest() + 0.13, seat + 0.09)
    shoulder = (hip[0] + 0.56 * math.sin(lean), hip[1] + 0.56 * math.cos(lean))
    knee = (hip[0] - 0.42, hip[1] + 0.07)
    heel = (inside.dash_s - 0.12, inside.floor_z + 0.1)
    wheel = (inside.wheel_s + 0.08, inside.wheel_z + 0.08)
    _head_x, head_s, head_z = inside.head()
    limbs = [([at_(*hip), at_(*shoulder)], 0.11), ([at_(*hip), at_(*knee)], 0.075), ([at_(*knee), at_(*heel)], 0.055),
             ([at_(*heel), at_(heel[0] - 0.13, heel[1] + 0.02)], 0.045),
             ([at_(*shoulder, -0.08), at_(0.5 * (shoulder[0] + wheel[0]) + 0.08, wheel[1] - 0.04, -0.1), at_(*wheel, -0.1)], 0.04),
             ([at_(head_s - 0.0025, head_z - 0.04), at_(head_s + 0.0025, head_z + 0.04)], 0.1)]
    return [tube(car, 'dummy.%d' % k, points, radius, car.mat['needle'], profile=True) for k, (points, radius) in enumerate(limbs)]


def _cutaway(car: Build, directory: str) -> str:
    """The car sliced just outboard of the driver and seen square from that side, with the figure in the seat."""
    scene = bpy.context.scene
    inside = car.spec.interior
    figure = _driver(car)
    cam = _camera(car, 'cam.cutaway')
    cam.data.type, cam.data.ortho_scale = 'ORTHO', 2.6
    cam.location = Vector((-10.0, car.y(0.5 * (inside.dash_s + inside.seats[0])), 0.78))
    cam.rotation_euler = (math.pi / 2, 0.0, -math.pi / 2)
    cam.data.clip_start = 10.0 + inside.driver_x - 0.13
    scene.camera = cam
    path = os.path.join(directory, 'cutaway.png')
    _shoot(path)
    for ob in figure:
        bpy.data.objects.remove(ob, do_unlink=True)
    return path
