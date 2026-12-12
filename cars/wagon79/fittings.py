"""The wagon's own fittings, built in Blender: rectangular headlamps with their turn signals, upright tail lamps at the corners,
side markers, chrome round the wheel openings, the tailgate's shut lines, the fuel flap and the rear door's vent post."""
from __future__ import annotations

import bpy
import numpy as np

from cars.wagon79 import PICTURE as P
from cars.wagon79 import SPEC
from vehicles.greenhouse import Greenhouse
from vehicles.parts import dome, lathe, rotation_to, spear, tube
from vehicles.scene import Build
from vehicles.solids import box
from vehicles.surface import face

__all__ = ['fittings']


def _nose(car: Build, x: float, z: float) -> float:
    return car.y(face(SPEC.body, x, z))


def _tail(car: Build, x: float, z: float) -> float:
    return car.y(face(SPEC.body, x, z, tail=True))


def _framed(car: Build, name: str, x: float, y: float, z: float, width: float, height: float) -> None:
    """A chrome bezel round a lamp's lens."""
    w, h = 0.5 * width + 0.006, 0.5 * height + 0.006
    loop = [(x - w, y, z - h), (x + w, y, z - h), (x + w, y, z + h), (x - w, y, z + h)]
    tube(car, name, loop, 0.008, car.mat['chrome'], profile=True, closed=True)


def fittings(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """The fittings. Nothing is cut from the body."""
    z = P.z(537)
    for side, label in ((-1, 'left'), (1, 'right')):
        for name, x, width, function, lens in (('headlamp', 0.62, 0.18, 'headlamp.', 'lens_clear'),
                                               ('turn', 0.77, 0.085, 'turn.front.', 'lens_amber')):
            front = _nose(car, x, z) + 0.006
            dome(car, car.name(name, label), (side * x, front, z), width, 0.17, 0.02,
                 car.mat[car.light(function + label, lens)], facing=1)
            if name == 'headlamp':          # the reflector and the bulb's housing, seen through the lens
                dome(car, car.name(name, label, 'reflector'), (side * x, front - 0.004, z), width - 0.01, 0.16, 0.006,
                     car.mat['reflector'], facing=1)
                lathe(car, car.name(name, label, 'bulb'), [(0.0, 0.03), (0.03, 0.026), (0.045, 0.01), (0.05, 0.0)], car.mat['chrome'],
                      32, location=(side * x, front, z), rotation=rotation_to((0, 1, 0)))
            _framed(car, car.name(name, label, 'bezel'), side * x, front, z, width, 0.17)
        x = 0.79
        for name, z_lamp, height, function, lens in (('turn', P.z(515), 0.09, 'turn.rear.', 'lens_amber'),
                                                     ('tail', P.z(540), 0.14, 'tail.', 'lens_red'),
                                                     ('reverse', P.z(562), 0.06, 'reverse.', 'lens_clear')):
            if name == 'reverse':
                z_lamp = P.z(564)
            back = _tail(car, x, z_lamp) - 0.008
            dome(car, car.name('tail', label, name), (side * x, back, z_lamp), 0.11, height, 0.022,
                 car.mat[car.light(function + label, lens)])
            _framed(car, car.name('tail', label, name, 'bezel'), side * x, back, z_lamp, 0.11, height)
        for name, s, lens in (('front', P.s(110), 'lens_amber'), ('rear', P.s(958), 'lens_red')):
            spear_s = [(s - 0.07, P.z(594 if name == 'front' else 532)), (s + 0.07, P.z(594 if name == 'front' else 532))]
            marker = spear(car, body, car.name('marker', name, label), side, spear_s, radius=0.016)
            marker.data.materials[0] = car.mat[lens]
        for axle, arch in (('front', SPEC.wheels.front_arch), ('rear', SPEC.wheels.rear_arch)):
            spear(car, body, car.name('arch', axle, label), side, [(s, z_arch + 0.022) for s, z_arch in arch], radius=0.01)
        flap = [P.point(px, py) for px, py in ((797, 483), (830, 483), (830, 505), (797, 505), (797, 483))]
        flap_line = spear(car, body, car.name('flap', label), side, flap, radius=0.003)
        flap_line.data.materials[0] = car.mat['dark']
    _vent_posts(car)
    _tailgate(car)
    return []


def _vent_posts(car: Build) -> None:
    house = Greenhouse(SPEC.cabin)
    s = P.s(682)
    for side, label in ((-1, 'left'), (1, 'right')):
        points = [(side * (house.x(s, z) + 0.004), car.y(s), z) for z in np.linspace(SPEC.cabin.foot_z, house.window_top(s), 8)]
        post = tube(car, car.name('vent', label), points, 0.007, car.mat['chrome'], profile=True)
        post['group'] = 'door.rear_' + label


def _tailgate(car: Build) -> None:
    """The tailgate's shut line down each side and across its foot, its two locks and the lettering's strip."""
    half, low, high = 0.69, P.z(575), SPEC.cabin.foot_z - 0.01
    for side, label in ((-1, 'left'), (1, 'right')):
        line = [(side * half, _tail(car, half, z) - 0.001, z) for z in np.linspace(low, high, 16)]
        tube(car, car.name('tailgate', 'shut', label), line, 0.005, car.mat['dark'], profile=True)
    foot = [(x, _tail(car, x, low) - 0.001, low) for x in np.linspace(-half, half, 24)]
    tube(car, car.name('tailgate', 'shut', 'foot'), foot, 0.005, car.mat['dark'], profile=True)
    for k, z in enumerate((P.z(498), P.z(533))):
        box(car, car.name('tailgate', 'lock%d' % k), (0.0, _tail(car, 0.0, z) - 0.012, z), (0.035, 0.012, 0.035), car.mat['chrome'],
            bevel=0.012)
