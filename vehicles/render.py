"""The views a car is checked in: the reference cameras where a car was traced from pictures, and a standard set for every car."""
from __future__ import annotations

import json
import math
import os

import bpy
from mathutils import Matrix, Vector

from vehicles.scene import Build

__all__ = ['VIEWS', 'render_levels', 'render_views']

#: The standard views: name, direction from the car to the camera, and the lens, mm.
VIEWS = (('front34', (-0.72, 0.62, 0.22), 70.0), ('rear34', (0.70, -0.62, 0.24), 70.0), ('front', (0.0, 1.0, 0.08), 85.0),
         ('rear', (0.0, -1.0, 0.1), 85.0), ('top', (0.0, 0.0001, 1.0), 50.0), ('cockpit', None, 24.0))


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
