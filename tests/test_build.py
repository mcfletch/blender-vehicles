"""Cars built in Blender, run headless: what a game loading the glB relies on, and shapes only a built mesh shows.

Blender is found at ``$BLENDER``, or as ``blender`` on the PATH.
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess

import pytest

from vehicles import glb

pytestmark = pytest.mark.blender

HERE = pathlib.Path(__file__).resolve().parent.parent


def _blender() -> str:
    blender = os.environ.get('BLENDER') or shutil.which('blender')
    if not blender:
        pytest.fail('these tests build the car in Blender: set $BLENDER to its executable, or put blender on the PATH')
    return blender


@pytest.fixture(scope='module')
def exported(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict, dict]:
    out = tmp_path_factory.mktemp('coupe50')
    subprocess.run([_blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'tools' / 'run.py'), '--',
                    'coupe50', '--export', '--out', str(out)], check=True, capture_output=True, timeout=600)
    report = json.loads((out / 'report.json').read_text())
    document, _binary = glb.read(str(out / 'coupe50.glb'))
    return report, document


def test_every_level_of_every_group_has_fewer_triangles_than_the_one_before(exported: tuple[dict, dict]) -> None:
    report, _document = exported
    for group, counts in report['triangles'].items():
        assert len(counts) >= 2, group
        assert all(b < a for a, b in zip(counts, counts[1:])), (group, counts)


def test_each_carrier_names_its_coarser_levels_and_a_coverage_for_each(exported: tuple[dict, dict]) -> None:
    _report, document = exported
    assert 'MSFT_lod' in document['extensionsUsed']
    nodes = document['nodes']
    carriers = [node for node in nodes if 'MSFT_lod' in node.get('extensions', {})]
    assert carriers
    roots = {n for scene in document['scenes'] for n in scene['nodes']}
    children = {c for node in nodes for c in node.get('children', [])}
    for node in carriers:
        ids = node['extensions']['MSFT_lod']['ids']
        coverage = node['extras']['MSFT_screencoverage']
        assert len(coverage) in (len(ids) + 1, len(ids) + 2), node['name']
        assert coverage == sorted(coverage, reverse=True), node['name']
        for index in ids:
            assert index not in roots and index not in children, nodes[index]['name']


def test_the_root_carries_what_a_game_needs_to_drive_the_car(exported: tuple[dict, dict]) -> None:
    _report, document = exported
    nodes = document['nodes']
    by_name = {node.get('name'): node for node in nodes}
    vehicle = next(node['extras']['vehicle'] for node in nodes if 'vehicle' in node.get('extras', {}))
    assert len(vehicle['wheels']) == 4
    assert sum(1 for wheel in vehicle['wheels'] if wheel['steer']) == 2
    assert len(vehicle['doors']) == 2
    for name in [w['node'] for w in vehicle['wheels']] + [d['node'] for d in vehicle['doors']] + [vehicle['steering']['node']]:
        assert name in by_name, name
    assert vehicle['wheelbase'] > 2.0 and vehicle['track'] > 1.0


def test_only_the_finest_dash_glows_and_nothing_built_to_cut_is_shipped(exported: tuple[dict, dict]) -> None:
    _report, document = exported
    glowing = {k for k, m in enumerate(document['materials']) if any(m.get('emissiveFactor', [0, 0, 0]))}
    assert glowing
    names = [node.get('name', '') for node in document['nodes']]
    assert not [n for n in names if n.startswith('cut.')]
    assert not [m for m in document['materials'] if m.get('name') == 'scaffold']
    lit = set()
    for node in document['nodes']:
        if 'mesh' in node and any(p.get('material') in glowing for p in document['meshes'][node['mesh']]['primitives']):
            lit.add(node['name'])
    assert lit and all('.L' not in name for name in lit), lit


@pytest.fixture(scope='module', params=['coupe50', 'muscle68'])
def shapes(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> tuple[str, dict]:
    out = tmp_path_factory.mktemp('shapes') / 'outlines.json'
    subprocess.run([_blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'tests' / 'outlines.py'), '--',
                    request.param, str(out)], check=True, capture_output=True, timeout=600)
    return request.param, json.loads(out.read_text())


def _widest_by_height(edge: list, bands: int = 12) -> list[float]:
    bottom, top = min(z for _x, z in edge), max(z for _x, z in edge)
    height = (top - bottom) / bands
    widths = []
    for k in range(bands):
        xs = [abs(x) for x, z in edge if bottom + k * height <= z < bottom + (k + 1) * height]
        if xs:
            widths.append(max(xs))
    return widths


def _highest_by_width(edge: list, bands: int = 8) -> list[float]:
    wide = 0.9 * max(abs(x) for x, _z in edge)
    heights = []
    for k in range(bands):
        zs = [z for x, z in edge if wide * k / bands <= abs(x) < wide * (k + 1) / bands]
        if zs:
            heights.append(max(zs))
    return heights


def test_the_rear_window_only_narrows_from_its_widest_to_its_header(shapes: tuple[str, dict]) -> None:
    _car, found = shapes
    widths = _widest_by_height(found['backlight'])
    above = widths[widths.index(max(widths)):]
    assert all(b <= a + 0.01 for a, b in zip(above, above[1:])), [round(w, 3) for w in widths]


def test_the_windshield_header_is_one_arc_highest_in_the_middle(shapes: tuple[str, dict]) -> None:
    _car, found = shapes
    heights = _highest_by_width(found['windshield'])
    assert all(b <= a + 0.003 for a, b in zip(heights, heights[1:])), [round(z, 3) for z in heights]
    assert heights[0] - heights[-1] < 0.05


def test_the_fender_line_runs_smoothly_from_headlamp_to_tail(shapes: tuple[str, dict]) -> None:
    car, found = shapes
    heights = [z for _s, z in found['crest']]
    bends = [abs(a - 2 * b + c) for a, b, c in zip(heights, heights[1:], heights[2:])]
    assert max(bends) < 0.012, [(round(s, 2), round(z, 3)) for s, z in found['crest']]
    if car == 'coupe50':        # one rise and one fall; the fastback dips at its door and rises over its hips by design
        peak = heights.index(max(heights))
        assert all(b >= a - 0.006 for a, b in zip(heights[:peak], heights[1:peak + 1])), [round(z, 3) for z in heights]
        assert all(b <= a + 0.006 for a, b in zip(heights[peak:], heights[peak + 1:])), [round(z, 3) for z in heights]


def test_nothing_shows_through_the_side_under_the_windows(shapes: tuple[str, dict]) -> None:
    _car, found = shapes
    assert not found['holes']


def test_no_cut_is_applied_under_the_body_s_smoothing(shapes: tuple[str, dict]) -> None:
    _car, found = shapes
    assert not found['cut_under_smoothing']


def test_the_bumpers_sit_close_to_the_nose_and_the_tail(shapes: tuple[str, dict]) -> None:
    car, found = shapes
    if car == 'coupe50':        # the reference's bumpers reach 4 to 5 cm past the body
        assert all(0.02 < reach < 0.07 for reach in found['ends']), [round(r, 3) for r in found['ends']]


def test_the_stone_guards_lie_on_the_body(shapes: tuple[str, dict]) -> None:
    car, found = shapes
    if car == 'coupe50':
        assert len(found['buried']) == 2
    assert all(share == 0.0 for share in found['buried'].values()), found['buried']


def test_the_end_panels_run_level_across_the_car(shapes: tuple[str, dict]) -> None:
    _car, found = shapes
    assert max(found['twist']) < 0.004, [round(t, 4) for t in found['twist']]


def test_the_end_panels_do_not_fold_over_themselves(shapes: tuple[str, dict]) -> None:
    _car, found = shapes
    # a fin tip or a lip on the deck faces forward over a few square centimetres
    assert max(found['folded']) < 0.003, found['folded']
