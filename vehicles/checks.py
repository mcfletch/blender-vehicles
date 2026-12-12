"""What a built car is held to: shapes only the mesh shows, measured in Blender, and the judgement of them, outside it.

:func:`watching` and :func:`measure` run in Blender and give plain data;
:func:`judge` reads that data against a car's limits and needs neither Blender
nor the mesh. A car's module may set ``WAIVED`` (required parts it does not
have, each with the reason), ``NO_REFERENCE`` (why there is no side picture to
compare it with), ``SINGLE_CREST`` (its fender line rises once and
falls once) and ``BUMPER_REACH`` (how far its bumpers may stand past the body,
least and most, in metres).
"""
from __future__ import annotations

import contextlib
import math
from collections.abc import Iterator
from dataclasses import dataclass
from types import ModuleType

import numpy as np

from vehicles.inventory import DIALS, LIGHTS, missing
from vehicles.profile import at
from vehicles.roundness import flat

__all__ = ['HARD_EDGE', 'Finding', 'judge', 'measure', 'watching']

#: The first part of the names of what the steering wheel must stand clear of.
DASH_AND_SEATS = ('dash', 'cluster', 'clock', 'radio', 'glovebox', 'seat')
#: An angle between two faces, radians, past which the edge between them is a crease rather than a curve.
HARD_EDGE = 0.6
#: The least a car's footwell reaches forward of the dash's face, in metres.
FOOTWELL = 0.35


@dataclass(frozen=True)
class Finding:
    """One check: its name, whether it passed, what was measured and what to change when it did not."""

    check: str
    ok: bool
    measured: str
    fix: str


@contextlib.contextmanager
def watching() -> Iterator[list[str]]:
    """While a car is built inside this, the list holds each cut applied to a body still carrying its smoothing."""
    import vehicles.cabin

    early: list[str] = []
    real = vehicles.cabin.apply_boolean

    def watched(car, target, other, operation):
        if any(m.type == 'SUBSURF' for m in target.modifiers):
            early.append(other.name)
        real(car, target, other, operation)

    vehicles.cabin.apply_boolean = watched
    try:
        yield early
    finally:
        vehicles.cabin.apply_boolean = real


#: The most triangles a car's undercarriage may have: it is seldom in view.
CHASSIS_BUDGET = 500


def _openings(car, tree_of, cast) -> tuple[list, list]:
    """What stands in the way of the left side's door openings, and where a shut line between two doors has no post behind it."""
    from vehicles.doors import leaves
    from vehicles.profile import inset_polygon
    inside, spec = car.spec.interior, car.spec
    shells = [tree_of(ob.name) for ob in car.visible()
              if ob.name in (car.name('tub'), car.name('cabin'), car.name('headliner'))
              or ob.name.startswith(car.name('post'))]
    side = -(inside.half_width - 0.05)        # anything struck outboard of this stands in a doorway

    def struck(s: float, z: float) -> bool:
        hits = [cast(m, t, (-2.0, car.y(s), z), (1.0, 0.0, 0.0)) for m, t in shells]
        return any(h is not None and h.x < side for h in hits)

    blocked = []
    for leaf in leaves(car):
        outline = inset_polygon(leaf.outline, 0.08)
        for z in np.arange(inside.floor_z + 0.12, spec.belt_z - 0.01, 0.04):   # above the sill the window pillars cross
            crossings = sorted(s0 + (s1 - s0) * (z - z0) / (z1 - z0) for (s0, z0), (s1, z1)
                               in zip(outline, outline[1:] + outline[:1]) if (z0 <= z) != (z1 <= z))
            for start, end in zip(crossings[::2], crossings[1::2]):
                blocked += [(leaf.suffix + 'left', round(float(s), 2), round(float(z), 2))
                            for s in np.arange(start, end, 0.08) if struck(s, z)]
    unposted = []
    doors = leaves(car)
    for ahead in doors[:-1]:
        for z in np.arange(inside.floor_z + 0.2, spec.belt_z - 0.1, 0.1):
            s = max(s0 + (s1 - s0) * (z - z0) / (z1 - z0) for (s0, z0), (s1, z1)
                    in zip(ahead.outline, ahead.outline[1:] + ahead.outline[:1]) if (z0 <= z) != (z1 <= z))
            if not all(struck(s + d, z) for d in (-0.025, 0.0, 0.025)):
                unposted.append((round(float(s), 2), round(float(z), 2)))
    return blocked, unposted


