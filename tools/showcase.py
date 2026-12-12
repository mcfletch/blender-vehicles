"""The README's table of cars: a ray-traced picture and a 3D model of each.

    python tools/check.py --all --view front34    # render the pictures
    python tools/check.py --all --quick           # export the models
    python tools/showcase.py                      # write docs/cars/ and the table in README.md

The 3D model is an STL of the car's second level of detail, which GitHub shows
in a viewer that turns. STL has shape only, with no colour or glass.
"""
from __future__ import annotations

import argparse
import importlib
import pathlib
import struct
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from tools.batch import cars  # noqa: E402  the repository root has to be on the path first
from vehicles import glb, levels  # noqa: E402

__all__ = ['BEGIN', 'END', 'facts', 'picture', 'row', 'splice', 'stl', 'table', 'triangles']

#: The marks in README.md between which the table is written.
BEGIN, END = '<!-- cars: written by tools/showcase.py -->', '<!-- cars: end -->'

#: The level of detail the 3D model is made from, and a picture's width in pixels.
LEVEL, WIDTH = 1, 720

_INDEX = {5121: 'u1', 5123: '<u2', 5125: '<u4'}


def _accessor(document: dict, binary: bytes, number: int) -> np.ndarray:
    accessor = document['accessors'][number]
    view = document['bufferViews'][accessor['bufferView']]
    kind = '<f4' if accessor['componentType'] == 5126 else _INDEX[accessor['componentType']]
    width = {'SCALAR': 1, 'VEC3': 3}[accessor['type']]
    size = np.dtype(kind).itemsize
    stride = view.get('byteStride') or width * size
    start = view.get('byteOffset', 0) + accessor.get('byteOffset', 0)
    raw = np.frombuffer(binary, 'u1', count=stride * (accessor['count'] - 1) + width * size, offset=start)
    rows = np.arange(accessor['count'])[:, None] * stride + np.arange(width * size)
    return raw[rows].copy().view(kind)


def _placement(node: dict) -> np.ndarray:
    """A node's own transform as a 4x4 matrix."""
    if 'matrix' in node:
        return np.array(node['matrix'], float).reshape(4, 4).T
    x, y, z, w = node.get('rotation', (0, 0, 0, 1))
    turn = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    made = np.eye(4)
    made[:3, :3] = turn * np.array(node.get('scale', (1, 1, 1)), float)
    made[:3, 3] = node.get('translation', (0, 0, 0))
    return made


def triangles(path: pathlib.Path, level: int = LEVEL) -> np.ndarray:
    """The triangles of the model at ``path`` at ``level`` of detail, or each node's coarsest where it has fewer:
    ``[triangle, corner, (x, y, z)]`` in glTF's axes."""
    document, binary = glb.read(str(path))
    nodes, out = document['nodes'], []

    def walk(index: int, above: np.ndarray) -> None:
        node = nodes[index]
        here = above @ _placement(node)
        chain = [index, *node.get('extensions', {}).get('MSFT_lod', {}).get('ids', [])]
        mesh = nodes[chain[min(level, len(chain) - 1)]].get('mesh')
        if mesh is not None:
            for primitive in document['meshes'][mesh]['primitives']:
                points = _accessor(document, binary, primitive['attributes']['POSITION']).astype(float)
                corners = (_accessor(document, binary, primitive['indices']).ravel() if 'indices' in primitive
                           else np.arange(len(points)))
                out.append((points @ here[:3, :3].T + here[:3, 3])[corners].reshape(-1, 3, 3))
        for child in node.get('children', ()):
            walk(child, here)

    for root in document['scenes'][document.get('scene', 0)]['nodes']:
        walk(root, np.eye(4))
    return np.concatenate(out)


def stl(faces: np.ndarray) -> bytes:
    """``faces`` in glTF's axes as a binary STL, turned so that +Z is up, which is how an STL viewer stands it."""
    up = np.stack([faces[..., 0], -faces[..., 2], faces[..., 1]], axis=-1)
    record = np.zeros(len(up), dtype=[('normal', '<f4', 3), ('corners', '<f4', (3, 3)), ('attribute', '<u2')])
    normal = np.cross(up[:, 1] - up[:, 0], up[:, 2] - up[:, 0])
    record['normal'] = normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    record['corners'] = up
    return b'\0' * 80 + struct.pack('<I', len(up)) + record.tobytes()


def picture(render: pathlib.Path) -> Image.Image:
    """A render with a clear background, trimmed to what it shows, laid on white and scaled to :data:`WIDTH`."""
    image = Image.open(render).convert('RGBA')
    left, top, right, bottom = image.getchannel('A').getbbox()
    margin = (right - left) // 30
    image = image.crop((max(left - margin, 0), max(top - margin, 0), min(right + margin, image.width),
                        min(bottom + margin, image.height)))
    white = Image.new('RGBA', image.size, 'white')
    white.alpha_composite(image)
    return white.convert('RGB').resize((WIDTH, round(WIDTH * image.height / image.width)), Image.LANCZOS)


