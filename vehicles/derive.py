"""A whole :class:`~vehicles.spec.Spec` from a car's traced side view and a few choices. No Blender here.

``references/<car>/contours.json`` gives the lines of the side view in the
picture's pixels, and :class:`Choices` what a picture does not say. Everything
else is worked out from those, so the body, windows, doors and cabin agree
with one another by construction.
"""
from __future__ import annotations

import json
import pathlib
import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace

import numpy as np

from vehicles.contours import LINES
from vehicles.era import KINDS, style
from vehicles.modernise import end_profile, modernise
from vehicles.profile import Picture, Point, at
from vehicles.proportion import SLACK, to_length
from vehicles.rooflines import back_window_under, trim_after
from vehicles.spec import Body, Bumper, Cabin, Doors, Grille, Interior, RearDoor, Spec, Tailgate, Trim, Wheels
from vehicles.surface import face

__all__ = ['BODIES', 'Choices', 'Lamp', 'derive', 'lamps', 'load', 'on_end']

#: The kinds of body: a saloon and a coupe have a boot lid, a hatchback and an estate a tailgate.
BODIES = ('saloon', 'coupe', 'hatchback', 'estate')
HERE = pathlib.Path(__file__).resolve().parent.parent


@dataclass
class Choices:
    """What a builder says of a car beyond its trace.

    ``size`` is the type's ``length``, ``wheelbase`` and ``height`` in metres,
    and may give ``width``, the body's. ``paint`` is the colour as seen, such as
    ``'#c8102e'``. ``dear`` is for a car with leather; ``sporting`` for bucket
    seats and a sports wheel. ``power`` is 'petrol' or 'electric'. ``roof`` is the colour of a roof painted apart from the
    body, ``#rrggbb``, or '' for one colour. The kinds of part left at None are the year's (:func:`vehicles.era.style`).
    """

    body: str
    doors: int
    year: int
    paint: str
    size: dict = field(default_factory=dict)
    dear: bool = False
    sporting: bool = False
    headlamps: str | None = None        # 'round', 'rectangular' or 'blade'
    tail_lamps: str | None = None       # 'upright', 'wide' or 'bar'
    bumpers: str | None = None          # 'chrome', 'plastic' or 'body'
    gearbox: str = 'automatic'          # or 'manual'
    power: str = 'petrol'               # or 'electric'
    wheels: str | None = None           # 'bowl', 'dish' or 'aero'
    handles: str | None = None          # 'bar' or 'flush'
    mirrors: str | None = None          # 'round' or 'pod'
    dash: str | None = None             # 'dials' or 'screens'
    roof: str = ''

    def __post_init__(self) -> None:
        for name, value, allowed in (('body', self.body, BODIES), ('doors', self.doors, (2, 4)),
                                     ('gearbox', self.gearbox, ('automatic', 'manual')), ('power', self.power, ('petrol', 'electric')),
                                     *[(name, getattr(self, name), (None, *kinds)) for name, kinds in KINDS.items()]):
            if value not in allowed:
                raise ValueError('%s must be one of %s: %r' % (name, ', '.join(map(str, allowed)), value))
        if self.roof and not re.fullmatch(r'#[0-9a-fA-F]{6}', self.roof):
            raise ValueError("roof must be a colour such as '#101014': %r" % self.roof)


def _linear(colour: str) -> tuple[float, float, float, float]:
    """A ``#rrggbb`` colour as seen, in the linear values a material takes."""
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    red, green, blue = (p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts)
    return red, green, blue, 1.0


def _ascending(points: Sequence[Point]) -> list[Point]:
    """``points`` in order of ``s``, one point to each."""
    out: list[Point] = []
    for s, z in sorted(points):
        if not out or s - out[-1][0] > 0.01:
            out.append((s, z))
    return out


def on_end(body: Body, x: float, z: float, tail: bool = False) -> tuple[float, float]:
    """``(s, z)`` on the nose or the tail at ``x`` from the middle, ``z`` high, or as near under it as the end's face reaches:
    where a lamp asked for there can be mounted."""
    end = body.length if tail else 0.0
    for down in np.arange(0.0, 0.6, 0.01):
        s = face(body, x, z - float(down), tail=tail)
        if s is not None and abs(s - end) < 0.14:
            return s, z - float(down)
    raise ValueError('the %s has no face %.2f m out at or under %.2f m' % ('tail' if tail else 'nose', x, z))


