"""The grain of the seat coverings: tiling normal maps, and the projection that lays them on a seat."""
from __future__ import annotations

import numpy as np
import pytest

from vehicles.grain import KINDS, box_uv, normal_map


@pytest.mark.parametrize('kind', KINDS)
def test_a_map_holds_unit_normals_that_lean_out_of_the_surface(kind: str) -> None:
    normals = normal_map(kind, 128) * 2.0 - 1.0
    assert normals.shape == (128, 128, 3)
    assert np.linalg.norm(normals, axis=2) == pytest.approx(1.0, abs=1e-5)
    assert normals[..., 2].min() > 0.5
    assert np.abs(normals[..., :2]).mean() > 0.02          # and the grain can be seen


@pytest.mark.parametrize('kind', KINDS)
def test_a_map_tiles_without_a_seam(kind: str) -> None:
    normals = normal_map(kind, 128)
    for axis in (0, 1):
        steps = np.abs(normals - np.roll(normals, 1, axis=axis)).mean(axis=(1 - axis, 2))
        assert steps[0] <= 1.5 * steps.max(initial=0.0, where=np.arange(128) > 0)


def test_each_covering_has_a_grain_of_its_own_and_the_same_every_time() -> None:
    assert set(KINDS) == {'vinyl', 'cloth', 'leather'}
    assert np.array_equal(normal_map('leather', 64), normal_map('leather', 64))
    for one, other in (('leather', 'vinyl'), ('vinyl', 'cloth'), ('cloth', 'leather')):
        assert np.abs(normal_map(one, 64) - normal_map(other, 64)).mean() > 0.01


@pytest.mark.parametrize('axis', range(3))
@pytest.mark.parametrize('sign', (-1.0, 1.0))
def test_the_projection_lies_flat_on_each_side_and_is_never_mirrored(axis: int, sign: float) -> None:
    normal = np.zeros(3)
    normal[axis] = sign
    along = [np.eye(3)[k] for k in range(3) if k != axis]
    origin = np.array(box_uv((0.0, 0.0, 0.0), normal))
    steps = [np.array(box_uv(tuple(a), normal)) - origin for a in along]
    assert [np.linalg.norm(step) for step in steps] == pytest.approx([1.0, 1.0])     # metre for metre
    turned = steps[0][0] * steps[1][1] - steps[0][1] * steps[1][0]
    assert turned * np.dot(np.cross(*along), normal) > 0
