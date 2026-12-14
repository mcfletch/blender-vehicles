"""A car's levels of detail, judged from each group's triangle counts."""
from __future__ import annotations

import pytest

from vehicles.levels import BUDGETS, TRIM, closeness, drawn, faults, folded_over, held, likeness, proud, rings, scheduled, segments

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


def test_a_group_already_a_few_hundred_triangles_may_stay_as_it_is() -> None:
    assert _failed({**SOUND, 'door.left': [20_000, 400, 165, 165]}) == []
    assert _failed({**SOUND, 'door.left': [20_000, 400, 165, 166]}) == ['each level of detail is lighter than the one before']


def test_a_car_over_a_distances_budget_is_found() -> None:
    heavy = {**SOUND, 'body': [200_000, 40_000, 9_000, BUDGETS[3]]}
    assert _failed(heavy) == ['the car is light enough at the furthest distance']


def test_a_large_panel_is_held_to_the_levels_tolerance() -> None:
    assert held(0.03, 2.0) == 0.03


def test_a_small_part_is_held_closer_so_that_it_keeps_its_shape() -> None:
    assert held(0.03, 0.2) == pytest.approx(0.01)


def test_a_thin_tube_is_held_within_its_radius_so_that_it_stays_a_tube() -> None:
    assert held(0.03, 1.5, radius=0.008) == 0.008


def test_no_part_is_held_closer_than_the_finest_depth_that_matters() -> None:
    assert held(0.03, 0.01, radius=0.0005) == 0.002


def test_painted_skin_may_come_only_a_little_outside_itself() -> None:
    assert proud(0.04, 2.0, painted=True) == pytest.approx(0.01)


def test_a_small_or_unpainted_part_may_move_either_way() -> None:
    assert proud(0.04, 0.3, painted=True) is None
    assert proud(0.04, 2.0, painted=False) is None


def _found(differs: float, patch: float, recoloured: float = 0.1) -> dict[str, float]:
    return {'differs': differs, 'patch': patch, 'recoloured': recoloured}


def test_a_few_slivers_folded_back_are_let_by_and_more_than_that_is_not() -> None:
    square = 0.0025 ** 2
    assert not folded_over([], 0.0025)
    assert not folded_over([1.2 * square, 1.2 * square], 0.0025)     # what two cuts leave at a corner
    assert folded_over([4.1 * square], 0.0025)
    assert folded_over([0.9 * square] * 5, 0.0025)


def test_levels_that_look_like_the_full_car_pass() -> None:
    sound = [_found(0.006, 0.02), _found(0.011, 0.069), _found(0.021, 0.094)]
    assert [what for what, holds, _measured in likeness(sound) if not holds] == []


def test_a_level_that_departs_over_too_much_of_the_car_is_found() -> None:
    found = likeness([_found(0.004, 0.0), _found(0.005, 0.0), _found(0.036, 0.05)])
    assert [what for what, holds, _measured in found if not holds] == ['the car looks like itself at the furthest distance']


def test_a_level_with_one_large_fault_is_found() -> None:
    found = likeness([_found(0.004, 0.0), _found(0.005, 0.22), _found(0.01, 0.05)])
    assert [what for what, holds, _measured in found if not holds] == ['the car looks like itself at the far distance']


def test_a_level_that_shows_much_more_of_one_material_is_found() -> None:
    sound = _found(0.004, 0.0, recoloured=0.15)
    found = likeness([sound, _found(0.004, 0.0, recoloured=0.55), sound])
    assert [what for what, holds, _measured in found if not holds] == ['the car looks like itself at the far distance']


def test_a_node_switches_level_at_the_same_distance_as_the_whole_car() -> None:
    assert scheduled([0.25, 0.08, 0.025, 0.0], radius=0.5, whole=2.5) == pytest.approx([0.05, 0.016, 0.005, 0.0])


def test_a_revolved_part_keeps_as_few_segments_as_hold_it_round() -> None:
    assert segments(72, 0.335, 0.001) == 72                      # 36 would stand 1.3 mm inside the circle
    assert segments(72, 0.335, 0.002) == 36
    assert segments(72, 0.335, 0.007) == 18
    assert segments(72, 0.335, 0.05) == 12                       # never fewer than reads as round
    assert segments(10, 0.335, 0.05) == 10


def test_a_revolved_profile_keeps_its_corners_and_where_its_material_changes() -> None:
    wall = [(0.5, 0.0, 0.0), (0.6, 0.0, 0.001), (0.7, 0.0, 0.0), (0.8, 0.0, 0.001), (0.9, 0.0, 0.0), (0.9, 0.0, 0.2)]
    assert rings(wall, ['black', 'white', 'white', 'black', 'black'], 0.01) == [0, 1, 3, 4, 5]
    assert rings(wall, ['black'] * 5, 0.01) == [0, 4, 5]
    assert rings(wall, ['black'] * 5, 0.0001) == [0, 1, 2, 3, 4, 5]


def test_a_part_of_black_trim_is_held_closer_than_painted_skin() -> None:
    assert closeness(['evsedan.dark']) == TRIM < 1.0
    assert closeness(['evsedan.paint', 'evsedan.dark']) == closeness(['evsedan.paint']) == closeness([]) == 1.0
