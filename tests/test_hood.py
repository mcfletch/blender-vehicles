"""A hood with creases and a centre ridge (:class:`vehicles.spec.HoodForm`)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from cars.coupe50 import SPEC
from vehicles.profile import at, grille_point
from vehicles.spec import Grille, HoodForm
from vehicles.surface import section

BODY = replace(SPEC.body, hood_form=None)
S = 0.6                                             # a station on the hood, clear of the nose and the cowl
CREASED = replace(BODY, hood_form=HoodForm())
RIDGED = replace(BODY, hood_form=HoodForm(ridge=0.4, step=0.015))


def heights(body, s: float = S):
    """The hood's height at each share of its half-width, from the section."""
    half, marks = section(body, s)
    edge = half[marks['lip_in']]
    hood = half[marks['lip_in']:][::-1]
    xs, zs = [x for x, _z in hood], [z for _x, z in hood]
    return lambda share: float(np.interp(share * edge[0], xs, zs)), edge[1]


def test_a_creased_hood_is_flatter_in_its_middle_and_keeps_its_height_and_edge() -> None:
    dome, edge = heights(BODY)
    creased, creased_edge = heights(CREASED)
    assert creased(0.0) == pytest.approx(dome(0.0)) and creased_edge == pytest.approx(edge)
    assert creased(0.0) - creased(0.5) < 0.4 * (dome(0.0) - dome(0.5))


def test_the_hood_turns_sharply_at_its_crease() -> None:
    z, _edge = heights(CREASED)
    crease = _crease_share(CREASED, S)
    inside = z(crease - 0.1) - z(crease)
    outside = z(crease) - z(crease + 0.1)
    assert outside > 2.5 * inside > 0


def test_a_ridge_stands_on_the_middle_of_the_hood_with_a_step_at_its_side() -> None:
    z, _edge = heights(RIDGED)
    dome, _edge = heights(BODY)
    assert z(0.0) - z(0.35) < 0.35 * (dome(0.0) - dome(0.35))
    assert z(0.4) - z(0.45) > 0.012


def test_every_station_has_the_same_number_of_points() -> None:
    for body in (CREASED, RIDGED):
        assert len({len(section(body, float(s))[0]) for s in np.linspace(0.0, body.length, 40)}) == 1


def test_the_deck_keeps_its_round_top() -> None:
    s = BODY.length - 0.6
    for share in (0.2, 0.6):
        assert heights(CREASED, s)[0](share) == pytest.approx(heights(BODY, s)[0](share), abs=0.006)


def test_a_body_with_no_form_is_as_before() -> None:
    half, marks = section(BODY, S)
    assert 'hood_crease' not in marks and half[-1] == pytest.approx((0.0, at(BODY.crown, S)))


def test_the_grille_steps_up_over_the_ridge() -> None:
    grille = Grille(half_width=0.5, foot_z=0.5, top_z=0.7, end_z=0.7, peak=0.2, peak_rise=0.04)
    assert grille_point(grille, 0.0, 1.0)[1] == pytest.approx(0.74)
    assert grille_point(grille, 0.3, 1.0)[1] == pytest.approx(0.74)
    assert grille_point(grille, 0.6, 1.0)[1] == pytest.approx(0.7)
    assert grille_point(grille, 0.0, -1.0)[1] == pytest.approx(0.5)


def _crease_share(body, s: float) -> float:
    half, marks = section(body, s)
    return half[marks['hood_crease']][0] / half[marks['lip_in']][0]


def test_the_creases_close_towards_the_nose() -> None:
    form = HoodForm(crease=0.75, crease_nose=0.55)
    body = replace(BODY, hood_form=form)
    end = BODY.hood_shut[1]
    assert _crease_share(body, 0.2) < _crease_share(body, 0.5 * end) < _crease_share(body, 0.95 * end)


def test_a_body_with_no_hood_shut_line_is_pressed_as_far_as_its_form_says() -> None:
    body = replace(BODY, hood_shut=None, hood_form=HoodForm(end=1.0))
    assert heights(body, 0.4)[0](0.4) > heights(BODY, 0.4)[0](0.4)


def test_a_van_s_snout_keeps_its_creases_under_the_cowl_arch() -> None:
    from cars.fullvan75 import SPEC as VAN
    s = 0.5 * VAN.body.hood_form.end
    half, marks = section(VAN.body, s)
    top, foot = half[marks['hood_crease']], half[marks['hood_step']]
    assert top[1] - foot[1] > 0.01, 'no step at the crease'
