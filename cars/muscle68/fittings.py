"""The fastback's own fittings, built in Blender: four headlamps in the grille, wide tail lamps across the tail panel, the hood's
scoop, side marker lamps, the filler cap and twin exhaust tips."""
from __future__ import annotations

import bpy

from cars.muscle68 import HEADLAMPS, SPEC, TAIL_LAMPS
from vehicles.parts import lamp, rotation_to
from vehicles.profile import at
from vehicles.scene import Build
from vehicles.solids import box, cylinder

__all__ = ['fittings']


def fittings(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """Lamps, scoop, filler cap and exhaust. Nothing is cut from the body."""
    face = car.y(0.0) + SPEC.grille.proud + 0.006
    spreads, z, radius = HEADLAMPS
    for side, label in ((-1, 'left'), (1, 'right')):
        for k, x in enumerate(spreads):
            lamp(car, car.name('headlamp', label, str(k)), (side * x, face, z), radius, 'lens_clear', depth=0.05)
    _tail_lamps(car)
    _scoop(car)
    for side, label in ((-1, 'left'), (1, 'right')):
        for name, s, lens in (('front', 0.30, 'lens_amber'), ('rear', 4.45, 'lens_red')):
            x = side * (at(SPEC.body.half_width, s) + 0.002)
            box(car, car.name('marker', name, label), (x, car.y(s), 0.66), (0.006, 0.09, 0.03), car.mat[lens], bevel=0.003)
    tail = car.y(SPEC.body.length)
    cylinder(car, car.name('filler'), 0.045, 0.012, (0.0, tail - 0.004, 0.70), rotation_to((0.0, -1.0, 0.0)), car.mat['chrome'])
    for side in (-1, 1):
        cylinder(car, car.name('exhaust', 'left' if side < 0 else 'right'), 0.032, 0.22, (side * 0.52, tail + 0.04, 0.27),
                 rotation_to((0.0, -1.0, 0.0)), car.mat['chrome'])
    return []


def _tail_lamps(car: Build) -> None:
    """A red lens in a chrome bezel each side of the filler cap, filling the tail panel between the bumper and the deck lip."""
    inner, outer, z, height = TAIL_LAMPS
    tail = car.y(SPEC.body.length)
    for side, label in ((-1, 'left'), (1, 'right')):
        x = side * 0.5 * (inner + outer)
        width = outer - inner
        box(car, car.name('tail', label, 'bezel'), (x, tail - 0.006, z), (width + 0.03, 0.02, height + 0.03), car.mat['chrome'],
            bevel=0.006)
        box(car, car.name('tail', label), (x, tail - 0.014, z), (width, 0.02, height), car.mat['lens_red'], bevel=0.004)


def _scoop(car: Build) -> None:
    """A low scoop on the middle of the hood, open at its front."""
    s = 1.05
    top = at(SPEC.body.crown, s)
    box(car, car.name('scoop'), (0.0, car.y(s), top + 0.025), (0.46, 0.62, 0.07), car.mat['paint'], bevel=0.02)
    box(car, car.name('scoop', 'mouth'), (0.0, car.y(s - 0.30), top + 0.03), (0.38, 0.02, 0.035), car.mat['dark'], bevel=0.006)