def _ledges(car) -> list:
    """Each post between doors whose top stands further out than the foot of the side window above it, and by how much."""
    from vehicles.greenhouse import Greenhouse
    g = Greenhouse(car.spec.cabin)
    found = []
    for ob in car.visible():
        if not ob.name.startswith(car.name('post')):
            continue
        top = max(v.co.z for v in ob.data.vertices)
        head = [v.co for v in ob.data.vertices if v.co.z > top - 1e-4]
        s = car.spec.nose_y - sum(v.y for v in head) / len(head)
        out = max(abs(v.x) for v in head) - float(g.x(s, g.c.foot_z))
        if out > 0.012:
            found.append((ob.name, round(out, 3)))
    return found


def _pillar_faults(car, tree_of, cast) -> tuple[list, list, list]:
    """On the left side: where a door stops short of the foot of its window, the heights at which the pillar between two
    doors is missing, and the pillars that are sheets instead of solids."""
    import bmesh

    from vehicles.doors import leaves
    from vehicles.greenhouse import Greenhouse
    spec, c = car.spec, car.spec.cabin
    g = Greenhouse(c)
    start, end = g.window_span()

    def edge(outline, z: float, pick) -> float:
        return pick(s0 + (s1 - s0) * (z - z0) / (z1 - z0)
                    for (s0, z0), (s1, z1) in zip(outline, outline[1:] + outline[:1]) if (z0 <= z) != (z1 <= z))

    short = []
    for leaf in leaves(car):
        key = leaf.suffix + 'left'
        parts = [tree_of(ob.name) for ob in car.visible()
                 if ob.name in (car.name('door', key), car.name('door', key, 'rail'))]
        low = max(edge(leaf.outline, c.foot_z - 0.03, min), start)
        high = min(edge(leaf.outline, c.foot_z - 0.03, max), end)
        for s in np.linspace(low + 0.07, high - 0.07, 6):
            x = -float(g.x(s, c.foot_z))
            hits = [cast(m, tr, (x, car.y(s), c.foot_z + 0.05), (0.0, 0.0, -1.0)) for m, tr in parts]
            top = max((h.z for h in hits if h is not None), default=0.0)
            if top < c.foot_z - 0.008:
                short.append((key, round(float(s), 2), round(float(c.foot_z - top), 3)))

    missing_at = []
    if spec.doors.second is not None and c.pillars:
        tree, matrix = tree_of(car.name('post', '0', 'left'))
        outline = leaves(car)[0].outline

        def middle(z: float) -> float:
            return float(sum(g.pillar_edge(c.pillars[0], back, z) for back in (False, True)) / 2)

        low = c.foot_z - 0.16
        for z in np.arange(spec.interior.floor_z + 0.2, g.window_top(middle(c.foot_z)) - 0.02, 0.02):
            z = float(z)
            if z >= c.foot_z:
                s = middle(z)
            else:
                below = edge(outline, min(z, spec.doors.top_z - 0.05), max)
                s = below + max((z - low) / (c.foot_z - low), 0.0) * (middle(c.foot_z) - below)
            if cast(tree, matrix, (-2.0, car.y(s), z), (1.0, 0.0, 0.0)) is None:
                missing_at.append(round(z, 2))

    sheets = []
    for ob in car.visible():
        if ob.name.startswith((car.name('post'), car.name('pillar'))):
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            if any(len(e.link_faces) != 2 for e in bm.edges):
                sheets.append(ob.name)
            bm.free()
    return short, missing_at, sheets


def _bare_underside(car) -> list:
    """The points under the car, ``(x, s)``, from which something other than its undercarriage or a wheel is seen: paint,
    the inside of the cabin, or nothing at all."""
    import bpy
    spec, w = car.spec, car.spec.wheels
    graph = bpy.context.evaluated_depsgraph_get()
    wide = w.track - 0.5 * w.width - 0.1
    found = []
    for s in np.linspace(0.35, spec.body.length - 0.35, 40):
        for x in np.linspace(-wide, wide, 9):
            hit, _at, _normal, index, ob, _matrix = bpy.context.scene.ray_cast(graph, (x, car.y(s), -1.0), (0.0, 0.0, 1.0))
            if hit and ob.name.startswith((car.name('chassis'), car.name('wheel'))):
                continue
            if hit:
                dark = (car.name('underside'), car.name('well'))
                me = ob.evaluated_get(graph).data
                if getattr(me, 'materials', None) and me.materials[me.polygons[index].material_index].name in dark:
                    continue
            found.append((round(float(x), 2), round(float(s), 2), ob.name if hit else 'nothing'))
    return found


