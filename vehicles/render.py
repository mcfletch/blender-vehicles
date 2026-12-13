"""The views a car is checked in: the reference cameras where a car was traced from pictures, and a standard set for every car."""
from __future__ import annotations

import contextlib
import json
import math
import os
from collections.abc import Iterator

import bpy
import numpy as np
from mathutils import Matrix, Vector

from vehicles import framing
from vehicles.convertible import set_top
from vehicles.driver import LEG_SPREAD, THIGH_RADIUS, figure, wheel_hub
from vehicles.lod import groups
from vehicles.openings import motion, pose
from vehicles.parts import tube
from vehicles.proportion import margin
from vehicles.scene import Build

__all__ = ['CLOSEUPS', 'TOPS', 'VIEWS', 'door_views', 'render_closeups', 'render_edges', 'render_levels', 'render_views', 'wanted']

#: The standard views: name, direction from the car to the camera, and the lens, mm.
VIEWS = (('front34', (-0.72, 0.62, 0.22), 70.0), ('rear34', (0.70, -0.62, 0.24), 70.0), ('front', (0.0, 1.0, 0.08), 85.0),
         ('rear', (0.0, -1.0, 0.1), 85.0), ('top', (0.0, 0.0001, 1.0), 50.0), ('cockpit', None, 24.0))


#: The views a part is judged in: a toy-like grille, tail or seat shows here and not in the views of the whole car.
CLOSEUPS = ('close_nose', 'close_tail', 'close_dash', 'close_seats', 'cutaway', 'doors_open', 'underside')
#: The extra pictures of a car with doors of other kinds (:func:`door_views`) are named as they are.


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


#: The names of the pictures being rendered; every picture when None.
_WANTED: set[str] | None = None


@contextlib.contextmanager
def wanted(names: list[str] | None) -> Iterator[None]:
    """Render only the pictures called ``names`` while the block runs, or every one when ``names`` is None."""
    global _WANTED
    was, _WANTED = _WANTED, None if names is None else set(names)
    try:
        yield
    finally:
        _WANTED = was


def _shoot(path: str) -> None:
    bpy.context.scene.render.filepath = path
    if _WANTED is None or os.path.basename(path)[:-4] in _WANTED:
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


def _height(spec) -> float:
    """How high the roof stands."""
    return max(z for _s, z in spec.cabin.roof_line)


