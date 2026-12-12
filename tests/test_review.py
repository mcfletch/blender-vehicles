"""The reviewer's contact sheet: every picture of a car, numbered."""
from __future__ import annotations

import pathlib

import pytest
from PIL import Image

from tools.review import CELL, PICTURES, sheets


def _render(directory: pathlib.Path, name: str) -> None:
    Image.new('RGBA', (64, 64), (200, 20, 20, 255)).save(directory / (name + '.png'))


def test_the_pictures_a_car_has_are_numbered_in_order_over_as_few_sheets_as_hold_them(tmp_path: pathlib.Path) -> None:
    for name in PICTURES[:8]:
        _render(tmp_path, name)
    made = sheets(tmp_path)
    assert [[label for label, _path in tiles] for _sheet, tiles in made] == [
        ['%d %s' % (k + 1, name) for k, name in enumerate(PICTURES[:6])],
        ['%d %s' % (k + 7, name) for k, name in enumerate(PICTURES[6:8])]]
    assert Image.open(made[0][0]).size == (3 * CELL, 2 * CELL)


def test_a_car_with_no_pictures_has_nothing_to_review(tmp_path: pathlib.Path) -> None:
    with pytest.raises(FileNotFoundError, match='check.py'):
        sheets(tmp_path)
