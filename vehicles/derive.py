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
from vehicles.era import FLUSH, KINDS, MODERN, SMOOTH, style
from vehicles.headroom import ADULT_EYE, seat_for_heads
from vehicles.modernise import end_profile, modernise
from vehicles.profile import Picture, Point, at
from vehicles.spec import (
    Body,
    Bumper,
    Cabin,
    Cladding,
    Doors,
    Grille,
    HoodForm,
    Interior,
    Rack,
    RearDoor,
    Spec,
    Tailgate,
    Trim,
    Wheels,
)
from vehicles.surface import face

__all__ = ['BODIES', 'Choices', 'Lamp', 'derive', 'lamps', 'load', 'on_end']

#: The kinds of body: a saloon and a coupe have a boot lid; a hatchback, an estate and a utility (a sport utility) a tailgate.
BODIES = ('saloon', 'coupe', 'hatchback', 'estate', 'utility')
#: How far back from the windshield's header the roof curves down to meet it, m.
BROW = 0.14
#: The colours of a modern car's cabin, as seen.
CABIN_COLOURS = {'seat': '#686a6e', 'interior': '#3d4044', 'headliner': '#b4b2aa', 'carpet': '#2c2d30'}
HERE = pathlib.Path(__file__).resolve().parent.parent
#: How far under a boot lid's traced line the fenders beside it run, metres.
LID_DROP = 0.065
#: The least a front seat cushion's base stands above the floor, metres.
#: The shortest crease worth pressing along a side, in metres.
SWAGE = 0.4
#: How far under the top of the wing a crease in the side has to lie, in metres.
SWAGE_UNDER = 0.015
LOWEST_SEAT = 0.07


