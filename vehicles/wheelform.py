"""The shape of a tyre's sidewall for the size of its rim. No Blender here."""
from __future__ import annotations

__all__ = ['TREAD_SHARE', 'sidewall']

#: Where the sidewall turns into the tread, as a share of the tyre's radius.
TREAD_SHARE = 0.94
#: The sidewall's stations on a rim of 0.56 of the radius.
_NARROW = (0.56, 0.58, 0.66, 0.74, 0.84, 0.9, TREAD_SHARE)


def sidewall(rim: float) -> list[float]:
    """The radii, as shares of the tyre's, at which the sidewall of a tyre on a rim of share ``rim`` is drawn."""
    scale = (TREAD_SHARE - rim) / (TREAD_SHARE - _NARROW[0])
    return [rim + (share - _NARROW[0]) * scale for share in _NARROW]
