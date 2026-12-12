"""The parts every car must show, by the names they are built under. NumPy-free and Blender-free.

A part that is not there is what makes an end of a car read as a toy, and no
measurement of the surfaces finds it. A car that has no such part says so in
its module, ``WAIVED = {label: reason}``.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

__all__ = ['DIALS', 'LIGHTS', 'Missing', 'Part', 'REQUIRED', 'missing']

#: The lamps every car has, each switched by itself: a function and a side.
LIGHTS = tuple('%s.%s' % (f, side) for f in ('headlamp', 'tail', 'turn.front', 'turn.rear') for side in ('left', 'right'))
#: The instruments every car has a needle for.
DIALS = ('speed', 'fuel')


@dataclass(frozen=True)
class Part:
    """A required part: ``pattern`` matches an object's name after the car's prefix, and ``count`` distinct matches are wanted."""

    label: str
    zone: str
    pattern: str
    count: int = 1
    examples: tuple[str, ...] = ()


@dataclass(frozen=True)
class Missing:
    label: str
    zone: str
    found: int
    wanted: int


def _part(label: str, zone: str, pattern: str, *examples: str, count: int = 1) -> Part:
    return Part(label, zone, pattern, count, tuple('car.' + e for e in examples))


#: Each part and how many of it. A pattern with a group counts the distinct values of the group, so a lamp's lens, bezel and
#: reflector are one lamp.
REQUIRED = (
    _part('grille', 'front', r'grille\.surround', 'grille.surround'),
    _part('headlamps', 'front', r'headlamp\.(left|right)', 'headlamp.left.lens', 'headlamp.right.lens', count=2),
    _part('front bumper', 'front', r'bumper\.front', 'bumper.front'),
    _part('front number plate', 'front', r'plate\.front', 'plate.front'),
    _part('front badge', 'front', r'badge(\.front)?$', 'badge.front'),
    _part('tail lamps', 'rear', r'tail\.(left|right)', 'tail.left.0', 'tail.right.0', count=2),
    _part('rear bumper', 'rear', r'bumper\.rear', 'bumper.rear'),
    _part('rear number plate', 'rear', r'plate\.rear', 'plate.rear'),
    _part('rear badge', 'rear', r'badge\.rear', 'badge.rear'),
    _part('exhaust', 'rear', r'exhaust', 'exhaust.right'),
    _part('door handles', 'side', r'door\.(left|right)\.handle', 'door.left.handle', 'door.right.handle', count=2),
    _part('door mirrors', 'side', r'mirror\.(left|right)\.head', 'mirror.left.head', 'mirror.right.head', count=2),
    _part('wipers', 'glass', r'wiper\.(left|right)', 'wiper.left.blade', 'wiper.right.blade', count=2),
    _part('steering wheel', 'cockpit', r'steering\.rim', 'steering.rim'),
    _part('gauges', 'cockpit', r'gauge\d+\.face', 'gauge0.face'),
    _part('seats', 'cockpit', r'seat\..*cushion$', 'seat.front.cushion', 'seat.rear.cushion', count=2),
    _part('pedals', 'cockpit', r'pedal\.(accelerator|brake)$', 'pedal.accelerator', 'pedal.brake', count=2),
    _part('interior mirror', 'cockpit', r'mirror\.inside$', 'mirror.inside'),
)


def missing(names: Iterable[str], waived: Mapping[str, str]) -> list[Missing]:
    """The required parts that ``names`` lacks, leaving out those ``waived`` by label."""
    tails = [name.split('.', 1)[-1] for name in names]
    out = []
    for part in REQUIRED:
        hits = [m for m in (re.match(part.pattern, tail) for tail in tails) if m]
        found = len({m.group(1) if m.groups() else m.group(0) for m in hits})
        if found < part.count and part.label not in waived:
            out.append(Missing(part.label, part.zone, found, part.count))
    return out