def _one_crown(line: Sequence[Point]) -> list[Point]:
    """``line`` rising to its highest point and falling after it: a trace's wobble along a flat roof taken out."""
    peak = max(range(len(line)), key=lambda i: line[i][1])
    keep = [line[peak]]
    for side in (line[:peak][::-1], line[peak + 1:]):
        level = line[peak][1]
        for i, (s, z) in enumerate(side):
            if z < level - 0.008 or i == len(side) - 1:
                level = min(z, level - 0.002)
                keep.append((s, level))
    return sorted(keep)


def _rising(line: Sequence[Point], start: float) -> list[Point]:
    """``line`` never falling from ``start`` on."""
    out, level = [], start
    for s, z in line:
        level = max(level, z)
        out.append((s, level))
    return out


def _eased(start: Point, end: Point) -> list[Point]:
    """Points on a curve from ``start`` up to ``end``, ``end`` among them, that arrives level: the line runs on without a
    corner."""
    return [(start[0] + (end[0] - start[0]) * f, start[1] + (end[1] - start[1]) * (1.0 - (1.0 - f) ** 2))
            for f in (0.2, 0.4, 0.6, 0.8, 1.0)]


def _bar(points: Sequence[Point]) -> float:
    """The height of a bumper's middle from its trace: down its face, or along its top edge."""
    heights = [z for _s, z in points]
    if max(heights) - min(heights) < 0.06:
        return float(np.mean(heights)) - 0.072
    return 0.5 * (max(heights) + min(heights))


@dataclass
class Lamp:
    """One lamp of a pair: what it is (``name``), the ``end`` it is on, its middle ``(x, s, z)`` on the right of the car, its
    size and the colour of its lens."""

    name: str
    end: str
    x: float
    s: float
    z: float
    width: float
    height: float
    lens: str
    round: bool = False


def _flush(body: Body, x: float, z: float, width: float, height: float, tail: bool) -> float | None:
    """``s`` for a lamp whose whole face lies on the end of ``body``: its proudest corner, so that no paint stands over it.
    None where the end has no room for it."""
    end = body.length if tail else 0.0
    corners = [face(body, x + dx * 0.5 * width, z + dz * 0.5 * height, tail=tail) for dx in (-1, 1) for dz in (-1, 1)]
    if any(s is None or abs(s - end) >= 0.2 for s in corners) or max(corners) - min(corners) > 0.06:
        return None
    return max(corners) if tail else min(corners)


def lamps(spec: Spec, choices: Choices) -> list[Lamp]:
    """The lamps of a derived car, one of each pair: a headlamp with a turn signal outboard of it above the front bumper, and at
    each rear corner a cluster of tail, turn and reversing lamps, clear of a tailgate."""
    half = max(v for _s, v in spec.body.half_width)
    gate = spec.doors.tailgate
    kinds = style(choices)
    high = spec.grille.top_z if spec.grille else at(spec.body.crown, 0.1) - 0.05
    low = spec.bumper.front_z + 0.07
    round_ = kinds.headlamps == 'round'
    wide, tall = (0.14, 0.14) if round_ else (0.16, 0.1)
    mid = max(high - 0.04, low + 0.5 * tall + 0.005)
    front = [Lamp('headlamp', 'nose', 0.64 * half, 0.0, mid, wide, tall, 'lens_clear', round_),
             Lamp('turn.front', 'nose', 0.64 * half + 0.5 * wide + 0.045, 0.0, mid, 0.075, 0.08, 'lens_amber')]
    base = spec.bumper.rear_z + 0.105
    corner = max(0.78 * half, gate.half_width + 0.065 if gate else 0.0)
    if kinds.tail_lamps == 'upright':
        rear = [Lamp('reverse', 'tail', corner, 0.0, base, 0.09, 0.055, 'lens_clear'),
                Lamp('tail', 'tail', corner, 0.0, base + 0.095, 0.09, 0.125, 'lens_red'),
                Lamp('turn.rear', 'tail', corner, 0.0, base + 0.195, 0.09, 0.07, 'lens_amber')]
    else:
        rear = [Lamp('tail', 'tail', corner, 0.0, base + 0.07, 0.09, 0.11, 'lens_red'),
                Lamp('turn.rear', 'tail', corner - 0.1, 0.0, base + 0.07, 0.09, 0.11, 'lens_amber'),
                Lamp('reverse', 'tail', corner - 0.2, 0.0, base + 0.07, 0.09, 0.11, 'lens_clear')]
    # blade headlamps and a light bar are strips that follow the body (vehicles.blades)
    return ((_cluster(spec, front) if kinds.headlamps != 'blade' else [])
            + (_cluster(spec, rear) if kinds.tail_lamps != 'bar' else []))


