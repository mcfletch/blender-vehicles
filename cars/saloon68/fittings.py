"""The saloon's own fittings, built in Blender: a round headlamp in a painted pod either side of the grille with the turn signal
under it, upright tail lamps at the corners, the front side markers and waist strips, the lips of the wheel openings, chrome trim
rings on the wheels, the grille's mascot, the fuel flaps, the boot lid's shut lines and lock, the walnut of the dash and console
and the rear doors' quarterlight posts."""
from __future__ import annotations

import bpy
import numpy as np
from mathutils import Vector

from cars.saloon68 import PICTURE as P
from cars.saloon68 import SPEC
from vehicles.greenhouse import Greenhouse
from vehicles.parts import arch_lip, dome, lamp, lathe, rotation_to, spear, tube
from vehicles.scene import Build
from vehicles.surface import face

__all__ = ['fittings']

#: A headlamp's middle across the car and above the ground, and its lens's radius.
HEADLAMP = (0.63, P.z(532), 0.095)


def _nose(car: Build, x: float, z: float) -> float:
    return car.y(face(SPEC.body, x, z))


def _tail(car: Build, x: float, z: float) -> float:
    return car.y(face(SPEC.body, x, z, tail=True))


def _framed(car: Build, name: str, x: float, y: float, z: float, width: float, height: float) -> None:
    """A chrome bezel round a lamp's lens."""
    w, h = 0.5 * width + 0.005, 0.5 * height + 0.005
    loop = [(x - w, y, z - h), (x + w, y, z - h), (x + w, y, z + h), (x - w, y, z + h)]
    tube(car, name, loop, 0.008, car.mat['chrome'], profile=True, closed=True)


