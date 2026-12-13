"""Where the doors are and how each one moves, and the floor's rise over the wheels. NumPy alone, so it is checked outside Blender.

A door is known by the end of its node's name: ``left`` and ``right`` for the
front doors, ``rear_left`` and ``rear_right`` for a second hinged pair,
``slide_left`` and ``slide_right`` for a sliding door, ``barn_left`` and
``barn_right`` for the pair in the tail, and ``tailgate`` for a hatch hinged at
the roof. Outlines of side doors are ``(s, z)`` on the side view; those of barn
doors and of a tailgate are ``(x, z)`` seen from behind.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from vehicles.greenhouse import Greenhouse
from vehicles.profile import Point, inset_polygon
from vehicles.spec import BarnDoors, Doors, Spec, Tailgate

__all__ = ['BOX_OVER', 'SIDES', 'WHEELHOUSE_IN', 'barn_outline', 'cabin_plan', 'door_keys', 'door_outline', 'floor_height', 'inside',
           'level_handle', 'motion', 'pose', 'side_openings', 'tailgate_half', 'tailgate_hinge', 'tailgate_outline', 'tailgate_window',
           'wheel_box']

SIDES = ('left', 'right')

#: The share of a sliding door's travel spent stepping out from the body before it runs back.
STEP_OUT = 0.2

#: How far a wheel box stands above its wheel opening or its tyre, whichever is higher, and in from the tyre's inner face.
BOX_OVER, BOX_IN = 0.03, 0.1
#: How far the inner face of a wheelhouse's wall stands in from the middle of its tyre.
#: How far behind the foot of the windshield the cut that opens the cabin begins, in metres.
BEHIND_GLASS = 0.02
WHEELHOUSE_IN = 0.22


def door_outline(doors: Doors, belt: float, inset: float) -> list[Point]:
    """The front door's outline on the side view, brought in by ``inset``: ``doors.outline`` where one is drawn, and otherwise
    a front edge leaning from the A pillar's foot at the ``belt`` down to the sill, with rounded lower corners."""
    d = doors
    if d.outline is not None:
        return inset_polygon(d.outline, inset) if inset else list(d.outline)
    f, ff, r, b, t, c = d.front + inset, d.front_foot + inset, d.rear - inset, d.bottom_z + inset, d.top_z, d.corner
    arc = lambda cs, cz, a0: [(cs + c * math.cos(a), cz + c * math.sin(a)) for a in np.linspace(a0, a0 + math.pi / 2, 7)]
    top_front = f + (f - ff) * (t - belt) / (belt - b)
    return [(top_front, t)] + arc(ff + c, b + c, math.pi) + arc(r - c, b + c, math.pi * 1.5)[1:] + [(r, t)]


def barn_outline(barn: BarnDoors, side: int, gap: float) -> list[Point]:
    """One barn door seen from behind, ``(x, z)``: ``side`` -1 for the left and 1 for the right, ``gap`` left between the two."""
    near, far, low, high, c = 0.5 * gap, barn.half_width, barn.bottom_z, barn.top_z, barn.corner
    arc = lambda cx, cz, a0: [(cx + c * math.cos(a), cz + c * math.sin(a)) for a in np.linspace(a0, a0 + math.pi / 2, 5)]
    right = [(near, low), *arc(far - c, low + c, math.pi * 1.5), *arc(far - c, high - c, 0.0), (near, high)]
    return [(side * x, z) for x, z in right]


def _gate(spec: Spec) -> Tailgate:
    assert spec.doors.tailgate is not None
    return spec.doors.tailgate


