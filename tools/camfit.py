"""Fit a pinhole camera to each three-quarter reference picture from landmarks marked on it, run outside Blender with SciPy.

    python tools/camfit.py coupe50          # references/coupe50/landmarks.json -> references/coupe50/cameras.json

A landmark is a point of the car whose height and place along it are read off
the side picture (in its pixels, converted by the car's ``PICTURE``), and
whose distance from the centre line is one of a few named half-widths, such
as the track at the tyres or the half-width at the headlamps, taken from the
car's spec. Each view lists the landmarks seen in it, the side each is on and
the pixel it is at. The fit solves every camera (rotation, position and focal
length) by least squares on the pixel error, and writes each camera in the
form ``vehicles.render`` reads: location, rotation (camera to world) and lens
in millimetres on a 36 mm sensor. Entries in ``cameras.json`` for views not
fitted here, such as the orthographic ``side``, are kept.

In a three-quarter view a wider car further away and a narrower one closer
project nearly alike, so the half-widths are held at the values given. With
``--free-widths`` they are solved with the cameras, which needs landmarks on
both sides of the car in more than one view to come out well conditioned.

``landmarks.json``::

    {"size": 1024, "target_z": 0.72,
     "unknowns": {"T": 0.7, "H": 0.66},
     "points": {"hubF": ["T", 218, 627], "head": ["H", 62, 490]},
     "views": {"0": {"from": [-0.78, 1.0, 0.3], "seen": [["hubF", -1, 465, 665], ["head", 1, 75, 495]]}}}

``from`` is roughly where the camera stands, as a direction from the car, to
start the fit from.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
from collections.abc import Mapping, Sequence

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

SENSOR = 36.0                                   # mm across, Blender's default


def project(camera: np.ndarray, points: np.ndarray, size: int) -> np.ndarray:
    """``points`` (n, 3) in Blender's world as pixels (n, 2) of a ``size`` square picture, rows counting down, seen by ``camera``:
    a rotation vector (world to camera), a position and a focal length in pixels. The camera looks down its -Z with +Y up."""
    rotation = Rotation.from_rotvec(camera[:3]).as_matrix()
    c = (points - camera[3:6]) @ rotation.T
    half = size / 2
    return np.stack([half + camera[6] * c[:, 0] / -c[:, 2], half - camera[6] * c[:, 1] / -c[:, 2]], 1)


def look(direction: Sequence[float], target: Sequence[float], distance: float = 9.0, focal: float = 2000.0) -> np.ndarray:
    """A camera ``distance`` from ``target`` along ``direction``, looking at it upright: the fit's starting point."""
    d = np.asarray(direction, 'd') / np.linalg.norm(direction)
    xc = np.cross((0.0, 0.0, 1.0), d)
    xc /= np.linalg.norm(xc)
    rows = np.stack([xc, np.cross(d, xc), d])
    return np.concatenate([Rotation.from_matrix(rows).as_rotvec(), np.asarray(target, 'd') + d * distance, [focal]])


def fit(points: Mapping[str, tuple[str, float, float]], unknowns: Mapping[str, float],
        views: Mapping[str, tuple[Sequence[float], Sequence[tuple[str, int, float, float]]]], size: int,
        target: Sequence[float], free: bool = False) -> tuple[dict[str, float], dict[str, np.ndarray], float]:
    """Solve the cameras, and with ``free`` the half-widths too, from their values in ``unknowns``. ``points`` gives each
    landmark's half-width name, Blender Y and Z; ``views`` each view's starting direction and its observations (landmark, side,
    u, v). Returns the half-widths, each view's camera and the root-mean-square pixel error."""
    names, keys = list(unknowns), list(views)
    n = len(names) if free else 0

    def unpack(p: np.ndarray) -> tuple[dict[str, float], dict[str, np.ndarray]]:
        widths = dict(zip(names, p[:n])) if free else dict(unknowns)
        return widths, {k: p[n + 7 * i:n + 7 * i + 7] for i, k in enumerate(keys)}

    def residuals(p: np.ndarray) -> np.ndarray:
        widths, cameras = unpack(p)
        out = []
        for k in keys:
            seen = views[k][1]
            world = np.array([(side * widths[points[n][0]], points[n][1], points[n][2]) for n, side, _u, _v in seen])
            out.append((project(cameras[k], world, size) - np.array([(u, v) for *_rest, u, v in seen])).ravel())
        return np.concatenate(out)

    start = np.concatenate([[unknowns[name] for name in names][:n]] + [look(views[k][0], target) for k in keys])
    result = least_squares(residuals, start)
    widths, cameras = unpack(result.x)
    return widths, cameras, float(np.sqrt(np.mean(result.fun ** 2)))


def blender_camera(camera: np.ndarray, size: int) -> dict:
    """``camera`` as ``vehicles.render`` reads it: location, rotation matrix camera to world, and lens in mm."""
    rotation = Rotation.from_rotvec(camera[:3]).as_matrix().T
    return {'loc': [float(v) for v in camera[3:6]], 'rot': rotation.tolist(), 'lens': float(camera[6] / size * SENSOR)}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='camfit.py', description=__doc__.split('\n')[0])
    parser.add_argument('car')
    parser.add_argument('--free-widths', action='store_true', help='solve the half-widths with the cameras')
    args = parser.parse_args(argv)
    package = importlib.import_module('cars.' + args.car)
    picture, spec = package.PICTURE, package.SPEC
    folder = os.path.join(HERE, 'references', spec.name)
    with open(os.path.join(folder, 'landmarks.json')) as handle:
        marks = json.load(handle)
    size = int(marks.get('size', 1024))
    points = {name: (unknown, spec.y(picture.s(px)), picture.z(py)) for name, (unknown, px, py) in marks['points'].items()}
    views = {k: (v['from'], [tuple(o) for o in v['seen']]) for k, v in marks['views'].items()}
    widths, cameras, rms = fit(points, marks['unknowns'], views, size, (0.0, 0.0, marks.get('target_z', 0.7)), args.free_widths)
    path = os.path.join(folder, 'cameras.json')
    found = {}
    if os.path.exists(path):
        with open(path) as handle:
            found = json.load(handle)
    found.update({k: blender_camera(c, size) for k, c in cameras.items()})
    with open(path, 'w') as handle:
        json.dump(found, handle, indent=1)
    print('camfit.py: %d views, rms %.2f px; half-widths %s; %s' % (len(cameras), rms, {k: round(v, 3) for k, v in widths.items()}, path))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
