"""The lower body: one lofted shell, its wheel openings and the wheelhouses behind them."""
from __future__ import annotations

import bmesh
import bpy
import numpy as np

from vehicles.profile import at, catmull, smooth
from vehicles.scene import Build
from vehicles.solids import cut, side_prism
from vehicles.surface import section

__all__ = ['arches', 'tub']


def tub(car: Build) -> bpy.types.Object:
    """The lower body as one lofted shell: a ring across the car at each station, its side pushed out by the fenders, closed at
    each end. The fender crests sharpen behind the cabin; the hood and the trunk lid have a crisp shut line round them."""
    body = car.spec.body
    bm = bmesh.new()
    stations = np.linspace(0.0, body.length, body.stations)
    rings, marks = [], {}
    for s in stations:
        half, marks = section(body, s)
        rings.append(half + [(-x, z) for x, z in reversed(half[1:-1])])
    n = len(rings[0])
    verts = [[bm.verts.new((x, car.y(s), z)) for x, z in ring] for s, ring in zip(stations, rings)]
    for a, b in zip(verts[:-1], verts[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])).smooth = True
    caps = []
    for ring in (verts[0], verts[-1]):
        # a grid of quads subdivides evenly, where a fan of long thin triangles subdivides into a dented panel
        loop = [bm.edges.get((ring[k], ring[(k + 1) % n])) for k in range(n)]
        filled = bmesh.ops.grid_fill(bm, edges=loop, use_interp_simple=True)['faces']
        if not filled:
            filled = bmesh.ops.triangulate(bm, faces=[bm.faces.new(ring)], quad_method='BEAUTY', ngon_method='EAR_CLIP')['faces']
        caps += filled
    for f in caps:
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    crease = bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    for ring in (verts[0], verts[-1]):
        for k in range(n):
            edge = bm.edges.get((ring[k], ring[(k + 1) % n]))
            if edge is not None:
                edge[crease] = 0.85
    front, rear = body.hood_shut
    blend = body.shut_blend
    on_hood = lambda s: smooth((rear - s) / blend) * smooth((s - front) / blend)
    on_trunk = (lambda s: smooth((s - body.trunk_shut) / blend)) if body.trunk_shut is not None else (lambda s: 0.0)
    shut = lambda s: max(on_hood(s), on_trunk(s))
    crest_from, crest_length, crest_weight = body.fin_crest
    rules = [('crest', lambda s: crest_weight * smooth((s - crest_from) / crest_length)), ('groove', shut),
             ('lip_out', lambda s: 0.8 * shut(s)), ('lip_in', lambda s: 0.8 * shut(s))]
    for key, weight in rules:
        k = marks[key]
        for s, a, b in zip(stations[:-1], verts[:-1], verts[1:]):
            for j in (k, n - k):
                edge = bm.edges.get((a[j], b[j]))
                if edge is not None:
                    edge[crease] = weight(s)
    me = bpy.data.meshes.new(car.name('tub'))
    bm.to_mesh(me)
    bm.free()
    ob = car.link(bpy.data.objects.new(car.name('tub'), me))
    me.materials.append(car.mat['paint'])
    sub = ob.modifiers.new('subsurf', 'SUBSURF')
    sub.levels, sub.render_levels = 1, 1
    return ob


def arches(car: Build, tub_ob: bpy.types.Object) -> None:
    """The wheel openings cut from the body, and a dark wall inboard of each tyre so the openings do not show through the car."""
    spec, body = car.spec, car.spec.body
    wheels = spec.wheels
    cut(car, tub_ob, *[side_prism(car, 'cut.arch.' + name, catmull(outline, 6), -1.6, 1.6, car.mat['well'])
                       for name, outline in (('front', wheels.front_arch), ('rear', wheels.rear_arch))])
    for name, outline in (('front', wheels.front_arch), ('rear', wheels.rear_arch)):
        for side, label in ((-1, 'left'), (1, 'right')):
            foot = min(at(body.bottom, outline[0][0]), at(body.bottom, outline[-1][0])) + wheels.wheelhouse_lift
            wall = [(s, max(z, foot)) for s, z in catmull(outline, 6)]
            well = side_prism(car, car.name('wheelhouse', name, label), wall, side * (wheels.track - 0.22),
                              side * (wheels.track - 0.19), car.mat['well'])
            well.hide_viewport = well.hide_render = False
