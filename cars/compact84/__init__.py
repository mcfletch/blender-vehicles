"""compact84: a compact four-door family saloon of 1984, drawn from a side picture.

The car is derived from ``references/compact84/contours.json`` and the choices below
(:mod:`vehicles.derive`).

Hallmarks of the type, five or more:

- three square boxes: a flat hood, an upright cabin and a distinct flat trunk deck;
- four side doors, two main side windows a side, and a thick upright rear pillar
  with a steep rear window;
- a short hood and a short front overhang, with the front wheels near the nose;
- a squared-off nose with rectangular headlamps either side of a chrome-framed slatted grille;
- black plastic bumpers with a narrow black rubbing strip along the sides;
- small wheels with full wheel covers and whitewall tyres;
- upright rectangular tail lamps at the rear corners.
"""
from __future__ import annotations

import json
import pathlib

from vehicles.derive import Choices, load
from vehicles.profile import Picture

__all__ = ['CHOICES', 'PICTURE', 'SIZE', 'SPEC']

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=4.50, wheelbase=2.55, height=1.35)

#: body: saloon, coupe, hatchback or estate. doors: 2 or 4. paint: '#rrggbb'. For the rest see vehicles.derive.Choices.
CHOICES = Choices(body='saloon', doors=4, year=1984, paint='#024066', size=SIZE,
                  headlamps='rectangular', tail_lamps='upright', bumpers='plastic', whitewalls=True,
                  trim='#1a1a1a')

SPEC = load('compact84', CHOICES)
_TRACE = json.loads((pathlib.Path(__file__).parents[2] / 'references' / 'compact84' / 'contours.json').read_text())
PICTURE = Picture(_TRACE['mpp'], _TRACE['nose_px'] + SPEC.trace_offset / _TRACE['mpp'], _TRACE['ground_py'])
