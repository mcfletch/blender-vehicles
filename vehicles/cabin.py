"""The greenhouse: a shell of plan slices from below the belt to the roof's crown, with the glass cut out of it as panes, each in
chrome, and the posts between them."""
from __future__ import annotations

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from vehicles.greenhouse import Greenhouse
from vehicles.parts import tube
from vehicles.profile import line_at
from vehicles.scene import Build
from vehicles.solids import (
    apply_boolean,
    apply_modifiers,
    copy_object,
    drop_scaffold,
    front_prism,
    mesh_object,
    outward,
    scaffold,
    side_prism,
)

__all__ = ['cabin', 'volume']

def volume(car: Build, g: Greenhouse, name: str, z0: float, z1: float, material: bpy.types.Material, rows: int = 12) -> bpy.types.Object:
    """The space inside the greenhouse from ``z0`` up to ``z1``, as a closed solid: its plan slices, the foot's outline carried
    straight down below the foot. Hidden, for clipping what has to stay inside the glass."""
    c = g.c
    levels = [min(z0, c.foot_z), *np.linspace(c.foot_z, min(z1, g.crown_z - 0.01), rows)]
    verts = []
    for z in levels:
        half = g.slice(max(z, c.foot_z))
        verts += [(x, car.y(s), z) for x, s in half + [(-x, s) for x, s in reversed(half[1:-1])]]
    n = len(verts) // len(levels)
    faces = [list(range(n))[::-1], list(range(len(verts) - n, len(verts)))]
    faces += [[r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n,
               (r + 1) * n + k] for r in range(len(levels) - 1) for k in range(n)]
    ob = mesh_object(car, name, verts, faces, material, hidden=True)
    outward(ob)
    return ob


def _shell(car: Build, g: Greenhouse) -> bpy.types.Object:
    c = g.c
    levels = c.foot_z + (g.crown_z - c.foot_z) * (1 - (1 - np.linspace(0, 1, 30)) ** 1.5)
    bm = bmesh.new()
    rows = []
    # a skirt below the foot, the foot's outline carried straight down, so the greenhouse reaches into the body wherever the body's
    # top falls below the foot, and the two trim each other closed
    for z in [c.foot_z - c.skirt, c.foot_z - c.skirt / 2, *levels]:
        half = g.slice(max(z, c.foot_z))
        full = half + [(-x, s) for x, s in reversed(half[1:-1])]
        rows.append([bm.verts.new((x, car.y(s), z)) for x, s in full])
    n = len(rows[0])
    for a, b in zip(rows[:-1], rows[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])).smooth = True
    bmesh.ops.remove_doubles(bm, verts=rows[-1], dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    # the top row collapses to the crown and leaves loose edges there, which would leave the shell open to the booleans
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_edges], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(car.name('cabin'))
    bm.to_mesh(me)
    bm.free()
    me.materials.append(car.mat[c.roof])
    shell = car.link(bpy.data.objects.new(car.name('cabin'), me))
    sub = shell.modifiers.new('subsurf', 'SUBSURF')
    sub.levels, sub.render_levels = 2, 2
    apply_modifiers(shell)
    # closed along its foot so the booleans have an inside; the closing faces are scaffold
    me.materials.append(scaffold())
    bm = bmesh.new()
    bm.from_mesh(me)
    new = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)['faces']
    for f in bmesh.ops.triangulate(bm, faces=new)['faces']:
        f.material_index = 1
    bm.to_mesh(me)
    bm.free()
    return shell


