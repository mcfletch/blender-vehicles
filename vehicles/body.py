"""The lower body: one lofted shell, its wheel openings and the wheelhouses behind them."""
from __future__ import annotations

import bmesh
import bpy
import numpy as np

from vehicles.openings import WHEELHOUSE_IN
from vehicles.profile import arch_opening, at, catmull, smooth
from vehicles.scene import Build
from vehicles.solids import cut, side_prism
from vehicles.surface import hood_end, raked, section, stations

__all__ = ['arches', 'tub']

#: The cell of the grid closing an end of the loft, in metres.
CAP_CELL = 0.02


def tub(car: Build) -> bpy.types.Object:
    """The lower body as one lofted shell: a ring across the car at each station, its side pushed out by the fenders, closed at
    each end. The fender crests sharpen behind the cabin; the hood and the trunk lid have a crisp shut line round them."""
    body = car.spec.body
    bm = bmesh.new()
    along_car = stations(body)
    rings, marks = [], {}
    for s in along_car:
        half, marks = section(body, s)
        rings.append(half + [(-x, z) for x, z in reversed(half[1:-1])])
    n = len(rings[0])
    verts = [[bm.verts.new((x, car.y(s), z)) for x, z in ring] for s, ring in zip(along_car, rings)]
    for a, b in zip(verts[:-1], verts[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])).smooth = True
    caps = []
    for s, ring in ((along_car[0], verts[0]), (along_car[-1], verts[-1])):
        caps += _cap(bm, ring, car.y(s))
    for f in caps:
        f.smooth = body.cap_crease < 0.5
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    crease = bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    for ring in (verts[0], verts[-1]):
        for k in range(n):
            edge = bm.edges.get((ring[k], ring[(k + 1) % n]))
            if edge is not None:
                edge[crease] = body.cap_crease
    if body.nose_edge:               # the leading edge of the hood: creased, and shaded as an edge
        waist = 0.5 * (at(body.bottom, 0.0) + at(body.shoulder, 0.0))
        for k in range(n):
            edge = bm.edges.get((verts[0][k], verts[0][(k + 1) % n]))
            if edge is not None and min(v.co.z for v in edge.verts) > waist:
                edge[crease], edge.smooth = body.nose_edge, False
    blend = body.shut_blend
    if body.hood_shut is not None:
        front, rear = body.hood_shut
        on_hood = lambda s: smooth((rear - s) / blend) * smooth((s - front) / blend)
    else:
        on_hood = lambda s: 0.0
    on_trunk = (lambda s: smooth((s - body.trunk_shut) / blend)) if body.trunk_shut is not None else (lambda s: 0.0)
    shut = lambda s: max(on_hood(s), on_trunk(s))
    crest_from, crest_length, crest_weight = body.fin_crest
    rules = [('crest', lambda s: crest_weight * smooth((s - crest_from) / crest_length)), ('groove', shut),
             ('lip_out', lambda s: 0.8 * shut(s)), ('lip_in', lambda s: 0.8 * shut(s))]
    reach = hood_end(body)
    if reach is not None:
        ahead = lambda s: smooth((reach - s) / blend)
        sharp = body.hood_form.fender_edge
        rules[0] = ('crest', lambda s: max(crest_weight * smooth((s - crest_from) / crest_length), sharp * ahead(s)))
        pressed = ['ridge_foot', 'ridge_top'] + (['hood_crease', 'hood_step'] if body.hood_form.drop else [])
        rules += [(key, lambda s: ahead(s)) for key in pressed if key in marks]
    for key, weight in rules:
        k = marks[key]
        for s, a, b in zip(along_car[:-1], verts[:-1], verts[1:]):
            for j in (k, n - k):
                edge = bm.edges.get((a[j], b[j]))
                if edge is not None:
                    edge[crease] = weight(s)
    if body.nose_rake or body.tail_rake or any(body.end_bow):
        nose = car.y(0.0)
        for v in bm.verts:
            v.co.y = car.y(raked(body, nose - v.co.y, v.co.z, v.co.x))
    me = bpy.data.meshes.new(car.name('tub'))
    bm.to_mesh(me)
    bm.free()
    ob = car.link(bpy.data.objects.new(car.name('tub'), me))
    me.materials.append(car.mat['paint'])
    sub = ob.modifiers.new('subsurf', 'SUBSURF')
    sub.levels, sub.render_levels = 1, 1
    return ob


def _cap(bm: bmesh.types.BMesh, ring: list, y: float) -> list:
    """The end of the loft closed by a level grid inside ``ring``. A raked end moves each vertex by its height alone, so a level
    row stays straight across the car, and cells cut from the outline's own inside cannot fold however it is notched."""
    face = bm.faces.new(ring)
    face.normal_update()
    faces = set(bmesh.ops.triangulate(bm, faces=[face], ngon_method='EAR_CLIP')['faces'])
    for axis in (0, 2):
        low, high = min(v.co[axis] for v in ring), max(v.co[axis] for v in ring)
        normal = (1.0, 0.0, 0.0) if axis == 0 else (0.0, 0.0, 1.0)
        for value in np.arange(low + CAP_CELL, high - 0.3 * CAP_CELL, CAP_CELL):
            point = (float(value), y, 0.0) if axis == 0 else (0.0, y, float(value))
            edges = {e for f in faces for e in f.edges}
            cut = bmesh.ops.bisect_plane(bm, geom=list(faces) + list(edges) + list({v for f in faces for v in f.verts}),
                                         plane_co=point, plane_no=normal, dist=1e-5)
            faces.update(g for g in cut['geom'] if isinstance(g, bmesh.types.BMFace))
            faces = {f for f in faces if f.is_valid}
    slanted = [e for e in {e for f in faces for e in f.edges}
               if len(e.link_faces) == 2 and all(f in faces for f in e.link_faces)
               and abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-4 and abs(e.verts[0].co.x - e.verts[1].co.x) > 1e-4]
    merged = bmesh.ops.dissolve_edges(bm, edges=slanted, use_verts=False)['region']
    return [f for f in faces | set(merged) if f.is_valid]


def arches(car: Build, tub_ob: bpy.types.Object) -> None:
    """The wheel openings cut from the body, and a dark wall inboard of each tyre so the openings do not show through the car."""
    spec, body = car.spec, car.spec.body
    wheels = spec.wheels
    cut(car, tub_ob, *[side_prism(car, 'cut.arch.' + name, arch_opening(outline, body.bottom), -1.6, 1.6, car.mat['well'])
                       for name, outline in (('front', wheels.front_arch), ('rear', wheels.rear_arch))])
    for name, outline in (('front', wheels.front_arch), ('rear', wheels.rear_arch)):
        for side, label in ((-1, 'left'), (1, 'right')):
            foot = min(at(body.bottom, outline[0][0]), at(body.bottom, outline[-1][0])) + wheels.wheelhouse_lift
            wall = [(s, max(z, foot)) for s, z in catmull(outline, 6)]
            well = side_prism(car, car.name('wheelhouse', name, label), wall, side * (wheels.track - WHEELHOUSE_IN),
                              side * (wheels.track - 0.19), car.mat['well'])
            well.hide_viewport = well.hide_render = False
