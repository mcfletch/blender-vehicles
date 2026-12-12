"""The glB chunk reader and writer, and the MSFT_lod linking of exported level nodes."""
from __future__ import annotations

import pathlib

import pytest

from vehicles import glb


def _document() -> dict:
    return {
        'scenes': [{'nodes': [0, 3]}],
        'nodes': [
            {'name': 'coupe', 'children': [1, 2, 4]},
            {'name': 'coupe.body', 'mesh': 0, 'translation': [0.0, 1.0, 0.0]},
            {'name': 'coupe.body.L2', 'mesh': 2, 'translation': [5.0, 5.0, 5.0]},
            {'name': 'coupe.body.L1', 'mesh': 1},
            {'name': 'coupe.wheel', 'mesh': 3},
        ],
    }


def test_link_levels_makes_level_nodes_the_carriers_alternatives_in_decreasing_detail() -> None:
    document = _document()
    linked = glb.link_levels(document, lambda name, levels: [0.5, 0.1, 0.01][:levels])
    assert linked == {'coupe.body': [3, 2]}
    body = document['nodes'][1]
    assert body['extensions']['MSFT_lod'] == {'ids': [3, 2]}
    assert body['extras']['MSFT_screencoverage'] == [0.5, 0.1, 0.01]
    assert document['extensionsUsed'] == ['MSFT_lod']


def test_link_levels_takes_alternatives_out_of_the_scene_and_gives_them_the_carriers_placement() -> None:
    document = _document()
    glb.link_levels(document, lambda name, levels: [0.0] * levels)
    nodes = document['nodes']
    assert nodes[0]['children'] == [1, 4]
    assert document['scenes'][0]['nodes'] == [0]
    assert nodes[2]['translation'] == nodes[3]['translation'] == [0.0, 1.0, 0.0]


def test_link_levels_leaves_a_document_without_levels_alone() -> None:
    document = {'nodes': [{'name': 'a.L1x'}, {'name': 'b'}], 'scenes': [{'nodes': [0, 1]}]}
    assert glb.link_levels(document, lambda name, levels: []) == {}
    assert 'extensionsUsed' not in document


def test_write_then_read_returns_the_document_and_the_padded_binary(tmp_path: pathlib.Path) -> None:
    path = str(tmp_path / 'a.glb')
    glb.write(path, {'asset': {'version': '2.0'}}, b'\x01\x02\x03')
    document, binary = glb.read(path)
    assert document == {'asset': {'version': '2.0'}}
    assert binary == b'\x01\x02\x03\x00'
    assert (tmp_path / 'a.glb').stat().st_size % 4 == 0


def test_rewrite_changes_the_document_and_keeps_the_binary(tmp_path: pathlib.Path) -> None:
    path = str(tmp_path / 'a.glb')
    glb.write(path, {'asset': {'version': '2.0'}}, b'abcd')
    glb.rewrite(path, lambda document: document.setdefault('extras', {}).update(car=1))
    assert glb.read(path) == ({'asset': {'version': '2.0'}, 'extras': {'car': 1}}, b'abcd')


def test_read_refuses_a_file_that_is_not_a_glb(tmp_path: pathlib.Path) -> None:
    path = tmp_path / 'a.glb'
    path.write_bytes(b'not a glb at all')
    with pytest.raises(ValueError):
        glb.read(str(path))