def cabin(car: Build, tub_ob: bpy.types.Object) -> dict[str, list[bpy.types.Object]]:
    """The greenhouse on ``tub_ob``, trimmed to it and trimming it; the panes, their chrome and seals, and the pillars. Returns the
    parts that belong to each door, by side label, so the doors can carry their own glass."""
    g = Greenhouse(car.spec.cabin)
    shell = _shell(car, g)
    # the greenhouse and the body trim each other: the foot of the glass follows the hood and the deck, and nothing of the body
    # stands inside the glass; what the greenhouse cuts from the body is left as the cowl top and the parcel shelf
    inside = copy_object(car, shell, 'cut.greenhouse')
    inside.data.materials.clear()
    inside.data.materials.append(car.mat['interior'])
    for poly in inside.data.polygons:
        poly.material_index = 0
    inside.hide_set(True)
    trim = copy_object(car, tub_ob, 'cut.body')
    apply_modifiers(trim)
    trim.data.materials.clear()
    trim.data.materials.append(scaffold())
    for poly in trim.data.polygons:
        poly.material_index = 0
    trim.hide_set(True)
    apply_boolean(car, shell, trim, 'DIFFERENCE')
    bpy.data.objects.remove(trim)
    apply_boolean(car, tub_ob, inside, 'DIFFERENCE')
    bpy.data.objects.remove(inside)
    door_parts: dict[str, list[bpy.types.Object]] = {'left': [], 'right': []}
    for side, label in ((-1, 'left'), (1, 'right')):
        if g.c.vent_s is not None:
            door_parts[label] += _vent_post(car, g, shell, side)
        _a_pillar(car, g, shell, side)
    for cutter in _openings(car, g):
        which = cutter.name.split('.')[1]
        if which == 'windshield':
            _parallel_header(car, g, shell, cutter)
        pane = copy_object(car, shell, car.name('glass', which))
        apply_boolean(car, pane, cutter, 'INTERSECT')
        apply_boolean(car, shell, cutter, 'DIFFERENCE')
        drop_scaffold(pane)
        for k in range(len(pane.data.materials)):
            pane.data.materials[k] = car.mat['glass']
        chrome = 0.010 if which in g.c.gasket else 0.007
        bead = _frame(car, pane.name.replace('glass', 'frame'), pane, chrome)
        if which in g.c.gasket:
            _gasket(car, bead, pane, g.c.gasket[which], chrome)
        if which.startswith('side'):
            label = 'left' if which.endswith('-1') else 'right'
            door_parts[label] += [pane, bead]
    drop_scaffold(shell)
    return door_parts


def _parallel_header(car: Build, g: Greenhouse, shell: bpy.types.Object, shield: bpy.types.Object) -> None:
    """Lower the windshield cutter's top so the header runs parallel to the glass's foot: the foot follows the hood's crown down
    to the corners, and the header stands the same height above it all the way across, its height at the centre line kept."""
    c = g.c
    probe = copy_object(car, shell, 'cut.probe')
    apply_boolean(car, probe, shield, 'INTERSECT')
    pts = np.array([v.co[:] for v in probe.data.vertices])
    bpy.data.objects.remove(probe)
    if len(pts) == 0:
        return
    xs, zs = np.abs(pts[:, 0]), pts[:, 2]
    edges = np.linspace(0.0, xs.max(), 18)
    centres, feet = [], []
    for a, b in zip(edges[:-1], edges[1:]):
        inside = (xs >= a) & (xs <= b)
        if inside.any():
            centres.append(0.5 * (a + b))
            feet.append(zs[inside].min())
    feet = np.convolve(np.pad(feet, 2, mode='edge'), np.ones(5) / 5, mode='valid')
    height = c.windshield[1][1] + c.header_rise - feet[0]
    under = [(x, float(np.interp(abs(x), centres, feet)) + height) for x in np.linspace(-1.4, 1.4, 57)]
    above = front_prism(car, 'cut.header', under + [(1.4, 3.0), (-1.4, 3.0)], -1.0, c.windshield[1][0] + 0.5)
    apply_boolean(car, shield, above, 'DIFFERENCE')
    bpy.data.objects.remove(above)


def _openings(car: Build, g: Greenhouse) -> list[bpy.types.Object]:
    """The solids that cut the glass out of the greenhouse: the windshield back to the A pillars, each side's glass, and the
    backlight."""
    c = g.c
    wide, far_front, far_rear = 1.3, -1.0, car.spec.body.length + 1.0
    lo = c.foot_z - c.glass_below
    drip = c.drip_z + c.drip_clear
    a_lo, a_hi = line_at(c.a_pillar, lo), line_at(c.a_pillar, drip)
    (header_s, header_z) = c.windshield[1]
    header = (header_s + c.header_ahead, header_z + c.header_rise)
    shield = side_prism(car, 'cut.windshield', [(far_front, lo), (a_lo, lo), (a_hi, drip), header, (far_front, header[1])], -wide, wide)
    gap = c.pillar_gap
    side_outline = ([(line_at(c.a_pillar, lo) + gap, lo), (line_at(c.a_pillar, c.drip_z) + gap, c.drip_z)] + g.side_glass_top[:-1] +
                    [(g.side_glass_top[-1][0], lo)])
    sides = [side_prism(car, 'cut.side%+d' % s, side_outline, s * 0.5, s * wide) for s in (-1, 1)]
    top = c.drip_z + c.backlight_clear
    b_lo, b_hi = line_at(c.backlight_edge, lo), line_at(c.backlight_edge, top)
    roof = g.crown_z + 0.5
    # behind the backlight's side edge and its header, which leans back from the top of the side edge; the roof above the glass is
    # left by the rear view's arch
    back = side_prism(car, 'cut.backlight', [(far_rear, lo), (b_lo, lo), (b_hi, top), (b_hi + c.backlight_lean * (roof - top), roof),
                                             (far_rear, roof)], -wide, wide)
    # seen from behind, the backlight is a wide arch with rounded upper corners; outboard of it the greenhouse stays as the C pillars
    start = min(s for s, _ in c.backlight_edge) - 0.2
    rear = front_prism(car, 'cut.backlight.rear', g.backlight_outline(lo, top + c.backlight_lift), start, far_rear)
    apply_boolean(car, back, rear, 'INTERSECT')
    bpy.data.objects.remove(rear)
    return [shield, back, *sides]


