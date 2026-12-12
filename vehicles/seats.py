"""Where an avatar sits in a car, as ``OMI_seat`` nodes. No Blender here.

``OMI_seat`` (https://github.com/omigroup/gltf-extensions) gives a seat three
points in its node's space: ``back``, the corner of the seat where the hips go;
``knee``, under the knees; and ``foot``, where the feet rest. Forward is from
``back`` to ``knee``. ``angle`` is between the spine and that line, in radians.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from vehicles.spec import Interior

__all__ = ['Place', 'annotate', 'places']

#: A seated adult's thigh, from hip to knee, and lower leg, from knee to heel, metres.
THIGH, SHIN = 0.45, 0.45

Point = tuple[float, float, float]                     # (x, s, z)


@dataclass
class Place:
    """One person's place: its ``role``, its ``row`` from the front, the three points and the ``angle``."""

    role: str
    row: int
    back: Point
    knee: Point
    foot: Point
    angle: float


def places(inside: Interior) -> list[Place]:
    """The places in a cabin, a row at a time from the front: the driver first."""
    found = []
    lean = math.radians(inside.recline)
    top = inside.floor_z + inside.seat_height + 0.08                            # the cushion's top
    for row, s in enumerate(inside.seats):
        hips = s + (0.2 if row == 0 and inside.seat_style == 'bucket' else 0.175)        # the front of the seat back
        # the feet go no further forward than the firewall, or behind the seat in front
        ahead = inside.span[0] + 0.16 if row == 0 else inside.seats[row - 1] + 0.3
        knee_z, foot_z = top + 0.04, inside.floor_z + 0.02
        knee_s = max(hips - THIGH, ahead + 0.02)
        foot_s = max(knee_s - math.sqrt(max(SHIN ** 2 - (knee_z - foot_z) ** 2, 0.0)), ahead)
        along, up = knee_s - hips, knee_z - top
        angle = math.acos((math.sin(lean) * along + math.cos(lean) * up) / math.hypot(along, up))
        if row == 0:
            sides = (('driver', inside.driver_x), ('front_passenger', -inside.driver_x))
        else:
            name = 'rear' if row == 1 else 'row%d' % (row + 1)
            sides = ((name + '_left', -abs(inside.driver_x)), (name + '_right', abs(inside.driver_x)))
        found += [Place(role, row, (x, hips, top), (x, knee_s, knee_z), (x, foot_s, foot_z), angle) for role, x in sides]
    return found


def annotate(document: dict, prefix: str, found: Sequence[Place], place: Callable[[float, float, float], list[float]]) -> None:
    """Add a node with ``OMI_seat`` for each of ``found`` under the car's node ``prefix``, and list them in its manifest with
    the door each is reached by. ``place`` turns ``(x, s, z)`` into the document's axes."""
    nodes = document['nodes']
    car = next(node for node in nodes if node.get('name') == prefix)
    doors = {node['name'] for node in nodes if node.get('name', '').startswith(prefix + '.door.')}
    listed = []
    for p in found:
        origin = place(*p.back)
        seat = {key: [round(a - b, 5) for a, b in zip(place(*point), origin)]
                for key, point in (('back', p.back), ('knee', p.knee), ('foot', p.foot))}
        name = '%s.seat.%s' % (prefix, p.role)
        car.setdefault('children', []).append(len(nodes))
        nodes.append({'name': name, 'translation': origin, 'extensions': {'OMI_seat': {**seat, 'angle': round(p.angle, 5)}}})
        side = 'right' if p.back[0] > 0 else 'left'
        own = '%s.door.%s%s' % (prefix, 'rear_' if p.row else '', side)
        listed.append({'node': name, 'role': p.role, 'door': own if own in doors else '%s.door.%s' % (prefix, side)})
    document.setdefault('extensionsUsed', []).append('OMI_seat')
    car['extras']['vehicle']['seats'] = listed