@dataclass
class Choices:
    """What a builder says of a car beyond its trace.

    ``size`` is the type's ``length``, ``wheelbase`` and ``height`` in metres,
    and may give ``width``, the body's. ``paint`` is the colour as seen, such as
    ``'#c8102e'``. ``dear`` is for a car with leather; ``sporting`` for bucket
    seats and a sports wheel. ``power`` is 'petrol' or 'electric'. ``roof`` is the colour of a roof painted apart from the
    body, ``#rrggbb``, or '' for one colour.

    The rest is chosen by the year, the body and the power where left at None: the kinds of part
    (:func:`vehicles.era.style`); ``cladding`` round the wheels and along the sides and ``rails`` on the roof, which a utility
    has; ``wheels``, a kind of :attr:`vehicles.spec.Wheels.hubcap`; and ``trim``, the colour of a modern car's bumpers,
    cladding and rails.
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
    whitewalls: bool | None = None      # by the year when None
    gearbox: str = 'automatic'          # or 'manual'
    hood: str | None = None             # 'creased', 'ridged', 'flat' or 'curved'; by the year and body when None
    cladding: bool | None = None
    rails: bool | None = None
    wheels: str | None = None           # 'bowl', 'dish', 'wire', 'alloy' or 'aero'
    trim: str | None = None             # '#rrggbb'
    power: str = 'petrol'               # or 'electric'
    handles: str | None = None          # 'bar' or 'flush'
    mirrors: str | None = None          # 'round', 'box' or 'pod'
    dash: str | None = None             # 'dials' or 'screens'
    roof: str = ''

    def __post_init__(self) -> None:
        for name, value, allowed in (('body', self.body, BODIES), ('doors', self.doors, (2, 4)),
                                     ('gearbox', self.gearbox, ('automatic', 'manual')), ('power', self.power, ('petrol', 'electric')),
                                     ('hood', self.hood, (None, 'creased', 'ridged', 'curved')),
                                     *[(name, getattr(self, name), (None, *kinds)) for name, kinds in KINDS.items()]):
            if value not in allowed:
                raise ValueError('%s must be one of %s: %r' % (name, ', '.join(map(str, allowed)), value))
        if self.roof and not re.fullmatch(r'#[0-9a-fA-F]{6}', self.roof):
            raise ValueError("roof must be a colour such as '#101014': %r" % self.roof)

    @property
    def modern(self) -> bool:
        return self.year >= MODERN

    @property
    def clad(self) -> bool:
        return self.cladding if self.cladding is not None else self.body == 'utility'

    @property
    def railed(self) -> bool:
        return self.rails if self.rails is not None else self.body == 'utility'

    @property
    def hubcap(self) -> str:
        if self.wheels is not None:
            return self.wheels
        if self.power == 'electric' and self.year >= FLUSH:
            return 'aero'
        if self.body == 'utility' and self.year >= 1980:
            return 'alloy'
        return 'bowl' if self.year < 1975 else 'dish'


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


def _to_height(foot: Point, header: Point, z: float) -> Point:
    """The point at height ``z`` on the line of the glass from ``foot`` through ``header``."""
    return foot[0] + (header[0] - foot[0]) * (z - foot[1]) / (header[1] - foot[1]), z


def _side_crease(line: Sequence[Point], crest: Sequence[Point], length: float) -> list[Point]:
    """The crease traced along the side as ``line``, clear of each end and where it lies below the wing's ``crest``: empty
    where that leaves less than ``SWAGE`` metres of it."""
    out = _ascending([(s, z) for s, z in line if 0.1 < s < length - 0.1 and z <= at(crest, s) - SWAGE_UNDER])
    return out if len(out) > 1 and out[-1][0] - out[0][0] >= SWAGE else []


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


def _bent_over(line: Sequence[Point]) -> list[Point]:
    """``line`` raised wherever it would turn back up, so that along ``s`` its slope only ever falls: the upper side of the
    hull of its points. A hood bends over towards the windshield and has no hollow on the way."""
    out: list[Point] = []
    for s, z in line:
        while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (z - out[-2][1]) - (out[-1][1] - out[-2][1]) * (s - out[-2][0])) >= 0:
            out.pop()
        out.append((s, z))
    return out


def _wing_beside(hood: Sequence[Point], end: float, under: float, nose_top: float) -> list[Point]:
    """The top of the wing from the nose back to ``end`` for a car whose wing is read off its ``hood``: 90 mm under the
    hood's line at the nose, closing evenly to nothing at the doors, so that it bends where the hood bends and nowhere else. It
    never falls: a dip in the trace would kink or starve it."""
    line = _ascending(_bent_over([*(p for p in hood if p[0] < end - 0.2), (end, under)]))
    level, out = nose_top - 0.06, []
    for s in np.linspace(0.04, end, 14):
        deep = 0.09 * (1 - s / end)                  # evenly, or the wing line turns where the hood does not
        level = max(level, min(at(line, s) - deep, under))
        out.append((float(s), float(level)))
    return out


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


def _bar_top(bumper: Bumper) -> float:
    """How far above its middle a bumper's section reaches."""
    return max(z for _x, z in bumper.section)


