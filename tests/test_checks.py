"""The judgement of what was measured on a built car, on measurements written by hand."""
from __future__ import annotations

from types import SimpleNamespace

from cars.coupe50 import SPEC
from vehicles.checks import judge

SOUND: dict = {
    'names': [], 'windshield': [(x / 10, 1.3) for x in range(-6, 7)],
    'backlight': [(x / 10, 1.3 + 0.01 * (6 - abs(x))) for x in range(-6, 7)],
    'crest': [(0.4, 1.0), (0.45, 1.0), (0.5, 1.0)], 'creases_smoothed': 0, 'holes': [], 'cowl_holes': [],
    'doorway': [], 'posts': [], 'door_tops': [],
    'broken_posts': [], 'bare_underside': [], 'chassis_triangles': 100,
    'low_headliner': 0.0, 'sheets': [], 'ledges': [], 'cut_under_smoothing': [],
    'ends': [0.1, 0.1], 'buried': {}, 'twist': [0.0], 'folded': [0.0], 'wheel_touches': [], 'wheel_clearance': 0.1, 'recline': {},
    'lights': [], 'lamps': {}, 'dials': ['speed', 'fuel'], 'footwell': [0.5], 'short_frames': [], 'open_panels': [],
    'door_clashes': [], 'bay_glass': [], 'bridged_lines': [], 'handles_off': [], 'uncarried': [], 'window_gaps': [],
    'thick_doors': [], 'pad_cut': [],
    'head': {'clearance': 0.3, 'nearest': 'van.cabin', 'up': None}, 'hang': {'below': 0.0, 'part': None},
}


def _failed(**changed: object) -> set[str]:
    module = SimpleNamespace(SPEC=SPEC)
    before = {f.check for f in judge(SOUND, module) if not f.ok}
    return {f.check for f in judge({**SOUND, **changed}, module) if not f.ok} - before


def test_a_blind_tail_has_no_back_window_to_judge() -> None:
    module = SimpleNamespace(SPEC=SPEC)
    checks = [f.check for f in judge({**SOUND, 'backlight': None}, module)]
    assert 'back window narrows upward' not in checks and 'windshield header is one arc' in checks


def test_each_fault_of_a_door_or_a_load_bay_is_found() -> None:
    assert _failed(short_frames=[('slide_right', 0.2)]) == {'each framed door reaches the top of its frame'}
    assert _failed(thick_doors=[('left', 0.26, 1.8, 0.5)]) == {'no door is deeper than a door'}
    assert _failed(open_panels=['van.door.left.panel']) == {'door panels are solid'}
    assert _failed(door_clashes=[('slide_right', 1.0, 4)]) == {'a sliding door runs clear of the body'}
    assert _failed(bay_glass=['van.glass.side']) == {'the load bay is blind'}
    assert _failed(bridged_lines=[('slide_right', 3.0, 1.7)]) == {'every door\'s shut line reads all round'}
    assert _failed(handles_off=[('slide_right', 0.1)]) == {'the sliding door\'s handle is level with the cab door\'s'}
    assert _failed(uncarried=[('slide_right', [1.2])]) == {'an open sliding door is carried at two heights or more'}
    assert _failed(window_gaps=[('left', 1.9, 1.7)]) == {'each framed door is closed round its window'}


def test_a_hole_beside_the_foot_of_the_windshield_is_found() -> None:
    assert 'no hole beside the foot of the windshield' in _failed(cowl_holes=[(-0.71, 1.32)])


def test_roof_lining_below_the_belt_is_found() -> None:
    assert _failed(low_headliner=0.02) == {'the headliner stays above the belt'}
