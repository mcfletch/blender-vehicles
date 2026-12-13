"""Door openings and how each door moves, floor wheel boxes and the load bay's bulkhead: NumPy alone, outside Blender."""
from __future__ import annotations

import importlib
from dataclasses import replace

import numpy as np
import pytest

from cars.coupe50 import SPEC
from vehicles.bay import LINING, STIFFENER, back_at, bulkhead_outline, roof_at, stiffener_stations
from vehicles.greenhouse import Greenhouse
from vehicles.openings import (
    WHEELHOUSE_IN,
    barn_outline,
    cabin_plan,
    door_keys,
    door_outline,
    floor_height,
    inside,
    level_handle,
    motion,
    pose,
    side_openings,
    wheel_box,
)
from vehicles.spec import BarnDoors, LoadBay, SlidingDoor

SLIDE = SlidingDoor(outline=[(2.0, 0.5), (3.0, 0.5), (3.0, 1.8), (2.0, 1.8)], handle_s=2.15, travel=0.9,
                    out=0.08)
BARN = BarnDoors(half_width=0.6, bottom_z=0.6, top_z=1.8, corner=0.05, open_degrees=100.0)
VAN = replace(SPEC, doors=replace(SPEC.doors, slide=SLIDE, barn=BARN))


def test_the_cars_doors_are_named_in_the_order_they_ship() -> None:
    assert door_keys(SPEC) == ['left', 'right']
    assert door_keys(VAN) == ['left', 'right', 'slide_right', 'barn_left', 'barn_right']


def test_a_sliding_door_is_on_the_sides_it_names() -> None:
    assert [key for key, _outline in side_openings(VAN, 'right')] == ['right', 'slide_right']
    assert [key for key, _outline in side_openings(VAN, 'left')] == ['left']


def test_a_door_may_be_any_outline_and_inset() -> None:
    square = [(1.0, 0.5), (2.0, 0.5), (2.0, 1.5), (1.0, 1.5)]
    doors = replace(SPEC.doors, outline=square)
    assert door_outline(doors, SPEC.belt_z, 0.0) == square
    inner = door_outline(doors, SPEC.belt_z, 0.01)
    assert min(s for s, _z in inner) == pytest.approx(1.01) and max(z for _s, z in inner) == pytest.approx(1.49)


def test_the_usual_front_door_keeps_its_shape() -> None:
    outline = door_outline(SPEC.doors, SPEC.belt_z, 0.0)
    assert outline[0][1] == outline[-1][1] == SPEC.doors.top_z
    assert min(z for _s, z in outline) == pytest.approx(SPEC.doors.bottom_z, abs=1e-6)


def test_the_two_barn_doors_part_down_the_middle() -> None:
    left, right = barn_outline(BARN, -1, 0.006), barn_outline(BARN, 1, 0.006)
    assert max(x for x, _z in left) == pytest.approx(-0.003) and min(x for x, _z in right) == pytest.approx(0.003)
    assert min(x for x, _z in left) == pytest.approx(-0.6) and max(x for x, _z in right) == pytest.approx(0.6)
    for outline in (left, right):
        assert min(z for _x, z in outline) == pytest.approx(0.6) and max(z for _x, z in outline) == pytest.approx(1.8)


def test_a_point_inside_an_outline() -> None:
    square = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    assert inside(square, 0.5, 0.5) and not inside(square, 1.5, 0.5) and not inside(square, 0.5, -0.1)


def test_hinged_doors_swing_about_the_upright_axis_each_outward() -> None:
    assert motion(VAN, 'left') == {'motion': 'hinge', 'hinge_axis': [0.0, 1.0, 0.0], 'open_degrees': -SPEC.doors.open_degrees}
    assert motion(VAN, 'right')['open_degrees'] == SPEC.doors.open_degrees
    assert motion(VAN, 'barn_left')['open_degrees'] == -100.0 and motion(VAN, 'barn_right')['open_degrees'] == 100.0


def test_a_sliding_door_steps_out_then_runs_back() -> None:
    found = motion(VAN, 'slide_right')
    assert found == {'motion': 'slide', 'path': [[0.08, 0.0, 0.0], [0.08, 0.0, 0.9]]}      # out to the right, then back (+Z in glTF)


