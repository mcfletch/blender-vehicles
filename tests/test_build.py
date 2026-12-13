"""Cars built in Blender, run headless: what a game loading the glB relies on, and shapes only a built mesh shows.

Blender is found at ``$BLENDER``, or as ``blender`` on the PATH.
"""
from __future__ import annotations

import importlib
import json
import pathlib
import subprocess
import sys

import pytest

from tools import find_blender
from vehicles import glb
from vehicles.checks import judge
from vehicles.levels import SPENT

pytestmark = pytest.mark.blender

HERE = pathlib.Path(__file__).resolve().parent.parent


def _blender() -> str:
    blender = find_blender.find()
    if not blender:
        pytest.fail('these tests build the car in Blender: ' + find_blender.MISSING)
    return blender


@pytest.fixture(scope='module')
def exported(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict, dict]:
    out = tmp_path_factory.mktemp('coupe50')
    subprocess.run([_blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'tools' / 'run.py'), '--',
                    'coupe50', '--export', '--out', str(out)], check=True, capture_output=True, timeout=600)
    report = json.loads((out / 'report.json').read_text())
    document, _binary = glb.read(str(out / 'coupe50.glb'))
    return report, document


def test_every_level_of_every_group_is_lighter_than_the_one_before_until_little_is_left(exported: tuple[dict, dict]) -> None:
    report, _document = exported
    for group, counts in report['triangles'].items():
        assert len(counts) >= (1 if group.startswith('needle.') else 2), group     # a needle is a few triangles at any distance
        assert all(b < a or b == a <= SPENT for a, b in zip(counts, counts[1:])), (group, counts)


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


def test_every_node_changes_level_at_the_distance_the_whole_car_does(exported: tuple[dict, dict]) -> None:
    _report, document = exported
    carriers = {node['name']: node for node in document['nodes'] if 'MSFT_lod' in node.get('extensions', {})}
    first = {}                                                  # each node's first changeover, over its own size
    for name, node in carriers.items():
        bounds = [document['accessors'][p['attributes']['POSITION']] for p in document['meshes'][node['mesh']]['primitives']]
        low = [min(a['min'][k] for a in bounds) for k in range(3)]
        high = [max(a['max'][k] for a in bounds) for k in range(3)]
        radius = sum((top - bottom) ** 2 for bottom, top in zip(low, high)) ** 0.5 / 2
        first[name] = node['extras']['MSFT_screencoverage'][0] / radius
    wheels = [ratio for name, ratio in first.items() if '.wheel.' in name]
    assert first['coupe.body'] < 0.25 / 2.0                      # the whole car is larger than its body's radius of 2 m
    assert all(ratio == pytest.approx(first['coupe.body'], rel=0.02) for ratio in wheels), first


def test_a_whitewall_is_the_same_band_of_the_tyre_at_every_level(exported: tuple[dict, dict]) -> None:
    _report, document = exported
    nodes = document['nodes']
    white = next(k for k, m in enumerate(document['materials']) if m['name'].endswith('.whitewall'))

    def reach(node: dict) -> float:                             # how far from the axle, along X, the band's primitive goes
        primitives = document['meshes'][node['mesh']]['primitives']
        return max(max(document['accessors'][p['attributes']['POSITION']]['max'][1:]) for p in primitives if p.get('material') == white)

    wheels = [node for node in nodes if '.wheel.' in node.get('name', '') and 'MSFT_lod' in node.get('extensions', {})]
    assert len(wheels) == 4
    for wheel in wheels:
        for index in wheel['extensions']['MSFT_lod']['ids']:
            assert reach(nodes[index]) <= reach(wheel) + 0.003, nodes[index]['name']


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


@pytest.fixture(scope='module', params=sorted(p.parent.name for p in (HERE / 'cars').glob('*/__init__.py')))
def shapes(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> tuple[str, dict]:
    out = tmp_path_factory.mktemp('shapes') / 'outlines.json'
    subprocess.run([_blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'tests' / 'outlines.py'), '--',
                    request.param, str(out)], check=True, capture_output=True, timeout=600)
    return request.param, json.loads(out.read_text())

