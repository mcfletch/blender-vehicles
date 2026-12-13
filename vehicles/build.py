"""A car from its spec: the steps every car takes, with the car's own fittings in the middle.

Each car is a package in ``cars/``: its ``SPEC`` in the package itself, and
its own lamps, badges and trim, where it has any, in a ``fittings`` module
with a function of the same name.
"""
from __future__ import annotations

import importlib
import importlib.util
from collections.abc import Callable

import bpy

from vehicles.body import arches, tub
from vehicles.cabin import cabin
from vehicles.chassis import chassis
from vehicles.convertible import convertible
from vehicles.doors import doors
from vehicles.dressing import dressing
from vehicles.hatch import load_area
from vehicles.interior import furnish, hollow
from vehicles.loadbay import load_bay, paint_bay
from vehicles.parts import bumper, grille, rear_view_mirror, wheel
from vehicles.scene import Build, studio
from vehicles.solids import cut
from vehicles.spec import Spec
from vehicles.trim import trim

__all__ = ['Fittings', 'assemble', 'build']

#: A car's own fittings: lamps, badges, trim. Takes the build and the body; returns any cutters to subtract from the body.
Fittings = Callable[[Build, bpy.types.Object], list[bpy.types.Object]]


def assemble(spec: Spec, fittings: Fittings | None = None) -> tuple[Build, bpy.types.Object]:
    """Build ``spec``: the body and its wheel openings, the greenhouse and its glass, the interior, the wheels, the car's own
    fittings, the grille and bumpers, the standard trim and undercarriage, and the doors cut from the body last. Returns the build
    and the body."""
    car = Build(spec)
    car.clear()
    studio()
    car.materials()
    body = tub(car)
    arches(car, body)
    carried = cabin(car, body)
    hollow(car, body)
    paint_bay(car, body)
    furnish(car)
    convertible(car)
    w = spec.wheels
    for axle, s in (('front', w.front_s), ('rear', w.rear_s)):
        for side, label in ((-1, 'left'), (1, 'right')):
            for part in wheel(car, car.name('wheel', axle, label), s, side):
                part['group'] = 'wheel.%s.%s' % (axle, label)
    cutters = fittings(car, body) if fittings is not None else []
    cutters += grille(car)
    cut(car, body, *cutters)
    if not spec.bumper.integral:
        bumper(car, car.name('bumper', 'front'), True)
        bumper(car, car.name('bumper', 'rear'), False)
    trim(car, body)
    dressing(car, body)
    chassis(car, body)
    for door in doors(car, body, carried):
        door['group'] = 'door.' + door.name.rsplit('.', 1)[-1]
    load_bay(car, body)
    load_area(car)
    for part in rear_view_mirror(car):
        part['group'] = 'interior'
    car.lay_grain()
    return car, body


def build(name: str) -> tuple[Build, bpy.types.Object]:
    """Build the car in ``cars/<name>`` in an emptied scene. Returns the build and the body."""
    spec = importlib.import_module('cars.' + name).SPEC
    fittings = None
    if importlib.util.find_spec('cars.%s.fittings' % name) is not None:
        fittings = importlib.import_module('cars.%s.fittings' % name).fittings
    for ob in list(bpy.data.objects):          # the factory scene's cube, light and camera
        bpy.data.objects.remove(ob, do_unlink=True)
    return assemble(spec, fittings)
