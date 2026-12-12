"""Run inside Blender: build a car and write the shapes only a built mesh has, as JSON.

    blender -b --factory-startup -P tests/outlines.py -- <car> <out.json>

``backlight`` and ``windshield`` are ``(x, z)`` of each vertex on a pane's edge.
``crest`` is ``(s, z)`` along the left fender's crest, the height of the body
and the door together. ``holes`` lists the ``(s, z)`` just under the belt where
a look straight into the car's side passes through it. ``ends`` is how far the
bumpers reach beyond the nose and the tail, and ``buried`` the share of each
stone guard's outward faces that lie inside the body. ``twist`` is, for the nose
and the tail, the most the end panel's surface varies across the car at any one
height, in metres. ``folded`` is, for each end, the area of the body near it that
faces back into the car, in square metres.
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))


def main(name: str, out: str) -> None:
    import bmesh
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    from vehicles import solids
    from vehicles.build import build
    from vehicles.profile import at

    early: list[str] = []
    real = solids.apply_boolean

    def watched(car, target, other, operation):
        if any(m.type == 'SUBSURF' for m in target.modifiers):
            early.append(other.name)
        real(car, target, other, operation)

    import vehicles.cabin
    vehicles.cabin.apply_boolean = watched
    car, _body = build(name)
    found = {'cut_under_smoothing': early}
    for which in ('backlight', 'windshield'):
        pane = next(ob for ob in car.collection.objects if ob.name.endswith('glass.' + which))
        bm = bmesh.new()
        bm.from_mesh(pane.data)
        found[which] = [(v.co.x, v.co.z) for v in {v for e in bm.edges if e.is_boundary for v in e.verts}]
        bm.free()
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    shells = [car.collection.objects[n] for n in (car.name('tub'), car.name('door', 'left'))]
    trees = [(ob.matrix_world.copy(), BVHTree.FromObject(ob, graph)) for ob in shells]
    body = car.spec.body
    crest = []
    for k in range(int((body.length - 0.9) / 0.05) + 1):
        s = 0.4 + 0.05 * k
        x = -(at(body.fender_x, s) * at(body.half_width, s) - 0.01)
        heights = []
        for matrix, tree in trees:
            inverse = matrix.inverted()
            hit = tree.ray_cast(inverse @ Vector((x, car.y(s), 3.0)), inverse.to_3x3() @ Vector((0.0, 0.0, -1.0)))[0]
            if hit is not None:
                heights.append((matrix @ hit).z)
        crest.append((s, max(heights) if heights else 0.0))
    found['crest'] = crest
    belt = car.spec.cabin.foot_z
    cover = [car.collection.objects[n] for n in (car.name('tub'), car.name('door', 'left'), car.name('cabin'))]
    sides = [(ob.matrix_world.copy(), BVHTree.FromObject(ob, graph)) for ob in cover]
    holes = []
    for k in range(int((car.spec.cabin.back_corner - car.spec.cabin.a_pillar[0][0]) / 0.05)):
        s = car.spec.cabin.a_pillar[0][0] + 0.05 * (k + 0.5)
        for z in (belt - 0.03, belt - 0.08, belt - 0.14):
            deepest = None
            for matrix, tree in sides:
                inverse = matrix.inverted()
                hit = tree.ray_cast(inverse @ Vector((-2.0, car.y(s), z)), inverse.to_3x3() @ Vector((1.0, 0.0, 0.0)))[0]
                if hit is not None:
                    x = (matrix @ hit).x
                    deepest = x if deepest is None else min(deepest, x)
            if deepest is None or deepest > -0.45:
                holes.append((round(s, 2), round(z, 2)))
    found['holes'] = holes
    forward = []
    for ob in car.collection.objects:
        if 'bumper' in ob.name:
            evaluated = ob.evaluated_get(graph)
            mesh = evaluated.to_mesh()
            forward += [(evaluated.matrix_world @ v.co).y for v in mesh.vertices]
            evaluated.to_mesh_clear()
    found['ends'] = [max(forward) - car.y(0.0), car.y(body.length) - min(forward)]
    matrix, tree = trees[0]
    inverse = matrix.inverted()
    buried = {}
    for ob in car.collection.objects:
        if 'stoneguard' in ob.name:
            evaluated = ob.evaluated_get(graph)
            mesh = evaluated.to_mesh()
            side = -1.0 if ob.name.endswith('left') else 1.0
            outward, under = 0, 0
            for face in mesh.polygons:
                if face.normal.x * side > 0.5:
                    centre = evaluated.matrix_world @ face.center
                    hit = tree.ray_cast(inverse @ Vector((side * 2.0, centre.y, centre.z)), inverse.to_3x3() @ Vector((-side, 0.0, 0.0)))[0]
                    outward += 1
                    under += hit is not None and side * centre.x < side * (matrix @ hit).x
            buried[ob.name] = under / outward if outward else 1.0
            evaluated.to_mesh_clear()
    found['buried'] = buried
    twist = []
    for end, sign in ((0.0, 1.0), (body.length, -1.0)):
        worst = 0.0
        for k in range(12):
            z = at(body.bottom, end) + 0.12 + 0.025 * k
            hits = [tree.ray_cast(inverse @ Vector((x, car.y(end) + sign * 1.0, z)), inverse.to_3x3() @ Vector((0.0, -sign, 0.0)))[0]
                    for x in (-0.3 + 0.025 * j for j in range(25))]
            ys = [(matrix @ hit).y for hit in hits if hit is not None]
            worst = max(worst, max(ys) - min(ys))
        twist.append(worst)
    found['twist'] = twist
    shell = shells[0].evaluated_get(graph)
    mesh = shell.to_mesh()
    found['folded'] = [sum(f.area for f in mesh.polygons if abs(car.y(end) - f.center.y) < 0.12 and sign * f.normal.y < -0.6)
                       for end, sign in ((0.0, 1.0), (body.length, -1.0))]
    shell.to_mesh_clear()
    pathlib.Path(out).write_text(json.dumps(found))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
