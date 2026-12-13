"""How a coarse level of detail's picture is compared with the full car's."""
from __future__ import annotations

import numpy as np

from vehicles.fidelity import View, differing, figures

SIZE = 20
TOLERANCE = 0.01


def _wall(depth: float = 1.0, material: int = 0, normal: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> View:
    """A flat wall facing the viewer, filling the picture."""
    return View(np.full((SIZE, SIZE), depth), np.tile(np.array(normal), (SIZE, SIZE, 1)), np.full((SIZE, SIZE), material))


def _with(view: View, rows: slice, columns: slice, depth: float | None = None, material: int | None = None,
          normal: tuple[float, float, float] | None = None) -> View:
    out = View(view.depth.copy(), view.normal.copy(), view.material.copy())
    if depth is not None:
        out.depth[rows, columns] = depth
    if material is not None:
        out.material[rows, columns] = material
    if normal is not None:
        out.normal[rows, columns] = normal
    return out


def _count(full: View, level: View) -> int:
    return int(differing(full, level, TOLERANCE).sum())


def test_the_same_picture_differs_nowhere() -> None:
    assert _count(_wall(), _wall()) == 0


def test_a_surface_moved_less_than_the_tolerance_is_the_same() -> None:
    assert _count(_wall(), _wall(1.0 + 0.5 * TOLERANCE)) == 0


def test_a_surface_moved_further_than_the_tolerance_differs_everywhere() -> None:
    assert _count(_wall(), _wall(1.0 + 3 * TOLERANCE)) == SIZE * SIZE


def test_an_edge_that_moved_by_one_cell_is_the_same() -> None:
    step = _with(_wall(), slice(None), slice(0, 10), material=1)
    moved = _with(_wall(), slice(None), slice(0, 11), material=1)
    assert _count(step, moved) == 0


def test_a_hole_is_found() -> None:
    holed = _with(_wall(), slice(5, 15), slice(5, 15), depth=np.inf, material=-1)
    assert _count(_wall(), holed) == 64          # all but the hole's rim, which is within a cell of the wall


def test_another_material_showing_through_is_found() -> None:
    assert _count(_wall(), _with(_wall(), slice(5, 15), slice(5, 15), material=1)) == 100


def test_a_surface_turned_to_shade_differently_is_found() -> None:
    assert _count(_wall(), _with(_wall(), slice(5, 15), slice(5, 15), normal=(1.0, 0.0, 0.0))) == 100


def test_the_figures_are_the_share_of_the_car_and_the_largest_patch() -> None:
    level = _with(_wall(), slice(0, 8), slice(0, 8), material=1)
    level = _with(level, slice(15, 19), slice(15, 19), material=1)
    found = figures([(_wall(), level)], TOLERANCE, cell=0.02)
    assert found['recoloured'] == 0.0                       # too little of either material shows to be judged by its share
    assert found['differs'] == round((64 + 16) / SIZE ** 2, 4)
    assert found['patch'] == round(64 * 0.02 ** 2, 4)


def test_a_line_one_cell_wide_is_left_out_of_the_figures() -> None:
    level = _with(_wall(), slice(3, 4), slice(None), depth=2.0)
    assert figures([(_wall(), level)], TOLERANCE, cell=0.02) == {'differs': 0.0, 'patch': 0.0, 'recoloured': 0.0}


def test_a_band_that_spreads_over_its_neighbour_is_found_though_it_moved_by_one_cell() -> None:
    full = _with(_wall(), slice(8, 12), slice(None), material=1)            # a band four cells wide, a cell more on each side
    spread = _with(_wall(), slice(7, 13), slice(None), material=1)
    found = figures([(full, spread)], TOLERANCE, cell=0.1)
    assert (found['differs'], found['recoloured']) == (0.0, 0.5)
