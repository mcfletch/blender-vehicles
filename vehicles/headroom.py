"""The room over the occupants' heads, from the car's numbers alone. No Blender here."""
from __future__ import annotations

import math

from vehicles.profile import at
from vehicles.spec import Cabin, Interior, Spec

__all__ = ['ADULT_EYE', 'HEADREST_BEHIND', 'HEADREST_UP', 'HEAD_HALF', 'LEAST', 'LINING', 'SEAT_BACK', 'headrest_shift', 'headroom',
           'least', 'over']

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
