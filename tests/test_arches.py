"""The outline a wheel opening is cut with, :func:`vehicles.profile.arch_opening`."""
from __future__ import annotations

from vehicles.profile import arch_opening

BOTTOM = ((0.0, 0.5), (0.3, 0.41), (4.0, 0.41))
ARCH = [(0.32, 0.43), (0.74, 0.84), (1.17, 0.50)]          # its feet traced a little above the body's underside


def test_an_opening_reaches_below_the_body_at_both_ends() -> None:
    cut = arch_opening(ARCH, BOTTOM)
    assert cut[0][0] == ARCH[0][0] and cut[0][1] <= 0.41 - 0.04
    assert cut[-1][0] == ARCH[-1][0] and cut[-1][1] <= 0.41 - 0.04
    assert max(z for _s, z in cut) >= 0.84 - 1e-9


def test_an_arch_already_below_the_body_is_cut_as_it_is() -> None:
    low = [(0.32, 0.2), (0.74, 0.84), (1.17, 0.2)]
    cut = arch_opening(low, BOTTOM)
    assert (cut[0], cut[-1]) == (low[0], low[-1])
