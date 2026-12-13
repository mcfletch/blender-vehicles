"""Turned parts, parts swept along curves, and the fittings built from them: wheels, lamps, bumpers, the grille, chrome trim and
mirrors."""
from __future__ import annotations

import math
from collections.abc import Sequence

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

from vehicles.profile import Point, along, at, grille_bar, grille_point, grille_reach, superellipse
from vehicles.scene import Build
from vehicles.scoop import ring
from vehicles.solids import box, front_prism, mesh_object, outward
from vehicles.spec import Scoop
from vehicles.surface import body_half_width, raked, tumble
from vehicles.wheels import sidewall, spoke

__all__ = [
    'arch_lip', 'bumper', 'dome', 'fuel_flap', 'grille', 'hood_scoop', 'lamp',
    'lathe', 'onto_body', 'rotation_to', 'side_mirror', 'spear', 'tube', 'wheel',
]

Material = bpy.types.Material | Sequence[bpy.types.Material]


def rotation_to(direction: Sequence[float]) -> Euler:
    """The rotation that turns +Z to ``direction``."""
    return Vector((0, 0, 1)).rotation_difference(Vector(direction)).to_euler()


def lathe(car: Build, name: str, profile: Sequence[Point], material: Material, segments: int = 48,
          location: Sequence[float] = (0, 0, 0), rotation: Sequence[float] = (0, 0, 0), smooth: bool = True) -> bpy.types.Object:
    """A solid of revolution of ``profile``, ``(radius, depth)`` points, about its local Z axis, placed at ``location`` and turned
    by ``rotation``."""
    bm = bmesh.new()
    rings = []
    for k in range(segments):
        a = 2 * math.pi * k / segments
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), d)) for r, d in profile])
    for k in range(segments):
        ra, rb = rings[k], rings[(k + 1) % segments]
        for j in range(len(profile) - 1):
            if profile[j][0] < 1e-6 and profile[j + 1][0] < 1e-6:
                continue
            bm.faces.new((ra[j], rb[j], rb[j + 1], ra[j + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    for m in (material if isinstance(material, (list, tuple)) else [material]):
        me.materials.append(m)
    ob = car.link(bpy.data.objects.new(name, me))
    ob.location, ob.rotation_euler = location, rotation
    return ob


def tube(car: Build, name: str, points: Sequence[Sequence[float]], radius: float, material: bpy.types.Material,
         profile: bool = False, closed: bool = False) -> bpy.types.Object:
    """A round tube of ``radius`` along ``points``: a smooth NURBS through them, or with ``profile`` a polyline, for a sweep the
    caller gives its own section (``radius`` 0) or for points already dense."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY' if profile else 'NURBS')
    sp.points.add(len(points) - 1)
    for p, xyz in zip(sp.points, points):
        p.co = (*xyz, 1.0)
    if not profile:
        sp.order_u = min(4, len(points))
        sp.use_endpoint_u = True
    sp.use_cyclic_u = closed
    if radius > 0:
        cu.bevel_mode = 'ROUND'
        cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    # a curve through a few points needs segments between them to run smooth; one through many points is smooth already
    cu.resolution_u = max(2, min(12, 96 // len(points)))
    ob = car.link(bpy.data.objects.new(name, cu))
    cu.materials.append(material)
    return ob


def section_curve(car: Build, name: str, points: Sequence[Point]) -> bpy.types.Object:
    """A closed 2D curve through ``points``, ``(x, y)``, for a sweep's cross-section. It is hidden: it shapes a sweep and is not drawn."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(points) - 1)
    for bp, (x, y) in zip(sp.bezier_points, points):
        bp.co = (x, y, 0)
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    sp.use_cyclic_u = True
    return car.link(bpy.data.objects.new(name, cu), hidden=True)


def wheel(car: Build, name: str, s: float, side: int) -> list[bpy.types.Object]:
    """A tyre, a steel wheel and a chrome hubcap on the axle at ``s``, on ``side`` (+1 right, -1 left), each placed about its own
    axle so it turns about its local Z axis. A whitewall is the band of the outer sidewall the spec names."""
    w = car.spec.wheels
    r = w.radius
    loc = (side * w.track, car.y(s), w.axle_z)
    rot = (0, math.pi / 2 * side, 0)
    half = 0.5 * w.width
    wall = sidewall(w.rim)
    outer = [(f * r, half * (0.9 + 0.1 * f)) for f in wall]
    tread = [(0.965 * r, half * 0.92), (r, half * 0.55), (r, -half * 0.55), (0.965 * r, -half * 0.92)]
    profile = [(f * r, -half * (0.9 + 0.1 * f)) for f in wall] + tread[::-1] + outer[::-1]
    tyre = lathe(car, name + '.tyre', profile, [car.mat['rubber'], car.mat['whitewall']], 72, location=loc, rotation=rot)
    tyre['revolved'] = 72                    # a coarser level draws it with fewer segments, its bands of material where they are
    if w.whitewall is not None:
        inner, outer_r = w.whitewall
        for poly in tyre.data.polygons:
            rr = math.hypot(*poly.center[:2])
            if poly.center[2] > 0.05 and inner * r < rr < outer_r * r:
                poly.material_index = 1
    rim = car.mat['dark' if w.hubcap in ('bowl', 'alloy') else 'steel']
    edge = w.rim * r
    parts = [tyre, lathe(car, name + '.rim', [(0.0, 0.07), (edge - 0.06 * r, 0.07), (edge, 0.06), (edge, -0.06)], rim, 48,
                         location=loc, rotation=rot)]
    if w.hubcap == 'aero':
        parts += _aero(car, name, r, edge, loc, rot)
    elif w.hubcap == 'wire':
        parts += _wires(car, name, r, loc, rot)
    elif w.hubcap == 'alloy':
        parts += _alloy(car, name, r, loc, rot)
    elif w.hubcap == 'bowl':
        # a bowl: a shallow cone with rounded flanks, rising from the rim to a small rounded point
        k = 0.5 * r / 0.177
        cap = [(rr * k, z) for rr, z in [(0.0, 0.178), (0.008, 0.1775), (0.02, 0.175), (0.045, 0.165), (0.075, 0.151), (0.105, 0.135),
                                         (0.135, 0.116), (0.157, 0.098), (0.17, 0.084), (0.176, 0.074), (0.177, 0.068)]]
        parts.append(lathe(car, name + '.cap', cap, car.mat['chrome'], 48, location=loc, rotation=rot))
    else:
        # a dish: a chrome trim ring at the rim, a painted dish and a small chrome centre cap
        ring = [(0.56 * r, 0.062), (0.6 * r, 0.075), (0.66 * r, 0.078), (0.7 * r, 0.07), (0.71 * r, 0.06)]
        parts.append(lathe(car, name + '.ring', ring, car.mat['chrome'], 64, location=loc, rotation=rot))
        dish = [(0.0, 0.095), (0.1 * r, 0.094), (0.22 * r, 0.088), (0.3 * r, 0.075), (0.5 * r, 0.068), (0.56 * r, 0.064)]
        parts.append(lathe(car, name + '.dish', dish, car.mat['paint'], 48, location=loc, rotation=rot))
        centre = [(0.0, 0.112), (0.05 * r, 0.111), (0.12 * r, 0.104), (0.2 * r, 0.094), (0.21 * r, 0.09)]
        parts.append(lathe(car, name + '.cap', centre, car.mat['chrome'], 40, location=loc, rotation=rot))
        # five lug nuts round the cap
        for k in range(5):
            a = 2 * math.pi * k / 5
            parts.append(lathe(car, name + '.lug%d' % k, [(0.0, 0.1), (0.012, 0.1), (0.014, 0.085), (0.014, 0.075)], car.mat['chrome'],
                               12, location=loc, rotation=rot))
            parts[-1].data.transform(_offset(0.28 * r * math.cos(a), 0.28 * r * math.sin(a)))
    return parts


def _aero(car: Build, name: str, r: float, edge: float, loc: tuple, rot: tuple) -> list[bpy.types.Object]:
    """A flat aerodynamic cover over a wheel out to its rim's ``edge``: a shallow cone, a bright rim edge round it, five slim
    dark vents and a small hub."""
    face = [(0.0, 0.112), (0.12 * r, 0.108), (edge - 0.1 * r, 0.096), (edge - 0.02 * r, 0.084), (edge, 0.07), (edge, 0.05)]
    parts = [lathe(car, name + '.cap', face, car.mat['alloy'], 64, location=loc, rotation=rot),
             lathe(car, name + '.ring', [(edge - 0.035 * r, 0.089), (edge - 0.02 * r, 0.094), (edge, 0.085), (edge + 0.008 * r, 0.068)],
                   car.mat['chrome'], 64, location=loc, rotation=rot),
             lathe(car, name + '.hub', [(0.0, 0.117), (0.08 * r, 0.116), (0.11 * r, 0.112), (0.12 * r, 0.106)], car.mat['dark'], 32,
                   location=loc, rotation=rot)]
    verts, faces = [], []
    for k in range(5):
        a = 2 * math.pi * k / 5
        for f, spread in ((0.24, 0.035), (edge / r - 0.12, 0.07)):
            height = 0.112 - (0.112 - 0.096) * f * r / (edge - 0.1 * r) + 0.0015
            verts += [(f * r * math.cos(a + d), f * r * math.sin(a + d), height) for d in (-spread, spread)]
        faces.append([4 * k, 4 * k + 2, 4 * k + 3, 4 * k + 1])
    vents = mesh_object(car, name + '.vents', verts, faces, car.mat['dark'])
    vents.location, vents.rotation_euler = loc, rot
    return [*parts, vents]


def _wires(car: Build, name: str, r: float, loc: tuple, rot: tuple) -> list[bpy.types.Object]:
    """A wire wheel cover: a chrome ring at the rim, two crossed rows of spokes from a hub standing out from it, and a cap."""
    ring = [(0.56 * r, 0.062), (0.6 * r, 0.078), (0.67 * r, 0.08), (0.71 * r, 0.068), (0.72 * r, 0.055)]
    hub = [(0.0, 0.125), (0.07 * r, 0.124), (0.14 * r, 0.116), (0.19 * r, 0.1), (0.2 * r, 0.07)]
    parts = [lathe(car, name + '.ring', ring, car.mat['chrome'], 64, location=loc, rotation=rot),
             lathe(car, name + '.dish', [(0.0, 0.05), (0.56 * r, 0.06)], car.mat['dark'], 48, location=loc, rotation=rot),
             lathe(car, name + '.cap', hub, car.mat['chrome'], 40, location=loc, rotation=rot)]
    verts, faces = [], []
    for row, (count, inner, outer, lead) in enumerate(((36, 0.108, 0.07, 0.55), (36, 0.088, 0.062, -0.55))):
        for k in range(count):
            a = 2 * math.pi * (k + 0.5 * row) / count
            ends = [(0.17 * r * math.cos(a), 0.17 * r * math.sin(a), inner),
                    (0.58 * r * math.cos(a + lead), 0.58 * r * math.sin(a + lead), outer)]
            start = len(verts)
            for x, y, z in ends:
                verts += [(x + 0.0032 * math.cos(t), y + 0.0032 * math.sin(t), z) for t in (0.0, 2.1, 4.2)]
            faces += [[start + i, start + (i + 1) % 3, start + 3 + (i + 1) % 3, start + 3 + i] for i in range(3)]
    spokes = mesh_object(car, name + '.spokes', verts, faces, car.mat['chrome'])
    spokes.location, spokes.rotation_euler = loc, rot
    return [*parts, spokes]


def _alloy(car: Build, name: str, r: float, loc: tuple, rot: tuple) -> list[bpy.types.Object]:
    """A cast wheel: a broad lip at the rim, six spokes standing over its dark inside, a hub and its five nuts."""
    metal = car.mat['alloy']
    lip = [(0.53 * r, 0.07), (0.55 * r, 0.096), (0.62 * r, 0.11), (0.66 * r, 0.108), (0.68 * r, 0.09)]
    hub = [(0.0, 0.118), (0.09 * r, 0.117), (0.16 * r, 0.11), (0.19 * r, 0.085)]
    parts = [lathe(car, name + '.ring', lip, metal, 48, location=loc, rotation=rot),
             lathe(car, name + '.cap', hub, metal, 32, location=loc, rotation=rot)]
    for k in range(6):
        verts, faces = spoke(0.56 * r, 2 * math.pi * k / 6)
        part = mesh_object(car, name + '.spoke%d' % k, [tuple(v) for v in verts], faces, metal)
        part.location, part.rotation_euler = loc, rot
        parts.append(part)
    for k in range(5):
        a = 2 * math.pi * (k + 0.5) / 5
        parts.append(lathe(car, name + '.lug%d' % k, [(0.0, 0.13), (0.011, 0.129), (0.013, 0.11)], car.mat['dark'], 10,
                           location=loc, rotation=rot))
        parts[-1].data.transform(_offset(0.11 * r * math.cos(a), 0.11 * r * math.sin(a)))
    return parts


def _offset(x: float, y: float):
    from mathutils import Matrix
    return Matrix.Translation((x, y, 0.0))


def lamp(car: Build, name: str, centre: Sequence[float], radius: float, lens: str, depth: float = 0.06,
         facing: Sequence[float] = (0, 1, 0)) -> list[bpy.types.Object]:
    """A round lamp set into the body: a chrome reflector bowl, a lens a little behind the bezel, and the bezel ring. ``facing`` is
    the direction it looks; the recess is the caller's."""
    rot = rotation_to(np.asarray(facing, 'd') / np.linalg.norm(facing))
    reflector = [(0.0, -depth), (radius * 0.35, -depth * 0.85), (radius * 0.7, -depth * 0.5), (radius * 0.95, -0.005)]
    lens_profile = [(0.0, 0.012), (radius * 0.5, 0.008), (radius * 0.92, -0.002)]
    bezel = [(radius * 0.9, -0.004), (radius * 1.0, 0.012), (radius * 1.12, 0.014), (radius * 1.2, 0.004), (radius * 1.22, -0.01)]
    return [lathe(car, name + '.reflector', reflector, car.mat['reflector'], 32, location=centre, rotation=rot),
            lathe(car, name + '.lens', lens_profile, car.mat[lens], 32, location=centre, rotation=rot),
            lathe(car, name + '.bezel', bezel, car.mat['chrome'], 40, location=centre, rotation=rot)]


def dome(car: Build, name: str, centre: Sequence[float], width: float, height: float, depth: float,
         material: bpy.types.Material, facing: int = -1, corners: float = 8.0) -> bpy.types.Object:
    """A rounded rectangle swelling ``depth`` towards ``facing`` (-1 rearward, +1 forward): a lens or a badge's blank."""
    e = 2.0 / corners
    around = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    shares = [1.0, 0.97, 0.88, 0.7, 0.4]
    verts = []
    for k in shares:
        y = centre[1] + facing * depth * (1 - k ** 4)
        for t in around:
            u, v = superellipse(t, e)
            verts.append((centre[0] + 0.5 * width * k * u, y, centre[2] + 0.5 * height * k * v))
    n = len(around)
    faces = [[r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k] for r in range(len(shares) - 1)
             for k in range(n)]
    faces.append([(len(shares) - 1) * n + k for k in range(n)])
    ob = mesh_object(car, name, verts, faces, material)
    outward(ob)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def arch_lip(car: Build, body: bpy.types.Object, name: str, outline: Sequence[Point], side: int, radius: float = 0.014) -> None:
    """The rolled edge of a wheel opening: a painted bead on the body along ``outline``, ``(s, z)`` a little outside the cut."""
    points = onto_body(car, body, along(outline, 64), side, 0.0)
    tube(car, name, points, radius, car.mat['paint'], profile=True)


def hood_scoop(car: Build, body: bpy.types.Object, name: str, shape: Scoop) -> None:
    """A scoop standing on the hood: a painted shell that fairs into it rearward, a rolled lip round a dark mouth, and two vanes."""
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())

    def on_hood(x: float, s: float, height: float) -> tuple[float, float, float]:
        hit = tree.ray_cast(Vector((x, car.y(s), 2.0)), Vector((0, 0, -1)))[0]
        return x, car.y(s), (hit.z if hit is not None else 0.0) + height

    def loft(label: str, rings: list, material: bpy.types.Material, cap: bool) -> None:
        n = len(rings[0])
        verts = [v for r in rings for v in r]
        faces = [[a * n + k, a * n + k + 1, (a + 1) * n + k + 1, (a + 1) * n + k] for a in range(len(rings) - 1) for k in range(n - 1)]
        if cap:
            faces.append([(len(rings) - 1) * n + k for k in range(n)])
        ob = mesh_object(car, label, verts, faces, material)
        for poly in ob.data.polygons:
            poly.use_smooth = True

    loft(name, [[on_hood(*p) for p in ring(shape, t)] for t in np.linspace(0, 1, 32)], car.mat['paint'], False)
    mouth = ring(shape, 0.0)
    tube(car, name + '.lip', [on_hood(x, s - 0.004, h) for x, s, h in mouth], 0.009, car.mat['paint'], profile=True)
    throat = [[on_hood(0.96 * x, s + back, 0.93 * h) for x, s, h in mouth] for back in (0.004, 0.11)]
    loft(name + '.mouth', throat, car.mat['dark'], True)
    for k, share in enumerate((-0.34, 0.34)):
        x = share * shape.half_width
        foot, head = on_hood(x, shape.front_s + 0.03, 0.0), on_hood(x, shape.front_s + 0.03, 0.9 * shape.height)
        tube(car, name + '.vane%d' % k, [foot, head], 0.006, car.mat['dark'], profile=True)


def bumper(car: Build, name: str, front: bool) -> None:
    """A chrome bar of a rounded section standing clear of the nose or tail on brackets, deepest at the middle, turning a tight
    corner and running back a little way along each side, with its overriders."""
    spec = car.spec
    bp = spec.bumper
    z0 = bp.front_z if front else bp.rear_z
    sign = 1 if front else -1
    end_s = 0.0 if front else spec.body.length
    wrap_s = bp.wrap[0] if front else bp.wrap[1]
    if bp.reach is None:
        y0 = car.y(end_s) + sign * (bp.standoff + 0.012 - bp.bow)
    else:
        deepest = max(x for x, _y in bp.section) * (1 + bp.swell)
        y0 = car.y(end_s) + sign * (bp.reach - bp.bow - deepest)
    x_side = body_half_width(spec.body, wrap_s, bp.measure_z if bp.measure_z is not None else z0) + bp.standoff + 0.012
    y_end = car.y(wrap_s)
    r = bp.corner_radius
    corner = [(x_side - r + r * math.sin(a), y0 - sign * (r - r * math.cos(a))) for a in np.linspace(0, math.pi / 2, 6)]
    # the bar bows forward at the middle and sweeps back to the corners
    bow = [(f * (x_side - r), y0 + sign * bp.bow * (1 - f * f)) for f in np.linspace(0, 1, 7)[:-1]]
    right = bow + corner + [(x_side, y_end)]
    yb = lambda x: y0 + sign * bp.bow * (1 - min(abs(x) / (x_side - r), 1.0) ** 2)     # the bar's back at x
    if bp.split:            # two quarter bumpers, each from beside the middle round its corner
        half = [(bp.split, yb(bp.split))] + [(x, y) for x, y in right if x > bp.split + 0.02 or y == y_end]
        bars = {name + '.left': [(-x, y) for x, y in reversed(half)], name + '.right': half}
    else:
        bars = {name: [(-x, y) for x, y in reversed(right[1:])] + right}
    section = section_curve(car, name + '.section', bp.section)
    for label, plan in bars.items():
        ob = tube(car, label, [(x, y, z0) for x, y in plan], 0.0, car.mat[bp.material], profile=True)
        ob.data.bevel_mode = 'OBJECT'
        ob.data.bevel_object = section
        ob.data.use_fill_caps = True
        ob.data.resolution_u = 2
        # the bar is deepest at the middle and slims towards the corners
        for p, (x, _) in zip(ob.data.splines[0].points, plan):
            p.radius = 1.0 + bp.swell * (1 - min(abs(x) / (x_side - r), 1.0) ** 2)
    for x in bp.overriders:
        tube(car, name + '.over%+.0f' % (x * 10), [(x, yb(x) + sign * 0.03, z0 - 0.10), (x, yb(x) + sign * 0.085, z0 + 0.0),
                                                   (x, yb(x) + sign * 0.07, z0 + 0.08), (x, yb(x) + sign * 0.02, z0 + 0.15)],
             bp.overrider_radius, car.mat[bp.material])
    for x in (b for b in bp.brackets if abs(b) >= bp.split):
        foot = car.y(raked(spec.body, end_s, z0)) - sign * 0.06        # inside the body at the bar's height
        tube(car, name + '.bracket%+.0f' % (x * 10), [(x, foot, z0), (x, yb(x) - sign * 0.01, z0)], 0.018, car.mat['dark'])


def onto_body(car: Build, body: bpy.types.Object, points: Sequence[Point], side: int, lift: float) -> list[tuple[float, float, float]]:
    """``points``, ``(s, z)`` on the side view, carried across onto ``side`` of the body's surface and ``lift`` metres off it."""
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    out = []
    for s, z in points:
        hit, normal = tree.ray_cast(Vector((side * 2.0, car.y(s), z)), Vector((-side, 0, 0)))[:2]
        if hit is not None:
            out.append(tuple(hit + normal * lift))
    return out


def spear(car: Build, body: bpy.types.Object, name: str, side: int, points: Sequence[Point], radius: float = 0.008) -> bpy.types.Object:
    """A thin chrome strip along the side through ``points``, ``(s, z)``, standing a little proud of the paint."""
    return tube(car, name, onto_body(car, body, along(points, 24), side, 0.006), radius, car.mat['chrome'])


def fuel_flap(car: Build, body: bpy.types.Object, outline: Sequence[Point]) -> bpy.types.Object:
    """The fuel filler's flap, a dark shut line round ``outline``, ``(s, z)``, on the driver's side. A car has one."""
    line = spear(car, body, car.name('flap', 'left'), -1, outline, radius=0.003)
    line.data.materials[0] = car.mat['dark']
    return line


def grille(car: Build) -> list[bpy.types.Object]:
    """The grille: a wide opening with an arched top, standing proud of the nose in a chrome collar, with an egg-crate of chrome
    uprights and bars in front of a dark mouth, the middle bar heavier and bowed forward. A recessed grille sits in a mouth
    cut into the nose: the cutter for it is returned, for the caller to subtract from the body."""
    gr = car.spec.grille
    if gr is None:
        return []
    e = 2.0 / gr.round

    def outline(n: int = 64, scale: float = 1.0) -> list[Point]:
        pts = []
        for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
            u, v = superellipse(t, e)
            pts.append(grille_point(gr, u * scale, v * scale))
        return pts

    face = car.y(gr.recess)
    front = face + gr.proud
    back_ring = [(x, face - 0.01, z) for x, z in outline(48, 1.06)]
    front_ring = [(x, front, z) for x, z in outline(48, 1.03)]
    collar = mesh_object(car, car.name('grille', 'collar'), back_ring + front_ring,
                         [[k, (k + 1) % 48, 48 + (k + 1) % 48, 48 + k] for k in range(48)], car.mat[gr.surround])
    for poly in collar.data.polygons:
        poly.use_smooth = True
    mesh_object(car, car.name('grille', 'back'), [(x, face + 0.004, z) for x, z in outline()], [list(range(64))], car.mat['dark'])
    tube(car, car.name('grille', 'surround'), [(x, front, z) for x, z in outline(48, 1.03)], 0.02, car.mat[gr.surround], closed=True)
    inset = front - 0.02
    for k, u in enumerate(np.linspace(-0.92, 0.92, gr.uprights)):
        end = 0.97 * grille_reach(gr, u)
        points = [(x, inset, z) for x, z in (grille_point(gr, u, v) for v in np.linspace(-end, end, 5))]
        tube(car, car.name('grille', 'upright%d' % k), points, 0.0065, car.mat[gr.finish])
    for k, (v, r) in enumerate(gr.bars):
        tube(car, car.name('grille', 'bar%d' % k), grille_bar(gr, v, r, inset + 0.008), r, car.mat[gr.finish])
    if not gr.recess:
        return []
    return [front_prism(car, 'cut.grille', outline(48, 1.08), -0.2, gr.recess, car.mat['dark'])]


def side_mirror(car: Build, label: str, side: int) -> list[bpy.types.Object]:
    """A mirror on the front of the door top, its glass facing back along the car: a round chrome one on a swept stalk, or with
    ``Spec.mirror`` 'box' a moulded housing on a short arm."""
    spec = car.spec
    s = spec.doors.mirror_s
    edge = at(spec.body.half_width, s) * tumble(spec.body, 1.0) - 0.02          # the door top's outer edge
    belt = spec.belt_z
    base = (side * edge, car.y(s), belt + 0.004)
    if spec.mirror == 'box':
        head = Vector((side * (edge + 0.13), car.y(s + 0.03), belt + 0.11))
        arm = tube(car, car.name('mirror', label, 'stalk'), [base, (side * (edge + 0.07), car.y(s + 0.03), belt + 0.06)], 0.018,
                   car.mat['trim'], profile=True)
        shell = box(car, car.name('mirror', label, 'head'), tuple(head), (0.17, 0.09, 0.14), car.mat['trim'], bevel=0.035,
                    subdivide=1)
        glass = box(car, car.name('mirror', label, 'glass'), (head.x, head.y - 0.046, head.z), (0.14, 0.004, 0.11),
                    car.mat['reflector'], bevel=0.0)
        return [arm, shell, glass]
    head = Vector((side * (edge + 0.085), car.y(s + 0.0498), belt + 0.12))
    stalk = tube(car, car.name('mirror', label, 'stalk'), [base, (side * (edge + 0.04), car.y(s + 0.0166), belt + 0.07),
                                                         tuple(head + Vector((0, 0.02, -0.03)))], 0.008, car.mat['chrome'])
    rot = rotation_to((side * 0.15, 1, 0))
    back = [(0.0, 0.03), (0.026, 0.028), (0.045, 0.016), (0.053, 0.002), (0.054, -0.004)]
    shell = lathe(car, car.name('mirror', label, 'head'), back, car.mat['chrome'], 32, location=tuple(head), rotation=rot)
    glass = lathe(car, car.name('mirror', label, 'glass'), [(0.0, -0.002), (0.05, -0.002)], car.mat['reflector'], 32,
                  location=tuple(head), rotation=rot)
    return [stalk, shell, glass]


def rear_view_mirror(car: Build) -> list[bpy.types.Object]:
    """The inside mirror, hanging from the middle of the windshield header."""
    header_s, header_z = car.spec.cabin.windshield[1]
    top = (0.0, car.y(header_s + 0.0664), header_z - 0.012)
    stem = (0.0, car.y(header_s + 0.083), header_z - 0.06)
    return [tube(car, car.name('mirror', 'inside', 'stem'), [top, stem], 0.006, car.mat['chrome']),
            box(car, car.name('mirror', 'inside'), (0.0, stem[1] - 0.005, stem[2] - 0.03), (0.2, 0.018, 0.055), car.mat['dark'],
                bevel=0.008)]
