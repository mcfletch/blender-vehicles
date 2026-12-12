"""The roadster's own fittings, built in Blender: faired headlamps with side lamps under them, stacked round tail lamps, the
vented panels behind the front wheels with their chrome bars, and the knock-off caps of the wheels."""
from __future__ import annotations

import bpy
import numpy as np

from cars.roadster66 import PICTURE as P
from cars.roadster66 import TAIL_LAMPS, VENT
from vehicles.parts import lamp, lathe, onto_body, rotation_to, spear, tube
from vehicles.profile import along
from vehicles.scene import Build
from vehicles.solids import cylinder
from vehicles.surface import face

__all__ = ['fittings']


def fittings(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """Put on the lamps, the side vents and the hub spinners. Returns the cutters the headlamps need in the body."""
    cuts = []
    for side, label in ((-1, 'left'), (1, 'right')):
        head = (side * 0.565, car.y(0.115), P.z(557))
        facing = np.array((side * 0.06, 1.0, 0.03))
        rot = rotation_to(facing)
        lathe(car, car.name('pod', label), [(0.0, -0.14), (0.108, -0.13), (0.122, -0.02), (0.118, 0.008), (0.104, 0.018)],
              car.mat['paint'], 48, location=head, rotation=rot)
        lamp(car, car.name('headlamp', label), tuple(np.asarray(head) + 0.02 * facing / np.linalg.norm(facing)), 0.09,
             car.light('headlamp.' + label, 'lens_clear'), facing=tuple(facing))
        cuts.append(cylinder(car, 'cut.head%+d' % side, 0.092, 0.12, head, rot, hidden=True))
        x, z = side * 0.53, P.z(612)
        lamp(car, car.name('park', label), (x, car.y(face(car.spec.body, x, z) - 0.008), z), 0.033,
             car.light('turn.front.' + label, 'lens_amber'), depth=0.03, facing=(side * 0.2, 1, 0))
        _tail_lamps(car, side, label)
        _vent(car, body, side, label)
    _spinners(car)
    return cuts


def _tail_lamps(car: Build, side: int, label: str) -> None:
    """A round red lamp over a round amber one, each on a chrome base standing back from the tail."""
    half_width, high, low, r = TAIL_LAMPS
    rot = rotation_to((side * 0.12, -1.0, 0.05))
    for name, ident, lens, z, radius in (('tail', 'tail.', 'lens_red', high, r), ('turn', 'turn.rear.', 'lens_amber', low, 0.8 * r)):
        x = side * half_width
        base = (x, car.y(face(car.spec.body, x, z, tail=True)) + 0.012, z)
        where = car.name(name, label)
        lathe(car, where + '.base', [(0.0, 0.0), (radius * 1.12, 0.0), (radius * 1.16, 0.022), (radius * 0.98, 0.032)],
              car.mat['chrome'], 40, location=base, rotation=rot)
        lathe(car, where, [(radius, 0.024), (radius * 0.9, 0.044), (radius * 0.55, 0.055), (0.0, 0.06)],
              car.mat[car.light(ident + label, lens)], 40, location=base, rotation=rot)


def _vent(car: Build, body: bpy.types.Object, side: int, label: str) -> None:
    """Behind each front wheel: a chrome bar over a panel edged in a raised bead, with three dark louvres in it."""
    top_front, top_back, bottom_back, bottom_front = VENT
    spear(car, body, car.name('vent', 'bar', label), side, [top_front, top_back], radius=0.009)
    edge = [top_back, bottom_back, bottom_front, top_front]
    for k, (a, b) in enumerate(zip(edge, edge[1:])):
        tube(car, car.name('vent', 'edge%d' % k, label), onto_body(car, body, along([a, b], 16), side, 0.001), 0.005,
             car.mat['paint'], profile=True)
    for k, share in enumerate((0.28, 0.52, 0.76)):
        start = tuple(np.add(top_front, share * np.subtract(bottom_front, top_front)) + (0.035, 0.0))
        end = tuple(np.add(top_back, share * np.subtract(bottom_back, top_back)) - (0.035, 0.0))
        tube(car, car.name('vent', 'louvre%d' % k, label), onto_body(car, body, along([start, end], 12), side, -0.001), 0.007,
             car.mat['dark'], profile=True)


def _spinners(car: Build) -> None:
    """A two-eared knock-off cap on each wheel's hub, turning with it."""
    w = car.spec.wheels
    for axle, s in (('front', w.front_s), ('rear', w.rear_s)):
        for side, label in ((-1, 'left'), (1, 'right')):
            x = side * (w.track + 0.128)
            for k, up in enumerate((-1.0, 1.0)):
                ear = tube(car, car.name('spinner', axle, label, 'ear%d' % k),
                           [(x, car.y(s), w.axle_z), (x + side * 0.006, car.y(s), w.axle_z + up * 0.075)], 0.011, car.mat['chrome'],
                           profile=True)
                ear['group'] = 'wheel.%s.%s' % (axle, label)