def _cluster(spec: Spec, wanted: list[Lamp]) -> list[Lamp]:
    """The lamps of one end placed together: moved down, then inboard, then made shallower as one, until every face lies on the
    body, so that they keep their places beside each other."""
    if not wanted:
        return []
    tail = wanted[0].end == 'tail'
    least = spec.doors.tailgate.half_width if tail and spec.doors.tailgate else 0.0
    middle = float(np.mean([lamp.z for lamp in wanted]))
    floor = (spec.bumper.rear_z if tail else spec.bumper.front_z) + 0.07       # the bumper's top edge
    for share in (1.0, 0.85, 0.7):
        for inboard in (0.0, 0.02, 0.04, 0.07, 0.1):
            for down in np.arange(0.0, 0.2, 0.01):
                placed = []
                for lamp in wanted:
                    x, z = lamp.x - inboard, middle + (lamp.z - middle) * share - float(down)
                    s = _flush(spec.body, x, z, lamp.width, lamp.height * share, tail)
                    if s is None or x - 0.5 * lamp.width < least or z - 0.5 * lamp.height * share < floor:
                        break
                    placed.append(replace(lamp, x=x, z=z, s=s, height=lamp.height * share))
                else:
                    return placed
    raise ValueError('no room on the %s for the lamps %s' % (wanted[0].end, [lamp.name for lamp in wanted]))


def _interior(c: Choices, choices: dict) -> Interior:
    if c.year < 1960:
        wheel, headrests, upholstery, seat = 'classic', False, 'leather' if c.dear else 'cloth', 'bench'
    elif c.year < 1970:
        wheel = 'sport' if c.sporting else 'classic' if c.year < 1967 else 'padded'
        headrests, upholstery = c.sporting, 'leather' if c.dear else 'vinyl'
        seat = 'bucket' if c.sporting else 'bench'
    else:
        wheel, headrests = 'sport' if c.sporting else 'padded', True
        upholstery, seat = 'leather' if c.dear else 'cloth', 'bucket'
    return Interior(seat_style=seat, upholstery=upholstery, headrests=headrests, wheel_style=wheel,
                    shifter='floor' if c.gearbox == 'manual' or c.sporting else 'column', pedals=3 if c.gearbox == 'manual' else 2,
                    **choices)


