"""The gate's command line: what it asks Blender to do, over how many cars."""
from __future__ import annotations

import pytest

from tools import check


def test_a_full_gate_renders_and_checks() -> None:
    command = check.command('blender', 'coupe50', '/tmp/o')
    assert command[command.index('--') + 1:] == ['coupe50', '--check', '--out', '/tmp/o', '--render', '--export']


def test_a_quick_gate_draws_only_the_outlines_the_traced_lines_need() -> None:
    command = check.command('blender', 'coupe50', '/tmp/o', quick=True)
    assert command[command.index('--') + 1:] == ['coupe50', '--check', '--out', '/tmp/o', '--edges', '--export']


def test_asking_for_pictures_renders_those_and_judges_nothing() -> None:
    command = check.command('blender', 'coupe50', '/tmp/o', views=['close_seats', 'doors_open'])
    assert command[command.index('--') + 1:] == ['coupe50', '--check', '--out', '/tmp/o', '--render', '--only', 'close_seats',
                                                 'doors_open']


def test_every_car_is_gated_and_one_failure_fails_the_run(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    asked = []

    def gate(blender: str, car: str, out: str, quick: bool, views: list[str]) -> tuple[int, str]:
        asked.append((car, quick))
        return (1, 'check.py: %s: 2 of 9 checks fail' % car) if car == 'muscle68' else (0, 'check.py: %s: 0 fail' % car)

    monkeypatch.setenv('BLENDER', 'blender')
    monkeypatch.setattr(check, 'gate', gate)
    assert check.main(['--all', '--quick']) == 1
    assert sorted(asked) == [(car, True) for car in check.cars()]
    lines = capsys.readouterr().out.splitlines()
    assert [line.split(':')[1].strip() for line in lines] == check.cars()      # reported in order, however they finish


def test_one_output_directory_cannot_take_several_cars(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('BLENDER', 'blender')
    with pytest.raises(SystemExit):
        check.main(['coupe50', 'muscle68', '--out', '/tmp/o'])
