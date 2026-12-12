"""The README's table of cars: a picture and a 3D model of each, made from what the build wrote."""
from __future__ import annotations

import pathlib
import struct

import numpy as np
import pytest
from PIL import Image

from tests.test_roster import CARS
from tools.showcase import BEGIN, END, picture, splice, stl, triangles
from vehicles import glb

HERE = pathlib.Path(__file__).resolve().parents[1]


def _model(path: pathlib.Path) -> None:
    """A car of one triangle: a node at x 1 with a coarser level, under a pivot at y 2."""
    points = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], '<f4').tobytes()
    far = np.array([[0, 0, 0], [2, 0, 0], [0, 2, 0]], '<f4').tobytes()
    index = struct.pack('<3H', 0, 1, 2) + b'\0\0'
    binary = points + far + index
    view = lambda offset, length: {'buffer': 0, 'byteOffset': offset, 'byteLength': length}
    document = {
        'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
        'nodes': [{'name': 'pivot', 'translation': [0, 2, 0], 'children': [1]},
                  {'name': 'body', 'translation': [1, 0, 0], 'mesh': 0, 'extensions': {'MSFT_lod': {'ids': [2]}}},
                  {'name': 'body.L1', 'translation': [1, 0, 0], 'mesh': 1}],
        'meshes': [{'primitives': [{'attributes': {'POSITION': 0}, 'indices': 2}]},
                   {'primitives': [{'attributes': {'POSITION': 1}, 'indices': 2}]}],
        'buffers': [{'byteLength': len(binary)}],
        'bufferViews': [view(0, 36), view(36, 36), view(72, 6)],
        'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': 3, 'type': 'VEC3'},
                      {'bufferView': 1, 'componentType': 5126, 'count': 3, 'type': 'VEC3'},
                      {'bufferView': 2, 'componentType': 5123, 'count': 3, 'type': 'SCALAR'}]}
    glb.write(str(path), document, binary)


def test_a_level_is_read_where_its_node_stands(tmp_path: pathlib.Path) -> None:
    _model(tmp_path / 'car.glb')
    assert triangles(tmp_path / 'car.glb', level=0).tolist() == [[[1, 2, 0], [2, 2, 0], [1, 3, 0]]]
    assert triangles(tmp_path / 'car.glb', level=1).tolist() == [[[1, 2, 0], [3, 2, 0], [1, 4, 0]]]
    assert triangles(tmp_path / 'car.glb', level=5).tolist() == triangles(tmp_path / 'car.glb', level=1).tolist()


def test_the_3d_model_is_a_binary_stl_standing_with_z_up() -> None:
    made = stl(np.array([[[1, 2, 3], [2, 2, 3], [1, 3, 3]]], float))
    assert len(made) == 84 + 50 and struct.unpack_from('<I', made, 80) == (1,)
    assert struct.unpack_from('<3f', made, 96) == (1.0, -3.0, 2.0)          # glTF's +Y up becomes +Z


def test_a_picture_is_trimmed_to_the_car_and_laid_on_white(tmp_path: pathlib.Path) -> None:
    render = Image.new('RGBA', (400, 400), (0, 0, 0, 0))
    render.paste((200, 0, 0, 255), (100, 150, 300, 250))
    render.save(tmp_path / 'front34.png')
    made = picture(tmp_path / 'front34.png')
    assert made.mode == 'RGB' and made.getpixel((0, 0)) == (255, 255, 255)
    assert made.width > 1.6 * made.height and made.getpixel((made.width // 2, made.height // 2))[0] > 150


def test_the_table_replaces_only_what_lies_between_its_marks() -> None:
    text = 'before\n%s\nold\n%s\nafter\n' % (BEGIN, END)
    assert splice(text, 'new') == 'before\n%s\nnew\n%s\nafter\n' % (BEGIN, END)
    with pytest.raises(ValueError):
        splice('no marks', 'new')


@pytest.mark.parametrize('name', CARS)
def test_the_readme_shows_every_car(name: str) -> None:
    text = (HERE / 'README.md').read_text()
    table = text[text.index(BEGIN):text.index(END)]
    for path in ('docs/cars/%s.jpg' % name, 'docs/cars/%s.stl' % name):
        assert path in table, 'run tools/showcase.py'
        assert (HERE / path).exists()
