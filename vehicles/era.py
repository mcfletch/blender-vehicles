"""The style of a car's parts, by its year and what drives it. No Blender here.

:func:`style` answers each part's kind for a :class:`~vehicles.derive.Choices`:
what the builder stated, and otherwise the usual one of the year.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vehicles.derive import Choices

__all__ = ['FLUSH', 'KINDS', 'MODERN', 'SMOOTH', 'Style', 'style']

#: The first year of flush lamps, black trim, boxed mirrors and grey cloth.
MODERN = 1985
#: The first year of rounded ends that are the bumpers, pod mirrors, wide low tyres and a gear lever on the floor.
SMOOTH = 1995
#: The first year an electric car has flush handles, disc wheels and no badges.
FLUSH = 2015

#: What may be stated of each part; None takes the year's.
KINDS = {
    'headlamps': ('round', 'rectangular', 'blade'),
    'tail_lamps': ('upright', 'wide', 'bar'),
    'bumpers': ('chrome', 'plastic', 'body'),
    'wheels': ('bowl', 'dish', 'wire', 'alloy', 'aero'),
    'handles': ('bar', 'flush'),
    'mirrors': ('round', 'box', 'pod'),
    'dash': ('dials', 'screens'),
}


@dataclass(frozen=True)
class Style:
    headlamps: str          # 'round', 'rectangular' or 'blade', a slim lamp that follows the nose
    tail_lamps: str         # 'upright', 'wide' or 'bar', one light across the tail
    bumpers: str            # 'chrome', 'plastic', or 'body': the ends themselves, painted
    wheels: str             # a kind of Wheels.hubcap
    handles: str            # 'bar' or 'flush'
    mirrors: str            # 'round', chrome on stalks; 'box' housings; or 'pod', streamlined ones
    dash: str               # 'dials' or 'screens'
    grille: bool            # False: a closed nose
    exhaust: bool
    badges: bool            # the plain discs on the nose and tail


def style(choices: Choices) -> Style:
    """Each part's kind for ``choices``."""
    year, electric = choices.year, choices.power == 'electric'
    recent = electric and year >= FLUSH
    painted = year >= SMOOTH and not choices.clad       # a clad car's bumpers stay apart from it, carrying the cladding
    return Style(
        headlamps=choices.headlamps or ('round' if year < SMOOTH else 'rectangular' if year < 2012 else 'blade'),
        tail_lamps=choices.tail_lamps or ('upright' if year < FLUSH else 'bar'),
        bumpers=choices.bumpers or ('chrome' if year < 1975 else 'body' if painted else 'plastic'),
        wheels=choices.hubcap,
        handles=choices.handles or ('flush' if recent else 'bar'),
        mirrors=choices.mirrors or ('round' if year < MODERN else 'box' if year < SMOOTH else 'pod'),
        dash=choices.dash or ('screens' if year >= 2018 else 'dials'),
        grille=not electric, exhaust=not electric, badges=not recent)
