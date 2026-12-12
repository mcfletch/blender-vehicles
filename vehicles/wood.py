"""A picture of woodgrain, for a band of it along a car. NumPy alone."""
from __future__ import annotations

import numpy as np

__all__ = ['grain']


def grain(width: int, height: int, seed: int = 7) -> np.ndarray:
    """``(height, width, 4)`` of 0 to 1: dark walnut with its lines running along the width, repeating across it."""
    random = np.random.default_rng(seed)
    x = np.linspace(0.0, 2 * np.pi, width, endpoint=False)[None, :]
    y = np.linspace(0.0, 1.0, height)[:, None]
    bend = np.zeros((height, width))
    for k in range(1, 6):               # whole waves, so that the picture's two ends meet
        phase, lift = random.uniform(0, 2 * np.pi, 2)
        bend += np.sin(k * x + phase + 4 * y * random.uniform() + lift) * random.uniform(0.01, 0.06) / k
    shade = np.zeros((height, width))
    for lines, weight in ((5.0, 0.5), (13.0, 0.3), (37.0, 0.2)):
        shade += weight * np.sin(2 * np.pi * lines * (y + bend) + random.uniform(0, 2 * np.pi))
    shade = 0.5 + 0.5 * shade + random.normal(0.0, 0.03, (height, width))
    dark, light = np.array((0.09, 0.035, 0.012)), np.array((0.36, 0.17, 0.06))
    pixels = np.ones((height, width, 4), np.float32)
    pixels[..., :3] = dark + np.clip(shade, 0.0, 1.0)[..., None] * (light - dark)
    return pixels