def test_the_built_car_passes_every_check(shapes: tuple[str, dict]) -> None:
    car, found = shapes
    failed = [f for f in judge(found, importlib.import_module('cars.' + car)) if not f.ok]
    assert not failed, '\n'.join('%s: %s' % (f.check, f.measured) for f in failed)


LIGHTS = ['%s.%s' % (function, side) for function in ('headlamp', 'tail', 'turn.front', 'turn.rear') for side in ('left', 'right')]


def test_each_light_is_a_material_of_its_own_and_off(exported: tuple[dict, dict]) -> None:
    _report, document = exported
    vehicle = next(node['extras']['vehicle'] for node in document['nodes'] if 'vehicle' in node.get('extras', {}))
    materials = {m['name']: m for m in document['materials']}
    lights = vehicle['lights']
    assert set(LIGHTS) <= set(lights)
    names = [lights[k]['material'] for k in LIGHTS]
    assert len(set(names)) == len(names), names
    for name in names:
        assert not any(materials[name].get('emissiveFactor', [0, 0, 0])), name
    assert all(any(entry['color']) and entry['strength'] > 0 for entry in lights.values())


def test_a_game_can_redraw_the_dials_and_turn_their_needles(exported: tuple[dict, dict]) -> None:
    _report, document = exported
    vehicle = next(node['extras']['vehicle'] for node in document['nodes'] if 'vehicle' in node.get('extras', {}))
    panel = vehicle['instruments']
    material = next(m for m in document['materials'] if m['name'] == panel['material'])
    texture = document['textures'][material['emissiveTexture']['index']]
    assert document['images'][texture['source']]['name'] == panel['texture'] == 'instruments'
    by_name = {node.get('name'): node for node in document['nodes']}
    dials = {d['kind']: d for d in panel['dials']}
    assert {'speed', 'fuel'} <= set(dials)
    width, height = panel['size']
    for dial in dials.values():
        x, y, w, h = dial['rect']
        assert 0 <= x and x + w <= width and 0 <= y and y + h <= height
        assert dial['needle'] in by_name and 'mesh' in by_name[dial['needle']]
        assert dial['sweep_degrees'] and dial['range'][0] < dial['range'][1]


def test_a_four_door_estate_ships_its_doors_tailgate_and_woodgrain(tmp_path: pathlib.Path) -> None:
    subprocess.run([_blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'tools' / 'run.py'), '--',
                    'wagon79', '--export', '--out', str(tmp_path)], check=True, capture_output=True, timeout=600)
    document, _binary = glb.read(str(tmp_path / 'wagon79.glb'))
    nodes = document['nodes']
    vehicle = next(node['extras']['vehicle'] for node in nodes if 'vehicle' in node.get('extras', {}))
    doors = sorted(door['node'] for door in vehicle['doors'])
    assert doors == ['estate.door.left', 'estate.door.rear_left', 'estate.door.rear_right', 'estate.door.right', 'estate.door.tailgate']
    by_name = {node.get('name'): node for node in nodes}
    materials = [m.get('name') for m in document['materials']]
    wood = materials.index('estate.wood')
    assert 'baseColorTexture' in document['materials'][wood]['pbrMetallicRoughness']
    for door in doors:                                          # each door takes its share of the woodgrain with it
        used = {p.get('material') for p in document['meshes'][by_name[door]['mesh']]['primitives']}
        assert wood in used, door


def test_a_game_recolours_a_car_through_the_materials_the_manifest_names(exported: tuple[dict, dict]) -> None:
    _report, document = exported
    vehicle = next(node['extras']['vehicle'] for node in document['nodes'] if 'vehicle' in node.get('extras', {}))
    materials = {m['name']: m for m in document['materials']}
    assert set(vehicle['paint']) == {'body', 'roof'}
    body = materials[vehicle['paint']['body']]['pbrMetallicRoughness']['baseColorFactor']
    painted = [name for name, m in materials.items() if m.get('pbrMetallicRoughness', {}).get('baseColorFactor') == body]
    assert painted == [vehicle['paint']['body']]