def measure(car, early: list[str]) -> dict:
    """The built car's shapes, as JSON-ready data. ``early`` is what :func:`watching` gathered."""
    import bmesh
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    spec, body = car.spec, car.spec.body
    found: dict = {'cut_under_smoothing': list(early), 'names': sorted(ob.name for ob in car.visible())}
    for which in ('backlight', 'windshield'):
        pane = next(ob for ob in car.collection.objects if ob.name.endswith('glass.' + which))
        bm = bmesh.new()
        bm.from_mesh(pane.data)
        found[which] = [(v.co.x, v.co.z) for v in {v for e in bm.edges if e.is_boundary for v in e.verts}]
        bm.free()
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()

    def tree_of(name):
        ob = car.collection.objects[name]
        return ob.matrix_world.copy(), BVHTree.FromObject(ob, graph)

    def cast(matrix, tree, origin, direction):
        inverse = matrix.inverted()
        hit = tree.ray_cast(inverse @ Vector(origin), inverse.to_3x3() @ Vector(direction))[0]
        return None if hit is None else matrix @ hit

    def verts(ob):
        evaluated = ob.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        out = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        evaluated.to_mesh_clear()
        return out

    doors_left = sorted(ob.name for ob in car.collection.objects
                        if ob.name in (car.name('door', 'left'), car.name('door', 'rear_left')))
    shells = [tree_of(car.name('tub')), *map(tree_of, doors_left)]
    tub = shells[0]
    crest = []
    for k in range(int((body.length - 0.9) / 0.05) + 1):
        s = 0.4 + 0.05 * k
        line = at(body.fender_x, s) * at(body.half_width, s) - body.shoulder_radius       # the top of the shoulder's roll
        hits = [cast(m, tree, (-(line + d), car.y(s + ds), 3.0), (0.0, 0.0, -1.0))            # the highest of a few rays, so that
                for m, tree in shells for d in (0.0, 0.015) for ds in (-0.008, 0.0, 0.008)]           # a shut line is not a dip
        crest.append((s, max([h.z for h in hits if h is not None], default=0.0)))
    found['crest'] = crest
    belt = spec.cabin.foot_z
    sides = shells + [tree_of(car.name('cabin'))]
    holes = []
    for k in range(int((spec.cabin.back_corner - spec.cabin.a_pillar[0][0]) / 0.05)):
        s = spec.cabin.a_pillar[0][0] + 0.05 * (k + 0.5)
        for z in (belt - 0.03, belt - 0.08, belt - 0.14):
            hits = [cast(m, t, (-2.0, car.y(s), z), (1.0, 0.0, 0.0)) for m, t in sides]
            deepest = min([h.x for h in hits if h is not None], default=None)
            if deepest is None or deepest > -0.45:
                holes.append((round(s, 2), round(z, 2)))
    found['holes'] = holes
    found['doorway'], found['posts'] = _openings(car, tree_of, cast)
    found['bare_underside'] = _bare_underside(car)
    found['chassis_triangles'] = sum(len(p.vertices) - 2 for ob in car.visible() if ob.name.startswith(car.name('chassis'))
                                     for p in ob.data.polygons)
    found['door_tops'], found['broken_posts'], found['sheets'] = _pillar_faults(car, tree_of, cast)
    found['ledges'] = _ledges(car)
    mesh = car.collection.objects[car.name('tub')].data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    found['creases_smoothed'] = sum(e.smooth and len(e.link_faces) == 2 and e.calc_face_angle(0.0) > HARD_EDGE for e in bm.edges)
    bm.free()
    bumpers = [v.y for ob in car.collection.objects if ob.name.startswith(car.name('bumper')) for v in verts(ob)]
    found['ends'] = [max(bumpers) - car.y(0.0), car.y(body.length) - min(bumpers)]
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
                    hit = cast(*tub, (side * 2.0, centre.y, centre.z), (-side, 0.0, 0.0))
                    outward += 1
                    under += hit is not None and side * centre.x < side * hit.x
            buried[ob.name] = under / outward if outward else 1.0
            evaluated.to_mesh_clear()
    found['buried'] = buried
    twist, folded = [], []
    bows = body.end_bow
    shell = car.collection.objects[car.name('tub')].evaluated_get(graph)
    mesh = shell.to_mesh()
    for end, sign in ((0.0, 1.0), (body.length, -1.0)):
        worst = 0.0
        for k in range(12):
            z = at(body.bottom, end) + 0.12 + 0.025 * k
            hits = [cast(*tub, (-0.3 + 0.025 * j, car.y(end) + sign, z), (0.0, -sign, 0.0)) for j in range(25)]
            bow, wide = bows[0 if sign > 0 else 1], at(body.half_width, end)
            ys = [h.y for h in hits if h is not None]
            unbowed = [h.y + sign * bow * (h.x / wide) ** 2 for h in hits if h is not None]
            if ys and end == 0.0 and spec.grille is not None and spec.grille.recess and spec.grille.foot_z - 0.02 < z:
                continue        # the grille's mouth is cut into this part of the nose
            if ys:          # level as it stands, such as the floor of a recess, or level once the end's bow is taken out
                worst = max(worst, min(max(ys) - min(ys), max(unbowed) - min(unbowed)))
        twist.append(worst)
        glazed = spec.cabin.backlight[0]                      # an estate's load space is cut close to its tail
        folded.append(sum(f.area for f in mesh.polygons
                          if abs(car.y(end) - f.center.y) < 0.12 and sign * f.normal.y < -0.6
                          and not (f.center.z > spec.cabin.foot_z - spec.cabin.skirt - 0.01
                                   and car.y(0.0) - f.center.y < glazed[0] + 0.01)))
    shell.to_mesh_clear()
    found['twist'], found['folded'] = twist, folded
    recline, wheel, fixed = {}, [], []
    for ob in car.visible():
        tail = ob.name.split('.', 1)[1]
        if tail.startswith('seat.') and tail.endswith('.back'):
            up = ob.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))
            recline[tail] = math.degrees(math.atan2(-up.y, up.z))
        if tail.startswith('steering.'):
            wheel.append(ob)
        elif tail.split('.')[0] in DASH_AND_SEATS or tail.startswith(('gauge', 'knob', 'heater')):
            fixed.append(ob)

    def soup(ob):
        evaluated = ob.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        points = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        faces = [tuple(f.vertices) for f in mesh.polygons]
        evaluated.to_mesh_clear()
        return points, BVHTree.FromPolygons(points, faces) if faces else None

    pads = [soup(ob)[1] for ob in car.visible() if ob.name == car.name('dash', 'pad')]
    found['pad_cut'] = sorted(ob.name.split('.', 1)[1] for ob in car.visible()
                              if ob.name.split('.', 1)[1].startswith(('clock', 'radio', 'glovebox', 'knob', 'heater'))
                              and (tree := soup(ob)[1]) is not None and any(pad and pad.overlap(tree) for pad in pads))
    turning = [soup(ob) for ob in wheel]
    touching, nearest = [], 1.0
    for ob in fixed:
        _points, tree = soup(ob)
        if tree is None:
            continue
        for points, moving in turning:
            if moving is not None and tree.overlap(moving):
                touching.append(ob.name)
            nearest = min([nearest] + [hit[3] for hit in (tree.find_nearest(p) for p in points) if hit[0] is not None])
    found['recline'], found['wheel_touches'], found['wheel_clearance'] = recline, sorted(set(touching)), nearest
    inside = spec.interior
    face = inside.dash_s + 0.062
    ahead = [(ob.matrix_world.copy(), BVHTree.FromObject(ob, graph)) for ob in car.visible()
             if ob.type == 'MESH' and not ob.name.split('.', 1)[1].startswith(('pedal', 'seat', 'column', 'steering'))]
    depths = []
    for x in (inside.driver_x - 0.12, -inside.driver_x + 0.12):
        for above in (0.22, 0.36):
            start = (x, car.y(face + 0.3), inside.floor_z + above)
            hits = [cast(m, t, start, (0.0, 1.0, 0.0)) for m, t in ahead]
            reached = max([car.spec.nose_y - h.y for h in hits if h is not None], default=0.0)      # the nearest of them
            depths.append(face - reached)
    found['footwell'] = depths
    shown = {m.name for ob in car.visible() if ob.type in {'MESH', 'CURVE'} for m in ob.data.materials if m is not None}
    found['lights'] = sorted(k for k, v in car.lights.items() if v['material'] in shown)
    found['dials'] = sorted(d['kind'] for d in car.instruments.get('dials', []))
    found['lamps'] = _lamps_seen(car, graph)
    return found


