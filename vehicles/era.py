"""The style of a car's parts, by its year and what drives it. No Blender here.

:func:`style` answers each part's kind for a :class:`~vehicles.derive.Choices`:
what the builder stated, and otherwise the usual one of the year.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vehicles.derive import Choices

__all__ = ['KINDS', 'Style', 'style']

#: What may be stated of each part; None takes the year's.
KINDS = {
    'headlamps': ('round', 'rectangular', 'blade'),
    'tail_lamps': ('upright', 'wide', 'bar'),
    'bumpers': ('chrome', 'plastic', 'body'),
    'wheels': ('bowl', 'dish', 'aero'),
    'handles': ('bar', 'flush'),
    'mirrors': ('round', 'pod'),
    'dash': ('dials', 'screens'),
}


@dataclass(frozen=True)
class Style:
    headlamps: str          # 'round', 'rectangular' or 'blade', a slim lamp that follows the nose
    tail_lamps: str         # 'upright', 'wide' or 'bar', one light across the tail
    bumpers: str            # 'chrome', 'plastic', or 'body': the ends themselves, painted
    wheels: str             # 'bowl', 'dish' or 'aero', a flat disc over a wide rim
    handles: str            # 'bar' or 'flush'
    mirrors: str            # 'round', chrome on stalks, or 'pod'
    dash: str               # 'dials' or 'screens'
    grille: bool            # False: a closed nose
    exhaust: bool
    badges: bool            # the plain discs on the nose and tail
    dark_trim: bool         # window surrounds, wiper arms and plate frames dark where False leaves them chrome


def style(choices: Choices) -> Style:
    """Each part's kind for ``choices``."""
    year, electric = choices.year, choices.power == 'electric'
    recent = electric and year >= 2015
    return Style(
        headlamps=choices.headlamps or ('round' if year < 1995 else 'rectangular' if year < 2012 else 'blade'),
        tail_lamps=choices.tail_lamps or ('upright' if year < 2015 else 'bar'),
        bumpers=choices.bumpers or ('chrome' if year < 1975 else 'plastic' if year < 1995 else 'body'),
        wheels=choices.wheels or ('bowl' if year < 1975 else 'aero' if recent else 'dish'),
        handles=choices.handles or ('flush' if recent else 'bar'),
        mirrors=choices.mirrors or ('round' if year < 1995 else 'pod'),
        dash=choices.dash or ('screens' if year >= 2018 else 'dials'),
        grille=not electric, exhaust=not electric, badges=not recent, dark_trim=year >= 1995)