def derive(name: str, trace: dict, choices: Choices) -> Spec:
    """The car ``name`` drawn from ``trace``, the contents of its ``contours.json``, and ``choices``."""
    missing = [line for line in LINES if line not in trace['lines'] and line not in ('deck', 'fender line')]
    if missing:
        raise ValueError('trace these lines too: %s' % ', '.join(missing))
    picture = Picture(trace['mpp'], trace['nose_px'], trace['ground_py'])
    lines = {key: [picture.point(px, py) for px, py in points] for key, points in trace['lines'].items()}
    kinds = style(choices)
    integral = kinds.bumpers == 'body'
    # separate bumpers stand proud of the body: its nose and tail are that far inside the trace's two ends
    reach = 0.0 if integral else 0.1
    offset = min(s for s, _z in lines['front bumper'] + lines['nose']) + reach
    lines = {key: [(s - offset, z) for s, z in points] for key, points in lines.items()}
    length = max(s for s, _z in lines['rear bumper'] + lines['tail']) - reach
    # a picture short of its type's length is made up in the overhangs, outside the wheel openings
    target = choices.size.get('length')
    stretch = to_length(min(s for s, _z in lines['front arch']), max(s for s, _z in lines['rear arch']), length,
                        target - 2 * reach if target else None, SLACK)
    knots: tuple = ()
    if stretch is not None:
        lines = {key: [(stretch(s), z) for s, z in points] for key, points in lines.items()}
        knots = tuple((s + offset, stretch(s) + offset - stretch.shift) for s, _to in stretch.knots)
        offset, length = offset - stretch.shift, stretch(length)
    width = choices.size.get('width') or min(1.94, 1.06 + 0.17 * length)
    half = 0.5 * width
    lid = choices.body in ('saloon', 'coupe')

    # -- wheels: each arch's crown is over its axle, two wheel radii up --
    crowns = {end: max(lines[end + ' arch'], key=lambda p: p[1]) for end in ('front', 'rear')}
    crown_z = float(np.mean([z for _s, z in crowns.values()]))
    modern = choices.year >= 1995             # wide low-profile tyres on big rims, flush with the body and close in their arches
    radius = float(np.clip(0.5 * crown_z - 0.02, 0.26, 0.41) if modern else np.clip(0.5 * crown_z + 0.005, 0.26, 0.40))
    front_s, rear_s = crowns['front'][0], crowns['rear'][0]
    wheels = Wheels(front_s=front_s, rear_s=rear_s, axle_z=radius - 0.005, radius=radius,
                    track=half - (0.135 if modern else 0.16), width=0.235 if modern else 0.2,
                    rim=0.76 if kinds.wheels == 'aero' else 0.7 if modern else 0.56,
                    front_arch=_ascending(lines['front arch']), rear_arch=_ascending(lines['rear arch']),
                    whitewall=(0.66, 0.8) if choices.year < 1970 else None, hubcap=kinds.wheels)

    # -- the lines of the glass --
    belt = float(np.median([z for _s, z in lines['belt']]))
    roof = _one_crown(_ascending(lines['roof']))
    screen = sorted(lines['windshield'], key=lambda p: p[1])
    back = sorted(lines['backlight'], key=lambda p: p[1])
    windshield, backlight = (screen[0], screen[-1]), (back[0], back[-1])
    deck = _ascending(lines.get('deck') or [])
    slope = not lid and bool(deck) and max(z for _s, z in deck) > belt + 0.15
    if slope:                           # a hatch's glass runs down the tail itself, from the roof's end to the belt
        high_end = max(deck, key=lambda p: p[1])
        down = sorted(deck, key=lambda p: p[1])             # s by height, to find where the tail's line meets the belt
        foot_z = belt - 0.045                               # under the belt, so the body closes over its foot
        foot_s = float(np.interp(foot_z, [z for _s, z in down], [s for s, _z in down]))
        backlight = ((min(foot_s, length - 0.03), foot_z), high_end)
    # the traced roof is the car's outline: where it runs on over the back window, the glass lies under it
    under_roof = back_window_under(roof, backlight) if lid else None
    backlight = under_roof or backlight
    (foot_back, header_back) = backlight
    if under_roof:
        roof = trim_after(roof, header_back[0])

    def inside(s: float, z: float) -> tuple[float, float]:
        """A traced window point kept clear of the roof above it and the back window behind it."""
        if s >= roof[0][0]:
            z = min(z, at(roof, s) - 0.085)
        behind = foot_back[0] + (header_back[0] - foot_back[0]) * (z - foot_back[1]) / (header_back[1] - foot_back[1])
        return min(s, behind - 0.065), z

    window = [inside(s, min(z, windshield[1][1] - 0.035)) for s, z in lines['side window']]
    window_top = max(z for _s, z in window)
    low = [p for p in window if p[1] < belt + 0.08]
    front_foot_s = min(s for s, _z in low or window)
    front_top_s = min(s for s, z in window if z > window_top - 0.05)
    top_s = max(front_top_s + 0.04, windshield[1][0] + 0.03)
    a_pillar = ((front_foot_s - 0.075, belt), (top_s, min(window_top + 0.025, windshield[1][1] - 0.012)))
    end_top_s = max(s for s, z in window if z > window_top - 0.05)
    eave_end = min(end_top_s + 0.1, header_back[0] - 0.02)
    eave = [a_pillar[1], *[(s, at(roof, s) - 0.06) for s in np.linspace(a_pillar[1][0] + 0.15, eave_end, 4)]]

    # -- doors: the front one from the A pillar, a rear one as far as the wheel --
    door_front = a_pillar[0][0]
    arch_front = min(s for s, _z in lines['rear arch'])
    sill = float(np.median([z for _s, z in lines['sill']]))
    second = None
    if choices.doors == 4:
        door_rear = door_front + 0.52 * (arch_front + 0.05 - door_front)
    else:
        door_rear = min(door_front + 1.2, arch_front - 0.05)
    door_top, door_bottom = window_top + 0.045, sill + 0.11
    handle_z = belt - 0.11

    def handle(end: float) -> list[Point]:
        return [(end - 0.24, handle_z), (end - 0.15, handle_z), (end - 0.06, handle_z)]

    pillars = ()
    if choices.doors == 4:
        outline = [(door_rear + 0.005, door_top), (arch_front + 0.04, door_top), (arch_front + 0.17, belt),
                   (arch_front + 0.21, belt - 0.13), (arch_front + 0.19, belt - 0.27), (arch_front + 0.08, belt - 0.37),
                   (arch_front - 0.03, door_bottom + 0.14), (arch_front - 0.06, door_bottom), (door_rear + 0.005, door_bottom)]
        second = RearDoor(outline=outline, hinge_s=door_rear + 0.03, handle=handle(arch_front + 0.1))
        pillars += (((door_rear - 0.04, door_rear + 0.06), (door_rear - 0.04, door_rear + 0.06)),)
    if choices.doors == 2 and end_top_s > door_rear + 0.25:
        pillars += (((door_rear - 0.03, door_rear + 0.06), (door_rear - 0.03, door_rear + 0.06)),)
    elif choices.doors == 4 and end_top_s > arch_front + 0.45:
        pillars += (((arch_front + 0.09, arch_front + 0.23), (arch_front - 0.09, arch_front + 0.05)),)

    cabin = Cabin(
        roof_line=roof, windshield=windshield, a_pillar=a_pillar, eave=_ascending(eave), side_window=window,
        backlight=backlight, back_corner=backlight[0][0] - 0.04, foot_z=belt,
        belt_half_width=((a_pillar[0][0], 0.805 * half), (a_pillar[0][0] + 0.7, 0.815 * half),
                         (backlight[0][0] - 0.35, 0.81 * half), (backlight[0][0], 0.79 * half)),
        eave_half_width=((a_pillar[1][0], 0.715 * half), (a_pillar[1][0] + 0.7, 0.735 * half), (eave_end, 0.70 * half)),
        pillars=pillars, vent_s=None, roof='paint')

    # -- bumpers, then the body between them --
    bumper_z = {end: _bar(lines[end + ' bumper']) for end in ('front', 'rear')}
    nose_height = at(_ascending([p for p in lines['hood'] if p[0] > 0.0]), 0.1)
    bumper_z['front'] = min(bumper_z['front'], nose_height - 0.2)
    ends = (max(0.18, max(s for s, _z in lines['front bumper'])), min(length - 0.18, min(s for s, _z in lines['rear bumper'])))
    bumper = Bumper(front_z=bumper_z['front'], rear_z=bumper_z['rear'], wrap=ends, bow=0.02, standoff=0.03,
                    swell=0.0, corner_radius=0.05, overriders=(), brackets=(-0.6, -0.2, 0.2, 0.6), integral=integral,
                    material='chrome' if kinds.bumpers == 'chrome' else 'plastic',
                    section=((0.0, -0.075), (0.05, -0.072), (0.062, -0.05), (0.062, 0.05), (0.05, 0.072), (0.0, 0.075),
                             (-0.015, 0.04), (-0.015, -0.04)))

    foot_s = windshield[0][0]
    hood = _ascending([p for p in lines['hood'] if p[0] > 0.0])
    under = belt - 0.02                 # the body's top under the glass
    nose_top = at(hood, 0.1)
    tail_top = float(max(z for _s, z in lines['tail']))
    behind = [(s, min(z, backlight[0][1] - 0.012)) for s, z in deck if not under_roof or s > backlight[0][0]] if lid else []
    behind = behind or [(length - 0.02, min(tail_top, under))]
    if under_roof:      # the short lid behind the glass stands crowned between its wings
        behind = [(length - 0.4, backlight[0][1]), (length - 0.02, min(tail_top, under))]
    # comes down through the body's top at a clear angle
    glass = [(backlight[0][0] - 0.02, under)] if slope else []                  # flat up to the hatch's wall, which
    crown = _ascending([(0.0, nose_top - 0.02), *hood, (foot_s + 0.15, under), (backlight[0][0] - 0.1, under), *glass, *behind,
                        (length, behind[-1][1] - 0.02)])
    # the crest of the fenders: the traced line ahead of the doors, then just under the belt to the tail
    # a line traced well under the belt is a rib pressed in the side, not the top of the fender
    line = lines.get('fender line') or []
    crease = bool(line) and float(np.median([z for _s, z in line])) < belt - 0.1 and max(s for s, _z in line) > door_front + 0.5
    over_hood = crease or not line or max(s for s, _z in line) <= door_front + 0.5 and min(z for _s, z in line) < belt - 0.2
    traced = [(s, min(z, under)) for s, z in ([(s, z - 0.045) for s, z in hood] if over_hood else line)
              if 0.0 < s < door_front - 0.2]
    if over_hood:       # a wing read off the hood rises from the nose to the glass: a dip in the trace kinks or starves it
        traced = _rising([p for p in traced if p[0] < door_front - 0.5], nose_top - 0.06)
        traced += _eased(traced[-1] if traced else (0.0, nose_top - 0.06), (door_front, under))
    rear_wing = [(length, min(tail_top, under) - 0.045)]
    if under_roof:      # the wings fall away from the glass's foot, so that the short lid stands crowned between them
        rear_wing = [(length - 0.4, under - 0.048), (length, min(tail_top, under) - 0.07)]
    crest = _ascending([(0.0, nose_top - 0.06), *traced, *([] if over_hood else [(door_front, under)]),
                        (backlight[0][0] - 0.2, under), *rear_wing])
    half_width = ((0.0, half - 0.055), (0.12, half - 0.015), (0.3 * length, half), (0.72 * length, half), (length - 0.3, half - 0.01),
                  (length, half - 0.035))
    # how far the tail leans in as it rises, read off the traced tail and the foot of a hatch's glass
    leans = [*lines['tail'], *([min(deck, key=lambda p: p[1])] if slope else [])]
    tail_rake = tuple((z, float(np.clip(length - s, 0.0, 0.16))) for z, s in sorted({round(z, 2): s for s, z in leans}.items()))
    bottom = _ascending([(0.0, min(bumper_z['front'] - 0.14, nose_top - 0.45)), (front_s - radius - 0.1, sill - 0.035),
                         (rear_s + radius + 0.1, sill - 0.035), (length - 0.25, sill - 0.01),
                         (length, max(sill + 0.04, bumper_z['rear'] - 0.1))])
    # a short overhang has the sill rising while the nose is still low: it stays far enough under the side for one to stand
    bottom = [(s, min(z, at(crest, s) - 0.085 - 0.32) if s < front_s else z) for s, z in bottom]
    nose_rake: tuple = ()
    if integral:                # the ends run down to the foot of their traced outlines, and follow them
        low_nose = lines['nose']
        low_tail = [*lines['tail'], *lines['rear bumper']]
        bottom = [(0.0, max(min(z for _s, z in low_nose), 0.2)), *bottom[1:-1], (length, max(min(z for _s, z in low_tail), 0.24))]
        nose_rake, tail_rake = end_profile(low_nose, 0.0), end_profile(low_tail, length)
    body = Body(
        length=length, crown=crown, fender=crest,
        fender_x=((0.0, 0.9), (0.5 * length, 0.91), (length, 0.9)),
        hood=((0.0, 0.74), (foot_s, 0.82), (length, 0.84)),
        shelf_drop=((0.0, 0.004), (length, 0.004)),
        shoulder=_ascending([(s, z - 0.085) for s, z in crest]),
        bottom=bottom, nose_rake=nose_rake,
        half_width=half_width,
        sweep=((0.7 * length, sill), (length, belt - 0.3)),
        hood_shut=(0.06, foot_s - 0.02),
        trunk_shut=backlight[0][0] + 0.08 if lid else None,
        panel_line=(0.008, 0.01), fin_crest=(0.0, 0.5, 0.0), cowl=(foot_s - 0.35, foot_s + 1.0, 0.15),
        tumble=(0.45, 0.07, 0.16), shoulder_radius=0.05, end_round=(0.08, 0.085 if integral else 0.07), tail_rake=tail_rake,
        rake_length=0.3,
        plan_round=(0.14, 0.15), end_bow=(0.042, 0.033))

    tailgate = None
    if not lid:
        sill_z = bumper_z['rear'] + 0.08
        tailgate = Tailgate(sill_z=sill_z, half_width=0.64 * half, handle_z=sill_z + 0.1)   # the corners are the tail lamps'
    doors = Doors(front=door_front, front_foot=door_front - 0.03, rear=door_rear, bottom_z=door_bottom, top_z=door_top,
                  hinge_s=door_front - 0.03, hinge_z=0.7, handle=handle(door_rear), mirror_s=door_front + 0.18, corner=0.04,
                  second=second, tailgate=tailgate)

    arch_end = max(s for s, _z in lines['front arch'])
    dash_s = max(door_front + 0.14, arch_end + 0.45)          # far enough back that the feet clear the wheelhouses
    front_seat = dash_s + 0.62
    seats = [front_seat]
    if front_seat + 0.7 < rear_s - 0.15:                      # a rear row, ahead of the wheels and the load area
        seats.append(min(front_seat + 0.82, rear_s - 0.22))
    roof_z = max(z for _s, z in roof)
    floor = sill + float(np.clip(roof_z - 1.35, 0.03, 0.1))
    seat_height = float(np.clip(roof_z - floor - 1.0, 0.12, 0.18))      # a low roof takes a low seat
    dash_z = min(belt - 0.055, windshield[0][1] - 0.1)                 # the pad on top ends under the glass
    floor = max(sill, min(floor, dash_z - 0.6))
    inside = _interior(choices, dict(
        span=(dash_s - 0.42, length - 0.14 if tailgate else backlight[0][0] + 0.02), cut_top=belt - 0.012,
        half_width=half - 0.125, seats=tuple(seats), dash_s=dash_s, dash_z=dash_z, wheel_s=front_seat - 0.21,
        wheel_z=dash_z - 0.05, floor_z=floor, seat_height=seat_height,
        eye_height=float(np.clip(roof_z - floor - seat_height - 0.08 - 0.2, 0.6, 0.76)), wheel_radius=0.19,
        gauges=((0.0, 0.07, 'speed'), (-0.13, 0.042, 'fuel'), (0.13, 0.042, 'temperature'))))

    grille_top = min(bumper_z['front'] + 0.29, nose_top - 0.05)
    grille_foot = min(bumper_z['front'] + 0.11, grille_top - 0.05)
    if choices.roof:
        cabin = replace(cabin, roof='roof')
    colours = {'paint': _linear(choices.paint), **({'roof': _linear(choices.roof)} if choices.roof else {})}
    spec = Spec(
        name=name, prefix=name.rstrip('0123456789'), body=body, wheels=wheels, cabin=cabin, doors=doors, interior=inside,
        bumper=bumper,
        grille=Grille(half_width=0.5 * half, foot_z=grille_foot, top_z=grille_top, end_z=grille_top, round=14.0, proud=0.02,
                      uprights=21, bars=tuple((v, 0.005) for v in (-0.5, 0.0, 0.5)), recess=0.04),
        trim=Trim(plate_z=bumper_z['rear'] + 0.16 if tailgate else None, exhaust_x=(0.3 * half,)),
        swages=(_ascending([p for p in line if 0.1 < p[0] < length - 0.1]),) if crease else (),
        belt_z=belt, trace_offset=offset, trace_stretch=knots, colours=colours)
    return modernise(spec, kinds, choices.year)


def load(name: str, choices: Choices) -> Spec:
    """The car ``name`` drawn from its ``references/<name>/contours.json``."""
    return derive(name, json.loads((HERE / 'references' / name / 'contours.json').read_text()), choices)
