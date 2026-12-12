"""Levels of detail: how many each group has, what is drawn from how far off, and how many triangles that may be.

A car is drawn at one of four distances, told apart by the share of the
window's height it covers (``Spec.coverage``). No Blender here.
"""
from __future__ import annotations

from collections.abc import Sequence

__all__ = ['BUDGETS', 'DISTANCES', 'GROUP_LEVELS', 'GROUP_RATIO', 'drawn', 'faults']

#: How much more of its triangles each kind of group keeps than a level's ratio says: a wheel's outline is round at every distance.
GROUP_RATIO = {'wheel': 4.0, 'steering': 2.0}

#: How many levels each kind of group has (None: one at every distance), and the coverage below which it is not drawn
#: (None: always drawn). The cabin and what is in it are not drawn at the furthest distance.
GROUP_LEVELS: dict[str, tuple[int | None, float | None]] = {
    'body': (None, None), 'door': (None, None), 'wheel': (None, None), 'top': (None, None),
    'interior': (3, 0.025), 'steering': (2, 0.025), 'needle': (1, 0.08)}

#: The distances, nearest first, and the most triangles a whole car may draw at each.
DISTANCES = ('near', 'middle', 'far', 'furthest')
BUDGETS = (450_000, 90_000, 25_000, 8_000)


def drawn(triangles: dict[str, list[int]], coverage: Sequence[float]) -> list[int]:
    """The triangles drawn at each distance, from each group's count at each of its levels."""
    totals = []
    for distance, least in enumerate(coverage):
        total = 0
        for group, counts in triangles.items():
            cutoff = GROUP_LEVELS[group.split('.')[0]][1]
            if cutoff is None or cutoff <= least:
                total += counts[min(distance, len(counts) - 1)]
        totals.append(total)
    return totals


def faults(triangles: dict[str, list[int]], coverage: Sequence[float]) -> list[tuple[str, bool, str]]:
    """Each thing asked of a car's levels, as ``(what, holds, measured)``."""
    levels = 1 + max(len(counts) for group, counts in triangles.items() if group == 'body')
    short = sorted(group for group, counts in triangles.items()
                   if len(counts) < (GROUP_LEVELS[group.split('.')[0]][0] or len(coverage)))
    flat = sorted(group for group, counts in triangles.items() if any(b >= a for a, b in zip(counts, counts[1:])))
    out = [('every group has all its levels of detail', not short and levels > 1, ', '.join(short)),
           ('each level of detail is lighter than the one before', not flat, ', '.join(flat))]
    for name, total, budget in zip(DISTANCES, drawn(triangles, coverage), BUDGETS):
        out.append(('the car is light enough at the %s distance' % name, total <= budget, '%d triangles, budget %d' % (total, budget)))
    return out
