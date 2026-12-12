"""Where an avatar sits: the ``OMI_seat`` points of each place in a car."""
from __future__ import annotations

import importlib
import math

import numpy as np
import pytest

from tests.test_roster import CARS
from vehicles import seats


def _place(x: float, s: float, z: float) -> list[float]:
    """glTF's axes for a car whose nose is at s = 0: +Y up, the nose toward -Z."""
    return [x, z, s]


def _spec(name: str):
    return importlib.import_module('cars.' + name).SPEC


@pytest.mark.parametrize('name', CARS)
def test_every_row_has_a_seat_each_side_and_the_driver_comes_first(name: str) -> None:
    inside = _spec(name).interior
    found = seats.places(inside)
    assert len(found) == 2 * len(inside.seats) and found[0].role == 'driver' and found[0].back[0] == inside.driver_x
    assert found[1].role == 'front_passenger' and found[1].back[0] == -inside.driver_x
    assert [p.role for p in found[2:4]] in ([], ['rear_left', 'rear_right'])


@pytest.mark.parametrize('name', CARS)
def test_an_avatar_faces_forward_with_its_right_to_the_car_s_right(name: str) -> None:
    """``OMI_seat`` takes forward from ``back`` to ``knee`` and right from the two legs' cross product."""
    for place in seats.places(_spec(name).interior):
        back, knee, foot = (np.array(_place(*p)) for p in (place.back, place.knee, place.foot))
        assert knee[2] < back[2] - 0.2 and foot[2] <= knee[2] and foot[1] < knee[1]
        right = np.cross(foot - knee, knee - back)
        assert right[0] > 0 and right[1:] == pytest.approx((0, 0), abs=1e-9)
        assert math.pi / 2 < place.angle < math.pi * 0.75


@pytest.mark.parametrize('name', CARS)
def test_no_one_s_feet_are_through_the_firewall_or_the_seat_in_front(name: str) -> None:
    inside = _spec(name).interior
    for place in seats.places(inside):
        ahead = inside.span[0] if place.row == 0 else inside.seats[place.row - 1] + 0.2
        assert place.foot[1] >= ahead


def test_each_seat_is_a_node_of_the_car_with_its_points_measured_from_the_hips() -> None:
    document = {'asset': {'version': '2.0'}, 'scenes': [{'nodes': [0]}],
                'nodes': [{'name': 'car', 'children': [1, 2], 'extras': {'vehicle': {}}},
                          {'name': 'car.door.left'}, {'name': 'car.door.right'}]}
    place = seats.Place('driver', 0, (-0.4, 2.0, 0.5), (-0.4, 1.55, 0.55), (-0.4, 1.3, 0.3), 1.9)
    seats.annotate(document, 'car', [place, seats.Place('rear_left', 1, *[(-0.4, 3.0, 0.5)] * 3, 1.9)], _place)
    node = document['nodes'][3]
    assert node['name'] == 'car.seat.driver' and node['translation'] == [-0.4, 0.5, 2.0]
    assert node['extensions']['OMI_seat'] == {'back': [0, 0, 0], 'knee': [0.0, 0.05, -0.45], 'foot': [0.0, -0.2, -0.7], 'angle': 1.9}
    assert document['nodes'][0]['children'] == [1, 2, 3, 4] and document['extensionsUsed'] == ['OMI_seat']
    assert document['nodes'][0]['extras']['vehicle']['seats'] == [
        {'node': 'car.seat.driver', 'role': 'driver', 'door': 'car.door.left'},
        {'node': 'car.seat.rear_left', 'role': 'rear_left', 'door': 'car.door.left'}]
