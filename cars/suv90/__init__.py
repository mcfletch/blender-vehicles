"""suv90: a 1990 four-door sport utility, drawn from a side picture.

The car is derived from ``references/suv90/contours.json`` and the choices below
(:mod:`vehicles.derive`). Its type is an estate: a tall two-box body with a
tailgate and no boot lid.

Hallmarks of the type, five or more:

- a tall two-box shape: a flat bonnet, an upright windscreen, a long flat roof
  and a near-vertical tailgate;
- four side doors and a long rear cargo window, three side windows a side;
- roof rails along the roof;
- high ground clearance, with the sills and bumpers well above the ground under
  open wheel arches;
- dark cladding round the wheel arches and along the lower body;
- large tyres on alloy wheels;
- a squared nose with rectangular headlamps, and tall tail lamps at the rear
  corners.
"""
from __future__ import annotations

import json
import pathlib

from vehicles.derive import Choices, load
from vehicles.profile import Picture

__all__ = ['CHOICES', 'PICTURE', 'SIZE', 'SPEC']

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=4.60, wheelbase=2.80, height=1.72)

#: body: saloon, coupe, hatchback or estate. doors: 2 or 4. paint: '#rrggbb'. For the rest see vehicles.derive.Choices.
CHOICES = Choices(body='utility', doors=4, year=1990, paint='#1e4a3a', size=SIZE, headlamps='rectangular',
                  tail_lamps='upright', bumpers='plastic')

SPEC = load('suv90', CHOICES)
_TRACE = json.loads((pathlib.Path(__file__).parents[2] / 'references' / 'suv90' / 'contours.json').read_text())
PICTURE = Picture(_TRACE['mpp'], _TRACE['nose_px'] + SPEC.trace_offset / _TRACE['mpp'], _TRACE['ground_py'])
