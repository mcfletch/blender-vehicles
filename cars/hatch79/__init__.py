"""hatch79: a small two-door hatchback of 1979, drawn from a side picture.

The car is derived from ``references/hatch79/contours.json`` and the choices below
(:mod:`vehicles.derive`).

Hallmarks of the type, five or more:

- two boxes: a short sloping bonnet and a roof running back to a steep tailgate,
  with almost no rear overhang;
- two side doors and a hatch: one long door a side and a fixed rear quarter window;
- an upright, angular glasshouse with thin pillars and a broad rear pillar;
- plain black trim: bumpers, window surrounds, a rubbing strip and door handle;
- small wheels with plain pressed-steel rims and little or no hubcap;
- a flat, simple front: a black slatted grille between single rectangular headlamps;
- upright tail lamps either side of the tailgate.
"""
from __future__ import annotations

import json
import pathlib

from vehicles.derive import Choices, load
from vehicles.profile import Picture

__all__ = ['CHOICES', 'PICTURE', 'SIZE', 'SPEC']

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=3.65, wheelbase=2.35, height=1.38)

#: body: saloon, coupe, hatchback, estate or utility. doors: 2 or 4. paint: '#rrggbb'. power='electric' for an electric car,
#: roof='#rrggbb' for a roof of another colour. For the rest see vehicles.derive.Choices.
CHOICES = Choices(body='hatchback', doors=2, year=1979, paint='#e1d7a9', size=SIZE,
                  headlamps='rectangular', tail_lamps='upright', trim='#1a1a1a')

SPEC = load('hatch79', CHOICES)
_TRACE = json.loads((pathlib.Path(__file__).parents[2] / 'references' / 'hatch79' / 'contours.json').read_text())
PICTURE = Picture(_TRACE['mpp'], _TRACE['nose_px'] + SPEC.trace_offset / _TRACE['mpp'], _TRACE['ground_py'])
