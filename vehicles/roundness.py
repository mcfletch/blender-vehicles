"""How rounded a car's metal is, from its numbers alone.

A pressed panel curves: the roof falls to its edges, the hood and lid are
crowned, the sides lean in above and below, and the nose and tail are rounded
seen from above and from the side. A body that does none of this reads as a
box. :func:`curves` measures each of these from the spec, and :data:`LEAST`
is the least of each a car may have, with the number that sets it.
"""
from __future__ import annotations

from vehicles.greenhouse import Greenhouse
from vehicles.profile import at
from vehicles.spec import Spec
from vehicles.surface import raked, section

__all__ = ['LEAST', 'curves', 'flat']

#: The shortest trunk lid, in metres: a back window whose foot is nearer the tail than this leaves none.
LID = 0.3
#: Each measure: the least of it, in metres, and what sets it.
LEAST = {
    'roof fall': (0.05, 'Cabin.eave lower, or Cabin.roof_line higher, over the middle of the roof'),
    'hood crown': (0.035, 'Body.crown higher than Body.fender along the hood'),
    'lid crown': (0.035, 'Body.crown higher than Body.fender along the trunk lid or tailgate'),
    'side lean above': (0.09, 'Body.shoulder_radius, and the second number of Body.tumble'),
    'side tuck below': (0.03, 'the third number of Body.tumble'),
    'nose corners': (0.10, 'Body.plan_round, first number'),
    'tail corners': (0.10, 'Body.plan_round, second number'),
    'nose bow': (0.025, 'Body.end_bow, first number'),
    'tail bow': (0.02, 'Body.end_bow, second number'),
    'nose top roll': (0.05, 'Body.end_round, first number'),
    'tail top roll': (0.05, 'Body.end_round, second number'),
}


def curves(spec: Spec) -> dict[str, float]:
    """Each of :data:`LEAST`'s measures of ``spec``, in metres."""
    body = spec.body
    length = body.length

    def half(s: float) -> list:
        return section(body, s)[0]

    def width(s: float) -> float:
        return max(x for x, _z in half(s))

    def top(s: float) -> float:
        return max(z for _x, z in half(s))

    def crown(s: float) -> float:
        points = half(s)
        wide = max(x for x, _z in points)
        near = [z for x, z in points[len(points) // 2:] if abs(x - 0.6 * wide) < 0.12]
        return points[-1][1] - min(near) if near else 0.0

    middle = 0.5 * length
    points, marks = section(body, middle)
    wide = max(x for x, _z in points)
    foot = at(body.bottom, middle) + 0.08
    low = max(x for x, z in points if abs(z - foot) < 0.05)
    out = {'side lean above': wide - points[marks['crest']][0], 'side tuck below': wide - low}
    for end, k, sign in (('nose', 0, 1.0), ('tail', 1, -1.0)):
        tip = k * length
        out[end + ' corners'] = width(tip + sign * 0.45) - width(tip + sign * 0.02)
        out[end + ' top roll'] = top(tip + sign * 0.2) - top(tip + sign * 0.01)
        z = 0.5 * (at(body.bottom, tip) + at(body.shoulder, tip))
        out[end + ' bow'] = abs(raked(body, tip, z, 0.8 * at(body.half_width, tip)) - raked(body, tip, z, 0.0))
    out['hood crown'] = crown(0.15 * length)
    if spec.cabin.backlight[0][0] < length - LID:          # an estate's back window reaches the tail: it has no lid
        out['lid crown'] = crown(length - 0.4)
    house = Greenhouse(spec.cabin)
    out['roof fall'] = house.spine_z(house.crown_s) - house.eave_z(house.crown_s)
    return out


def flat(spec: Spec) -> list[tuple[str, float, float, str]]:
    """Each measure of ``spec`` under its least: ``(name, measured, least, what sets it)``."""
    found = curves(spec)
    return [(name, found[name], least, knob) for name, (least, knob) in LEAST.items() if name in found and found[name] < least]
