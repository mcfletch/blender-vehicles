"""suv90 wears the standard lamps and fuel flap."""
from cars.suv90 import CHOICES
from vehicles.standard import fittings as _standard

__all__ = ['fittings']

fittings = _standard(CHOICES)
