"""Levels of detail: how many each group has, what is drawn from how far off, and how many triangles that may be.

A car is drawn at one of four distances, told apart by the share of the
window's height it covers (``Spec.coverage``). No Blender here.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

__all__ = ['BUDGETS', 'DEPARTS', 'DISTANCES', 'GROUP_LEVELS', 'GROUP_TOLERANCE', 'PATCH', 'TRIM', 'closeness', 'drawn', 'drawn_at',
           'faults', 'folded_over', 'held', 'likeness', 'pixel', 'proud', 'scheduled', 'rings', 'segments']

#: How many times a level's tolerance each kind of group is held to, 1 where not named: a wheel's outline is a circle against
#: the road and shows its corners before a panel does, and the cabin is seen only through the glass.
GROUP_TOLERANCE = {'wheel': 0.5, 'interior': 2.0, 'steering': 2.0}

#: The share of a level's tolerance a part that is black trim all over is held to. Such a part is a thin strip (a seal, a
#: slot, the gap round a lamp), and the paint beside it covers it when it moves.
TRIM = 0.65

#: The most a part is moved, as a share of its largest dimension, and the closest any part is held, in metres.
KEEPS = 0.05
CLOSEST = 0.002

#: A painted part this many metres across is skin that other parts lie on, such as the nose under a grille's back. Its reduction
#: comes outside it by no more than this share of the tolerance, so that it does not rise through them.
BROAD = 1.0
PROUD = 0.25

#: The most a reduction may have folded back in all, in squares of its tolerance's side.
FOLDS = 4

#: How many levels each kind of group has (None: one at every distance), and the coverage below which it is not drawn
#: (None: always drawn). The cabin and what is in it are not drawn at the furthest distance.
GROUP_LEVELS: dict[str, tuple[int | None, float | None]] = {
    'body': (None, None), 'door': (None, None), 'wheel': (None, None), 'top': (None, None),
    'interior': (3, 0.025), 'steering': (2, 0.025), 'needle': (1, 0.08)}

#: The distances, nearest first, and the most triangles a whole car may draw at each.
DISTANCES = ('near', 'middle', 'far', 'furthest')
BUDGETS = (450_000, 90_000, 25_000, 8_000)
#: A group's level of this many triangles or fewer may be drawn at the next level too, having nothing left to give up.
SPENT = 500


#: The most of the car's picture that may depart from the full car's at each coarser level, nearest first, and the largest
#: single patch of it in square metres (:mod:`vehicles.fidelity`).
DEPARTS = (0.01, 0.015, 0.026)
PATCH = 0.15
#: The most the visible area of any one material may change at a coarser level, as a share of what the full car shows of it.
RECOLOURED = 0.25

#: The fewest lines of window a level's distance is worked out for: a finer window shows a finer pixel.
LINES = 2160
#: The least depth, in metres, told apart between two levels' surfaces.
FINEST = 0.01
#: The fewest segments that still read as round.
ROUND = 12


def closeness(materials: Sequence[str]) -> float:
    """The share of a level's tolerance that a part with ``materials``, by name, is held to."""
    return TRIM if materials and all(name.rsplit('.', 1)[-1] == 'dark' for name in materials) else 1.0


def held(tolerance: float, size: float, radius: float = 0.0) -> float:
    """How close a part ``size`` metres across is held at a level of ``tolerance``: closer where that would change its
    shape, and within its ``radius`` where it is a round tube, which further off is crushed into flakes."""
    most = min(tolerance, size * KEEPS)
    if radius > 0:
        most = min(most, radius)
    return max(most, CLOSEST)


def segments(built: int, radius: float, tolerance: float) -> int:
    """The segments a solid of revolution built with ``built`` of them is drawn with: the fewest dividing ``built`` whose flats
    stay within ``tolerance`` of a circle of ``radius``, and never fewer than :data:`ROUND`."""
    for keep in range(ROUND, built):
        if built % keep == 0 and radius * (1 - math.cos(math.pi / keep)) <= tolerance:
            return keep
    return built


def _off(point: Sequence[float], start: Sequence[float], end: Sequence[float]) -> float:
    """How far ``point`` stands from the line between ``start`` and ``end``."""
    along = [b - a for a, b in zip(start, end)]
    to = [b - a for a, b in zip(start, point)]
    length = sum(a * a for a in along)
    share = min(max(sum(a * b for a, b in zip(to, along)) / length, 0.0), 1.0) if length else 0.0
    return math.dist(point, [a + share * d for a, d in zip(start, along)])


