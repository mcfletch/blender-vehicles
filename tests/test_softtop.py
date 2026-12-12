"""A convertible's folding top and standalone windshield frame: their shapes, outside Blender."""
from __future__ import annotations

import importlib
from collections import Counter
from dataclasses import replace

import numpy as np
import pytest

from vehicles.greenhouse import Greenhouse
from vehicles.softtop import LEVELS, SoftTopShape, frame_mesh, weights
from vehicles.spec import OpenTop, SoftTop

#: A greenhouse to hang a top on: the coupe's, made a convertible.
CABIN = replace(importlib.import_module('cars.coupe50').SPEC.cabin, open_top=OpenTop(soft_top=SoftTop()))


@pytest.fixture(scope='module')
def shape() -> SoftTopShape:
    return SoftTopShape(Greenhouse(CABIN))


def _open_edges(faces: list) -> int:
    edges = Counter(frozenset(pair) for f in faces for pair in zip(f, [*f[1:], f[0]]))
    return sum(n != 2 for n in edges.values())


def test_the_raised_top_spans_the_header_to_the_back_windows_foot(shape: SoftTopShape) -> None:
    outer = shape.pose('raised')[0]
    house = Greenhouse(CABIN)
    middle = outer.shape[1] // 2
    header = house.roof()[0]
    assert outer[0, middle] == pytest.approx(header[len(header) // 2], abs=1e-6)
    foot = house.backlight()[0]
    assert outer[-1, middle] == pytest.approx(foot[len(foot) // 2], abs=1e-6)


def test_the_top_is_a_closed_shell_with_a_window_let_into_the_back(shape: SoftTopShape) -> None:
    for level in range(len(LEVELS)):
        verts, faces, glazed = shape.mesh('raised', level)
        assert len(verts) == len(shape.mesh('stowed', level)[0])
        assert not _open_edges(faces)
        if level == 0:
            assert any(glazed) and not all(glazed)


def test_each_coarser_level_has_fewer_faces(shape: SoftTopShape) -> None:
    counts = [len(shape.mesh('raised', level)[1]) for level in range(len(LEVELS))]
    assert all(b < a for a, b in zip(counts, counts[1:])), counts
    assert counts[0] < 4000


def test_stowed_it_is_a_low_stack_behind_the_seats(shape: SoftTopShape) -> None:
    stowed = shape.pose('stowed')[0]
    foot_s, foot_z = CABIN.backlight[0]
    x, s, z = stowed[..., 0], stowed[..., 1], stowed[..., 2]
    length = shape.length / SoftTop().folds
    assert s.min() > foot_s - length - 0.15 and s.max() < foot_s + 0.2
    # the middle of the folded stack is a few layers high
    middle = stowed[:, stowed.shape[1] // 2, 2]
    assert middle.max() - middle.min() < SoftTop().folds * SoftTop().layer + 0.05
    assert z.max() < CABIN.windshield[1][1] - 0.1
    assert np.abs(x).max() <= np.abs(shape.pose('raised')[0][..., 0]).max() + 1e-6


def test_it_stows_behind_and_below_the_back_windows_foot_where_asked() -> None:
    cabin = replace(CABIN, open_top=OpenTop(soft_top=SoftTop(stow=(0.3, 0.1))))
    shape = SoftTopShape(Greenhouse(cabin))
    foot_s, foot_z = cabin.backlight[0]
    stowed = shape.pose('stowed')[0]
    each = shape.length / shape.top.folds
    # the stack is as long as one fold, straight across however the raised top curves in plan
    assert stowed[..., 1].min() > foot_s + 0.3 - each - 0.08
    assert stowed[..., 1].max() < foot_s + 0.3 + 0.08
    assert stowed[:, stowed.shape[1] // 2, 2].max() < foot_z + 0.03                     # no higher than a tonneau
    # raised, the top is where it was
    assert shape.pose('raised')[0] == pytest.approx(SoftTopShape(Greenhouse(CABIN)).pose('raised')[0])


def test_folding_keeps_the_fabric_its_length(shape: SoftTopShape) -> None:
    def run(name: str) -> float:
        points = shape.pose(name)[0]
        line = points[:, points.shape[1] // 2, 1:]
        return float(np.hypot(*np.diff(line, axis=0).T).sum())

    for name in ('half', 'stowed'):
        assert run(name) == pytest.approx(run('raised'), rel=0.15), name


def test_half_way_it_stands_behind_the_seats_over_the_stack(shape: SoftTopShape) -> None:
    half, stowed = shape.pose('half')[0], shape.pose('stowed')[0]
    assert half[..., 2].max() > stowed[..., 2].max() + 0.1
    assert half[..., 1].min() > CABIN.backlight[0][0] - 0.6
    # it folds down towards the stack and never stands up over where the raised top was
    assert half[..., 2].max() <= shape.pose('raised')[0][..., 2].max()


def test_a_games_one_number_drives_both_targets() -> None:
    assert weights(0.0) == (0.0, 0.0)
    assert weights(0.5) == (1.0, 0.0)
    assert weights(1.0) == (0.0, 1.0)
    assert weights(0.75) == (0.5, 0.5)


def test_the_windshield_frame_is_one_solid_ring_round_the_glass() -> None:
    house = Greenhouse(CABIN)
    verts, faces = frame_mesh(house, 0.045, 0.035)
    assert not _open_edges(faces)
    pane = house.windshield()
    points = np.array(verts)
    assert points[:, 2].max() >= pane[..., 2].max() and points[:, 2].min() <= pane[..., 2].min() + 0.02
    assert points[:, 0].max() >= pane[..., 0].max()
    # the section is as wide and as deep as asked
    ring = points[:8]
    spread = np.linalg.norm(ring[:, None] - ring[None, :], axis=-1).max()
    assert spread == pytest.approx(np.hypot(0.045, 0.035), rel=0.25)
