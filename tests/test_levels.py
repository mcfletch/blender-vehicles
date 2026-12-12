"""A car's levels of detail, judged from each group's triangle counts."""
from __future__ import annotations

from vehicles.levels import BUDGETS, drawn, faults

COVERAGE = (0.25, 0.08, 0.025, 0.0)
SOUND = {'body': [200_000, 40_000, 9_000, 4_000], 'door.left': [20_000, 4_000, 1_000, 400],
         'wheel.front.left': [3600, 3000, 700, 170], 'interior': [43_000, 9_000, 2_000], 'steering': [4_000, 1_300],
         'needle.speed': [284]}


def _failed(triangles: dict) -> list[str]:
    return [what for what, holds, _measured in faults(triangles, COVERAGE) if not holds]


def test_a_car_with_light_distant_levels_passes() -> None:
    assert _failed(SOUND) == []


def test_the_cabin_is_not_counted_where_it_is_not_drawn() -> None:
    assert drawn(SOUND, COVERAGE) == [270_884, 57_584, 14_000, 4_570]


def test_a_group_with_a_level_missing_is_found() -> None:
    assert _failed({**SOUND, 'door.left': [20_000, 2_000]}) == ['every group has all its levels of detail']


def test_a_level_no_lighter_than_the_one_before_is_found() -> None:
    assert _failed({**SOUND, 'door.left': [20_000, 4_000, 4_000, 400]}) == ['each level of detail is lighter than the one before']


def test_a_car_over_a_distances_budget_is_found() -> None:
    heavy = {**SOUND, 'body': [200_000, 40_000, 9_000, BUDGETS[3]]}
    assert _failed(heavy) == ['the car is light enough at the furthest distance']