class _Gate:
    """A tailgate's lines against its back window, which is drawn once."""

    def __init__(self, spec: Spec) -> None:
        self.gate, self.belt, self.window_foot = _gate(spec), spec.cabin.foot_z, spec.cabin.backlight[0][1]
        grid = Greenhouse(spec.cabin).backlight()            # [from the foot up, from left to right, (x, s, z)]
        self.edge, self.middle = grid[:, -1], grid[:, grid.shape[1] // 2]
        self.header = grid[-1, grid.shape[1] // 2:]

    def half(self, z: float) -> float:
        """The opening's half-width at the height ``z``."""
        if z <= self.belt:
            return self.gate.half_width
        return float(min(self.gate.half_width, np.interp(z, self.edge[:, 2], self.edge[:, 0]) - self.gate.jamb))

    def roof_edge(self, x: float) -> float:
        """The height of the top of the back window at ``x`` across."""
        return float(np.interp(abs(x), self.header[:, 0], self.header[:, 2]))

    def arched(self, bottom: float, inset: float, drop: float) -> list[Point]:
        """A closed outline ``(x, z)``, the same either side of the middle: from ``bottom`` up to ``drop`` under the back window's
        top, ``inset`` in from the opening's sides, its corners rounded."""
        side = lambda z: self.half(z) - inset
        top = lambda x: self.roof_edge(x) - drop
        meet = top(0.0)
        for _ in range(20):                 # the height at which the side comes up to the top
            meet = top(side(meet))
        c = self.gate.corner
        low = [(side(bottom + c) - c + c * math.cos(a), bottom + c + c * math.sin(a)) for a in np.linspace(-math.pi / 2, 0.0, 6)]
        belt = [self.belt] if bottom + c < self.belt < meet - c else []
        up = [(side(float(z)), float(z)) for z in sorted({*np.linspace(bottom + c, meet - c, 20), *belt})[1:]]
        a, b = up[-1], (side(meet), meet)
        end = (b[0] - c, top(b[0] - c))
        turn = [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * b[0] + t * t * end[0],
                 (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * b[1] + t * t * end[1]) for t in np.linspace(0.0, 1.0, 7)[1:]]
        over = [(float(x), top(float(x))) for x in np.linspace(end[0], 0.0, 10)[1:]]
        right = [(0.0, bottom), *low, *up, *turn, *over]
        return [(float(x), float(z)) for x, z in [*right, *[(-x, z) for x, z in reversed(right[1:-1])]]]


def tailgate_half(spec: Spec, z: float) -> float:
    """The half-width of the tailgate's opening at the height ``z``: ``half_width``, and above the belt no more than leaves
    ``jamb`` of the body beside the back window's side edge."""
    return _Gate(spec).half(z)


def tailgate_outline(spec: Spec) -> list[Point]:
    """The tailgate's opening seen from behind, ``(x, z)``."""
    lines = _Gate(spec)
    return lines.arched(lines.gate.sill_z, 0.0, lines.gate.head)


def tailgate_window(spec: Spec) -> list[Point]:
    """The window in the tailgate seen from behind, ``(x, z)``: ``frame`` in from its sides and top, and as much above the belt."""
    lines = _Gate(spec)
    frame = lines.gate.frame
    return lines.arched(max(lines.window_foot, lines.belt) + frame, frame, lines.gate.head + frame)


def tailgate_hinge(spec: Spec) -> Point:
    """``(s, z)`` of the line the tailgate swings about: the middle of its top edge, on the outside of the body."""
    lines = _Gate(spec)
    z = lines.roof_edge(0.0) - lines.gate.head
    return float(np.interp(z, lines.middle[:, 2], lines.middle[:, 1])), z


def level_handle(doors: Doors, s: float) -> list[Point]:
    """The front door's handle line moved along the car to be centred on ``s``."""
    ends = [p for p, _z in doors.handle]
    shift = s - 0.5 * (min(ends) + max(ends))
    return [(p + shift, z) for p, z in doors.handle]


def cabin_plan(spec: Spec) -> list[Point]:
    """``(x, s)`` round the part of the cabin that opens the body up to its top, seen from above: its front follows the
    windshield's foot, :data:`BEHIND_GLASS` behind it, so that a wrapped windshield has body ahead of it right to its corners."""
    room = spec.interior
    row = Greenhouse(spec.cabin).windshield()[0]
    half = row[row[:, 0] >= 0.0]
    front = [(float(x), float(np.interp(abs(x), half[:, 0], half[:, 1])) + BEHIND_GLASS)
             for x in np.linspace(-room.half_width, room.half_width, 17)]
    return [*front, (room.half_width, room.span[1]), (-room.half_width, room.span[1])]


def inside(outline: Sequence[Point], a: float, b: float) -> bool:
    """Whether the point ``(a, b)`` lies inside the closed ``outline``."""
    hit = False
    for (a0, b0), (a1, b1) in zip(outline, [*outline[1:], outline[0]]):
        if (b0 > b) != (b1 > b) and a < a0 + (a1 - a0) * (b - b0) / (b1 - b0):
            hit = not hit
    return hit


def side_openings(spec: Spec, label: str) -> list[tuple[str, list[Point]]]:
    """The openings in the ``label`` side of the car, front to back: each door's name and its outline."""
    d = spec.doors
    out = [(label, door_outline(d, spec.belt_z, 0.0))]
    if d.second is not None:
        out.append(('rear_' + label, list(d.second.outline)))
    if d.slide is not None and label in d.slide.sides:
        out.append(('slide_' + label, list(d.slide.outline)))
    return out


def door_keys(spec: Spec) -> list[str]:
    """Every door of the car, each side's hinged doors first, then the sliding doors and the barn doors."""
    d = spec.doors
    keys = [prefix + label for prefix in ('', *(['rear_'] if d.second is not None else [])) for label in SIDES]
    if d.slide is not None:
        keys += ['slide_' + label for label in SIDES if label in d.slide.sides]
    if d.barn is not None:
        keys += ['barn_' + label for label in SIDES]
    if d.tailgate is not None:
        keys.append('tailgate')
    return keys


def motion(spec: Spec, key: str) -> dict:
    """How the door ``key`` opens, in glTF's axes (+Y up, the nose toward -Z, +X to the car's right) about and from its node.

    ``{'motion': 'hinge', 'hinge_axis', 'open_degrees'}``: turn the node about the axis by ``open_degrees``.
    ``{'motion': 'slide', 'path'}``: move the node from where it is shut through each offset of ``path`` in turn, in
    straight lines; the last is fully open.
    """
    outward = -1.0 if key.endswith('left') else 1.0
    if key == 'tailgate':
        return {'motion': 'hinge', 'hinge_axis': [1.0, 0.0, 0.0], 'open_degrees': -_gate(spec).open_degrees}
    if key.startswith('slide_'):
        slide = spec.doors.slide
        assert slide is not None
        out = outward * slide.out
        return {'motion': 'slide', 'path': [[out, 0.0, 0.0], [out, 0.0, slide.travel]]}
    if key.startswith('barn_'):
        assert spec.doors.barn is not None
        degrees = spec.doors.barn.open_degrees
    else:
        degrees = spec.doors.open_degrees
    return {'motion': 'hinge', 'hinge_axis': [0.0, 1.0, 0.0], 'open_degrees': outward * degrees}


def pose(how: dict, share: float) -> tuple[float, tuple[float, float, float]]:
    """A door moving as ``how`` (:func:`motion`), ``share`` of the way open: the degrees it has turned and the offset it has
    moved by, in glTF's axes. A sliding door's step out takes the first :data:`STEP_OUT` of its opening."""
    if how['motion'] == 'hinge':
        return share * how['open_degrees'], (0.0, 0.0, 0.0)
    points = [(0.0, 0.0, 0.0), *map(tuple, how['path'])]
    times = [0.0, *np.linspace(STEP_OUT, 1.0, len(points) - 1)]
    x, y, z = (float(np.interp(share, times, [p[k] for p in points])) for k in range(3))
    return 0.0, (x, y, z)


def wheel_box(spec: Spec, s: float) -> tuple[float, float, float] | None:
    """The box over the wheel whose opening reaches ``s``: the height of its top, and its inner side's distance from the middle.
    None where no wheel opening is at ``s``."""
    w = spec.wheels
    for arch in (w.front_arch, w.rear_arch):
        if min(p for p, _z in arch) - BOX_OVER <= s <= max(p for p, _z in arch) + BOX_OVER:
            return max(w.axle_z + w.radius, *(z for _s, z in arch)) + BOX_OVER, w.track - max(0.5 * w.width + BOX_IN, WHEELHOUSE_IN + 0.005)
    return None


def floor_height(spec: Spec, x: float, s: float, floor: float | None = None) -> float:
    """The height of the floor at ``(x, s)``: ``floor`` (the cabin's when None), or the top of the wheel box standing there."""
    base = spec.interior.floor_z if floor is None else floor
    box = wheel_box(spec, s) if spec.interior.wheel_boxes else None
    if box is None or abs(x) < box[1]:
        return base
    return max(base, box[0])
