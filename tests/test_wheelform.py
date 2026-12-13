"""A wheel's sidewall on rims of different sizes."""
from __future__ import annotations

import pytest

from vehicles.wheelform import TREAD_SHARE, sidewall


def test_the_narrow_rim_of_older_cars_keeps_its_sidewall() -> None:
    assert sidewall(0.56) == pytest.approx([0.56, 0.58, 0.66, 0.74, 0.84, 0.9, 0.94])


def test_a_wide_rim_leaves_a_shallow_sidewall() -> None:
    shares = sidewall(0.76)
    assert shares[0] == pytest.approx(0.76) and shares[-1] == pytest.approx(TREAD_SHARE)
    assert all(b > a for a, b in zip(shares, shares[1:]))