def fittings(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """The fittings. Nothing is cut from the body."""
    x, z, radius = HEADLAMP
    for side, label in ((-1, 'left'), (1, 'right')):
        front = _nose(car, x, z) + 0.012
        lamp(car, car.name('headlamp', label), (side * x, front, z), radius, car.light('headlamp.' + label, 'lens_clear'))
        pod = [(1.2 * radius, -0.11), (1.25 * radius, -0.02), (1.2 * radius, -0.006)]
        lathe(car, car.name('headlamp', label, 'pod'), pod, car.mat['paint'], 40, location=(side * x, front, z),
              rotation=rotation_to((0, 1, 0)))
        _turn(car, label, side)
        _tail_lamps(car, label, side)
        s = P.s(122)
        marker = spear(car, body, car.name('marker', 'front', label), side, [(s - 0.07, P.z(535)), (s + 0.07, P.z(535))], radius=0.015)
        marker.data.materials[0] = car.mat['lens_amber']
        waist = [P.point(px, py) for px, py in ((106, 528), (200, 520), (300, 516), (372, 515))]
        spear(car, body, car.name('waist', label), side, waist, radius=0.008)
        flap = [P.point(px, py) for px, py in ((803, 485), (838, 485), (840, 516), (805, 516), (803, 485))]
        line = spear(car, body, car.name('flap', label), side, flap, radius=0.003)
        line.data.materials[0] = car.mat['dark']
        for axle, arch in (('front', SPEC.wheels.front_arch), ('rear', SPEC.wheels.rear_arch)):
            arch_lip(car, body, car.name('lip', axle, label), [(s, z_arch + 0.02) for s, z_arch in arch[2:-2]], side, radius=0.012)
            _trim_ring(car, axle, label, side)
    _mascot(car)
    _walnut(car)
    _lid(car)
    _quarterlight_posts(car)
    return []


def _turn(car: Build, label: str, side: int) -> None:
    x, z, width, height = 0.63, P.z(560), 0.21, 0.042
    front = _nose(car, x, z) + 0.01
    dome(car, car.name('turn', label), (side * x, front, z), width, height, 0.018,
         car.mat[car.light('turn.front.' + label, 'lens_amber')], facing=1)
    _framed(car, car.name('turn', label, 'bezel'), side * x, front, z, width, height)


def _tail_lamps(car: Build, label: str, side: int) -> None:
    """One upright lamp at the corner, amber over red, in one chrome frame."""
    x, width = 0.73, 0.1
    back = min(_tail(car, x, z) for z in (P.z(524), P.z(556))) - 0.008
    for name, z, height, function, lens in (('turn', P.z(529), 0.06, 'turn.rear.', 'lens_amber'),
                                            ('tail', P.z(547), 0.11, 'tail.', 'lens_red')):
        dome(car, car.name('tail', label, name), (side * x, back, z), width, height, 0.022, car.mat[car.light(function + label, lens)])
    _framed(car, car.name('tail', label, 'bezel'), side * x, back, P.z(541), width, 0.175)


def _trim_ring(car: Build, axle: str, label: str, side: int) -> None:
    """The slotted chrome ring round a hubcap: a ring and the dark slots in its dish."""
    w = SPEC.wheels
    s = w.front_s if axle == 'front' else w.rear_s
    r = w.radius
    where = (side * w.track, car.y(s), w.axle_z)
    turned = (0, np.pi / 2 * side, 0)
    ring = [(0.5 * r, 0.072), (0.55 * r, 0.082), (0.62 * r, 0.076), (0.66 * r, 0.088), (0.71 * r, 0.082), (0.73 * r, 0.064)]
    parts = [lathe(car, car.name('wheel', axle, label, 'trim'), ring, car.mat['chrome'], 64, location=where, rotation=turned)]
    for k in range(14):
        a = 2 * np.pi * k / 14
        y, z = 0.59 * r * np.cos(a), 0.59 * r * np.sin(a)
        slot = lathe(car, car.name('wheel', axle, label, 'slot%d' % k), [(0.0, 0.081), (0.014, 0.08), (0.017, 0.072)],
                     car.mat['dark'], 10, location=(where[0], where[1] + y, where[2] + z), rotation=turned)
        parts.append(slot)
    for part in parts:
        part['group'] = 'wheel.%s.%s' % (axle, label)


def _mascot(car: Build) -> None:
    z = P.z(498)
    y = car.y(SPEC.grille.recess) + SPEC.grille.proud
    tube(car, car.name('mascot', 'stem'), [(0.0, y - 0.01, z), (0.0, y - 0.02, z + 0.06)], 0.007, car.mat['chrome'])
    tube(car, car.name('mascot', 'wings'), [(-0.04, y - 0.045, z + 0.075), (0.0, y - 0.015, z + 0.062),
                                            (0.04, y - 0.045, z + 0.075)], 0.006, car.mat['chrome'])


def _lid(car: Build) -> None:
    """The boot lid's shut line down the tail either side and across above the bumper, and its lock."""
    half, low, high = 0.61, P.z(556), P.z(508)
    for side, label in ((-1, 'left'), (1, 'right')):
        line = [(side * half, _tail(car, half, z) - 0.001, z) for z in np.linspace(low, high, 12)]
        tube(car, car.name('lid', 'shut', label), line, 0.004, car.mat['dark'], profile=True)
    foot = [(x, _tail(car, x, low) - 0.001, low) for x in np.linspace(-half, half, 24)]
    tube(car, car.name('lid', 'shut', 'foot'), foot, 0.004, car.mat['dark'], profile=True)
    z = P.z(523)
    lathe(car, car.name('lid', 'lock'), [(0.0, 0.01), (0.014, 0.008), (0.018, 0.0), (0.018, -0.01)], car.mat['chrome'], 20,
          location=(0.0, _tail(car, 0.0, z) - 0.004, z), rotation=rotation_to((0, -1, 0)))


def _walnut(car: Build) -> None:
    """Walnut, the wheel rim's wood, on the dash's face, the glovebox's lid and the console's top; their other sides are trimmed
    in leather."""
    wood, leather = car.mat['ivory'], car.mat['interior']
    # which way the veneered faces look: rearward for the dash and its lid, up for the console
    for part, look in (('dash', (0, -1, 0)), ('glovebox', (0, -1, 0)), ('console', (0, 0, 1))):
        ob = car.collection.objects[car.name(part)]
        ob.data.materials.clear()
        for material in (leather, wood):
            ob.data.materials.append(material)
        turn = ob.matrix_world.to_3x3()
        for poly in ob.data.polygons:
            poly.material_index = int((turn @ poly.normal).dot(Vector(look)) > 0.6)


def _quarterlight_posts(car: Build) -> None:
    house = Greenhouse(SPEC.cabin)
    s = P.s(700)
    for side, label in ((-1, 'left'), (1, 'right')):
        points = [(side * (house.x(s, z) + 0.004), car.y(s), z) for z in np.linspace(SPEC.cabin.foot_z, house.window_top(s), 8)]
        post = tube(car, car.name('quarter', label), points, 0.007, car.mat['chrome'], profile=True)
        post['group'] = 'door.rear_' + label