@pytest.mark.parametrize('van', ['cargovan75', 'fullvan75'])
def test_a_van_ships_its_sliding_and_barn_doors_with_how_each_moves(van: str, tmp_path: pathlib.Path) -> None:
    subprocess.run([_blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'tools' / 'run.py'), '--',
                    van, '--export', '--out', str(tmp_path)], check=True, capture_output=True, timeout=600)
    document, _binary = glb.read(str(tmp_path / (van + '.glb')))
    nodes = document['nodes']
    vehicle = next(node['extras']['vehicle'] for node in nodes if 'vehicle' in node.get('extras', {}))
    doors = {door['node'].split('.', 2)[2]: door for door in vehicle['doors']}
    assert sorted(doors) == ['barn_left', 'barn_right', 'left', 'right', 'slide_right']
    assert {door['node'] for door in vehicle['doors']} <= {node.get('name') for node in nodes}
    assert [doors[k]['motion'] for k in ('left', 'barn_left', 'slide_right')] == ['hinge', 'hinge', 'slide']
    assert doors['barn_left']['open_degrees'] < 0 < doors['barn_right']['open_degrees']
    out, back = doors['slide_right']['path']
    assert out[0] > 0 and out[2] == 0 and back[0] == out[0] and back[2] > 0.5       # out to the right, then rearward


def test_the_seats_ship_with_a_grain_a_game_can_recolour(exported: tuple[dict, dict]) -> None:
    _report, document = exported
    seat = next(i for i, m in enumerate(document['materials']) if m['name'].endswith('.seat'))
    material = document['materials'][seat]
    assert 'normalTexture' in material
    assert 'baseColorTexture' not in material['pbrMetallicRoughness']          # its colour stays one factor
    primitives = [p for mesh in document['meshes'] for p in mesh['primitives'] if p.get('material') == seat]
    assert primitives
    assert all('TEXCOORD_0' in p['attributes'] for p in primitives)


def test_a_game_raises_a_convertibles_top_through_its_morph_targets(tmp_path: pathlib.Path) -> None:
    subprocess.run([_blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'tools' / 'run.py'), '--',
                    'roadster66', '--export', '--out', str(tmp_path)], check=True, capture_output=True, timeout=600)
    document, _binary = glb.read(str(tmp_path / 'roadster66.glb'))
    nodes = document['nodes']
    vehicle = next(node['extras']['vehicle'] for node in nodes if 'vehicle' in node.get('extras', {}))
    top = vehicle['top']
    assert top['targets'] == ['half', 'raised'] and top['rest'] == 'stowed'
    assert top['material'] in [m['name'] for m in document['materials']]
    carrier = next(node for node in nodes if node.get('name') == top['node'])
    levels = [carrier] + [nodes[k] for k in carrier['extensions']['MSFT_lod']['ids']]
    assert len(levels) > 1
    for node in levels:
        mesh = document['meshes'][node['mesh']]
        assert mesh['extras']['targetNames'] == top['targets'], node['name']
        assert all(len(p['targets']) == len(top['targets']) for p in mesh['primitives']), node['name']
        # the file opens with the top down
        assert not any(node.get('weights', mesh.get('weights', []))), node['name']
    # the convertible's glass still comes down and its doors still open
    assert len(vehicle['doors']) == 2


def test_the_quick_gate_judges_a_car_without_rendering_its_pictures(tmp_path: pathlib.Path) -> None:
    _blender()
    ran = subprocess.run([sys.executable, str(HERE / 'tools' / 'check.py'), 'coupe50', '--quick', '--out', str(tmp_path)],
                         capture_output=True, text=True, timeout=600)
    assert ran.returncode == 0, ran.stdout          # the traced lines are measured as they are with the pictures
    assert (tmp_path / 'check.md').exists() and (tmp_path / 'edges.png').exists()
    assert not (tmp_path / 'front34.png').exists() and not (tmp_path / 'closeups.jpg').exists()


