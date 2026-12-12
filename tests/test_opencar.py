"""What the gate holds a car with no roof to."""
from __future__ import annotations

import copy
import importlib
from dataclasses import replace

from vehicles.checks import judge_open, level_rows
from vehicles.contours import CLOSED_LINES, LINES, TOP_LINES, lines_for
from vehicles.surface import section

GOOD = {
    'frame': {'open_edges': 0, 'thickness': 0.04, 'foot_gap': 0.004},
    'open_behind': [],
    'glass_past_door': 0.0,
    'seats_out': -0.03,
    'top': {'header_gap': 0.01, 'leaks': [], 'well': [], 'headrests_out': 0, 'lid_seen': 0,
            'stowed': {'behind_seats': 0.15, 'above_deck': 0.05, 'below_header': 0.15, 'wide': -0.05}},
}


def _failed(found: dict) -> set[str]:
    return {f.check for f in judge_open(found) if not f.ok}


def test_a_sound_open_car_passes() -> None:
    assert not _failed(GOOD)
    assert len(judge_open(GOOD)) >= 6


def test_each_fault_of_an_open_car_is_found() -> None:
    assert _failed({**GOOD, 'seats_out': 0.02}) == {'the seats stay inside the cockpit'}
    faults = [
        ('frame', 'open_edges', 3, 'the windshield frame is solid and stands on the body'),
        ('frame', 'thickness', 0.008, 'the windshield frame is solid and stands on the body'),
        ('frame', 'foot_gap', 0.06, 'the windshield frame is solid and stands on the body'),
        ('top', 'header_gap', 0.08, 'the raised top meets the windshield frame'),
        ('top', 'leaks', [(0.0, 2.0)], 'the raised top covers the cockpit'),
        ('top', 'well', [(0.0, 3.0)], 'the stowage well is shut with the top up'),
        ('top', 'headrests_out', 12, 'the headrests stay under the raised top'),
        ('top', 'lid_seen', 4, "the well's lid is out of sight with the top down"),
    ]
    for part, key, value, check in faults:
        found = copy.deepcopy(GOOD)
        found[part][key] = value
        assert _failed(found) == {check}, (key, value)
    # a headrest stands behind each seat back, and the folded top lies clear of it, low on the deck
    for key, value in (('behind_seats', 0.02), ('above_deck', 0.2), ('below_header', -0.02), ('wide', 0.1)):
        found = copy.deepcopy(GOOD)
        found['top']['stowed'][key] = value
        assert _failed(found) == {'the stowed top lies behind the seats'}, key
    found = copy.deepcopy(GOOD)
    found['open_behind'] = [(0.5, 0.5)]
    assert _failed(found) == {'the cockpit is closed behind the seats'}
    found = copy.deepcopy(GOOD)
    found['glass_past_door'] = 0.2
    assert _failed(found) == {'the door glass ends with the door'}


def test_an_open_car_without_a_soft_top_is_held_to_its_frame_alone() -> None:
    found = {k: v for k, v in GOOD.items() if k != 'top'}
    assert [f.check for f in judge_open(found)] == ['the windshield frame is solid and stands on the body',
                                                    'the cockpit is closed behind the seats', 'the door glass ends with the door',
                                                    'the seats stay inside the cockpit']


def test_an_open_cars_roof_lines_are_traced_with_its_top_up() -> None:
    assert lines_for(False) == LINES == CLOSED_LINES
    assert set(lines_for(True)) | set(TOP_LINES) == set(LINES)
    assert not set(lines_for(True)) & set(TOP_LINES)
    assert {'roof', 'backlight', 'side window'} == set(TOP_LINES)


def test_an_end_is_checked_level_only_below_the_roll_at_its_top() -> None:
    body = importlib.import_module('cars.coupe50').SPEC.body
    # a tall end is sampled over the whole of its panel
    assert len(level_rows(body, body.length)) == 12
    low = replace(body, crown=[(0.0, 0.84), (body.length, 0.84)], fender=[(0.0, 0.86), (body.length, 0.86)],
                  shoulder=[(0.0, 0.80), (body.length, 0.80)])
    half, _marks = section(low, low.length)
    top = max(z for _x, z in half)
    rows = level_rows(low, low.length)
    assert 0 < len(rows) < 12 and max(rows) <= top - 0.03