def _corners(target: Vector) -> np.ndarray:
    """The corners of the boxes round everything that is rendered, from ``target``."""
    bpy.context.view_layer.update()
    return np.array([ob.matrix_world @ Vector(corner) - target for ob in bpy.context.scene.collection.all_objects
                     if ob.type in ('MESH', 'CURVE') and not ob.hide_render for corner in ob.bound_box])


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
    top = _height(spec)
    middle = Vector((0.0, 0.0, max(0.72, 0.5 * top)))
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
            if name.endswith('34'):
                distance = framing.distance(_corners(middle), direction, lens)
            elif name == 'top':
                distance = reach * lens / 18.0 + max(0.0, top - 1.45)
            else:
                distance = max(0.6 * reach * lens / 18.0, 1.25 * top * lens / 36.0)      # a tall body is framed by its height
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
    tall = max(1.0, _height(spec) / 1.5)            # a tall body is shot from further off, and aimed higher
    dash = Vector((-0.15, car.y(inside.dash_s), inside.dash_z - 0.05))
    shots = {
        'close_nose': (Vector((0.9 * tall, nose + 2.0 * tall ** 2, 0.95 * tall)), Vector((0.05, nose, 0.62 * tall)), 70.0),
        'close_tail': (Vector((-0.9 * tall, tail - 2.0 * tall ** 2, 1.05 * tall)), Vector((-0.05, tail, 0.68 * tall ** 1.5)),
                       70.0),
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
    written += _doors_open(car, directory)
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


def door_views(spec) -> list[str]:
    """The pictures of the doors swung or slid open that a car of ``spec`` has: ``doors_open``, its left side from the front
    quarter; ``doors_open_right`` where the right side has a door of its own kind; and ``doors_open_rear`` for barn doors or a
    tailgate."""
    d = spec.doors
    right = d.slide is not None and 'right' in d.slide.sides
    return ['doors_open', *(['doors_open_right', 'doors_open_slide'] if right else []),
            *(['doors_open_rear'] if d.barn is not None or d.tailgate is not None else [])]


def _doors_open(car: Build, directory: str) -> list[str]:
    """Each of :func:`door_views` with the doors it shows open: what stands in the way in, how thick each edge is and what the
    doors leave behind show only here."""
    spec = car.spec
    found = {key.split('.', 1)[1]: group for key, group in groups(car).items() if group.kind == 'door'}
    middle = car.y(0.5 * (spec.wheels.front_s + spec.wheels.rear_s))
    tall = max(1.0, _height(spec) / 1.6, spec.body.length / 3.3 if spec.bay is not None else 1.0)      # a van fills more frame
    ahead = tall - 1.0          # a tall body's side doors are framed nearer the nose, where they swing out furthest
    tail = car.y(spec.body.length)
    shots = {
        # which doors open, where the camera stands and what it looks at
        'doors_open': (lambda key: key.endswith('left') and not key.startswith('barn'),
                       Vector((-5.0 * tall, middle + 2.6 * tall, 2.1 * tall)), Vector((-0.6, middle + ahead, 0.7 * tall))),
        'doors_open_right': (lambda key: key.endswith('right') and not key.startswith('barn'),
                             Vector((5.0 * tall, middle + 1.6 * tall, 2.1 * tall)), Vector((0.6, middle, 0.7 * tall))),
        'doors_open_rear': (lambda key: key.startswith('barn') or key == 'tailgate',
                            Vector((-2.4 * tall, tail - 4.6 * tall, 2.0 * tall)), Vector((0.0, tail, 0.7 * tall))),
    }
    if spec.doors.tailgate is not None:             # from nearer and lower, to see into the load area under the raised gate
        shots['doors_open_rear'] = (shots['doors_open_rear'][0], Vector((-1.7 * tall, tail - 3.3 * tall, 1.75 * tall)),
                                    Vector((0.0, tail + 0.2, 0.95 * tall)))
    lenses = {}
    if spec.doors.slide is not None:
        # from ahead of the open sliding door's leading edge, back into the gap behind it: what carries the door
        outline = spec.doors.slide.outline
        lead = min(s for s, _z in outline) + spec.doors.slide.travel
        half = 0.5 * (min(z for _s, z in outline) + max(z for _s, z in outline))
        shots['doors_open_slide'] = (lambda key: key == 'slide_right',
                                     Vector((max(x for _s, x in spec.body.half_width) + 1.25, car.y(lead - 2.1), half + 0.35)),
                                     Vector((0.9, car.y(lead - 0.15), half)))
        lenses['doors_open_slide'] = 34.0
    cam = _camera(car, 'cam.doors')
    bpy.context.scene.camera = cam
    written = []
    for name in door_views(spec):
        opens, position, target = shots[name]
        moved = []
        for key, group in found.items():
            if not opens(key):
                continue
            how = motion(spec, key)
            degrees, (x, y, z) = pose(how, 0.85 if key.startswith(('left', 'right', 'rear')) else 1.0)
            ax, ay, az = how.get('hinge_axis', (0.0, 1.0, 0.0))
            hinge = group.pivot.translation
            swing = (Matrix.Translation(Vector((x, -z, y))) @ Matrix.Translation(hinge)            # glTF's axes to Blender's
                     @ Matrix.Rotation(math.radians(degrees), 4, Vector((ax, -az, ay))) @ Matrix.Translation(-hinge))
            # a part parented to another of the group follows it
            roots = [ob for ob in group.parts if ob.parent not in group.parts]
            bpy.context.view_layer.update()
            for ob in roots:
                moved.append((ob, ob.matrix_world.copy()))
                ob.matrix_world = swing @ ob.matrix_world
        cam.data.lens = lenses.get(name, 55.0)
        _aim(cam, position, target)
        path = os.path.join(directory, name + '.png')
        with _fill(Vector((position.x * 0.5, position.y * 0.5 + target.y * 0.5, 1.6)), 40.0 if spec.bay is not None else 0.0, 1.5):
            _shoot(path)
        written.append(path)
        for ob, was in moved:
            ob.matrix_world = was
    return written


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
    mpp = d['mpp']
    width, height = picture.size
    width += 2 * margin(mpp, car.spec.trace_stretch)          # room for what a lengthened car's ends moved outward
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.film_transparent = True            # a picture is the same whether or not others were rendered before it
    cam = _camera(car, 'cam.side')
    cam.data.type, cam.data.ortho_scale = 'ORTHO', max(width, height) * mpp
    cam.data.sensor_fit = 'AUTO'
    middle = car.y((picture.size[0] / 2 - d['nose_px']) * mpp - car.spec.trace_offset)
    cam.location = Vector((-10.0, middle, (d['ground_py'] - height / 2) * mpp))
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
    """:func:`vehicles.driver.figure` in tubes, for judging the seat, the wheel and the footwell against a body. Rendered, never
    exported."""
    inside = car.spec.interior
    body = figure(inside)
    x = inside.driver_x

    def at_(s: float, z: float, dx: float = 0.0) -> tuple[float, float, float]:
        return x + dx, car.y(s), z

    (_hx, hip_s, hip_z), (_sx, shoulder_s, shoulder_z) = body.hip, body.shoulder
    _wx, wheel_s, wheel_z = wheel_hub(inside)
    hand_s, hand_z = wheel_s + 0.08, wheel_z + 0.08
    _head_x, head_s, head_z = inside.head()
    limbs = [([at_(hip_s, hip_z), at_(shoulder_s, shoulder_z)], 0.11),
             ([at_(shoulder_s, shoulder_z, -0.08), at_(0.5 * (shoulder_s + hand_s) + 0.08, hand_z - 0.04, -0.1),
               at_(hand_s, hand_z, -0.1)], 0.04),
             ([at_(head_s - 0.0025, head_z - 0.04), at_(head_s + 0.0025, head_z + 0.04)], 0.1)]
    for dx in (-LEG_SPREAD, LEG_SPREAD):
        limbs += [([at_(*body.hip[1:], dx), at_(*body.knee[1:], dx)], THIGH_RADIUS),
                  ([at_(*body.knee[1:], dx), at_(*body.heel[1:], dx)], 0.055),
                  ([at_(*body.heel[1:], dx), at_(*body.toe[1:], dx)], 0.045)]
    return [tube(car, 'dummy.%d' % k, points, radius, car.mat['needle'], profile=True) for k, (points, radius) in enumerate(limbs)]


def _cutaway(car: Build, directory: str) -> str:
    """The car sliced just outboard of the driver and seen square from that side, with the figure in the seat."""
    scene = bpy.context.scene
    inside = car.spec.interior
    figure = _driver(car)
    cam = _camera(car, 'cam.cutaway')
    top = _height(car.spec)
    cam.data.type, cam.data.ortho_scale = 'ORTHO', max(2.6, 1.2 * top)
    cam.location = Vector((-10.0, car.y(0.5 * (inside.dash_s + inside.seats[0])), max(0.78, 0.5 * top)))
    cam.rotation_euler = (math.pi / 2, 0.0, -math.pi / 2)
    cam.data.clip_start = 10.0 + inside.driver_x - 0.13
    scene.camera = cam
    path = os.path.join(directory, 'cutaway.png')
    _shoot(path)
    for ob in figure:
        bpy.data.objects.remove(ob, do_unlink=True)
    return path
