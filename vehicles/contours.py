"""The lines that control a car's shape, and how far a render is from them. NumPy and SciPy, outside Blender.

A car's lines are traced on a reference picture and kept in
``references/<car>/contours.json``. Each is measured against the edges of the
build's render from the same camera: a line the car has is near an edge along
its whole length, and a line it lacks, or has in the wrong place, is not.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

__all__ = ['CLOSED_LINES', 'LINES', 'Line', 'TOP_LINES', 'edges', 'lines_for', 'measure']

#: The lines every side view is traced for.
LINES = ('roof', 'windshield', 'backlight', 'side window', 'belt', 'hood', 'deck', 'nose', 'tail', 'sill', 'fender line',
         'front arch', 'rear arch', 'front bumper', 'rear bumper')
CLOSED_LINES = LINES
#: The lines of a convertible that only its raised top shows, traced on a second picture.
TOP_LINES = ('roof', 'backlight', 'side window')


def lines_for(open_top: bool, lid: bool = True, bumpers: bool = True) -> tuple[str, ...]:
    """The lines a car's side view is traced for: all of :data:`LINES`, less those of the raised top on an open car, less
    the deck for a body with no ``lid`` behind its back window, as an estate or a van has none, and less the bumpers' where
    the body's ends are the ``bumpers`` and no bar is built."""
    left_out = (*(TOP_LINES if open_top else ()), *(() if lid else ('deck',)),
                *(() if bumpers else ('front bumper', 'rear bumper')))
    return tuple(name for name in LINES if name not in left_out)


@dataclass(frozen=True)
class Line:
    """How far a traced line is from the render's edges, in pixels: the middle distance, the distance nine tenths of it is
    within, and where on the line it is worst."""

    middle: float
    far: float
    at: tuple[float, float]


def edges(picture: np.ndarray, threshold: float = 0.04) -> np.ndarray:
    """Where ``picture``, ``(height, width, channels)`` of 0 to 1, changes sharply."""
    from scipy import ndimage  # not in Blender's Python, which reads this module for its line names

    steps = [np.hypot(ndimage.sobel(picture[..., k], 0), ndimage.sobel(picture[..., k], 1)) / 4.0 for k in range(picture.shape[2])]
    return np.max(steps, axis=0) > threshold


def measure(render: np.ndarray, lines: Mapping[str, Sequence[tuple[float, float]]]) -> dict[str, Line]:
    """Each of ``lines``, polylines of ``(px, py)``, measured against the edges of ``render``."""
    from scipy import ndimage

    distance = ndimage.distance_transform_edt(~edges(render))
    out = {}
    for name, points in lines.items():
        pts = np.asarray(points, 'd')
        run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        t = np.linspace(0.0, run[-1], max(int(run[-1]), 2))
        xs, ys = np.interp(t, run, pts[:, 0]), np.interp(t, run, pts[:, 1])
        d = ndimage.map_coordinates(distance, [ys, xs], order=1, mode='nearest')
        worst = int(np.argmax(d))
        out[name] = Line(float(np.median(d)), float(np.percentile(d, 90)), (float(xs[worst]), float(ys[worst])))
    return out
