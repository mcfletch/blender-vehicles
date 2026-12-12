"""The tailgate: its outline, its window, its hinge and how it opens, sized from the spec. NumPy alone, outside Blender."""
from __future__ import annotations

from dataclasses import replace

import pytest

from cars.wagon79 import SPEC as WAGON
from vehicles.checks import judge_tailgate
from vehicles.greenhouse import Greenhouse
from vehicles.openings import door_keys, inside, motion, tailgate_hinge, tailgate_outline, tailgate_window
from vehicles.spec import Tailgate

GATE = Tailgate(sill_z=0.55, half_width=0.68, jamb=0.05, head=0.02, frame=0.05)
CAR = replace(WAGON, doors=replace(WAGON.doors, tailgate=GATE))


def _half_at(outline, z: float) -> float:
    """The outline's half-width at the height ``z``."""
    return max(x0 + (x1 - x0) * (z - z0) / (z1 - z0)
               for (x0, z0), (x1, z1) in zip(outline, outline[1:] + outline[:1]) if (z0 <= z) != (z1 <= z))


def test_the_tailgate_is_the_last_of_the_cars_doors() -> None:
    assert door_keys(CAR)[-1] == 'tailgate'
    assert 'tailgate' not in door_keys(replace(CAR, doors=replace(CAR.doors, tailgate=None)))


def test_it_runs_from_its_sill_up_to_under_the_roofs_rear_edge() -> None:
    outline = tailgate_outline(CAR)
    header_z = CAR.cabin.backlight[1][1]
    assert min(z for _x, z in outline) == pytest.approx(GATE.sill_z)
    assert header_z - 0.06 < max(z for _x, z in outline) < header_z
    assert max(x for x, _z in outline) == pytest.approx(-min(x for x, _z in outline))


def test_it_is_as_wide_as_asked_below_the_belt_and_follows_the_window_above() -> None:
    outline = tailgate_outline(CAR)
    grid = Greenhouse(CAR.cabin).backlight()
    belt = CAR.cabin.foot_z
    assert _half_at(outline, belt - 0.2) == pytest.approx(GATE.half_width, abs=1e-3)
    for x, _s, z in grid[1:-3, -1]:                  # the side edge of the back window
        assert _half_at(outline, float(z)) <= float(x) - GATE.jamb + 0.01
    assert _half_at(outline, belt + 0.35) < GATE.half_width - 0.02


def test_its_window_lies_within_it_with_a_painted_frame_round() -> None:
    outline, window = tailgate_outline(CAR), tailgate_window(CAR)
    assert min(z for _x, z in window) > CAR.cabin.foot_z
    for x, z in window:
        assert inside(outline, x, z)
        assert _half_at(outline, z) - abs(x) >= GATE.frame - 0.01
    assert max(z for _x, z in outline) - max(z for _x, z in window) == pytest.approx(GATE.frame, abs=0.01)


def test_it_is_hinged_across_the_car_at_the_roofs_rear_edge() -> None:
    s, z = tailgate_hinge(CAR)
    assert z == pytest.approx(max(z for _x, z in tailgate_outline(CAR)), abs=0.005)
    assert CAR.cabin.windshield[1][0] < s <= CAR.cabin.backlight[1][0] + 0.1


def test_it_swings_up_and_back_about_the_axis_across_the_car() -> None:
    how = motion(CAR, 'tailgate')
    # glTF: +X to the car's right, +Y up, +Z rearward. A negative turn about +X carries what hangs below the hinge rearward and up.
    assert how == {'motion': 'hinge', 'hinge_axis': [1.0, 0.0, 0.0], 'open_degrees': -GATE.open_degrees}


FOUND = {'blocked': [], 'seen_through': [], 'not_solid': [], 'glass_left': [], 'clashes': []}


@pytest.mark.parametrize(('key', 'value', 'name'), [
    ('blocked', [(0.0, 0.8, 4.6)], 'the tailgate opens a way into the load area'),
    ('seen_through', [(0.6, 0.6, 'estate.wheel.rear.left')], 'nothing of the underside shows through the open tailgate'),
    ('not_solid', ['estate.door.tailgate'], 'the tailgate is a solid with thickness'),
    ('glass_left', ['estate.glass.backlight'], 'the back window goes with the tailgate'),
    ('clashes', [(0.3, 12)], 'the tailgate opens clear of the body')])
def test_each_fault_of_a_tailgate_is_found(key: str, value: list, name: str) -> None:
    assert all(f.ok for f in judge_tailgate(FOUND))
    assert {f.check for f in judge_tailgate({**FOUND, key: value}) if not f.ok} == {name}