def rings(profile: Sequence[Sequence[float]], bands: Sequence[object], tolerance: float) -> list[int]:
    """The points of a solid of revolution's ``profile`` it is drawn with, by index: both ends, each where the material of its
    ``bands`` (one between each point and the next) changes, and what else holds the outline within ``tolerance``."""
    fixed = [0, *(k for k in range(1, len(bands)) if bands[k] != bands[k - 1]), len(profile) - 1]
    keep = set(fixed)
    spans = list(zip(fixed, fixed[1:]))
    while spans:
        first, last = spans.pop()
        if last - first < 2:
            continue
        worst = max(range(first + 1, last), key=lambda k: _off(profile[k], profile[first], profile[last]))
        if _off(profile[worst], profile[first], profile[last]) > tolerance:
            keep.add(worst)
            spans += [(first, worst), (worst, last)]
    return sorted(keep)


def proud(tolerance: float, size: float, painted: bool) -> float | None:
    """How far outside itself a part held to ``tolerance`` may come, where that is limited: for painted skin."""
    return max(tolerance * PROUD, CLOSEST) if painted and size >= BROAD else None


def folded_over(areas: Sequence[float], tolerance: float) -> bool:
    """Whether the faces a reduction folded back, of these ``areas`` in square metres, are more than the slivers a cut leaves:
    more than :data:`FOLDS` squares of the tolerance's side between them."""
    return sum(areas) > FOLDS * tolerance ** 2


def pixel(radius: float, coverage: float) -> float:
    """The size of a pixel at the nearest a car of ``radius`` is while it covers no more than ``coverage`` of a window
    :data:`LINES` lines high, in metres."""
    return max(2 * radius / (coverage * LINES), FINEST)


def drawn_at(group: str, coverage: float) -> bool:
    """Whether ``group`` is drawn while the car covers as little as ``coverage``."""
    cutoff = GROUP_LEVELS[group.split('.')[0]][1]
    return cutoff is None or cutoff <= coverage


def scheduled(coverage: Sequence[float], radius: float, whole: float) -> list[float]:
    """The screen coverage a node of ``radius`` states for each level, so that it changes level at the distance where the car, of
    radius ``whole``, covers ``coverage``: a loader judges each node by its own size."""
    return [round(figure * radius / whole, 6) for figure in coverage]


def likeness(figures: Sequence[dict[str, float]]) -> list[tuple[str, bool, str]]:
    """Each coarser level's likeness to the full car, from the :func:`vehicles.fidelity.figures` of each, nearest first, as
    ``(what, holds, measured)``."""
    def holds(found: dict[str, float], most: float) -> bool:
        return found['differs'] <= most and found['patch'] <= PATCH and found['recoloured'] <= RECOLOURED

    return [('the car looks like itself at the %s distance' % name, holds(found, most),
             '%.2f%% of the picture departs (at most %.1f%%), the largest patch %.3f m2 (at most %.2f), a material shows %.0f%% '
             'more or less (at most %.0f%%)' % (100 * found['differs'], 100 * most, found['patch'], PATCH,
                                              100 * found['recoloured'], 100 * RECOLOURED))
            for name, found, most in zip(DISTANCES[1:], figures, DEPARTS)]


def drawn(triangles: dict[str, list[int]], coverage: Sequence[float]) -> list[int]:
    """The triangles drawn at each distance, from each group's count at each of its levels."""
    totals = []
    for distance, least in enumerate(coverage):
        total = 0
        for group, counts in triangles.items():
            if drawn_at(group, least):
                total += counts[min(distance, len(counts) - 1)]
        totals.append(total)
    return totals


def faults(triangles: dict[str, list[int]], coverage: Sequence[float]) -> list[tuple[str, bool, str]]:
    """Each thing asked of a car's levels, as ``(what, holds, measured)``."""
    levels = 1 + max(len(counts) for group, counts in triangles.items() if group == 'body')
    short = sorted(group for group, counts in triangles.items()
                   if len(counts) < (GROUP_LEVELS[group.split('.')[0]][0] or len(coverage)))
    flat = sorted(group for group, counts in triangles.items()
                  if any(b > a or (b == a and a > SPENT) for a, b in zip(counts, counts[1:])))
    out = [('every group has all its levels of detail', not short and levels > 1, ', '.join(short)),
           ('each level of detail is lighter than the one before', not flat, ', '.join(flat))]
    for name, total, budget in zip(DISTANCES, drawn(triangles, coverage), BUDGETS):
        out.append(('the car is light enough at the %s distance' % name, total <= budget, '%d triangles, budget %d' % (total, budget)))
    return out
