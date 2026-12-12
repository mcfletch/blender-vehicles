"""The grain of a seat covering, as a tiling normal map, and the projection that lays it on a seat.

The grain is relief only, so a seat's colour stays one value a game can change.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

__all__ = ['KINDS', 'TILE', 'box_uv', 'normal_map']

#: The side of one repeat of a map, metres.
TILE = 0.12

#: The coverings, the values of ``Interior.upholstery``.
KINDS = ('vinyl', 'cloth', 'leather')

#: Pebbles (or threads, for cloth) along one repeat, and the depth between them in metres.
_GRAIN = {'leather': (30, 0.00040), 'vinyl': (46, 0.00016), 'cloth': (48, 0.00030)}


def _pebbles(size: int, cells: int, seed: int) -> np.ndarray:
    """Heights 0 to 1 of irregular pebbles with creases between them: one point in each of ``cells`` squared cells, and each
    pixel's height how much nearer it is to its nearest point than to the next."""
    jitter = np.random.default_rng(seed).uniform(0.1, 0.9, (cells, cells, 2))
    at = (np.arange(size) + 0.5) * cells / size
    u, v = np.meshgrid(at, at)
    home_u, home_v = u.astype(int), v.astype(int)
    nearest = np.full((size, size), np.inf)
    second = np.full((size, size), np.inf)
    for dv in (-2, -1, 0, 1, 2):
        for du in (-2, -1, 0, 1, 2):
            cell_u, cell_v = home_u + du, home_v + dv
            point = jitter[cell_v % cells, cell_u % cells]
            distance = np.hypot(u - cell_u - point[..., 0], v - cell_v - point[..., 1])
            second = np.minimum(second, np.maximum(distance, nearest))
            nearest = np.minimum(nearest, distance)
    edge = np.clip((second - nearest) / 0.45, 0.0, 1.0)
    return edge * edge * (3.0 - 2.0 * edge)


def _weave(size: int, threads: int) -> np.ndarray:
    """Heights 0 to 1 of a plain weave: threads passing over and under each other in turn."""
    at = (np.arange(size) + 0.5) * threads / size
    u, v = np.meshgrid(at, at)
    across, along = np.abs(np.sin(np.pi * u)), np.abs(np.sin(np.pi * v))
    warp = across * (0.6 + 0.4 * along)
    weft = along * (0.6 + 0.4 * across)
    return np.where((u.astype(int) + v.astype(int)) % 2 == 0, warp, weft)


def normal_map(kind: str, size: int = 256) -> np.ndarray:
    """The normal map of covering ``kind``, ``[row, column, (r, g, b)]`` in 0 to 1, rows running up ``v``."""
    cells, depth = _GRAIN[kind]
    height = depth * (_weave(size, cells) if kind == 'cloth' else _pebbles(size, cells, seed=KINDS.index(kind)))
    pixel = TILE / size
    du = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / (2.0 * pixel)
    dv = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / (2.0 * pixel)
    normal = np.stack([-du, -dv, np.ones_like(du)], axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    return 0.5 * normal + 0.5


def box_uv(point: Sequence[float], normal: Sequence[float]) -> tuple[float, float]:
    """``point`` seen square on from whichever side of a box ``normal`` faces most, in the units of ``point``."""
    axis = max(range(3), key=lambda k: abs(normal[k]))
    first, second = (axis + 1) % 3, (axis + 2) % 3
    return (point[first] if normal[axis] > 0 else -point[first]), point[second]
