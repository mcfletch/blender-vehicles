"""The roof's line against the back window's."""
from __future__ import annotations

import pytest

from vehicles.profile import at
from vehicles.rooflines import back_window_under, trim_after

FASTBACK = [(1.7, 1.40), (2.2, 1.50), (2.8, 1.49), (3.2, 1.40), (3.6, 1.28), (3.9, 1.17)]


def test_the_roof_ends_at_the_back_window_s_header() -> None:
    trimmed = trim_after(FASTBACK, 3.0)
    assert trimmed[-1] == pytest.approx((3.0, at(FASTBACK, 3.0))) and trimmed[:3] == FASTBACK[:3]
    assert trim_after(FASTBACK, 3.89) == FASTBACK and trim_after(FASTBACK, 4.2) == FASTBACK


def test_a_roof_traced_on_over_the_back_window_puts_the_glass_under_it() -> None:
    foot, header = back_window_under(FASTBACK, ((3.4, 1.17), (2.95, 1.42)))
    assert foot == pytest.approx((3.9, 1.158))
    assert header[0] >= 2.95 and header[1] == pytest.approx(at(FASTBACK, header[0]) - 0.012)
    for share in (0.25, 0.5, 0.75):
        s = header[0] + share * (foot[0] - header[0])
        chord = header[1] + share * (foot[1] - header[1])
        assert at(FASTBACK, s) - 0.012 - chord <= 0.031


def test_a_back_window_traced_down_to_the_roof_s_end_is_left_as_traced() -> None:
    assert back_window_under(FASTBACK, ((3.85, 1.17), (2.95, 1.42))) is None
