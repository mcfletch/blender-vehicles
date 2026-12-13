"""coupe72: a 1972 two-door sporting coupe with a sloping fastback roof, drawn from a side picture.

The car is derived from ``references/coupe72/contours.json`` and the choices below
(:mod:`vehicles.derive`).

Hallmarks of the type, five or more:

- two doors, one long side door per flank, with a short rear deck beyond the glass;
- a fastback roof: the rear glass slopes from the roof's rear corner down to the boot lid;
- a long bonnet falling to a thin nose with rectangular amber lamps and slim chrome bumpers;
- a steel roof with a thin chrome drip rail along the glasshouse edge;
- chrome bumpers and whitewall tyres on dished steel wheels;
- a flat, low side profile with a bodyside crease running from the front arch toward the windscreen.

Every position here was read off ``references/coupe72/coupe72.view1.png`` in its
pixels, converted to metres by :data:`PICTURE`. The lamps and the chrome work the
library has no part for are built by :mod:`cars.coupe72.fittings`.
"""
from __future__ import annotations

import json
import pathlib

from vehicles.derive import Choices, load
from vehicles.profile import Picture

__all__ = ['CHOICES', 'PICTURE', 'SIZE', 'SPEC']

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=4.3, wheelbase=2.5, height=1.37)

#: body: saloon, coupe, hatchback or estate. doors: 2 or 4. paint: '#rrggbb'. For the rest see vehicles.derive.Choices.
CHOICES = Choices(body='coupe', doors=2, year=1972, paint='#f67b37', size=SIZE,
                  headlamps='rectangular', tail_lamps='upright', bumpers='chrome', whitewalls=True,
                  gearbox='manual')

SPEC = load('coupe72', CHOICES)
_TRACE = json.loads((pathlib.Path(__file__).parents[2] / 'references' / 'coupe72' / 'contours.json').read_text())
PICTURE = Picture(_TRACE['mpp'], _TRACE['nose_px'] + SPEC.trace_offset / _TRACE['mpp'], _TRACE['ground_py'])
