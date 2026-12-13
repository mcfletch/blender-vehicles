"""A side picture drawn short of its type's length is made up in the overhangs."""
from __future__ import annotations

import pytest

from vehicles.proportion import Stretch, to_length, traced_to_built


def test_the_overhangs_take_up_the_length_and_the_middle_keeps_its_shape() -> None:
    stretch = to_length(front=0.3, rear=3.9, length=4.3, target=4.8, slack=0.05)
    assert stretch is not None
    assert stretch(0.0) == pytest.approx(0.0) and stretch(4.3) == pytest.approx(4.8)
    # each overhang takes its share: 0.3 and 0.4 of 0.7
    assert stretch(0.3) == pytest.approx(0.3 + 0.5 * 3 / 7) and stretch.shift == pytest.approx(0.5 * 3 / 7)
    assert stretch(2.0) - stretch(1.0) == pytest.approx(1.0)
    assert stretch(-0.1) < 0.0 and stretch(4.4) > 4.8


def test_a_picture_within_the_gates_slack_is_left_alone() -> None:
    assert to_length(front=0.3, rear=3.9, length=4.65, target=4.8, slack=0.05) is None
    assert to_length(front=0.3, rear=3.9, length=4.3, target=None, slack=0.05) is None
    assert to_length(front=0.3, rear=3.9, length=4.9, target=4.3, slack=0.05) is None, 'a long one is not squeezed'



def test_traced_points_are_carried_to_where_the_build_has_them() -> None:
    stretch = Stretch(((0.0, -0.2), (0.3, 0.3), (3.9, 3.9), (4.3, 4.6)))
    points = traced_to_built([(100.0, 5.0), (300.0, 6.0), (530.0, 7.0)], nose_px=100.0, mpp=0.01, stretch=stretch.knots)
    assert points == [pytest.approx((80.0, 5.0)), pytest.approx((300.0, 6.0)), pytest.approx((560.0, 7.0))]
    assert traced_to_built([(5.0, 6.0)], 100.0, 0.01, ()) == [(5.0, 6.0)]
