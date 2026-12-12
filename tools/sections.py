"""Cross sections of the built car against a generated reference mesh, for the contours the pictures cannot show.

A picture shows outlines; it does not show how high a fender crown stands over
the hood, how the roof falls off to its edges, or how the body tucks under.
A generated mesh of the same car does, roughly, and its sections beside the
build's are read for those contours. Two steps:

    blender -b --factory-startup -P tools/sections.py -- coupe50     # cut: out/coupe50/sections.json
    python tools/sections.py coupe50                                 # draw: out/coupe50/sections.png

The reference is ``references/<car>/generated.ply``, already placed in the
build's axes (metres, nose to +Y, ground at z 0). Cuts across the car are at
``SECTIONS`` in the car's module (``s`` along the car) or eight evenly spaced
stations; cuts along it at ``LONG_SECTIONS`` (``x`` across), by default the
centre line, the fender crown and the roof's edge.

The drawing step also prints, for each section, how far the build's top
surface stands above (+) or below (-) the reference's, in centimetres; a
contour that is wrong by a few centimetres is read there, not in the picture.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def cut(argv: list[str]) -> int:
    """Inside Blender: build the car, load its reference mesh and write both sets of sections."""
    import importlib

    import bmesh
    import bpy

    from vehicles.build import build

    parser = argparse.ArgumentParser(prog='sections.py')
    parser.add_argument('car')
    args = parser.parse_args(argv)
    module = importlib.import_module('cars.' + args.car)
    spec = module.SPEC
    car, _body = build(args.car)
    reference = os.path.join(HERE, 'references', spec.name, 'generated.ply')
    bpy.ops.wm.ply_import(filepath=reference)
    generated = bpy.context.selected_objects[0]
    outside = (None, 'door.left', 'door.right')
    built = [ob for ob in car.visible()
             if ob.type in {'MESH', 'CURVE'} and (ob.get('group') in outside or ob.name.endswith(('.tub', '.cabin')))]
    stations = list(getattr(module, 'SECTIONS', [spec.body.length * (k + 0.5) / 8 for k in range(8)]))
    offsets = list(getattr(module, 'LONG_SECTIONS', [0.0, 0.62, 0.55 * spec.cabin.half_width]))
    depsgraph = bpy.context.evaluated_depsgraph_get()

    def segments(objects, point, normal, axes):
        found = []
        for ob in objects:
            evaluated = ob.evaluated_get(depsgraph)
            me = evaluated.to_mesh()
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.transform(ob.matrix_world)
            result = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=point, plane_no=normal)
            for e in result['geom_cut']:
                if isinstance(e, bmesh.types.BMEdge):
                    a, b = e.verts
                    found.append([[round(axes(a.co)[0], 4), round(axes(a.co)[1], 4)], [round(axes(b.co)[0], 4), round(axes(b.co)[1], 4)]])
            bm.free()
            evaluated.to_mesh_clear()
        return found

    across = lambda co: (co.x, co.z)
    along = lambda co: (spec.nose_y - co.y, co.z)
    data = {'car': spec.name,
            'across': [{'s': s, 'generated': segments([generated], (0, car.y(s), 0), (0, 1, 0), across),
                        'built': segments(built, (0, car.y(s), 0), (0, 1, 0), across)} for s in stations],
            'along': [{'x': x, 'generated': segments([generated], (x, 0, 0), (1, 0, 0), along),
                       'built': segments(built, (x, 0, 0), (1, 0, 0), along)} for x in offsets]}
    out = os.path.join(HERE, 'out', spec.name)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'sections.json'), 'w') as handle:
        json.dump(data, handle)
    print('sections.py: %d across, %d along in %s' % (len(stations), len(offsets), os.path.join(out, 'sections.json')))
    return 0


def top(segments: list, u: float) -> float | None:
    """The highest point of ``segments`` over ``u`` on the section's horizontal axis, or None where nothing crosses it."""
    best = None
    for (u0, z0), (u1, z1) in segments:
        if u0 != u1 and min(u0, u1) <= u <= max(u0, u1):
            z = z0 + (z1 - z0) * (u - u0) / (u1 - u0)
            best = z if best is None else max(best, z)
    return best


