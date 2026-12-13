"""A side picture drawn short of its type, brought to length. NumPy alone.

Pictures of a car are rarely in proportion: the usual one is short for its
wheelbase. :func:`to_length` makes up the difference in the two overhangs,
outside the wheel openings, and :func:`traced_to_built` carries the traced
lines the same way, so the gate measures the build against what was drawn.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

__all__ = ['SLACK', 'Stretch', 'margin', 'to_length', 'traced_to_built']

#: How far, as a share, a car's overall size may be from the figures for its type.
SLACK = 0.05


@dataclass(frozen=True)
class Stretch:
    """A piecewise-linear map along the car through ``knots``, ``(from, to)`` in metres, carried on past its ends."""

    knots: tuple[tuple[float, float], ...]

    def __call__(self, s: float) -> float:
        xs, ys = [a for a, _b in self.knots], [b for _a, b in self.knots]
        if s < xs[0]:
            return float(ys[0] + (s - xs[0]) * (ys[1] - ys[0]) / (xs[1] - xs[0]))
        if s > xs[-1]:
            return float(ys[-1] + (s - xs[-1]) * (ys[-1] - ys[-2]) / (xs[-1] - xs[-2]))
        return float(np.interp(s, xs, ys))

    @property
    def shift(self) -> float:
        """How far the middle of the car moves back from the nose."""
        return self.knots[1][1] - self.knots[1][0]


def to_length(front: float, rear: float, length: float, target: float | None, slack: float) -> Stretch | None:
    """The map that makes a car ``length`` long, its nose at 0, ``target`` long by scaling what lies ahead of ``front`` and
    behind ``rear``, the outer ends of its wheel openings, in the same proportion. None where no target is given or
    ``length`` is not short of it by more than ``slack``, a share."""
    if not target or length >= (1.0 - slack) * target or not 0.0 < front < rear < length:
        return None
    extra = target - length
    shift = extra * front / (front + length - rear)
    return Stretch(((0.0, 0.0), (front, front + shift), (rear, rear + shift), (length, target)))


def traced_to_built(points: Sequence[tuple[float, float]], nose_px: float, mpp: float,
                    stretch: Sequence[tuple[float, float]]) -> list[tuple[float, float]]:
    """``points``, ``(px, py)`` on the side picture, moved along it to where a car stretched by the knots ``stretch`` has
    them: unchanged with no knots. The knots are in metres from ``nose_px``."""
    if not stretch:
        return list(points)
    move = Stretch(tuple(stretch))
    return [(nose_px + move((px - nose_px) * mpp) / mpp, py) for px, py in points]


def margin(mpp: float, stretch: Sequence[tuple[float, float]]) -> int:
    """The pixels a picture of the build needs on each side beyond the reference's own, for what :func:`to_length` moved
    past its edges: none with no stretch."""
    return int(max((abs(to - from_) for from_, to in stretch), default=0.0) / mpp) + 2 if stretch else 0
