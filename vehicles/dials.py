"""The instrument faces as one picture, so a game can redraw it. NumPy alone.

Every dial of a car is a square of one atlas, drawn lit on dark. A needle rests
at its range's low end, ``start`` degrees round from three o'clock, and turns
``sweep`` degrees clockwise, as the driver sees it, to the high end.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

__all__ = ['CELL', 'FONT', 'KINDS', 'Dial', 'atlas']

#: The side of each dial's square of the atlas, in pixels.
CELL = 256

#: Each character five rows of three dots.
FONT = {'0': '111101101101111', '1': '010110010010111', '2': '111001111100111', '3': '111001111001111', '4': '101101111001001',
        '5': '111100111001111', '6': '111100111101111', '7': '111001001001001', '8': '111101111101111', '9': '111101111001111',
        'C': '111100100100111', 'E': '111100111100111', 'F': '111100111100100', 'H': '101101111101101',
        'K': '101101110101101', 'M': '101111111101101',
        'P': '111101111100100', 'R': '110101110101101', '/': '001001010100100', ' ': '000000000000000'}


@dataclass(frozen=True)
class Dial:
    """A kind of instrument: the values it runs between and their unit, the angle its needle sweeps, the figures round its face
    from low to high, and the letters under its hub."""

    low: float
    high: float
    unit: str
    sweep: float
    figures: Sequence[str]
    letters: str = ''
    ticks: int = 5      # the marks from one figure to the next

    @property
    def start(self) -> float:
        """The needle's angle at ``low``, in degrees anticlockwise from three o'clock."""
        return 90.0 + 0.5 * self.sweep


KINDS = {
    'speed': Dial(0.0, 200.0, 'km/h', 270.0, [str(v) for v in range(0, 201, 40)], 'KM/H', ticks=4),     # a mark each 10 km/h
    'tach': Dial(0.0, 7000.0, 'rpm', 270.0, [str(v) for v in range(8)], 'RPM'),
    'fuel': Dial(0.0, 1.0, 'full', 100.0, ['E', 'F']),
    'temperature': Dial(0.0, 1.0, 'hot', 100.0, ['C', 'H']),
}


def _dot(pixels: np.ndarray, x: float, y: float, radius: float, colour: Sequence[float]) -> None:
    x0, x1 = max(int(x - radius), 0), min(int(x + radius) + 2, pixels.shape[1])
    y0, y1 = max(int(y - radius), 0), min(int(y + radius) + 2, pixels.shape[0])
    yy, xx = np.mgrid[y0:y1, x0:x1]
    pixels[y0:y1, x0:x1, :3][(xx - x) ** 2 + (yy - y) ** 2 <= radius ** 2] = colour


def _text(pixels: np.ndarray, text: str, cx: float, cy: float, size: int, colour: Sequence[float]) -> None:
    left = int(cx - size * (4 * len(text) - 1) / 2)
    top = int(cy - size * 2.5)
    for k, character in enumerate(text):
        for n, on in enumerate(FONT[character]):
            if on == '1':
                x, y = left + size * (4 * k + n % 3), top + size * (n // 3)
                pixels[y:y + size, x:x + size, :3] = colour


def atlas(kinds: Sequence[str], colour: Sequence[float]) -> tuple[np.ndarray, list[tuple[int, int, int, int]]]:
    """The faces of the dials named by ``kinds``, lit in ``colour``: the picture as ``(height, width, 4)`` of 0 to 1, row 0 at
    the top, and each dial's ``(x, y, width, height)`` in it, in ``kinds``' order."""
    columns = 2 if len(kinds) > 1 else 1
    rows = (len(kinds) + columns - 1) // columns
    pixels = np.zeros((rows * CELL, columns * CELL, 4), np.float32)
    pixels[..., :3], pixels[..., 3] = 0.02, 1.0
    rects = []
    for k, kind in enumerate(kinds):
        dial = KINDS[kind]
        x, y = (k % columns) * CELL, (k // columns) * CELL
        rects.append((x, y, CELL, CELL))
        cx, cy = x + CELL / 2, y + CELL / 2
        ticks = dial.ticks * (len(dial.figures) - 1)
        for n in range(ticks + 1):
            a = math.radians(dial.start - dial.sweep * n / ticks)
            major = n % dial.ticks == 0
            for r in np.linspace(0.38 if major else 0.42, 0.47, 16):
                _dot(pixels, cx + r * CELL * math.cos(a), cy - r * CELL * math.sin(a), 3.0 if major else 1.5, colour)
        for n, figure in enumerate(dial.figures):
            a = math.radians(dial.start - dial.sweep * n / (len(dial.figures) - 1))
            size = 9 if len(dial.figures) <= 2 else 4 if max(map(len, dial.figures)) > 2 else 5     # three digits are wide
            _text(pixels, figure, cx + 0.27 * CELL * math.cos(a), cy - 0.27 * CELL * math.sin(a), size, colour)
        if dial.letters:
            _text(pixels, dial.letters, cx, cy + 0.33 * CELL, 5, colour)
    return pixels, rects