def _ray_onto(shell: bpy.types.Object, side: int, points: list[tuple[float, float]], car: Build) -> list[Vector]:
    """``(s, z)`` points carried across onto ``side`` of ``shell``."""
    tree = BVHTree.FromObject(shell, bpy.context.evaluated_depsgraph_get())
    hits = []
    for s, z in points:
        hit = tree.ray_cast(Vector((side * 1.5, car.y(s), z)), Vector((-side, 0, 0)))[0]
        if hit is not None:
            hits.append(hit)
    return hits


def _vent_post(car: Build, g: Greenhouse, shell: bpy.types.Object, side: int) -> list[bpy.types.Object]:
    """The upright chrome post between the vent window and the door glass, standing on the cabin's side."""
    c = g.c
    pts = _ray_onto(shell, side, [(c.vent_s, z) for z in np.linspace(c.foot_z + 0.0249, c.drip_z - 0.00415, 8)], car)
    if len(pts) < 2:
        return []
    label = 'left' if side < 0 else 'right'
    return [tube(car, car.name('vent', label), [(p.x + side * 0.004, p.y, p.z) for p in pts], 0.006, car.mat['chrome'])]


def _a_pillar(car: Build, g: Greenhouse, shell: bpy.types.Object, side: int) -> None:
    """The chrome A pillar: a round post on the greenhouse from the cowl to the top of the windshield."""
    c = g.c
    if c.a_pillar_radius is None:
        return
    zs = np.linspace(c.foot_z + 0.0166, c.drip_z + 0.0083, 12)
    pts = _ray_onto(shell, side, [(line_at(c.a_pillar, z) + 0.010375, z) for z in zs], car)
    if len(pts) >= 2:
        tube(car, car.name('apillar', 'left' if side < 0 else 'right'), [tuple(p) for p in pts], c.a_pillar_radius, car.mat['chrome'])


def _frame(car: Build, name: str, piece: bpy.types.Object, radius: float) -> bpy.types.Object:
    """A chrome bead round the edge of a pane: the pane's boundary loops smoothed along their length and made a round tube."""
    bm = bmesh.new()
    bm.from_mesh(piece.data)
    keep = {e for e in bm.edges if e.is_boundary}
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if e not in keep], context='EDGES_FACES')
    # a boolean's edge zig-zags across the faces it cut; smoothed along the loop, the bead runs true and its reflections with it
    for _ in range(car.spec.cabin.frame_smoothing):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = car.link(bpy.data.objects.new(name, me))
    ob.matrix_world = piece.matrix_world
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        bpy.ops.object.convert(target='CURVE')
    ob.data.bevel_mode = 'ROUND'
    ob.data.bevel_depth = radius
    ob.data.bevel_resolution = 3
    ob.data.materials.clear()
    ob.data.materials.append(car.mat['chrome'])
    return ob


def _gasket(car: Build, frame_ob: bpy.types.Object, pane: bpy.types.Object, width: float, chrome: float) -> None:
    """The black rubber seal inside a pane's chrome: a bead on the glass beside the chrome bead, ``width`` across."""
    tree = BVHTree.FromObject(pane, bpy.context.evaluated_depsgraph_get())
    centre = sum((v.co for v in pane.data.vertices), Vector()) / max(len(pane.data.vertices), 1)
    for k, sp in enumerate(frame_ob.data.splines):
        pts = [Vector(p.co[:3]) for p in sp.points] if len(sp.points) else [b.co.copy() for b in sp.bezier_points]
        if len(pts) < 8:
            continue
        loop = []
        for i, p in enumerate(pts):
            tangent = (pts[(i + 1) % len(pts)] - pts[i - 1]).normalized()
            inward = tree.find_nearest(p)[1].cross(tangent).normalized()
            if inward.dot(centre - p) < 0:
                inward = -inward
            loop.append(tuple(p + inward * (chrome + 0.5 * width)))
        tube(car, '%s.gasket%d' % (frame_ob.name, k), loop, 0.5 * width, car.mat['rubber'], profile=True, closed=True)
