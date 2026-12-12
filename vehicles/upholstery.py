"""The shape of an upholstered cushion or seat back: one contoured surface.

The top is padded, rises into a bolster down each side, rolls over at its edges
and ends, and carries shallow sewn channels pressed into it. No part is laid on
top of it.
"""
from __future__ import annotations

import numpy as np

__all__ = ['CHANNEL', 'padding']

#: How deep a sewn channel is pressed, metres.
CHANNEL = 0.005

#: The share of the half-width where the flat of the seat ends and the bolster rises.
_FLAT = 0.56

#: The half-width of the crease of a sewn channel, metres.
_CREASE = 0.007


def padding(width: float, length: float, thickness: float, bolster: float = 0.0, channels: int = 0,
            taper: float = 0.0) -> np.ndarray:
    """A cushion as closed cross-sections, ``[station, corner, (x, v, z)]``, centred on the origin.

    ``x`` runs across it, ``v`` along it from one end to the other and ``z`` out
    of its face, which lies ``thickness / 2`` above the middle and the back the
    same below. ``bolster`` is how far the sides stand above that face,
    ``channels`` how many creases are sewn down the middle, and ``taper`` the
    share of the width given up toward the ``+v`` end, as a seat back narrows to
    the shoulders.
    """
    half, thick = 0.5 * width, 0.5 * thickness
    creases = [_FLAT * half * (2.0 * (k + 1) / (channels + 1) - 1.0) for k in range(channels)]
    across = np.unique(np.round(np.concatenate([
        half * np.sin(np.linspace(-0.5 * np.pi, 0.5 * np.pi, 29)),
        [c + d for c in creases for d in (-2 * _CREASE, -_CREASE, 0.0, _CREASE, 2 * _CREASE)]]), 6))
    across = np.unique(np.concatenate([across, -across]))
    nx = across / half
    rise = np.clip((np.abs(nx) - _FLAT) / 0.26, 0.0, 1.0)
    face = thick + bolster * rise * rise * (3.0 - 2.0 * rise)
    face = face - sum(CHANNEL * np.exp(-((across - c) / _CREASE) ** 2) for c in creases)
    roll = np.sqrt(np.clip(1.0 - np.abs(nx) ** 12, 0.0, 1.0))
    top = -thick + (face + thick) * (0.35 + 0.65 * roll)
    under = -thick * (0.55 + 0.45 * roll)
    under[np.abs(nx) < 0.9] = -thick

    end = min(0.45 * length, 0.07)
    along = 0.5 * length * np.sin(np.linspace(-0.5 * np.pi, 0.5 * np.pi, 17))
    rings = []
    for v in along:
        inward = np.clip((0.5 * length - abs(v)) / end, 0.0, 1.0)
        full = float(np.sqrt(1.0 - (1.0 - inward) ** 2))
        narrow = 1.0 - taper * max(2.0 * v / length, 0.0) - 0.08 * (1.0 - full)
        scale = 0.35 + 0.65 * full
        upper = np.stack([across * narrow, np.full_like(across, v), -thick + (top + thick) * scale], axis=1)
        lower = np.stack([across[-2:0:-1] * narrow, np.full(len(across) - 2, v), under[-2:0:-1]], axis=1)
        rings.append(np.concatenate([upper, lower]))
    return np.array(rings)