def test_an_exported_car_says_it_is_in_the_public_domain(exported: tuple[dict, dict]) -> None:
    _report, document = exported
    assert document['asset']['copyright'] == 'CC0-1.0'


def test_a_wagon_ships_its_tailgate_with_how_it_opens(tmp_path: pathlib.Path) -> None:
    subprocess.run([_blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'tools' / 'run.py'), '--',
                    'wagon79', '--export', '--out', str(tmp_path)], check=True, capture_output=True, timeout=600)
    document, _binary = glb.read(str(tmp_path / 'wagon79.glb'))
    nodes = document['nodes']
    vehicle = next(node['extras']['vehicle'] for node in nodes if 'vehicle' in node.get('extras', {}))
    gate = next(door for door in vehicle['doors'] if door['node'] == 'estate.door.tailgate')
    assert gate['motion'] == 'hinge' and gate['hinge_axis'] == [1.0, 0.0, 0.0] and gate['open_degrees'] < -60
    carrier = next(node for node in nodes if node.get('name') == gate['node'])
    x, y, z = carrier['translation']
    assert x == 0.0 and y > 1.2 and z > 1.0                  # on the middle line, up at the roof's edge, toward the tail (+Z)
    assert len(carrier['extensions']['MSFT_lod']['ids']) == 3
    materials = [m['name'] for m in document['materials']]
    used = {materials[p['material']] for p in document['meshes'][carrier['mesh']]['primitives']}
    assert {'estate.glass', 'estate.paint', 'estate.wood'} <= used       # its window and its share of the woodgrain go with it
    # the back window is part of the gate, with no node of its own
    assert not any(node.get('name', '').startswith('estate.glass.backlight') for node in nodes)


#: Divides a flat grid of 0.1 m cells along a slanting line and writes how far the edge between its materials strays from it.
STRAY = """
import json, sys, bmesh, bpy
sys.path.insert(0, {root!r})
from vehicles import chassis

bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=20, y_segments=20, size=1.0)
mesh = bpy.data.meshes.new('grid')
bm.to_mesh(mesh)
bm.free()
for name in ('paint', 'dark'):
    mesh.materials.append(bpy.data.materials.new(name))
line = lambda co: co.y - 0.37 * co.x - 0.013
chassis._split_where(mesh, lambda co, _normal: line(co), 1, lambda _co: True)
faces = {{}}
for face in mesh.polygons:
    for key in face.edge_keys:
        faces.setdefault(key, set()).add(face.material_index)
strays = [abs(line(mesh.vertices[v].co)) for key, found in faces.items() if len(found) == 2 for v in key]
with open({out!r}, 'w') as handle:
    json.dump(strays, handle)
"""


def test_the_edge_of_the_underside_runs_along_its_line_and_not_round_the_faces(tmp_path: pathlib.Path) -> None:
    script, out = tmp_path / 'stray.py', tmp_path / 'strays.json'
    script.write_text(STRAY.format(root=str(HERE), out=str(out)))
    subprocess.run([_blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(script)], check=True,
                   capture_output=True, timeout=600)
    strays = json.loads(out.read_text())
    assert strays
    assert max(strays) < 0.03           # a face at a time, it strays by the best part of a cell


def test_two_builds_of_a_car_make_the_same_meshes() -> None:
    """A mesh that varies from build to build reduces differently too, and the gate then passes by chance."""
    def printed() -> list[str]:
        run = subprocess.run([_blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P',
                              str(HERE / 'tools' / 'meshprint.py'), '--', 'wagon79'],
                             check=True, capture_output=True, text=True, timeout=600)
        return [line for line in run.stdout.splitlines() if line.startswith('MESH ')]

    first = printed()
    assert first
    assert printed() == first
