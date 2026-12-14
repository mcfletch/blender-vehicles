"""Lamps and fuel flap for a car drawn by :mod:`vehicles.derive`, built in Blender: a car with these needs no code of its own."""
from __future__ import annotations

from collections.abc import Callable

import bpy
from mathutils.bvhtree import BVHTree

from vehicles.blades import headlamp_opening, panels
from vehicles.derive import Choices, lamps
from vehicles.era import style
from vehicles.greenhouse import Greenhouse
from vehicles.modern import headlamp, panel
from vehicles.parts import dome, fuel_flap, lamp, rotation_to
from vehicles.scene import Build
from vehicles.solids import cylinder, loft

__all__ = ['fittings']


def _framed(car: Build, name: str, x: float, y: float, z: float, width: float, height: float, lens: str, facing: int) -> None:
    """A rounded lens on a chrome back plate that shows round it as a bezel."""
    dome(car, name + '.bezel', (x, y - facing * 0.006, z), width + 0.016, height + 0.016, 0.008, car.mat[car.spec.bright], facing=facing)
    dome(car, name, (x, y, z), width, height, 0.024, car.mat[lens], facing=facing)


def _cowl(car: Build) -> None:
    """The vent strip between the hood and the glass, 5 cm of dark trim along the windshield's foot."""
    foot = Greenhouse(car.spec.cabin).windshield()[0]
    rings = [[(x, car.y(s - 0.055), z - 0.012), (x, car.y(s - 0.05), z + 0.004), (x, car.y(s + 0.005), z + 0.006),
              (x, car.y(s + 0.01), z - 0.012)] for x, s, z in foot[1:-1]]
    loft(car, car.name('cowl'), rings, car.mat['dark'])


def _strips(car: Build, body: bpy.types.Object, choices: Choices) -> list[bpy.types.Object]:
    """The blade headlamps, light bar and dark panels of :mod:`vehicles.blades`. Returns the solids to cut from the body."""
    wanted, opening = panels(car.spec, style(choices)), headlamp_opening(car.spec, style(choices))
    if not wanted and opening is None:
        return []
    bpy.context.view_layer.update()
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    for shape in wanted:
        panel(car, tree, shape)
    return [headlamp(car, tree, opening, side) for side in (-1, 1)] if opening is not None else []


def fittings(choices: Choices) -> Callable[[Build, bpy.types.Object], list[bpy.types.Object]]:
    """The fittings of a car of ``choices``: its :func:`~vehicles.derive.lamps`, the cowl vent and one fuel flap."""

    def build(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
        spec = car.spec
        cuts: list[bpy.types.Object] = []
        for found in lamps(spec, choices):
            for side, label in ((-1, 'left'), (1, 'right')):
                tail = found.end == 'tail'
                facing = -1 if tail else 1
                if found.name == 'headlamp':
                    name = car.name('headlamp', label)
                elif found.name == 'turn.front':
                    name = car.name('turn', 'front', label)
                else:
                    name = car.name('tail', label, found.name.split('.')[0])
                lens = car.light(found.name + '.' + label, found.lens)
                spot = (side * found.x, car.y(found.s) + facing * 0.006, found.z)
                if found.round:
                    lamp(car, name, spot, 0.5 * found.width, lens)
                    cuts.append(cylinder(car, 'cut.head%+d' % side, 0.5 * found.width - 0.001, 0.1,
                                         (spot[0], car.y(found.s), found.z), rotation_to((0, 1, 0)), hidden=True))
                else:
                    _framed(car, name, *spot, found.width, found.height, lens, facing)
        cuts += _strips(car, body, choices)
        _cowl(car)
        s, z = spec.wheels.rear_s + 0.12, spec.belt_z - 0.13
        fuel_flap(car, body, [(s - 0.08, z + 0.06), (s + 0.08, z + 0.06), (s + 0.08, z - 0.06), (s - 0.08, z - 0.06),
                              (s - 0.08, z + 0.06)])
        return cuts

    return build
