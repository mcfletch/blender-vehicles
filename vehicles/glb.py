"""Reading and rewriting a glB's JSON chunk, with the standard library alone.

The Blender exporter writes no ``MSFT_lod``. It writes each coarser level as a
sibling node named ``<node>.L1``, ``<node>.L2`` and so on; :func:`link_levels`
then takes those out of the scene and names them as the carrier node's
alternatives, in the form the engine's glTF loader reads
(``OpenGLContext.loaders.gltf.lod``).
"""
from __future__ import annotations

import json
import re
import struct
from collections.abc import Callable, Sequence
from typing import Any

__all__ = ['link_levels', 'read', 'rewrite', 'write']

_MAGIC, _JSON, _BIN = 0x46546C67, 0x4E4F534A, 0x004E4942
_LEVEL = re.compile(r'^(?P<carrier>.+)\.L(?P<level>[1-9][0-9]*)$')


def read(path: str) -> tuple[dict[str, Any], bytes]:
    """The glB at ``path``: its JSON document and its binary chunk (empty when it has none)."""
    with open(path, 'rb') as handle:
        data = handle.read()
    magic, version, length = struct.unpack_from('<III', data, 0)
    if magic != _MAGIC or version != 2:
        raise ValueError('%s is not a glTF 2.0 binary file' % path)
    offset, document, binary = 12, None, b''
    while offset < length:
        size, kind = struct.unpack_from('<II', data, offset)
        chunk = data[offset + 8:offset + 8 + size]
        if kind == _JSON:
            document = json.loads(chunk.decode('utf-8'))
        elif kind == _BIN:
            binary = chunk
        offset += 8 + size
    if document is None:
        raise ValueError('%s has no JSON chunk' % path)
    return document, binary


def write(path: str, document: dict[str, Any], binary: bytes) -> None:
    """Write ``document`` and ``binary`` to ``path`` as a glB, each chunk padded to four bytes as the format requires."""
    text = json.dumps(document, separators=(',', ':')).encode('utf-8')
    text += b' ' * (-len(text) % 4)
    chunks = struct.pack('<II', len(text), _JSON) + text
    if binary:
        binary += b'\0' * (-len(binary) % 4)
        chunks += struct.pack('<II', len(binary), _BIN) + binary
    with open(path, 'wb') as handle:
        handle.write(struct.pack('<III', _MAGIC, 2, 12 + len(chunks)) + chunks)


def rewrite(path: str, change: Callable[[dict[str, Any]], None]) -> None:
    """Apply ``change`` to the JSON document of the glB at ``path`` in place; the binary chunk is kept as it is."""
    document, binary = read(path)
    change(document)
    write(path, document, binary)


def link_levels(document: dict[str, Any], coverage: Callable[[str, int], Sequence[float]]) -> dict[str, list[int]]:
    """Make each set of ``<node>.L<n>`` siblings the ``MSFT_lod`` alternatives of ``<node>``. Returns each carrier's name and its
    alternatives' node indices, in decreasing detail.

    The alternatives are taken out of their parents' children and out of every
    scene's roots, and given the carrier's own placement, so they are drawn only
    where the carrier is. ``coverage(name, levels)`` is the carrier's
    ``MSFT_screencoverage``, one figure for each of its ``levels`` levels and
    optionally one more below which it is not drawn.
    """
    nodes = document.get('nodes', [])
    by_name = {node.get('name'): index for index, node in enumerate(nodes)}
    chains: dict[str, list[tuple[int, int]]] = {}
    for index, node in enumerate(nodes):
        match = _LEVEL.match(node.get('name') or '')
        if match and match.group('carrier') in by_name:
            chains.setdefault(match.group('carrier'), []).append((int(match.group('level')), index))
    alternatives = {index for chain in chains.values() for _, index in chain}
    for node in nodes:
        if 'children' in node:
            node['children'] = [c for c in node['children'] if c not in alternatives]
            if not node['children']:
                del node['children']
    for scene in document.get('scenes', []):
        scene['nodes'] = [n for n in scene.get('nodes', []) if n not in alternatives]
    linked: dict[str, list[int]] = {}
    for name, chain in chains.items():
        carrier = nodes[by_name[name]]
        ids = [index for _, index in sorted(chain)]
        for index in ids:
            for key in ('translation', 'rotation', 'scale', 'matrix'):
                nodes[index].pop(key, None)
                if key in carrier:
                    nodes[index][key] = carrier[key]
        carrier.setdefault('extensions', {})['MSFT_lod'] = {'ids': ids}
        carrier.setdefault('extras', {})['MSFT_screencoverage'] = [float(v) for v in coverage(name, len(ids) + 1)]
        linked[name] = ids
    if linked:
        used = document.setdefault('extensionsUsed', [])
        if 'MSFT_lod' not in used:
            used.append('MSFT_lod')
    return linked
