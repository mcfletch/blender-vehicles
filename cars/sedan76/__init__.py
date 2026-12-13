"""sedan76: a mid-1970s full-size American four-door saloon, drawn from a side picture.

The car is derived from ``references/sedan76/contours.json`` and the choices below
(:mod:`vehicles.derive`).

Hallmarks of the type, five or more:

- a long flat hood running from a low nose to a windshield set well back;
- a sharply raked windshield and a separate boot lid above a short rear deck;
- a crease running the full length of the car, under the belt;
- chrome bumpers, flat-faced and standing out from the body at both ends;
- whitewall tyres with bright hubcaps;
- wide horizontal tail lamp clusters on the rear of the body;
- chrome door handles and a fuel filler flap on the rear quarter.
"""
from __future__ import annotations

import json
import pathlib

from vehicles.derive import Choices, load
from vehicles.profile import Picture

__all__ = ['CHOICES', 'PICTURE', 'SIZE', 'SPEC']

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=5.09, wheelbase=2.95, height=1.57)

#: body: saloon, coupe, hatchback or estate. doors: 2 or 4. paint: '#rrggbb'. For the rest see vehicles.derive.Choices.
CHOICES = Choices(body='saloon', doors=4, year=1976, paint='#132447', size=SIZE,
                  headlamps='rectangular', tail_lamps='wide', gearbox='automatic', bumpers='chrome', whitewalls=True)

SPEC = load('sedan76', CHOICES)
_TRACE = json.loads((pathlib.Path(__file__).parents[2] / 'references' / 'sedan76' / 'contours.json').read_text())
PICTURE = Picture(_TRACE['mpp'], _TRACE['nose_px'] + SPEC.trace_offset / _TRACE['mpp'], _TRACE['ground_py'])