def splice(text: str, made: str) -> str:
    """``text`` with ``made`` in place of what lies between :data:`BEGIN` and :data:`END`."""
    if BEGIN not in text or END not in text:
        raise ValueError('no %r and %r to write the table between' % (BEGIN, END))
    head, rest = text.split(BEGIN, 1)
    return head + BEGIN + '\n' + made + '\n' + END + rest.split(END, 1)[1]


def facts(path: pathlib.Path) -> dict:
    """What the model at ``path`` says of itself: the triangles ``drawn`` at each level of detail, the ``materials`` and
    ``textures``, the ``size`` (length, width, height) and ``wheelbase`` in metres, the file's ``bytes`` and what ``moves``."""
    document, _binary = glb.read(str(path))
    nodes = document['nodes']
    car = next(node for node in nodes if 'vehicle' in node.get('extras', {}))
    manifest, prefix = car['extras']['vehicle'], car['name'] + '.'
    lighter = {i for node in nodes for i in node.get('extensions', {}).get('MSFT_lod', {}).get('ids', [])}
    counts = {}
    for index, node in enumerate(nodes):
        if 'mesh' not in node or index in lighter:
            continue
        chain = [index, *node.get('extensions', {}).get('MSFT_lod', {}).get('ids', [])]
        counts[node['name'].removeprefix(prefix)] = [
            sum(document['accessors'][p.get('indices', p['attributes']['POSITION'])]['count'] // 3
                for p in document['meshes'][nodes[i]['mesh']]['primitives']) for i in chain]
    points = triangles(path, level=0).reshape(-1, 3)
    extent = points.max(axis=0) - points.min(axis=0)
    doors = [door for door in manifest.get('doors', []) if not door['node'].endswith('.tailgate')]
    sliding = sum(door['motion'] == 'slide' for door in doors)
    moves = ['%d doors%s' % (len(doors), ' (%d sliding)' % sliding if sliding else '')]
    if len(doors) < len(manifest.get('doors', [])):
        moves.append('tailgate')
    moves += ['4 wheels', 'steering wheel', '%d dials' % len(manifest['instruments']['dials'])]
    if 'top' in manifest:
        moves.append('soft top')
    return {'drawn': levels.drawn(counts, manifest['levels']['coverage']), 'materials': len(document.get('materials', [])),
            'textures': len(document.get('images', [])), 'size': (manifest['length'], float(extent[0]), float(extent[1])),
            'wheelbase': manifest['wheelbase'], 'bytes': path.stat().st_size, 'moves': ', '.join(moves)}


def _count(triangles_: int) -> str:
    return '%.1fk' % (triangles_ / 1000) if triangles_ < 10_000 else '%.0fk' % (triangles_ / 1000)


def row(name: str, what: str, found: dict) -> str:
    """One car's row of the table: its picture, what it is, and the :func:`facts` of its model."""
    cells = ['<img src="docs/cars/%s.jpg" width="320" alt="%s">' % (name, name),
             '%s<br>`%s`<br>[3D view](docs/cars/%s.stl)' % (what, name, name),
             '%.2f × %.2f × %.2f<br>wheelbase %.2f' % (*found['size'], found['wheelbase']),
             '%d' % len(found['drawn']),
             '<br>'.join(_count(n) for n in found['drawn']),
             '%.0f MB<br>%d materials<br>%d textures' % (found['bytes'] / 1e6, found['materials'], found['textures']),
             found['moves']]
    return '| %s |' % ' | '.join(cells)


def table(names: list[str]) -> str:
    """The table of the cars ``names``, from their modules and the models under ``out/``."""
    rows = ['| Picture | Car | Length × width × height, m | LODs | Triangles, near to far | glB | Moving parts |',
            '| --- | --- | --- | --- | --- | --- | --- |']
    for name in names:
        module = importlib.import_module('cars.' + name)
        what = (module.__doc__ or name).split('\n')[0].split(': ', 1)[-1]
        for tail in (', traced', ', drawn'):
            what = what.split(tail)[0]
        rows.append(row(name, what.rstrip('.'), facts(HERE / 'out' / name / (name + '.glb'))))
    return '\n'.join(rows)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='showcase.py', description=__doc__.splitlines()[0])
    parser.parse_args(argv)
    into = HERE / 'docs' / 'cars'
    into.mkdir(parents=True, exist_ok=True)
    names = cars()
    for name in names:
        out = HERE / 'out' / name
        picture(out / 'front34.png').save(into / (name + '.jpg'), quality=88)
        (into / (name + '.stl')).write_bytes(stl(triangles(out / (name + '.glb'))))
    readme = HERE / 'README.md'
    readme.write_text(splice(readme.read_text(), table(names)))
    print('showcase.py: %d cars in %s and README.md' % (len(names), into))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
