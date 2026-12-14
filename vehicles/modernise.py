"""What the style of a derived car changes in its drawing (:mod:`vehicles.era`). No Blender here.

:func:`vehicles.derive.derive` draws the body, glass and cabin from the trace,
and :func:`modernise` then dresses that drawing as a car of its year and power.
What a modern car's year alone changes, its black trim and grey cloth, is drawn by ``derive``.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from vehicles.blades import bar_height, slot_span
from vehicles.era import SMOOTH, Style
from vehicles.profile import Point, bent_over, eased
from vehicles.spec import Spec

__all__ = ['end_profile', 'modernise']

#: A dark roof's finish: a full clear coat on it mirrors the sky and reads as a pale one.
DARK_ROOF = {'rough': 0.45, 'coat': 0.15}
#: A screen's lit figures.
SCREEN_GLOW = (0.75, 0.88, 1.0, 1.0)
#: The furthest an end's outline is followed back from its foremost or rearmost point, metres.
RAKE = 0.1


def end_profile(points: Sequence[Point], end_s: float) -> tuple[tuple[float, float], ...]:
    """``(z, setback)`` for :class:`~vehicles.spec.Body`'s rake from the traced outline ``points`` of the end at ``end_s``:
    at each height, how far in from the end the outline stands, at most :data:`RAKE`.

    A painted end curves one way: a hollow in the traced outline is bridged, and the corners between its points are
    rounded off."""
    found: dict[float, float] = {}
    for s, z in points:
        height, back = round(z, 2), abs(end_s - s)
        found[height] = min(back, found.get(height, back))
    outline = sorted((z, -min(back, RAKE)) for z, back in found.items())
    return tuple((z, -back) for z, back in eased(bent_over(outline)))


def modernise(spec: Spec, style: Style, year: int) -> Spec:
    """``spec``, the car as drawn from its trace, with the grille, trim, doors, mirrors and cabin of ``style``."""
    waived = dict(spec.waived)
    trim = replace(spec.trim, badges=style.badges)
    grille, interior = spec.grille, spec.interior
    if not style.grille:
        grille = None
        waived['grille'] = 'an electric car with a closed nose'
    if not style.exhaust:
        trim = replace(trim, exhaust_x=())
        waived['exhaust'] = 'an electric car'
    if not style.badges:
        waived.update({'front badge': 'a smooth nose', 'rear badge': 'a smooth tail'})
    if spec.bumper.integral:
        waived.update({'front bumper': 'the nose is the bumper', 'rear bumper': 'the tail is the bumper'})
        front = spec if grille is None else None
        trim = replace(trim, plate_z=bar_height(spec) - 0.17,
                       front_plate_z=slot_span(front)[1] + 0.07 if front is not None else spec.bumper.front_z - 0.02)
    doors = replace(spec.doors, handle_style=style.handles)
    interior = replace(interior, dash_style=style.dash, window_cranks=year < SMOOTH)
    if year >= SMOOTH:
        interior = replace(interior, shifter='floor')
    if style.dash == 'screens':
        interior = replace(interior, gauge_colour=SCREEN_GLOW)
    finishes = dict(spec.finishes)
    if 'roof' in spec.colours and max(spec.colours['roof'][:3]) < 0.1:
        finishes['roof'] = DARK_ROOF
    return replace(spec, grille=grille, trim=trim, doors=doors, mirror=style.mirrors, interior=interior,
                   finishes=finishes, waived=waived)
