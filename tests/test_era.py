"""What a car's year and power choose for it."""
from __future__ import annotations

import pytest

from vehicles.derive import Choices
from vehicles.era import style


def _choices(**change) -> Choices:
    return Choices(**{'body': 'saloon', 'doors': 4, 'year': 1979, 'paint': '#ffffff', **change})


def test_an_older_car_keeps_round_lamps_and_bars() -> None:
    made = style(_choices(year=1965))
    assert (made.headlamps, made.tail_lamps, made.bumpers, made.wheels) == ('round', 'upright', 'chrome', 'bowl')
    assert (made.handles, made.mirrors, made.dash, made.grille) == ('bar', 'round', 'dials', True)
    assert style(_choices()).bumpers == 'plastic' and style(_choices()).wheels == 'dish'


def test_an_electric_car_of_the_2020s_is_smooth() -> None:
    made = style(_choices(year=2024, power='electric'))
    assert (made.headlamps, made.tail_lamps, made.bumpers, made.wheels) == ('blade', 'bar', 'body', 'aero')
    assert (made.handles, made.mirrors, made.dash) == ('flush', 'pod', 'screens')
    assert not made.grille and not made.exhaust and not made.badges


def test_a_petrol_car_of_the_2020s_keeps_its_grille_and_pipe() -> None:
    made = style(_choices(year=2024))
    assert made.grille and made.exhaust and made.badges and made.handles == 'bar' and made.wheels == 'dish'
    assert made.bumpers == 'body' and made.mirrors == 'pod'


def test_what_the_builder_states_is_kept() -> None:
    made = style(_choices(year=2024, power='electric', headlamps='rectangular', tail_lamps='wide', bumpers='plastic',
                          wheels='dish', handles='bar', mirrors='round', dash='dials'))
    assert (made.headlamps, made.tail_lamps, made.bumpers, made.wheels, made.handles, made.mirrors, made.dash) == (
        'rectangular', 'wide', 'plastic', 'dish', 'bar', 'round', 'dials')


@pytest.mark.parametrize('choice', ['power', 'headlamps', 'tail_lamps', 'wheels', 'handles', 'mirrors', 'dash'])
def test_a_choice_that_is_none_of_them_is_refused(choice: str) -> None:
    with pytest.raises(ValueError, match=choice):
        _choices(**{choice: 'steam'})


def test_a_roof_colour_is_a_colour() -> None:
    assert _choices(roof='#101010').roof == '#101010'
    with pytest.raises(ValueError, match='roof'):
        _choices(roof='black')


def test_between_1985_and_the_rounded_years_the_mirrors_are_boxes() -> None:
    made = style(_choices(year=1990))
    assert (made.mirrors, made.bumpers, made.headlamps) == ('box', 'plastic', 'round')


def test_a_utility_s_bumpers_stay_apart_to_carry_its_cladding() -> None:
    assert style(_choices(body='utility', year=2024)).bumpers == 'plastic'
    assert style(_choices(body='utility', year=2024, cladding=False)).bumpers == 'body'


def test_an_electric_car_s_wheels_are_discs_unless_stated() -> None:
    assert _choices(year=2024, power='electric').hubcap == 'aero'
    assert _choices(body='utility', year=2024, power='electric').hubcap == 'aero'
    assert _choices(year=2024, power='electric', wheels='alloy').hubcap == 'alloy'
