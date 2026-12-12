"""The fastback's own fittings, built in Blender: four headlamps in the grille, the hood's scoop, the rolled edges of the wheel
openings, the recessed tail with its lamps, filler cap and number plate, side marker lamps and twin exhaust tips."""
from __future__ import annotations

import bpy

from cars.muscle68 import HEADLAMPS, SCOOP, SPEC, TAIL_PANEL
from vehicles.parts import arch_lip, dome, hood_scoop, lamp, lathe, rotation_to, tube
from vehicles.profile import arch, at
from vehicles.scene import Build
from vehicles.solids import box, front_prism

__all__ = ['fittings']

#: How deep the tail panel is set into the tail.
RECESS = 0.055
REAR = rotation_to((0.0, -1.0, 0.0))


def fittings(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """The fittings, and the cutter for the tail panel's recess."""
    grille = SPEC.grille
    face = car.y(grille.recess) + grille.proud + 0.006
    spreads, z, radius = HEADLAMPS
    for side, label in ((-1, 'left'), (1, 'right')):
        for k, x in enumerate(spreads):
            lamp(car, car.name('headlamp', label, str(k)), (side * x, face, z), radius, 'lens_clear', depth=0.05)
    hood_scoop(car, body, car.name('scoop'), SCOOP)
    _arch_lips(car, body)
    for side, label in ((-1, 'left'), (1, 'right')):
        for name, s, lens in (('front', 0.36, 'lens_amber'), ('rear', 4.42, 'lens_red')):
            x = side * (at(SPEC.body.half_width, s) + 0.003)
            box(car, car.name('marker', name, label), (x, car.y(s), 0.68), (0.008, 0.11, 0.032), car.mat[lens], bevel=0.004)
    recess = _tail(car)
    _exhaust(car)
    return [recess]


def _arch_lips(car: Build, body: bpy.types.Object) -> None:
    w = SPEC.wheels
    for axle, s in (('front', w.front_s), ('rear', w.rear_s)):
        outline = arch(s, w.axle_z, 0.424, 0.26, 25)
        for side, label in ((-1, 'left'), (1, 'right')):
            arch_lip(car, body, car.name('lip', axle, label), outline, side)


def _rounded_rect(half: float, foot: float, top: float, corner: float) -> list[tuple[float, float]]:
    """``(x, z)`` round a rectangle ``2 * half`` wide with rounded corners, anticlockwise from the lower right."""
    import numpy as np
    out = []
    for cx, cz, start in ((half - corner, foot + corner, -90), (half - corner, top - corner, 0), (-half + corner, top - corner, 90),
                          (-half + corner, foot + corner, 180)):
        out += [(cx + corner * np.cos(np.radians(a)), cz + corner * np.sin(np.radians(a))) for a in np.linspace(start, start + 90, 8)]
    return out


def _tail(car: Build) -> bpy.types.Object:
    """A dark panel set into the tail in a chrome surround: three lenses a side, the inner one clear for reversing, chrome ribs
    across them, the filler cap between, and the number plate below. Returns the recess's cutter."""
    half, foot, top = TAIL_PANEL
    length = SPEC.body.length
    tail = car.y(length)
    floor = car.y(length - RECESS)
    outline = _rounded_rect(half, foot, top, 0.07)
    tube(car, car.name('tail', 'surround'), [(x, tail - 0.004, z) for x, z in outline], 0.013, car.mat['chrome'], profile=True,
         closed=True)
    middle = 0.5 * (foot + top)
    height = top - foot - 0.06
    for side, label in ((-1, 'left'), (1, 'right')):
        for k, lens in enumerate(('lens_clear', 'lens_red', 'lens_red')):
            x = side * (0.255 + 0.165 * k)
            name = car.name('tail', label, str(k))
            tube(car, name + '.bezel', [(x + u, floor - 0.022, z) for u, z in _rounded_rect(0.072, middle - 0.5 * height,
                 middle + 0.5 * height, 0.028)], 0.01, car.mat['chrome'], profile=True, closed=True)
            dome(car, name, (x, floor - 0.012, middle), 0.138, height, 0.026, car.mat[lens])
        for k, z in enumerate((middle - 0.022, middle + 0.022)):
            tube(car, car.name('tail', label, 'rib%d' % k), [(side * 0.34, floor - 0.043, z), (side * 0.655, floor - 0.043, z)],
                 0.004, car.mat['chrome'], profile=True)
    cap = [(0.0, 0.04), (0.02, 0.039), (0.036, 0.033), (0.04, 0.02), (0.05, 0.02), (0.058, 0.012), (0.062, 0.0)]
    lathe(car, car.name('filler'), cap, car.mat['chrome'], 48, location=(0.0, floor, middle), rotation=REAR)
    plate = 0.64
    tube(car, car.name('plate', 'frame'), [(x, tail - 0.012, z) for x, z in _rounded_rect(0.165, plate - 0.06, plate + 0.06, 0.015)],
         0.006, car.mat['chrome'], profile=True, closed=True)
    box(car, car.name('plate'), (0.0, tail - 0.004, plate), (0.32, 0.016, 0.11), car.mat['whitewall'], bevel=0.004)
    return front_prism(car, 'cut.tail', outline, length - RECESS, length + 0.2, car.mat['dark'])


def _exhaust(car: Build) -> None:
    """Twin pipes under the tail, each a thick-rimmed tube with a dark bore."""
    tail = car.y(SPEC.body.length)
    pipe = [(0.032, -0.13), (0.042, -0.13), (0.044, 0.11), (0.042, 0.125), (0.036, 0.128), (0.033, 0.12), (0.032, -0.02)]
    bore = [(0.0, -0.02), (0.033, -0.02)]
    for side, label in ((-1, 'left'), (1, 'right')):
        where = (side * 0.52, tail + 0.05, 0.305)
        lathe(car, car.name('exhaust', label), pipe, car.mat['chrome'], 40, location=where, rotation=REAR)
        lathe(car, car.name('exhaust', label, 'bore'), bore, car.mat['dark'], 40, location=where, rotation=REAR)