def differences(data: dict) -> list[str]:
    """Each section's top surface as built less generated, in centimetres: along the car every 0.1 m, across it every 0.1 m
    out from the centre line. A dash is a place one of the two has no surface."""
    def row(entry: dict, stations) -> str:
        cells = []
        for u in stations:
            g, b = top(entry['generated'], u), top(entry['built'], u)
            cells.append('%.1f:%s' % (u, '-' if g is None or b is None else '%+.0f' % (100 * (b - g))))
        return ' '.join(cells)
    length = max((max(a[0], b[0]) for e in data['along'] for a, b in e['built']), default=0.0)
    lines = ['along x %.2f  %s' % (e['x'], row(e, [k / 10 for k in range(1, int(length * 10) + 1)])) for e in data['along']]
    lines += ['across s %.2f  %s' % (e['s'], row(e, [k / 10 for k in range(9)])) for e in data['across']]
    return lines


def draw(argv: list[str]) -> int:
    """Outside Blender: draw ``sections.json``, generated in red and built in blue, on a 0.1 m grid, and print the top surfaces'
    differences."""
    from PIL import Image, ImageDraw

    parser = argparse.ArgumentParser(prog='sections.py')
    parser.add_argument('car')
    args = parser.parse_args(argv)
    out = os.path.join(HERE, 'out', args.car)
    with open(os.path.join(out, 'sections.json')) as handle:
        data = json.load(handle)
    k = 320.0                                  # pixels a metre
    across, along = data['across'], data['along']
    cw, ch = int(2.2 * k), int(1.75 * k)
    lw = int(5.4 * k)
    columns = 4
    rows = (len(across) + columns - 1) // columns
    image = Image.new('RGB', (max(columns * cw, lw), rows * ch + len(along) * ch), 'white')
    pen = ImageDraw.Draw(image)

    def grid(ox, oy, x0, x1, z1):
        for z in [i / 10 for i in range(0, int(z1 * 10) + 1)]:
            pen.line([(ox + x0 * k, oy - z * k), (ox + x1 * k, oy - z * k)], fill=(210, 210, 210) if z * 10 % 5 else (170, 170, 170))
        x = x0
        while x <= x1 + 1e-9:
            pen.line([(ox + x * k, oy - z1 * k), (ox + x * k, oy)], fill=(210, 210, 210) if round(x * 10) % 5 else (170, 170, 170))
            x += 0.1

    def strokes(entry, ox, oy):
        for key, colour, width in (('generated', (192, 57, 43), 1), ('built', (36, 113, 163), 2)):
            for (x0, z0), (x1, z1) in entry[key]:
                pen.line([(ox + x0 * k, oy - z0 * k), (ox + x1 * k, oy - z1 * k)], fill=colour, width=width)

    for i, entry in enumerate(across):
        ox, oy = (i % columns) * cw + cw // 2, (i // columns) * ch + ch - 10
        grid(ox, oy, -1.0, 1.0, 1.6)
        strokes(entry, ox, oy)
        pen.text((ox - cw // 2 + 6, oy - ch + 16), 'across at s %.2f m' % entry['s'], fill='black')
    for j, entry in enumerate(along):
        ox, oy = int(0.2 * k), rows * ch + (j + 1) * ch - 10
        grid(ox, oy, -0.1, 5.1, 1.6)
        strokes(entry, ox, oy)
        pen.text((ox + 6, oy - ch + 16), 'along at x %.2f m: red generated, blue built; grid 0.1 m' % entry['x'], fill='black')
    path = os.path.join(out, 'sections.png')
    image.save(path)
    print('sections.py: %s; top surface, built less generated, cm:' % path)
    print('\n'.join(differences(data)))
    return 0


if __name__ == '__main__':
    try:
        import bpy  # noqa: F401 -- present only inside Blender, where the sections are cut
        inside = True
    except ImportError:
        inside = False
    arguments = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    sys.exit(cut(arguments) if inside else draw(arguments))
