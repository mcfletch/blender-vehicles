"""Slim lamps and dark panels that follow the nose and tail of a smooth car, as outlines seen from that end. No Blender here.

Each :class:`Panel` is a strip across the end: columns of ``x`` from the middle
of the car, each with the heights of its lower and upper edge.
:func:`vehicles.modern.panel` lays one onto the body's surface.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from vehicles.era import Style
from vehicles.profile import at
from vehicles.spec import Spec

__all__ = ['Panel', 'bar_height', 'panels', 'slot_span']

#: Columns across a strip.
COLUMNS = 25
#: How far the air slot and the valance stand off the body, metres: a coarser level's body, drawn centimetres from the finest,
#: must not rise through them.
PROUD = 0.024


@dataclass(frozen=True)
class Panel:
    """One strip on the ``end`` ('nose' or 'tail'): the object's ``name`` after the car's prefix, its ``material``, its columns
    ``xs`` with the lower and upper edge at each, how far it stands ``lift`` off the body, and for a lens the ``light`` that
    switches it."""

    name: str
    end: str
    material: str
    xs: tuple[float, ...]
    low: tuple[float, ...]
    high: tuple[float, ...]
    lift: float
    light: str = ''


def _strip(name: str, end: str, material: str, x0: float, x1: float, centre, height, lift: float, light: str = '') -> Panel:
    """A panel from ``x0`` to ``x1``, its middle and its height functions of the share of the way across."""
    t = np.linspace(0.0, 1.0, COLUMNS)
    xs = tuple(float(x0 + (x1 - x0) * v) for v in t)
    middles, heights = [centre(float(v)) for v in t], [height(float(v)) for v in t]
    return Panel(name, end, material, xs, tuple(c - 0.5 * h for c, h in zip(middles, heights)),
                 tuple(c + 0.5 * h for c, h in zip(middles, heights)), lift, light)


def _mirrored(panel: Panel) -> Panel:
    """The left-hand one of a ``panel`` drawn on the right: its name and light say ``left`` for ``right``."""
    return replace(panel, name=panel.name.replace('right', 'left'), light=panel.light.replace('right', 'left'),
                   xs=tuple(-x for x in panel.xs[::-1]), low=panel.low[::-1], high=panel.high[::-1])


def _half_width(spec: Spec) -> float:
    return max(v for _s, v in spec.body.half_width)


def bar_height(spec: Spec) -> float:
    """The height of the middle of a light bar across the tail: under the belt and under the lid's rear edge."""
    return min(spec.belt_z - 0.13, at(spec.body.crown, spec.body.length - 0.1) - 0.08)


def slot_span(spec: Spec) -> tuple[float, float]:
    """The foot and top of the low air slot across a closed nose."""
    foot = at(spec.body.bottom, 0.1) + 0.045
    return foot, foot + 0.125


def _headlamps(spec: Spec) -> list[Panel]:
    half = _half_width(spec)
    inner = at(spec.body.crown, 0.1) - 0.085
    x0, x1 = 0.40 * half, 0.86 * half
    centre = lambda t: inner + 0.04 * t
    height = lambda t: (0.03 + 0.045 * t) * (1.0 - 0.7 * max(t - 0.85, 0.0) / 0.15)
    made = [_strip('headlamp.right.housing', 'nose', 'dark', x0 - 0.012, x1 + 0.008, centre, lambda t: height(t) + 0.016, PROUD),
            _strip('headlamp.right.lens', 'nose', 'lens_clear', x0, x1, centre, height, PROUD + 0.004, 'headlamp.right')]
    share = 0.3             # the turn signal runs under the outer seven tenths of the lamp
    under = lambda t: centre(share + (1 - share) * t) - 0.5 * height(share + (1 - share) * t) - 0.022
    made.append(_strip('turn.front.right.lens', 'nose', 'lens_amber', x0 + share * (x1 - x0), x1, under, lambda t: 0.014, PROUD + 0.004,
                       'turn.front.right'))
    return made


def _tail_bar(spec: Spec) -> list[Panel]:
    half, z = _half_width(spec), bar_height(spec)
    x1 = 0.86 * half
    centre = lambda t: z + 0.012 * t ** 3
    return [_strip('tail.right.housing', 'tail', 'dark', 0.0, x1 + 0.008, centre, lambda t: 0.03 + 0.04 * t ** 2, PROUD),
            _strip('tail.right.lens', 'tail', 'lens_red', 0.002, x1, centre, lambda t: 0.018 + 0.036 * t ** 2, PROUD + 0.004, 'tail.right'),
            _strip('tail.right.turn.lens', 'tail', 'lens_amber', 0.62 * half, x1, lambda t: z - 0.055, lambda t: 0.022, PROUD + 0.004,
                   'turn.rear.right'),
            _strip('tail.right.reverse.lens', 'tail', 'lens_clear', 0.45 * half, 0.6 * half, lambda t: z - 0.055, lambda t: 0.022,
                   PROUD + 0.004, 'reverse.right')]


def _slot(spec: Spec) -> list[Panel]:
    half = _half_width(spec)
    foot, top = slot_span(spec)
    middle = 0.5 * (foot + top)
    ends = lambda t: (top - foot) * (1.0 - 0.45 * t ** 6)
    made = []
    made.append(_strip('slot.right', 'nose', 'dark', 0.0, 0.72 * half, lambda t: middle, ends, PROUD))
    made += [_strip('slot.right.slat%d' % k, 'nose', 'plastic', 0.0, 0.55 * half, lambda t, k=k: middle + 0.028 * k,
                    lambda t: 0.007, PROUD + 0.006) for k in (-1, 0, 1)]
    return made


def _valance(spec: Spec) -> list[Panel]:
    half = _half_width(spec)
    foot = at(spec.body.bottom, spec.body.length - 0.08) + 0.025
    top = foot + 0.16
    height = lambda t: (top - foot) * (1.0 - 0.6 * t ** 4)
    return [_strip('valance.right', 'tail', 'plastic', 0.0, 0.74 * half, lambda t: foot + 0.5 * height(t), height, PROUD)]


def panels(spec: Spec, style: Style) -> list[Panel]:
    """The strips a car of ``style`` wears: blade headlamps with a turn signal under each, a light bar across the tail, and on
    ends that are the bumpers a low dark panel behind and, where there is no grille, an air slot ahead. Both sides."""
    right: list[Panel] = []
    if style.headlamps == 'blade':
        right += _headlamps(spec)
    if style.tail_lamps == 'bar':
        right += _tail_bar(spec)
    if spec.bumper.integral:
        right += _valance(spec)
        if spec.grille is None:
            right += _slot(spec)
    return [*right, *map(_mirrored, right)]