def _lamps_seen(car, graph) -> dict[str, tuple[float, float]]:
    """For each switchable lamp's lens, the share of it seen from its end of the car, and the share with the car behind it."""
    import bpy
    from mathutils import Vector

    switched = {v['material'] for v in car.lights.values()}
    shown = {ob.name for ob in car.visible()}
    out = {}
    for ob in car.visible():
        if ob.type != 'MESH' or not any(m is not None and m.name in switched for m in ob.data.materials):
            continue
        family = ob.name.removesuffix('.lens').removesuffix('.turn')
        evaluated = ob.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        points = [evaluated.matrix_world @ f.center for f in mesh.polygons]
        evaluated.to_mesh_clear()
        points = points[::max(len(points) // 60, 1)]
        middle = sum((p.y for p in points), 0.0) / len(points)
        out_of = Vector((0.0, 1.0 if middle > car.y(car.spec.body.length / 2) else -1.0, 0.0))

        def first(origin, direction, skip=None):
            for _ in range(40):
                hit, where, _n, _i, found_ob, _m = bpy.context.scene.ray_cast(graph, origin, direction)
                if not hit:
                    return None
                if found_ob.name in shown and not (skip and found_ob.name.startswith(skip)):
                    return found_ob.name
                origin = where + direction * 0.001
            return None

        seen = sum((first(p + out_of * 3.0, -out_of) or '').startswith(family) for p in points)
        backed = sum(first(p, -out_of, skip=family) is not None for p in points)
        out[ob.name.split('.', 1)[1]] = (seen / len(points), backed / len(points))
    return out


def _widest_by_height(edge: list, bands: int = 12) -> list[float]:
    bottom, top = min(z for _x, z in edge), max(z for _x, z in edge)
    height = (top - bottom) / bands
    widths = [[abs(x) for x, z in edge if bottom + k * height <= z < bottom + (k + 1) * height] for k in range(bands)]
    return [max(w) for w in widths if w]


def _highest_by_width(edge: list, bands: int = 8) -> list[float]:
    wide = 0.9 * max(abs(x) for x, _z in edge)
    heights = [[z for x, z in edge if wide * k / bands <= abs(x) < wide * (k + 1) / bands] for k in range(bands)]
    return [max(h) for h in heights if h]


def judge(found: dict, module: ModuleType) -> list[Finding]:
    """Every check of ``found`` against the limits of the car's ``module``."""
    out = []

    def check(name: str, ok: bool, measured: object, fix: str) -> None:
        out.append(Finding(name, bool(ok), str(measured), fix))

    lacking = missing(found['names'], getattr(module, 'WAIVED', {}))
    check('every required part', not lacking, ', '.join('%s (%s %d of %d)' % (m.label, m.zone, m.found, m.wanted) for m in lacking),
          'add the part in the car\'s fittings or Trim; WAIVED only for a part the real car has not got')
    widths = _widest_by_height(found['backlight'])
    above = widths[widths.index(max(widths)):]
    check('back window narrows upward', all(b <= a + 0.01 for a, b in zip(above, above[1:])), [round(w, 3) for w in widths],
          'Cabin.backlight and back_corner')
    heights = _highest_by_width(found['windshield'])
    check('windshield header is one arc', all(b <= a + 0.003 for a, b in zip(heights, heights[1:])) and heights[0] - heights[-1] < 0.05,
          [round(z, 3) for z in heights], 'Cabin.windshield header against the eave\'s first point')
    crest = [z for _s, z in found['crest']]
    bends = [abs(a - 2 * b + c) for a, b, c in zip(crest, crest[1:], crest[2:])]
    worst = bends.index(max(bends)) + 1
    check('cut edges are sharp', not found['creases_smoothed'], '%d edges at a hard angle are shaded smooth' % found['creases_smoothed'],
          'vehicles.solids.sharpen on the cut mesh; smooth shading across the edge draws saw teeth')
    check('fender line is smooth', max(bends) < 0.012, 'bend %.3f at s %.2f' % (max(bends), found['crest'][worst][0]),
          'Body.fender, front_fender.end/end_blend and rear_fender at that s')
    if getattr(module, 'SINGLE_CREST', False):
        peak = crest.index(max(crest))
        check('fender line rises once and falls once',
              all(b >= a - 0.006 for a, b in zip(crest[:peak], crest[1:peak + 1]))
              and all(b <= a + 0.006 for a, b in zip(crest[peak:], crest[peak + 1:])), [round(z, 3) for z in crest], 'Body.fender')
    check('no hole under the windows', not found['holes'], found['holes'][:5],
          'Cabin.belt_half_width narrower, or the body higher and wider there')
    check('the doorways are clear', not found['doorway'], found['doorway'][:5],
          'something of the body or the greenhouse runs across a door opening: a fault of the library')
    check('a post stands between the doors', not found['posts'], found['posts'][:5], 'vehicles.doors: the post behind the shut line')
    check('each door comes up to its window', not found['door_tops'], found['door_tops'][:6], 'vehicles.doors: the rail on the door')
    check('the pillar between the doors is one piece from floor to roof', not found['broken_posts'], found['broken_posts'][:8],
          'vehicles.doors: the post behind the shut line')
    check('the underside is an undercarriage', not found['bare_underside'],
          '%d points, such as %s' % (len(found['bare_underside']), found['bare_underside'][:4]), 'vehicles.chassis')
    check('the undercarriage is very low polygon', found['chassis_triangles'] <= CHASSIS_BUDGET,
          '%d triangles, budget %d' % (found['chassis_triangles'], CHASSIS_BUDGET), 'vehicles.chassis')
    check('pillars are solid', not found['sheets'], found['sheets'], 'vehicles.solids.loft for every pillar')
    check('each post runs into the window pillar above it', not found['ledges'], found['ledges'],
          'vehicles.doors: the head of the post')
    check('no cut under smoothing', not found['cut_under_smoothing'], found['cut_under_smoothing'], 'a fault of the library: report it')
    low, high = getattr(module, 'BUMPER_REACH', (0.0, 0.2))
    check('bumpers close to the body', all(low < r < high for r in found['ends']), [round(r, 3) for r in found['ends']],
          'Bumper.reach and standoff')
    check('trim strips lie on the body', all(share == 0.0 for share in found['buried'].values()), found['buried'],
          'move the strip\'s outline inside the panel')
    check('end panels level', max(found['twist']) < 0.004, [round(t, 4) for t in found['twist']], 'Body.nose_rake and tail_rake')
    check('end panels not folded', max(found['folded']) < 0.003, [round(a, 4) for a in found['folded']],
          'something within 12 cm of the end faces back into the car: the end sections crossing, or the greenhouse or a panel '
          'that close to the end')
    check('steering wheel clear of the dash and seats', not found['wheel_touches'] and found['wheel_clearance'] > 0.015,
          'touches %s; nearest %.3f' % (found['wheel_touches'], found['wheel_clearance']),
          'Interior.wheel_s further back, or wheel_radius smaller')
    check('nothing on the dash face cuts its pad', not found['pad_cut'], found['pad_cut'][:6], 'vehicles.interior._dash')
    check('seat backs lean back', all(10.0 <= a <= 32.0 for a in found['recline'].values()),
          {k: round(a, 1) for k, a in found['recline'].items()}, 'Interior.recline, in degrees rearward from upright')
    reach = module.SPEC.interior.chest() - module.SPEC.interior.wheel_s
    check('wheel over the driver\'s lap', 0.25 <= reach <= 0.36, 'hub %.2f m ahead of the chest' % reach,
          'Interior.wheel_s about 0.21 m ahead of seats[0]')
    dark = [k for k in LIGHTS if k not in found['lights']]
    check('every lamp switches by itself', not dark, 'no lamp for %s' % ', '.join(dark) if dark else len(found['lights']),
          'give the lamp\'s lens car.light(name, lens) in the car\'s fittings')
    hidden = {k: round(seen, 2) for k, (seen, _backed) in found['lamps'].items() if seen < 0.6}
    check('every lamp can be seen', not hidden, 'share seen %s' % hidden if hidden else len(found['lamps']),
          'the lamp is inside the body: move it out to the surface, or cut its recess')
    hanging = {k: round(backed, 2) for k, (_seen, backed) in found['lamps'].items() if backed < 0.9}
    check('no lamp hangs off the body', not hanging, 'share with the car behind %s' % hanging if hanging else len(found['lamps']),
          'move the lamp inboard, onto the panel')
    boxy = flat(module.SPEC)
    check('metal is rounded', not boxy, '; '.join('%s %.1f cm of %.1f' % (n, 100 * got, 100 * want) for n, got, want, _k in boxy),
          '; '.join(k for _n, _g, _w, k in boxy) + ' (docs/PROCESS.md, rounded metal)')
    check('speed and fuel dials', set(DIALS) <= set(found['dials']), found['dials'], 'Interior.gauges, with a kind for each')
    check('feet go under the dash', min(found['footwell']) >= FOOTWELL, 'reaches %s m past the dash face' %
          [round(d, 2) for d in found['footwell']], 'Interior.span: start it 0.38 m ahead of dash_s')
    return out