def _section(half: float) -> tuple[Point, ...]:
    """A bumper's section ``half`` high either side of its middle: a flat face with rounded edges."""
    return ((0.0, -half), (0.05, 0.004 - half), (0.062, 0.025 - half), (0.062, half - 0.025), (0.05, half - 0.004), (0.0, half),
            (-0.015, 0.5 * half), (-0.015, -0.5 * half))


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
    foot = spec.grille.foot_z if spec.grille else high - 0.14
    low = spec.bumper.front_z + _bar_top(spec.bumper) - 0.005
    round_ = kinds.headlamps == 'round'
    wide, tall = (0.14, 0.14) if round_ else (0.21, 0.14) if choices.modern else (0.16, 0.1)
    turn_width, turn_tall = (0.085, tall) if choices.modern else (0.075, 0.08)
    # a modern car's lamps stand level with its grille; an older car's hang from the grille's top
    mid = 0.5 * (foot + high) if choices.modern else high - 0.04
    mid = max(mid, low + 0.5 * tall + 0.005)
    front = [Lamp('headlamp', 'nose', 0.64 * half, 0.0, mid, wide, tall, 'lens_clear', round_),
             Lamp('turn.front', 'nose', 0.64 * half + 0.5 * wide + 0.5 * turn_width + 0.008, 0.0, mid, turn_width, turn_tall,
                  'lens_amber')]
    base = spec.bumper.rear_z + _bar_top(spec.bumper) + 0.03
    corner = max(0.78 * half, gate.half_width + 0.065 if gate else 0.0)
    if choices.modern and gate and kinds.tail_lamps == 'upright':
        # a tall cluster at each corner, from the bumper to under the belt
        whole = spec.belt_z - 0.1 - (base - 0.03)        # under the roll at the top of the tail
        rear, foot = [], base - 0.03
        for name, share, lens in (('reverse', 0.22, 'lens_clear'), ('turn.rear', 0.2, 'lens_amber'), ('tail', 0.58, 'lens_red')):
            rear.append(Lamp(name, 'tail', corner, 0.0, foot + 0.5 * share * whole, 0.11, share * whole, lens))
            foot += share * whole
    elif kinds.tail_lamps == 'upright':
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
    floor = (spec.bumper.rear_z if tail else spec.bumper.front_z) + _bar_top(spec.bumper) - 0.005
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
    dash = 'interior' if c.modern else 'paint'
    if c.year < 1960:
        wheel, headrests, upholstery, seat = 'classic', False, 'leather' if c.dear else 'cloth', 'bench'
    elif c.year < 1970:
        wheel = 'sport' if c.sporting else 'classic' if c.year < 1967 else 'padded'
        headrests, upholstery = c.sporting, 'leather' if c.dear else 'vinyl'
        seat = 'bucket' if c.sporting else 'bench'
    else:
        wheel, headrests = 'sport' if c.sporting else 'padded', True
        upholstery, seat = 'leather' if c.dear else 'cloth', 'bucket'
    return Interior(dash=dash, seat_style=seat, upholstery=upholstery, headrests=headrests, wheel_style=wheel,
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
    width = choices.size.get('width') or min(1.94, 1.06 + 0.17 * length)
    half = 0.5 * width
    lid = choices.body in ('saloon', 'coupe')

    # -- wheels: each arch's crown is over its axle, two wheel radii up --
    crowns = {end: max(lines[end + ' arch'], key=lambda p: p[1]) for end in ('front', 'rear')}
    utility = choices.body == 'utility'
    crown_z = float(np.mean([z for _s, z in crowns.values()]))
    low_profile = choices.year >= SMOOTH and not utility       # wide tyres on big rims, flush with the body and close in the arches
    # a utility's tyres stand well below its arches; another car's half fill the height of them, a later one's nearly all of it
    radius = float(np.clip(0.44 * crown_z if utility else 0.5 * crown_z - 0.02 if low_profile else 0.5 * crown_z + 0.005,
                           0.26, 0.41 if low_profile else 0.40))
    tyre = 0.245 if utility else 0.235 if low_profile else 0.2
    front_s, rear_s = crowns['front'][0], crowns['rear'][0]
    # a utility's tyres come out to its flanks
    track = half - (0.01 + 0.5 * tyre if utility else 0.135 if low_profile else 0.16)
    whitewalls = choices.year < 1970 and not utility if choices.whitewalls is None else choices.whitewalls
    wheels = Wheels(front_s=front_s, rear_s=rear_s, axle_z=radius - 0.005, radius=radius, track=track, width=tyre,
                    rim=0.76 if choices.hubcap == 'aero' else 0.7 if low_profile else 0.56,
                    front_arch=_ascending(lines['front arch']), rear_arch=_ascending(lines['rear arch']),
                    whitewall=(0.66, 0.8) if whitewalls else None, hubcap=choices.hubcap)

    # -- the lines of the glass --
    belt = float(np.median([z for _s, z in lines['belt']]))
    roof = _one_crown(_ascending(lines['roof']))
    screen = sorted(lines['windshield'], key=lambda p: p[1])
    back = sorted(lines['backlight'], key=lambda p: p[1])
    windshield, backlight = (screen[0], screen[-1]), (back[0], back[-1])
    brow = at(roof, windshield[1][0] + BROW) - 0.04             # the roof turns down to meet the header from above it
    if windshield[1][1] > brow:
        windshield = (windshield[0], _to_height(*windshield, brow))
    # the glass stands on the hood, however far under it the foot was traced
    hood = _ascending([p for p in lines['hood'] if p[0] > 0.0])
    over = at(_ascending([*hood, (windshield[0][0] + 0.15, belt - 0.02)]), windshield[0][0])
    if windshield[0][1] < over:
        windshield = (_to_height(*windshield, over), windshield[1])
    deck = _ascending(lines.get('deck') or [])
    upper = deck or lines['tail']        # an estate has no deck to trace: its back window stands on the line of its tail
    slope = not lid and max(z for _s, z in upper) > belt + 0.15
    if slope:                           # a hatch's glass runs down the tail itself, from the roof's end to the belt
        high_end = max(upper, key=lambda p: p[1])
        down = sorted(upper, key=lambda p: p[1])            # s by height, to find where the tail's line meets the belt
        # under the belt, so the body closes over its foot; a utility's glass stops at its body's top, on the tailgate
        foot_z = belt - (0.025 if utility else 0.045)
        foot_s = float(np.interp(foot_z, [z for _s, z in down], [s for s, _z in down]))
        foot = (min(foot_s, length - 0.03), foot_z)
        edge = at(roof, high_end[0]) - 0.045                # a header under the roof's side edge lifts the sides over the middle
        backlight = (foot, _to_height(foot, high_end, edge) if high_end[1] < edge else high_end)
    elif not lid:                       # an upright tailgate's glass stands on the tail, wherever it was traced
        tail = sorted(lines['tail'], key=lambda p: p[1])
        foot_z = belt - (0.025 if utility else 0.045)
        foot_s = min(float(np.interp(belt, [z for _s, z in tail], [s for s, _z in tail])), length - 0.03)
        (old_s, _z), (head_s, head_z) = backlight
        shift = max(0.0, foot_s - old_s - 0.03)
        backlight = ((old_s if shift == 0.0 else foot_s, foot_z), (min(head_s + shift, foot_s - 0.02), head_z))
    (foot_back, header_back) = backlight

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
    # the glass wraps back to the pillar, so the pillar's foot is behind the middle of the glass's
    a_pillar = ((max(front_foot_s - 0.075, windshield[0][0] + 0.02), belt), (top_s, min(window_top + 0.025, windshield[1][1] - 0.012)))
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

    wider = (1.02, 1.07) if utility else (1.0, 1.0)          # a utility's sides stand more upright, to a broader roof
    cabin = Cabin(
        roof_line=roof, windshield=windshield, a_pillar=a_pillar, eave=_ascending(eave), side_window=window,
        backlight=backlight, back_corner=backlight[0][0] - 0.04, foot_z=belt,
        belt_half_width=((a_pillar[0][0], 0.805 * wider[0] * half), (a_pillar[0][0] + 0.7, 0.815 * wider[0] * half),
                         (backlight[0][0] - 0.35, 0.81 * wider[0] * half), (backlight[0][0], 0.79 * wider[0] * half)),
        eave_half_width=((a_pillar[1][0], 0.715 * wider[1] * half), (a_pillar[1][0] + 0.7, 0.735 * wider[1] * half),
                         (eave_end, 0.70 * wider[1] * half)),
        pillars=pillars, vent_s=None, roof='paint', brow=BROW)

    # -- bumpers, then the body between them --
    bumper_z = {end: _bar(lines[end + ' bumper']) for end in ('front', 'rear')}
    nose_height = at(_ascending([p for p in lines['hood'] if p[0] > 0.0]), 0.1)
    bumper_z['front'] = min(bumper_z['front'], nose_height - 0.2)
    material = kinds.bumpers
    integral = material == 'body'
    if choices.clad:            # the bumpers carry the cladding round each end as far as the wheels
        ends = (min(s for s, _z in wheels.front_arch), max(s for s, _z in wheels.rear_arch))
    else:
        ends = (max(0.18, max(s for s, _z in lines['front bumper'])), min(length - 0.18, min(s for s, _z in lines['rear bumper'])))
    moulded = choices.modern and material == 'plastic'          # a deep moulded bumper, the colour of the car's other trim
    bumper = Bumper(front_z=bumper_z['front'], rear_z=bumper_z['rear'], wrap=ends, bow=0.02, standoff=0.03,
                    swell=0.0, corner_radius=0.05, overriders=(), brackets=(-0.6, -0.2, 0.2, 0.6), integral=integral,
                    material='trim' if moulded else 'chrome' if material == 'chrome' else 'plastic',
                    section=_section((0.11 if utility else 0.095) if moulded else 0.075))

    foot_s = windshield[0][0]
    under = belt - 0.02                 # the body's top under the glass
    nose_top = at(hood, 0.1)
    tail_top = float(max(z for _s, z in lines['tail']))
    behind = [(s, min(z, backlight[0][1] - 0.012)) for s, z in deck] if lid and deck else [(length - 0.02, min(tail_top, under))]
    # comes down through the body's top at a clear angle
    # flat up to the tailgate's wall, which comes down through the body's top at a clear angle
    glass = [] if lid else [(backlight[0][0] - 0.02, min(under, backlight[0][1] + 0.003))]
    lip = nose_top - (0.005 if choices.body == 'hatchback' else 0.02)        # a small hatch's hood runs straight to its nose
    # the trace's wobbles are not hollows in the hood, which runs into the foot of the glass just under it
    top = _bent_over([(0.0, lip), *(p for p in hood if p[0] < foot_s - 0.05), (foot_s, windshield[0][1] - 0.01)])
    crown = _ascending([*top, (foot_s + 0.15, under), (backlight[0][0] - 0.1, under), *glass, *behind,
                        (length, behind[-1][1] - 0.02)])
    # the crest of the fenders: the traced line ahead of the doors, then just under the belt to the tail
    # a line traced well under the belt is a rib pressed in the side, not the top of the fender
    line = lines.get('fender line') or []
    crease = bool(line) and float(np.median([z for _s, z in line])) < belt - 0.1
    over_hood = crease or not line
    if over_hood:
        traced = _wing_beside(hood, door_front, under, nose_top)
    else:
        traced = [(s, min(z, under)) for s, z in line if 0.0 < s < door_front - 0.2]
    # the fenders run under a boot lid's own line, so that the lid is crowned between them
    beside = [(s, min(z - LID_DROP, under)) for s, z in deck if backlight[0][0] + 0.1 < s < length - 0.15] if lid else []
    wing = ([(0.0, nose_top - 0.06), *traced] if over_hood else
            _bent_over([(0.0, nose_top - 0.06), *[p for p in traced if p[0] > 0.0], (door_front, under)]))
    crest = _ascending([*wing,
                        (backlight[0][0] - 0.2, under), *beside, (length, min(tail_top, under) - 0.045)])
    half_width = ((0.0, half - 0.055), (0.12, half - 0.015), (0.3 * length, half), (0.72 * length, half), (length - 0.3, half - 0.01),
                  (length, half - 0.035))
    # how far the tail leans in as it rises, read off the traced tail and the foot of a hatch's glass
    leans = [*lines['tail'], *([min(deck, key=lambda p: p[1])] if slope and deck else [])]
    tail_rake = tuple((z, float(np.clip(length - s, 0.0, 0.16))) for z, s in sorted({round(z, 2): s for s, z in leans}.items()))
    shoulder = _ascending([(s, z - 0.085) for s, z in crest])
    # low enough at the nose that the sides stand above it, however low the trace brings the front of the hood
    nose_bottom = min(bumper_z['front'] - 0.14, nose_top - 0.51, at(shoulder, 0.05) - 0.32)
    front_foot = front_s - radius - 0.1
    front_foot_z = min(sill - 0.035, at(shoulder, front_foot) - 0.32)
    # a chin no steeper than 1 in 2 back from the nose, or the underside of a low nose faces back into the car
    nose_bottom = max(nose_bottom, front_foot_z - 0.5 * front_foot)
    angular = 'flat' if choices.body == 'hatchback' else 'creased'      # a small hatch is flat panels and light folds
    hood_style = choices.hood or (angular if 1955 <= choices.year < 2010 else 'curved')
    curved = hood_style == 'curved'
    form = (HoodForm(flat=0.35, crease=0.72, crease_nose=0.55, fender_edge=0.0, fade=0.45) if curved else
            HoodForm(flat=0.25, crease=0.82, crease_nose=0.76, drop=0.0, ridge=0.5, step=0.03, fender_edge=0.9))
    if hood_style == 'flat':
        form = HoodForm(flat=0.1, crease=0.84, crease_nose=0.82, drop=0.007, fender_edge=0.7)
    if hood_style == 'ridged':
        form = HoodForm(ridge=0.42, crease_nose=0.7)
    bottom = _ascending([(0.0, nose_bottom), (front_foot, front_foot_z), (rear_s + radius + 0.1, sill - 0.035),
                         (length - 0.25, sill - 0.01), (length, max(sill + 0.04, bumper_z['rear'] - 0.1))])
    boxy = choices.body == 'hatchback' and hood_style == 'flat'
    if boxy:                    # an upright, nearly straight nose with no painted chin under its bumper
        bottom = [(0.0, max(nose_bottom, min(front_foot_z - 0.01, at(shoulder, 0.0) - 0.31))), *bottom[1:]]
    nose_rake: tuple = ()
    if integral:                # the ends run down to the foot of their traced outlines, and follow them
        low_nose = [*lines['nose'], *lines['front bumper']]
        low_tail = [*lines['tail'], *lines['rear bumper']]
        bottom = [(0.0, max(min(z for _s, z in low_nose), 0.2)), *bottom[1:-1], (length, max(min(z for _s, z in low_tail), 0.24))]
        nose_rake, tail_rake = end_profile(low_nose, 0.0), end_profile(low_tail, length)
    body = Body(
        length=length, crown=crown, fender=crest,
        fender_x=((0.0, 0.9), (0.5 * length, 0.93 if utility else 0.91), (length, 0.9)),
        hood=((0.0, 0.74), (foot_s, 0.82), (length, 0.84)),
        shelf_drop=((0.0, 0.004), (length, 0.004)),
        shoulder=shoulder,
        bottom=bottom, nose_rake=nose_rake,
        half_width=half_width,
        sweep=((0.7 * length, sill), (length, belt - 0.3)),
        hood_shut=(0.06, foot_s - 0.02),
        trunk_shut=backlight[0][0] + 0.08 if lid else None,
        panel_line=(0.008, 0.01), fin_crest=(0.0, 0.5, 0.0),
        # the arch is under the glass, so the hood keeps its own shape
        cowl=(foot_s + 0.05, foot_s + 1.0, 0.15),
        tumble=(0.45, 0.07, 0.16), shoulder_radius=0.05, end_round=(0.08 if curved else 0.025, 0.085 if slope or integral else 0.07),
        tail_rake=tail_rake, rake_length=0.3,
        plan_round=(0.14 if curved else 0.13, 0.15), end_bow=(0.042, 0.033), hood_form=form, nose_edge=0.0 if curved else 0.9)

    tailgate = None
    if not lid:
        sill_z = bumper_z['rear'] + _bar_top(bumper) + 0.005
        # the corners are the tail lamps'; a modern gate's handle is up under its window
        tailgate = Tailgate(sill_z=sill_z, half_width=0.64 * half, handle_z=belt - 0.13 if choices.modern else sill_z + 0.1)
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
        eye_height=float(np.clip(roof_z - floor - seat_height - 0.08 - 0.2, ADULT_EYE, 0.76)), wheel_radius=0.19,
        gauges=((0.0, 0.07, 'speed'), (-0.13, 0.042, 'fuel'), (0.13, 0.042, 'temperature'))))

    low_nosed = nose_top < 0.75                 # the grille then fills what there is between the bumper and the hood's lip
    grille_top = min(bumper_z['front'] + _bar_top(bumper) + 0.215, nose_top - (0.012 if low_nosed else 0.05))
    grille_foot = min(bumper_z['front'] + _bar_top(bumper) + (0.01 if low_nosed else 0.035), grille_top - 0.05)
    grille = Grille(half_width=0.5 * half, foot_z=grille_foot, top_z=grille_top, end_z=grille_top, round=14.0, proud=0.02,
                    uprights=21, bars=tuple((v, 0.005) for v in (-0.5, 0.0, 0.5)), recess=0.04)
    if material == 'plastic' and choices.body == 'hatchback':      # an economy car's grille is moulded black, not plated
        grille = replace(grille, finish='trim', surround='plastic', uprights=0, half_width=0.43 * half, recess=0.03,
                         bars=tuple((v, 0.007) for v in (-0.66, -0.33, 0.0, 0.33, 0.66)))
    if form.ridge:                          # the grille steps up to meet the ridge
        grille = replace(grille, top_z=grille_top - 0.03, end_z=grille_top - 0.03, peak=0.74 * half * form.ridge,
                         peak_rise=0.03)
    colours = {'paint': _linear(choices.paint),
               'trim': _linear(choices.trim or ('#4b4e52' if choices.clad else '#1c1d1f'))}
    if choices.roof:
        cabin = replace(cabin, roof='roof')
        colours['roof'] = _linear(choices.roof)
    if choices.modern:          # black bars between the headlamps, black round the glass, grey cloth
        lamp_width = 0.14 if kinds.headlamps == 'round' else 0.21
        grille = replace(grille, half_width=0.64 * half - 0.5 * lamp_width - 0.04, proud=0.012, uprights=9, round=12.0,
                         bars=tuple((v, 0.006) for v in (-0.6, -0.2, 0.2, 0.6)), finish='trim', surround='trim')
        cabin = replace(cabin, surround='rubber', drip='paint', a_pillar_radius=None)
        colours.update({key: _linear(value) for key, value in CABIN_COLOURS.items()})
    cladding = None
    if choices.clad:
        cladding = Cladding(top_z=min(sill + 0.3, handle_z - 0.25))
    rack = None
    if choices.railed:
        front, back = windshield[1][0] + 0.45, backlight[1][0] - 0.12
        rack = Rack(front=front, back=back, half_width=0.62 * half, bars=(back - 0.25,), height=0.045,
                    material='trim' if choices.modern else 'chrome')
    spec = Spec(
        name=name, prefix=name.rstrip('0123456789'), body=body, wheels=wheels, cabin=cabin, doors=doors, interior=inside,
        bumper=bumper,
        grille=grille, cladding=cladding, rack=rack,
        bright='plastic' if choices.modern else 'chrome',
        trim=Trim(plate_z=bumper_z['rear'] + _bar_top(bumper) + 0.085 if tailgate else None, exhaust_x=(0.3 * half,),
                  rear_badge_x=0.42 * half if choices.modern and tailgate else 0.0,
                  badge_z=0.5 * (grille.foot_z + grille.top_z) if boxy else None),
        # pressed in the side, so it ends where the wing comes down to it, as at a low nose
        swages=tuple(filter(None, [_side_crease(line, crest, length)] if crease else [])),
        belt_z=belt, trace_offset=offset, colours=colours)
    spec = modernise(spec, kinds, choices.year)
    underside = at(spec.body.bottom, spec.interior.seats[0]) + 0.005        # the lowest a floor pan may lie
    return seat_for_heads(spec, min(sill, underside), LOWEST_SEAT)


def load(name: str, choices: Choices) -> Spec:
    """The car ``name`` drawn from its ``references/<name>/contours.json``."""
    return derive(name, json.loads((HERE / 'references' / name / 'contours.json').read_text()), choices)
