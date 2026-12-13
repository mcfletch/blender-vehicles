"""Starting a car from another."""
from __future__ import annotations

import pathlib
import shutil

import pytest

from tools.new_car import HERE, derived_car, new_car


def test_the_copy_is_renamed_throughout(tmp_path: pathlib.Path) -> None:
    shutil.copytree(HERE / 'cars' / 'muscle68', tmp_path / 'cars' / 'muscle68')
    made = new_car('wagon64', 'muscle68', tmp_path)
    text = ''.join(p.read_text() for p in made.glob('*.py'))
    assert "name='wagon64'" in text and "prefix='wagon'" in text and 'from cars.wagon64 import' in text
    assert 'cars.muscle68' not in text and 'NO_REFERENCE' not in text


@pytest.mark.parametrize('name, source', [('Wagon', 'muscle68'), ('wagon64', 'nothing99'), ('muscle68', 'muscle68')])
def test_a_bad_name_or_source_is_refused(name: str, source: str) -> None:
    with pytest.raises(ValueError):
        new_car(name, source)


def test_the_copy_leaves_its_choices_and_size_to_be_stated(tmp_path: pathlib.Path) -> None:
    shutil.copytree(HERE / 'cars' / 'coupe50', tmp_path / 'cars' / 'coupe50')
    text = (new_car('wagon64', 'coupe50', tmp_path) / '__init__.py').read_text()
    for stated in ('seat_style=', 'upholstery=', 'headrests=', 'wheel_style=', 'shifter=', 'pedals=', 'SIZE ='):
        assert stated not in text
    compile(text, 'wagon64', 'exec')


def test_a_derived_car_is_two_small_files_with_its_choices_left_to_state(tmp_path: pathlib.Path) -> None:
    made = derived_car('cab58', tmp_path)
    assert sorted(p.name for p in made.iterdir()) == ['__init__.py', 'fittings.py']
    text = (made / '__init__.py').read_text()
    compile(text, 'cab58', 'exec')
    assert "load('cab58', CHOICES)" in text and 'from cars.cab58 import CHOICES' in (made / 'fittings.py').read_text()
    for stated in ("body='?'", 'doors=0', 'year=0', "paint='?'", 'length=0, wheelbase=0, height=0'):
        assert stated in text
    with pytest.raises(ValueError):
        derived_car('cab58', tmp_path)
