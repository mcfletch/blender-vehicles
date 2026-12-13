"""Lamps and fuel flap for a car drawn by :mod:`vehicles.derive`, built in Blender: a car with these needs no code of its own."""
from __future__ import annotations

from collections.abc import Callable

import bpy

from vehicles.derive import Choices, on_end
from vehicles.parts import dome, fuel_flap, lamp, rotation_to
from vehicles.scene import Build
from vehicles.solids import cylinder

__all__ = ['fittings']


def _framed(car: Build, name: str, x: float, y: float, z: float, width: float, height: float, lens: str, facing: int) -> None:
    """A rounded lens on a chrome back plate that shows round it as a bezel."""
    dome(car, name + '.bezel', (x, y - facing * 0.006, z), width + 0.016, height + 0.016, 0.008, car.mat['chrome'], facing=facing)
    dome(car, name, (x, y, z), width, height, 0.024, car.mat[lens], facing=facing)


def fittings(choices: Choices) -> Callable[[Build, bpy.types.Object], list[bpy.types.Object]]:
    """The fittings of a car of ``choices``: headlamps and turn signals in the nose, tail lamps at the corners, one fuel flap."""

    def build(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
        spec = car.spec
        grille = spec.grille
        half = 0.5 * choices.size.get('width', 2 * max(v for _s, v in spec.body.half_width))
        z = grille.top_z - 0.02
        cuts: list[bpy.types.Object] = []
        for side, label in ((-1, 'left'), (1, 'right')):
            x = 0.66 * half
            s, z = on_end(spec.body, x, z)
            front = car.y(s)
            if choices.headlamps == 'round':
                lamp(car, car.name('headlamp', label), (side * x, front - 0.004, z), 0.075,
                     car.light('headlamp.' + label, 'lens_clear'))
                cuts.append(cylinder(car, 'cut.head%+d' % side, 0.074, 0.1, (side * x, front, z), rotation_to((0, 1, 0)),
                                     hidden=True))
            else:
                _framed(car, car.name('headlamp', label), side * x, front + 0.008, z, 0.2, 0.11,
                        car.light('headlamp.' + label, 'lens_clear'), 1)
            turn_x = 0.72 * half
            s, turn_z = on_end(spec.body, turn_x, spec.bumper.front_z + 0.11)
            _framed(car, car.name('turn', 'front', label), side * turn_x, car.y(s) + 0.006, turn_z,
                    0.14, 0.05, car.light('turn.front.' + label, 'lens_amber'), 1)
            x = 0.79 * half
            base = spec.bumper.rear_z + 0.15
            if choices.tail_lamps == 'upright':
                stack = (('reverse', base, 0.0, 0.11, 0.055, 'lens_clear'), ('tail', base + 0.11, 0.0, 0.11, 0.14, 'lens_red'),
                         ('turn', base + 0.23, 0.0, 0.11, 0.08, 'lens_amber'))
            else:
                stack = (('tail', base + 0.08, 0.0, 0.2, 0.11, 'lens_red'), ('turn', base + 0.08, -0.16, 0.1, 0.11, 'lens_amber'),
                         ('reverse', base + 0.08, -0.28, 0.1, 0.11, 'lens_clear'))
            # a low tail takes the whole stack down with its highest lamp
            high = max(lamp_z for _kind, lamp_z, *_rest in stack)
            drop = high - on_end(spec.body, x, high, tail=True)[1]
            for kind, lamp_z, inboard, width, height, lens in stack:
                function = {'tail': 'tail.', 'turn': 'turn.rear.', 'reverse': 'reverse.'}[kind]
                at_x = x + inboard
                s, lamp_z = on_end(spec.body, at_x, lamp_z - drop, tail=True)
                back = car.y(s) - 0.006
                _framed(car, car.name('tail', label, kind), side * at_x, back, lamp_z, width, height,
                        car.light(function + label, lens), -1)
        s, z = spec.wheels.rear_s + 0.12, spec.belt_z - 0.13
        fuel_flap(car, body, [(s - 0.08, z + 0.06), (s + 0.08, z + 0.06), (s + 0.08, z - 0.06), (s - 0.08, z - 0.06),
                              (s - 0.08, z + 0.06)])
        return cuts

    return build
