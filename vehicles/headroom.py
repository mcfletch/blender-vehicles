"""The room over the occupants' heads, from the car's numbers alone. No Blender here."""
from __future__ import annotations

import math
from dataclasses import replace

from vehicles.profile import at
from vehicles.spec import Cabin, Interior, Spec

__all__ = ['ADULT_EYE', 'HEADREST_BEHIND', 'HEADREST_UP', 'HEAD_HALF', 'LEAST', 'LEG_ROOM', 'LINING', 'SEAT_BACK',
           'headrest_shift', 'headroom',
           'least', 'over', 'seat_for_heads']

#: The least from a seat's cushion to the glass or lining above an adult's head, metres: in front, and in the back.
LEAST = (0.97, 0.87)
#: An adult driver's eyes above the front cushion's top, at the least, metres (``Interior.eye_height``).
ADULT_EYE = 0.72
#: From the middle of a head to its top, metres.
HEAD_HALF = 0.115
#: How far a front seat back's foot is behind the seat's hip point, and how far along the back past its top the headrest is.
SEAT_BACK, HEADREST_UP = 0.26, 0.11
#: From the middle of the driver's head back to the middle of the headrest, metres.
HEADREST_BEHIND = 0.19
#: The closest the back seat's hip point comes to the front one's, metres.
LEG_ROOM = 0.70
#: How far behind the hips a reclined passenger's head is, metres.
LEAN = 0.22
#: The thickness of the roof under its outer line, metres.
LINING = 0.03


def over(cabin: Cabin, s: float) -> float:
    """The height of the roof at ``s``, or of the back window where that is what is overhead."""
    foot, head = cabin.backlight
    if s <= head[0]:
        return at(cabin.roof_line, s)
    return head[1] + (foot[1] - head[1]) * (s - head[0]) / (foot[0] - head[0])


def least(spec: Spec, row: int) -> float:
    """The head room row ``row`` of this car is to have: :data:`LEAST`, or the car's own ``Interior.low_roof`` in front."""
    low = spec.interior.low_roof
    return LEAST[row] if row or low is None else low


def headroom(spec: Spec, row: int) -> float | None:
    """From the cushion of seat row ``row`` (0 in front, 1 behind) to what is over its occupant's head, metres; None where the
    car has no such row."""
    inside = spec.interior
    if len(inside.seats) <= row:
        return None
    hips = inside.floor_z + inside.seat_height - (inside.rear_drop if row else 0.0)
    return over(spec.cabin, inside.seats[row] + LEAN) - LINING - hips


def headrest_shift(inside: Interior) -> float:
    """How far ahead of the reclined back's own line a front headrest stands, to reach the driver's head, metres."""
    behind = SEAT_BACK + (inside.back_height + HEADREST_UP) * math.sin(math.radians(inside.recline))
    return max(inside.seats[0] + behind - inside.head()[1] - HEADREST_BEHIND, 0.0)


def seat_for_heads(spec: Spec, sill: float, lowest: float) -> Spec:
    """``spec`` with its occupants placed for their heads: the front cushion brought down to no less than ``lowest`` above the
    floor, then the floor to no lower than ``sill``; then the back cushion below the front's, and the back seat forward to
    no nearer the front one than :data:`LEG_ROOM`. For a car whose seats are worked out rather than drawn."""
    room = headroom(spec, 0)
    if room is not None and room < LEAST[0]:
        short, inside = LEAST[0] - room + 0.005, spec.interior
        cushion = min(short, max(inside.seat_height - lowest, 0.0))
        floor = min(short - cushion, max(inside.floor_z - sill, 0.0))
        spec = replace(spec, interior=replace(inside, seat_height=inside.seat_height - cushion, floor_z=inside.floor_z - floor))
    room = headroom(spec, 1)
    if room is None or room >= LEAST[1]:
        return spec
    inside = spec.interior
    drop = min(LEAST[1] - room + 0.005, max(inside.seat_height - 0.08, 0.0))
    spec = replace(spec, interior=replace(inside, rear_drop=drop))
    front, back = inside.seats[0], inside.seats[1]
    while (headroom(spec, 1) or 0.0) < LEAST[1] and back - front - LEG_ROOM >= 0.01:
        back -= 0.01
        spec = replace(spec, interior=replace(spec.interior, seats=(front, back, *spec.interior.seats[2:])))
    return spec
