"""Where the tools look for Blender."""
from __future__ import annotations

import pathlib

import pytest

from tools import find_blender


@pytest.fixture
def home(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
    monkeypatch.delenv('BLENDER', raising=False)
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setattr(find_blender.shutil, 'which', lambda name: None)
    return tmp_path


def installed(home: pathlib.Path, name: str) -> str:
    path = home / 'opt' / name / 'blender'
    path.parent.mkdir(parents=True)
    path.touch()
    return str(path)


def test_the_variable_wins(home: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    installed(home, 'blender-5.3.1-linux-x64')
    monkeypatch.setenv('BLENDER', '/elsewhere/blender')
    assert find_blender.find() == '/elsewhere/blender'


def test_the_newest_under_opt_is_taken_where_none_is_on_the_path(home: pathlib.Path) -> None:
    installed(home, 'blender-5.3.1-linux-x64')
    newest = installed(home, 'blender-5.12.0-linux-x64')
    assert find_blender.find() == newest


def test_none_is_none(home: pathlib.Path) -> None:
    assert find_blender.find() is None
