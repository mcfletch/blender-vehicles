"""evsedan24 wears the standard lamps and fuel flap."""
from cars.evsedan24 import CHOICES
from vehicles.standard import fittings as _standard

__all__ = ['fittings']

fittings = _standard(CHOICES)
