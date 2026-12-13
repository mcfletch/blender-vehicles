"""evsedan24: an electric four-door saloon of 2024, drawn from a side picture.

The car is derived from ``references/evsedan24/contours.json`` and the choices below
(:mod:`vehicles.derive`).

Hallmarks of the type, five or more:

- one smooth arc from a very short low hood over a fast windshield and roof to a short high tail
- a long wheelbase with short overhangs, the wheels at the corners
- four doors with flush glass and a black glasshouse
- a closed, smooth nose with no grille
- slim headlamps and a full-width light bar at the tail
- large wheels with flat faces
"""
from __future__ import annotations

import json
import pathlib

from vehicles.derive import Choices, load
from vehicles.profile import Picture

__all__ = ['CHOICES', 'PICTURE', 'SIZE', 'SPEC']

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=4.26, wheelbase=2.78, height=1.50)

#: body: saloon, coupe, hatchback or estate. doors: 2 or 4. paint: '#rrggbb'. For the rest see vehicles.derive.Choices.
CHOICES = Choices(body='saloon', doors=4, year=2024, paint='#e4e6ea', size=SIZE, dear=True, power='electric', roof='#141518')

SPEC = load('evsedan24', CHOICES)
_TRACE = json.loads((pathlib.Path(__file__).parents[2] / 'references' / 'evsedan24' / 'contours.json').read_text())
PICTURE = Picture(_TRACE['mpp'], _TRACE['nose_px'] + SPEC.trace_offset / _TRACE['mpp'], _TRACE['ground_py'])
