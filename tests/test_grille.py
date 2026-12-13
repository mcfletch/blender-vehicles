"""The lines of a grille's face, :func:`vehicles.profile.grille_point` and :func:`~vehicles.profile.grille_bar`."""
from __future__ import annotations

import pytest

from vehicles.profile import grille_bar
from vehicles.spec import Grille

GRILLE = Grille(half_width=0.4, foot_z=0.5, top_z=0.7, end_z=0.66, round=8.0)


def test_a_heavy_bar_bows_forward_most_in_the_middle() -> None:
    bar = grille_bar(GRILLE, 0.0, 0.015, y=1.0)
    ahead = [y - 1.0 for _x, y, _z in bar]
    assert ahead[len(bar) // 2] == pytest.approx(0.025)
    assert ahead[0] < 0.006 and ahead[-1] < 0.006
    assert all(a <= b for a, b in zip(ahead[: len(bar) // 2], ahead[1 : len(bar) // 2 + 1]))


def test_a_light_bar_is_straight() -> None:
    assert {y for _x, y, _z in grille_bar(GRILLE, 0.5, 0.008, y=1.0)} == {1.0}


def test_a_bar_stays_inside_the_opening() -> None:
    for x, _y, z in grille_bar(GRILLE, -0.5, 0.008, y=0.0):
        assert abs(x) < 0.4 and 0.5 < z < 0.7