def test_a_pose_is_part_way_along_its_motion() -> None:
    assert pose(motion(VAN, 'left'), 0.5) == (pytest.approx(-SPEC.doors.open_degrees / 2), (0.0, 0.0, 0.0))
    path = motion(VAN, 'slide_right')
    assert pose(path, 0.0) == (0.0, (0.0, 0.0, 0.0))
    degrees, offset = pose(path, 1.0)
    assert degrees == 0.0 and offset == pytest.approx((0.08, 0.0, 0.9))
    # the step out is the first part of the travel: by the time it is open a quarter it is clear of the body
    assert pose(path, 0.25)[1][0] == pytest.approx(0.08)


def test_the_floor_rises_over_the_wheels_only_where_boxes_are_asked_for() -> None:
    w = SPEC.wheels
    low = SPEC.interior.floor_z
    assert floor_height(SPEC, w.track, w.rear_s) == low
    boxed = replace(SPEC, interior=replace(SPEC.interior, wheel_boxes=True))
    top = max(z for _s, z in w.rear_arch)
    assert floor_height(boxed, w.track, w.rear_s) > top
    assert floor_height(boxed, -w.track, w.rear_s) > top
    assert floor_height(boxed, 0.0, w.rear_s) == low
    assert floor_height(boxed, w.track, 0.5 * (w.front_s + w.rear_s)) == low


def test_the_bulkhead_follows_the_inside_of_the_walls_and_the_roof() -> None:
    bay = LoadBay(bulkhead_s=0.5 * (SPEC.cabin.a_pillar[0][0] + SPEC.cabin.back_corner), floor_z=0.4, end_s=4.0)
    spec = replace(SPEC, bay=bay)
    outline = bulkhead_outline(spec)
    house = Greenhouse(spec.cabin)
    top = max(z for _x, z in outline)
    assert min(z for _x, z in outline) == pytest.approx(0.4)
    assert top > spec.cabin.foot_z + 0.2 and top < house.spine_z(bay.bulkhead_s)
    for x, z in outline:
        assert abs(x) <= (house.x(bay.bulkhead_s, z) if z > spec.cabin.foot_z else spec.interior.half_width) + 1e-6
    assert max(x for x, _z in outline) == pytest.approx(-min(x for x, _z in outline))


def test_the_load_bays_stiffeners_stand_inside_the_back_of_the_shell() -> None:
    van = importlib.import_module('cars.cargovan75').SPEC
    house = Greenhouse(van.cabin)
    back = house.backlight()
    last = max(stiffener_stations(van, van.bay.bows))
    across = house.x(last, house.eave_z(last)) - LINING                  # as far as a bow reaches
    for x in np.linspace(-across, across, 21):
        z = roof_at(house, float(x), last) - LINING
        assert last + STIFFENER <= back_at(house, float(x), z) - 0.005
    assert back.shape[0] > 1 and back_at(house, 0.0, van.cabin.foot_z) == pytest.approx(back[0, back.shape[1] // 2, 1])


def test_a_sliding_doors_handle_is_the_front_doors_moved_along() -> None:
    line = level_handle(SPEC.doors, 3.0)
    assert [z for _s, z in line] == [z for _s, z in SPEC.doors.handle]
    assert 0.5 * (min(s for s, _z in line) + max(s for s, _z in line)) == pytest.approx(3.0)


def test_a_wheel_box_clears_a_tyre_that_stands_higher_than_its_opening() -> None:
    w = SPEC.wheels
    top = max(z for _s, z in w.rear_arch)
    tall = replace(SPEC, interior=replace(SPEC.interior, wheel_boxes=True),
                   wheels=replace(w, radius=top + 0.05 - w.axle_z))
    assert floor_height(tall, w.track, w.rear_s) > top + 0.05


def test_a_wheel_box_covers_the_wheelhouse_wall() -> None:
    boxed = replace(SPEC, interior=replace(SPEC.interior, wheel_boxes=True), wheels=replace(SPEC.wheels, width=0.18))
    top, inner = wheel_box(boxed, boxed.wheels.rear_s)
    assert inner <= boxed.wheels.track - WHEELHOUSE_IN


@pytest.mark.parametrize('car', ['evsedan24', 'saloon68', 'cargovan75'])
def test_the_cabin_s_cut_stays_behind_the_foot_of_the_windshield_right_across(car):
    spec = importlib.import_module('cars.' + car).SPEC
    row = Greenhouse(spec.cabin).windshield()[0]
    half = row[row[:, 0] >= 0.0]
    front = cabin_plan(spec)[:-2]
    assert [x for x, _s in front][0] == -spec.interior.half_width
    assert [x for x, _s in front][-1] == spec.interior.half_width
    for x, s in front:
        assert s > float(np.interp(abs(x), half[:, 0], half[:, 1]))
