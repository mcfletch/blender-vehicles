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
from vehicles.surface import hood_end, raked, section

__all__ = ['LEAST', 'curves', 'flat', 'has_lid']

#: The shortest trunk lid, in metres: a back window whose foot is nearer the tail than this leaves none.
LID = 0.3
#: A greenhouse whose foot stands this little inside the body's widest, in metres, is a wall continuing the body's side.
CONTINUES = 0.06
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


def has_lid(spec: Spec) -> bool:
    """Whether metal lies flat behind the back window: an estate's or a van's window reaches the tail."""
    return spec.cabin.backlight[0][0] < spec.body.length - LID


def curves(spec: Spec) -> dict[str, float]:
    """Each of :data:`LEAST`'s measures of ``spec``, in metres.

    Where the greenhouse's wall continues the body's side, as on a van, the side's lean is measured to the roof's edge.
    A body with no hood shut line has its snout's crown measured as its hood's."""
    body = spec.body
    length = body.length

    def half(s: float) -> list:
        return section(body, s)[0]

    def width(s: float) -> float:
        return max(x for x, _z in half(s))

    def top(s: float) -> float:
        return max(z for _x, z in half(s))

    def crown(s: float) -> float:
        points, marks = section(body, s)
        edges = 0.0
        if 'hood_crease' in marks and s < (hood_end(body) or 0.0):        # a pressed hood may fall at its edges alone
            edges = points[-1][1] - points[marks['lip_in']][1]
        wide = max(x for x, _z in points)
        near = [z for x, z in points[len(points) // 2:] if abs(x - 0.6 * wide) < 0.12]
        return max(edges, points[-1][1] - min(near) if near else 0.0)

    middle = 0.5 * length
    points, marks = section(body, middle)
    wide = max(x for x, _z in points)
    foot = at(body.bottom, middle) + 0.08
    low = max(x for x, z in points if abs(z - foot) < 0.05)
    house = Greenhouse(spec.cabin)
    lean = wide - points[marks['crest']][0]
    if wide - house.x(middle, spec.cabin.foot_z) <= CONTINUES:       # the greenhouse's wall carries the side up to the roof
        lean = max(lean, wide - house.x(middle, house.eave_z(middle)))
    out = {'side lean above': lean, 'side tuck below': wide - low}
    for end, k, sign in (('nose', 0, 1.0), ('tail', 1, -1.0)):
        tip = k * length
        out[end + ' corners'] = width(tip + sign * 0.45) - width(tip + sign * 0.02)
        out[end + ' top roll'] = top(tip + sign * 0.2) - top(tip + sign * 0.01)
        z = 0.5 * (at(body.bottom, tip) + at(body.shoulder, tip))
        out[end + ' bow'] = abs(raked(body, tip, z, 0.8 * at(body.half_width, tip)) - raked(body, tip, z, 0.0))
    if body.hood_shut is None:          # a cab-forward body: its snout, ahead of the windshield's foot
        out['hood crown'] = crown(min(0.15 * length, 0.75 * spec.cabin.windshield[0][0]))
    else:
        out['hood crown'] = crown(0.15 * length)
    if has_lid(spec):
        out['lid crown'] = crown(length - 0.4)
    out['roof fall'] = house.spine_z(house.crown_s) - house.eave_z(house.crown_s)
    return out


def flat(spec: Spec) -> list[tuple[str, float, float, str]]:
    """Each measure of ``spec`` under its least: ``(name, measured, least, what sets it)``."""
    found = curves(spec)
    return [(name, found[name], least, knob) for name, (least, knob) in LEAST.items() if name in found and found[name] < least]
