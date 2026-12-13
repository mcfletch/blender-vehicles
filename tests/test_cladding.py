"""The outlines of wheel-arch flares and lower cladding, and an alloy wheel's spokes."""
from __future__ import annotations

import numpy as np
import pytest

from vehicles.cladding import band, flare
from vehicles.wheels import spoke

ARCH = [(0.4, 0.42), (0.47, 0.62), (0.6, 0.77), (0.83, 0.84), (1.04, 0.81), (1.18, 0.67), (1.27, 0.5)]


def test_a_flare_is_its_width_outside_the_opening_all_the_way_round() -> None:
    inner, outer = flare(ARCH, 0.09, 0.4)
    assert inner.shape == outer.shape
    over = outer[:, 1] > 0.4 + 1e-6
    assert np.linalg.norm(outer - inner, axis=1)[over] == pytest.approx(0.09, abs=0.005)
    assert inner[:, 1].min() == outer[:, 1].min() == pytest.approx(0.4)          # carried down to the sill
    top = int(np.argmax(outer[:, 1]))
    assert outer[top, 1] == pytest.approx(0.93, abs=0.01)
    assert outer[0, 0] < inner[0, 0] and outer[-1, 0] > inner[-1, 0]


def test_the_band_runs_from_one_flare_to_the_other() -> None:
    rear = [(s + 2.8, z) for s, z in ARCH]
    start, end = band(ARCH, rear, 0.09, 0.4)
    assert 1.27 < start < 1.27 + 0.11 and 3.2 - 0.11 < end < 3.2


@pytest.mark.parametrize('turn', [0.0, 1.3])
def test_a_spoke_is_a_closed_solid_from_the_hub_to_the_rim(turn: float) -> None:
    verts, faces = spoke(0.2, turn)
    reach = np.hypot(verts[:, 0], verts[:, 1])
    assert reach.min() < 0.06 and reach.max() == pytest.approx(0.2 * 0.98, abs=0.02)
    assert np.ptp(verts[:, 2]) >= 0.02
    edges: dict = {}
    for f in faces:
        for a, b in zip(f, [*f[1:], f[0]]):
            edges[(a, b)] = edges.get((a, b), 0) + 1
    assert all(n == 1 and (b, a) in edges for (a, b), n in edges.items()), 'closed, and every face turned alike'
    volume = sum(np.dot(verts[f[0]], np.cross(verts[f[i]], verts[f[i + 1]])) for f in faces for i in range(1, len(f) - 1)) / 6
    assert volume > 0, 'faces turned outward'
