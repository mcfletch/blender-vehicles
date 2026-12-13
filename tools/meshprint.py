"""Print a digest of every mesh of a built car, its vertices in their order.

    blender -b --factory-startup -P tools/meshprint.py -- wagon79

Two builds of an unchanged car print the same lines.
"""
from __future__ import annotations

import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main(name: str) -> None:
    from vehicles.build import build

    car, _body = build(name)
    for ob in sorted(car.collection.all_objects, key=lambda o: o.name):
        if ob.type != 'MESH':
            continue
        points = [tuple(round(c, 5) for c in vertex.co) for vertex in ob.data.vertices]
        faces = [tuple(polygon.vertices) for polygon in ob.data.polygons]
        print('MESH', ob.name, len(points), len(faces), hashlib.sha256(repr((points, faces)).encode()).hexdigest()[:16])


if __name__ == '__main__':
    main(sys.argv[-1])
