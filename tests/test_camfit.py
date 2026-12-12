"""The camera fit: a camera recovered from the pixels its own landmarks project to."""
from __future__ import annotations

import importlib.util
import pathlib

import numpy as np
import pytest

_spec = importlib.util.spec_from_file_location('camfit', pathlib.Path(__file__).resolve().parent.parent / 'tools' / 'camfit.py')
camfit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(camfit)

POINTS = {'hubF': ('T', 1.08, 0.34), 'hubR': ('T', -1.33, 0.34), 'gndF': ('T', 1.08, 0.0), 'gndR': ('T', -1.33, 0.0),
          'head': ('H', 1.76, 0.90), 'tail': ('L', -1.95, 0.82)}
WIDTHS = {'T': 0.70, 'H': 0.66, 'L': 0.80}


def _seen(camera: np.ndarray) -> list[tuple[str, int, float, float]]:
    seen = []
    for name, (key, y, z) in POINTS.items():
        for side in (-1, 1):
            u, v = camfit.project(camera, np.array([(side * WIDTHS[key], y, z)]), 1024)[0]
            seen.append((name, side, float(u), float(v)))
    return seen


def test_look_points_the_camera_at_its_target() -> None:
    camera = camfit.look((-0.8, 1.0, 0.3), (0.0, 0.0, 0.72))
    assert camfit.project(camera, np.array([(0.0, 0.0, 0.72)]), 1024)[0] == pytest.approx((512.0, 512.0))


def test_fit_recovers_a_camera_from_its_own_landmarks() -> None:
    truth = camfit.look((-0.75, 0.9, 0.25), (0.1, -0.1, 0.65), distance=7.0, focal=2300.0)
    widths, cameras, rms = camfit.fit(POINTS, WIDTHS, {'0': ((-0.8, 1.0, 0.3), _seen(truth))}, 1024, (0.0, 0.0, 0.72))
    assert rms < 1e-3
    assert widths == WIDTHS
    assert camfit.project(cameras['0'], np.array([(0.3, 0.2, 1.0)]), 1024)[0] == pytest.approx(
        camfit.project(truth, np.array([(0.3, 0.2, 1.0)]), 1024)[0], abs=1e-2)


def test_blender_camera_gives_the_lens_on_a_36_mm_sensor_and_rotation_camera_to_world() -> None:
    camera = camfit.look((0.0, 1.0, 0.0), (0.0, 0.0, 0.0), distance=5.0, focal=1024.0)
    blender = camfit.blender_camera(camera, 1024)
    assert blender['lens'] == pytest.approx(36.0)
    assert blender['loc'] == pytest.approx([0.0, 5.0, 0.0])
    # the camera looks down its own -Z: in the world, towards -Y
    assert np.asarray(blender['rot'])[:, 2] == pytest.approx([0.0, 1.0, 0.0])
