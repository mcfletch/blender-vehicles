"""What is wrong with a trace, in words a builder can act on (:mod:`vehicles.tracecheck`)."""
from __future__ import annotations

import copy

from tools.trace import stated
from vehicles.tracecheck import problems, scale_advice

SIZE = dict(length=4.0, wheelbase=2.4, height=1.4)

#: A side view 1000 px wide at 5 mm a pixel, the car facing left with its ground at y 700.
TRACE = {'picture': 'x.png', 'mpp': 0.005, 'nose_px': 100, 'ground_py': 700, 'lines': {
    'roof': [[400, 420], [500, 420], [650, 430]],
    'windshield': [[330, 530], [400, 425]],
    'backlight': [[740, 530], [655, 432]],
    'side window': [[350, 525], [420, 445], [650, 445], [700, 530]],
    'belt': [[340, 535], [720, 535]],
    'hood': [[110, 560], [320, 530]],
    'deck': [[745, 532], [880, 545]],
    'nose': [[108, 560], [105, 600]],
    'tail': [[880, 545], [892, 600]],
    'sill': [[330, 660], [650, 660]],
    'fender line': [[130, 565], [870, 565]],
    'front arch': [[150, 660], [220, 580], [290, 660]],
    'rear arch': [[630, 660], [700, 580], [770, 660]],
    'front bumper': [[100, 605], [160, 605]],
    'rear bumper': [[840, 605], [900, 605]],
}}


def found(change: dict, body: str = 'saloon') -> str:
    trace = copy.deepcopy(TRACE)
    trace['lines'].update(change)
    return '\n'.join(problems(trace, SIZE, body, (1000, 800)))


def test_a_sound_trace_has_nothing_wrong() -> None:
    assert found({}) == ''


def test_a_line_not_traced_is_named() -> None:
    assert "'hood'" in found({'hood': []})


def test_a_point_outside_the_picture_is_named() -> None:
    assert "'sill'" in found({'sill': [[330, 660], [1200, 660]]})


def test_a_car_facing_right_is_turned_round() -> None:
    mirrored = {name: [[1000 - x, y] for x, y in line] for name, line in TRACE['lines'].items()}
    assert 'face left' in found(mirrored)


def test_a_nose_drawn_down_onto_the_bumper_is_said() -> None:
    assert 'bumper' in found({'nose': [[108, 560], [102, 640]]})


def test_a_roof_drawn_on_down_the_back_window_is_said() -> None:
    assert 'back window' in found({'roof': [[400, 420], [650, 430], [740, 525]]})


def test_a_deck_drawn_up_the_back_window_is_said() -> None:
    assert "'deck' rises" in found({'deck': [[660, 435], [745, 532], [880, 545]]})


def test_a_hatch_deck_runs_up_to_the_roof() -> None:
    assert found({'deck': [[660, 435], [745, 532], [880, 545]]}, body='hatchback') == ''


def test_a_side_window_above_the_roof_is_said() -> None:
    assert 'side window' in found({'side window': [[350, 525], [420, 400], [700, 530]]})


def test_a_scale_that_fits_is_named() -> None:
    assert 'mpp' in scale_advice(dict(length=4.4, wheelbase=2.64, height=1.54), SIZE, 0.0055)


def test_where_no_scale_fits_the_size_to_state_is_named() -> None:
    advice = scale_advice(dict(length=3.5, wheelbase=2.4, height=1.55), SIZE, 0.005)
    assert 'SIZE' in advice and 'length=3.50' in advice and 'height=1.55' in advice


def test_figures_within_a_twentieth_need_no_advice() -> None:
    assert scale_advice(dict(length=4.1, wheelbase=2.4, height=1.38), SIZE, 0.005) == ''


def test_what_a_car_module_states_is_read_without_running_it() -> None:
    source = "SIZE = dict(length=4.0, wheelbase=2.4, height=1.4)\nCHOICES = Choices(body='estate', doors=4, size=SIZE)\n"
    assert stated(source) == (dict(length=4.0, wheelbase=2.4, height=1.4), 'estate')


def test_a_back_window_traced_along_the_side_window_s_rear_edge_is_said() -> None:
    change = {'backlight': [[700, 530], [650, 445]], 'deck': [[745, 532], [880, 545]]}
    assert 'side window' in found(change)
    assert found(change, body='hatchback') == ''
