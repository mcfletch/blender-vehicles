"""How far a render's edges are from the lines traced on a reference picture."""
from __future__ import annotations

import numpy as np
import pytest

from vehicles.contours import LINES, lines_for, measure


def _box(x0: int, y0: int, x1: int, y1: int) -> np.ndarray:
    picture = np.ones((100, 100, 3))
    picture[y0:y1, x0:x1] = (0.2, 0.5, 0.3)
    return picture


def test_a_line_on_an_edge_is_at_no_distance_from_it() -> None:
    found = measure(_box(20, 30, 80, 70), {'top': [(25, 30), (75, 30)]})
    assert found['top'].far <= 1.0


def test_a_line_off_its_edge_is_measured_where_it_strays() -> None:
    found = measure(_box(20, 30, 80, 70), {'top': [(25, 30), (50, 30), (75, 20)]})
    assert found['top'].far == pytest.approx(7.0, abs=1.5)      # nine tenths of the line is within this
    assert found['top'].at[0] == pytest.approx(75, abs=2)


def test_a_line_with_no_edge_near_it_is_far() -> None:
    assert measure(_box(20, 30, 80, 70), {'roof': [(25, 5), (75, 5)]})['roof'].far > 20


def test_a_body_with_no_lid_behind_its_back_window_has_no_deck_to_trace() -> None:
    assert set(lines_for(open_top=False, lid=True)) == set(LINES)
    assert set(lines_for(open_top=False, lid=False)) == set(LINES) - {'deck'}
