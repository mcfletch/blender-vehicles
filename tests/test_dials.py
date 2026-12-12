"""The instrument atlas: one picture holding every dial face."""
from __future__ import annotations

import numpy as np

from vehicles.dials import FONT, KINDS, atlas


def test_each_dial_has_its_own_square_of_the_picture_with_marks_on_it() -> None:
    pixels, rects = atlas(['speed', 'fuel', 'temperature'], (0.6, 1.0, 0.8))
    assert pixels.shape[2] == 4 and len(rects) == 3
    seen = np.zeros(pixels.shape[:2], int)
    for x, y, w, h in rects:
        seen[y:y + h, x:x + w] += 1
        face = pixels[y:y + h, x:x + w, :3]
        assert face.max() > 0.5 and np.median(face) < 0.2      # lit marks on a dark face
    assert seen.max() == 1


def test_every_kind_has_a_range_a_sweep_and_a_face() -> None:
    for kind, dial in KINDS.items():
        assert dial.low < dial.high and 0 < dial.sweep <= 300, kind
        pixels, _rects = atlas([kind], (1.0, 1.0, 1.0))
        assert pixels[..., :3].max() > 0.5, kind


def test_the_speedometer_reads_in_kilometres_an_hour() -> None:
    speed = KINDS['speed']
    assert (speed.unit, speed.letters, speed.high) == ('km/h', 'KM/H', 200.0)
    assert [float(v) for v in speed.figures] == [0, 40, 80, 120, 160, 200]


def test_every_figure_and_letter_of_a_face_can_be_drawn() -> None:
    assert not {character for dial in KINDS.values() for text in [dial.letters, *dial.figures] for character in text} - set(FONT)
