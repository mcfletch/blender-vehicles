"""The van's own fittings, built in Blender: round headlamps with their turn lamps below, upright tail lamps at the corners, side
markers, painted lips round the wheel openings, the pressed lines of the tail doors and the doghouse over the engine."""
from __future__ import annotations

import bpy

from cars.fullvan75 import PICTURE as P
from cars.fullvan75 import SPEC
from vehicles.parts import arch_lip, dome, lamp, spear, tube
from vehicles.profile import inset_polygon
from vehicles.scene import Build
from vehicles.solids import box
from vehicles.surface import face

__all__ = ['fittings']


def _nose(car: Build, x: float, z: float) -> float:
    return car.y(face(SPEC.body, x, z))


def _tail(car: Build, x: float, z: float) -> float:
    return car.y(face(SPEC.body, x, z, tail=True))


def _framed(car: Build, name: str, x: float, y: float, z: float, width: float, height: float, material: str = 'chrome') -> None:
    """A bezel round a lamp's lens."""
    w, h = 0.5 * width + 0.006, 0.5 * height + 0.006
    loop = [(x - w, y, z - h), (x + w, y, z - h), (x + w, y, z + h), (x - w, y, z + h)]
    tube(car, name, loop, 0.009, car.mat[material], profile=True, closed=True)


def fittings(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """The fittings. Nothing is cut from the body."""
    for side, label in ((-1, 'left'), (1, 'right')):
        _front_lamps(car, side, label)
        _tail_lamps(car, side, label)
        marker = spear(car, body, car.name('marker', 'front', label), side, [(P.s(92), P.z(563)), (P.s(125), P.z(563))],
                       radius=0.02)
        marker.data.materials[0] = car.mat['lens_amber']
        for axle, arch in (('front', SPEC.wheels.front_arch), ('rear', SPEC.wheels.rear_arch)):
            arch_lip(car, body, car.name('arch', axle, label), inset_polygon(list(arch), -0.03)[1:-1], side, radius=0.018)
    _tail_lines(car)
    _doghouse(car)
    return []


def _front_lamps(car: Build, side: int, label: str) -> None:
    """A round headlamp over a small amber turn lamp, in one square chrome bezel at the end of the grille."""
    x, z = 0.78, P.z(567)
    front = max(_nose(car, x + dx, z + dz) for dx in (-0.09, 0.0, 0.09) for dz in (-0.09, 0.0, 0.09)) + 0.012
    lens = car.light('headlamp.' + label, 'lens_clear')
    lamp(car, car.name('headlamp', label), (side * x, front, z), 0.092, lens)
    dome(car, car.name('headlamp', label, 'housing'), (side * x, front - 0.075, z), 0.225, 0.235, 0.065, car.mat['chrome'],
         facing=1, corners=8.0)
    z = P.z(603)
    front = _nose(car, x, z) + 0.006
    dome(car, car.name('turn', label), (side * x, front, z), 0.17, 0.055, 0.022,
         car.mat[car.light('turn.front.' + label, 'lens_amber')], facing=1)
    _framed(car, car.name('turn', label, 'bezel'), side * x, front, z, 0.17, 0.055)


def _tail_lamps(car: Build, side: int, label: str) -> None:
    x = 0.87
    for name, z, height, function, lens in (('tail', 1.09, 0.18, 'tail.', 'lens_red'),
                                            ('turn', 0.93, 0.10, 'turn.rear.', 'lens_amber'),
                                            ('reverse', 0.82, 0.08, 'reverse.', 'lens_clear')):
        back = _tail(car, x, z) - 0.008
        dome(car, car.name('tail', label, name), (side * x, back, z), 0.085, height, 0.024,
             car.mat[car.light(function + label, lens)])
        _framed(car, car.name('tail', label, name, 'bezel'), side * x, back, z, 0.085, height)


def _tail_lines(car: Build) -> None:
    """The side's two pressed lines carried across the tail doors, and a pressed panel low in each door."""
    barn = SPEC.doors.barn
    for side, label in ((-1, 'left'), (1, 'right')):
        for k, z in enumerate((P.z(474), P.z(509))):
            xs = [side * (0.02 + (barn.half_width - 0.05) * i / 16) for i in range(17)]
            line = tube(car, car.name('swage', 'tail%d' % k, label), [(x, _tail(car, x, z), z) for x in xs], 0.011,
                        car.mat['paint'], profile=True)
            line['group'] = 'door.barn_' + label
        low, high, near, far = 0.80, 1.24, 0.08, barn.half_width - 0.1
        corners = [(near, low), (far, low), (far, high), (near, high), (near, low)]
        run = [(a[0] + (b[0] - a[0]) * i / 8, a[1] + (b[1] - a[1]) * i / 8) for a, b in zip(corners, corners[1:]) for i in range(8)]
        panel = tube(car, car.name('panel', 'tail', label), [(side * x, _tail(car, side * x, z) - 0.001, z) for x, z in run], 0.007,
                     car.mat['paint'], profile=True, closed=True)
        panel['group'] = 'door.barn_' + label


def _doghouse(car: Build) -> None:
    """The cover over the engine, between the seats."""
    inside = SPEC.interior
    cover = box(car, car.name('doghouse'), (0.0, car.y(1.16), inside.floor_z + 0.21), (0.48, 0.72, 0.40), car.mat['interior'],
                bevel=0.13, subdivide=1)
    cover['group'] = 'interior'
    for k, s in enumerate((0.96, 1.36)):
        latch = box(car, car.name('doghouse', 'latch%d' % k), (0.0, car.y(s), inside.floor_z + 0.412), (0.07, 0.03, 0.012),
                    car.mat['chrome'], bevel=0.004)
        latch['group'] = 'interior'
