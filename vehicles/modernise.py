"""What the style of a derived car changes in its drawing (:mod:`vehicles.era`). No Blender here.

:func:`vehicles.derive.derive` draws the body, glass and cabin from the trace,
and :func:`modernise` then dresses that drawing as a car of its year and power.
A car of before 1995 comes out unchanged.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from vehicles.blades import bar_height, slot_span
from vehicles.era import Style
from vehicles.profile import Point
from vehicles.spec import Spec

__all__ = ['CABIN_COLOURS', 'end_profile', 'modernise']

#: The inside of a car of 1995 or later, linear: charcoal trim and seats under a pale headliner.
CABIN_COLOURS = {
    'interior': (0.085, 0.09, 0.098, 1.0), 'seat': (0.055, 0.057, 0.062, 1.0), 'carpet': (0.025, 0.025, 0.028, 1.0),
    'headliner': (0.55, 0.55, 0.56, 1.0),
}
#: A dark roof's finish: a full clear coat on it mirrors the sky and reads as a pale one.
DARK_ROOF = {'rough': 0.45, 'coat': 0.15}
#: A screen's lit figures.
SCREEN_GLOW = (0.75, 0.88, 1.0, 1.0)
#: The furthest an end's outline is followed back from its foremost or rearmost point, metres.
RAKE = 0.1


def end_profile(points: Sequence[Point], end_s: float) -> tuple[tuple[float, float], ...]:
    """``(z, setback)`` for :class:`~vehicles.spec.Body`'s rake from the traced outline ``points`` of the end at ``end_s``:
    at each height, how far in from the end the outline stands, at most :data:`RAKE`."""
    found: dict[float, float] = {}
    for s, z in points:
        height, back = round(z, 2), abs(end_s - s)
        found[height] = min(back, found.get(height, back))
    return tuple((z, min(back, RAKE)) for z, back in sorted(found.items()))


def modernise(spec: Spec, style: Style, year: int) -> Spec:
    """``spec``, the car as drawn from its trace, with the grille, trim, glass surrounds, doors and cabin of ``style``."""
    waived = dict(spec.waived)
    trim = replace(spec.trim, badges=style.badges, brightwork='dark' if style.dark_trim else 'chrome')
    grille, cabin, interior, colours = spec.grille, spec.cabin, spec.interior, dict(spec.colours)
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
    if style.dark_trim:
        cabin = replace(cabin, surround='plastic', drip='plastic')
    doors = replace(spec.doors, handle_style=style.handles, mirror_style=style.mirrors)
    interior = replace(interior, dash_style=style.dash, window_cranks=year < 1995)
    if year >= 1995:
        colours.update(CABIN_COLOURS)
        interior = replace(interior, shifter='floor')
    if style.dash == 'screens':
        interior = replace(interior, gauge_colour=SCREEN_GLOW)
    finishes = dict(spec.finishes)
    if 'roof' in colours and max(colours['roof'][:3]) < 0.1:
        finishes['roof'] = DARK_ROOF
    return replace(spec, grille=grille, trim=trim, cabin=cabin, doors=doors, interior=interior, colours=colours,
                   finishes=finishes, waived=waived)
