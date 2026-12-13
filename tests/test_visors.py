"""A sun visor is stowed flat under the roof, out of the driver's view."""
from __future__ import annotations

import importlib
import math

import pytest

from tests.test_roster import CARS
from vehicles.bay import roof_at
from vehicles.greenhouse import Greenhouse
from vehicles.visors import THICK, stowed

CLOSED = [name for name in CARS if importlib.import_module('cars.' + name).SPEC.cabin.open_top is None]


@pytest.mark.parametrize('name', CLOSED)
def test_a_stowed_visor_lies_along_the_roof_and_no_lower_than_the_header(name: str) -> None:
    spec = importlib.import_module('cars.' + name).SPEC
    house = Greenhouse(spec.cabin)
    header_s, header_z = spec.cabin.windshield[1]
    _x, eye_s, eye_z = spec.interior.eye()
    x = min(-spec.interior.driver_x, house.x(house.a_top, house.eave_z(house.a_top)) - 0.22)
    pose = stowed(house, x - 0.15, x + 0.15)
    seen = lambda s, z: math.atan2(z - eye_z, eye_s - s)
    for share in (0.0, 0.5, 1.0):
        s = pose.front[0] + share * (pose.back[0] - pose.front[0])
        z = pose.front[1] + share * (pose.back[1] - pose.front[1])
        assert s >= header_s + 0.02 and s >= house.a_top + 0.03, 'under the roof as it turns down to the header'
        assert z + 0.5 * THICK <= roof_at(house, x + 0.15, s) - 0.012 + 1e-6, 'through the lining'
        assert seen(s, z - 0.5 * THICK) >= seen(header_s, header_z - 0.035), 'hanging into the view'
    assert abs(pose.tilt) < math.radians(35)
