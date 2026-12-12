"""coupe50: a 1950s two-tone hardtop coupe built in Blender from the four source views (coupe50.view0-3.png).

Run inside Blender: exec(open(__file__).read()).  Units are metres; the nose points to +Y, so the glTF export (+Y up, nose -Z) has its
nose toward -Z as the engine wants.  Positions along the car and heights are read from the left-side picture at MPP metres a pixel:
Y(px) along the car, Z(py) above the ground.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

MPP = 0.00415
CENTRE_PX = 522.5
GROUND_PY = 709


def Y(px):
    return (CENTRE_PX - px) * MPP


def Z(py):
    return (GROUND_PY - py) * MPP


def at(table, px):
    """``table``, (px, value) points, read at ``px`` along a monotone cubic through them: smooth, and with no overshoot between points."""
    xs, vs = (np.asarray(c, 'd') for c in zip(*table))
    px = min(max(float(px), xs[0]), xs[-1])
    k = int(np.clip(np.searchsorted(xs, px) - 1, 0, len(xs) - 2))
    h = np.diff(xs)
    d = np.diff(vs) / h
    m = np.empty_like(vs)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    t = (px - xs[k]) / h[k]
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return float(h00 * vs[k] + h10 * h[k] * m[k] + h01 * vs[k + 1] + h11 * h[k] * m[k + 1])


COLLECTION = 'coupe50'


def collection():
    col = bpy.data.collections.get(COLLECTION)
    if col is None:
        col = bpy.data.collections.new(COLLECTION)
        bpy.context.scene.collection.children.link(col)
    return col


def clear():
    col = collection()
    for ob in list(col.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for cu in list(bpy.data.curves):
        if cu.users == 0:
            bpy.data.curves.remove(cu)


def link(ob, hidden=False):
    collection().objects.link(ob)
    if hidden:
        ob.hide_render = True
        ob.hide_viewport = True
    return ob


# -- materials -----------------------------------------------------------------------------------------------------

def principled(name, colour, rough, metal=0.0, coat=0.0, alpha=1.0, emission=None, strength=0.0, transmission=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = colour
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.03
    b.inputs['Alpha'].default_value = alpha
    b.inputs['Transmission Weight'].default_value = transmission
    if emission is not None:
        b.inputs['Emission Color'].default_value = emission
        b.inputs['Emission Strength'].default_value = strength
    m.surface_render_method = 'BLENDED' if alpha < 1 else 'DITHERED'
    m.use_backface_culling = False
    return m


MAT = {}


def materials():
    MAT['paint'] = principled('coupe.paint', (0.14, 0.31, 0.19, 1), 0.3, coat=1.0)
    MAT['cream'] = principled('coupe.cream', (0.54, 0.48, 0.35, 1), 0.3, coat=1.0)
    MAT['chrome'] = principled('coupe.chrome', (0.95, 0.95, 0.95, 1), 0.06, metal=1.0)
    # glass transmits (KHR_materials_transmission in the export), which is what the engine draws as glass over the opaque picture
    MAT['glass'] = principled('coupe.glass', (0.86, 0.95, 0.92, 1), 0.0)
    shader = next(n for n in MAT['glass'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Transmission Weight'].default_value = 1.0
    shader.inputs['IOR'].default_value = 1.5
    MAT['glass'].use_raytrace_refraction = True          # EEVEE shows what is behind transmitting glass only by tracing it
    MAT['glass'].thickness_mode = 'SLAB'                   # each pane is one sheet: thin glass, not a solid lens
    MAT['well'] = principled('coupe.well', (0.01, 0.01, 0.01, 1), 0.9)
    MAT['rubber'] = principled('coupe.rubber', (0.02, 0.02, 0.02, 1), 0.8)
    MAT['whitewall'] = principled('coupe.whitewall', (0.85, 0.83, 0.76, 1), 0.6)
    MAT['dark'] = principled('coupe.dark', (0.015, 0.015, 0.015, 1), 0.7)
    MAT['lens_clear'] = principled('coupe.lens_clear', (0.9, 0.92, 0.95, 1), 0.02, alpha=0.35, emission=(1.0, 0.92, 0.8, 1), strength=0.0)
    MAT['lens_red'] = principled('coupe.lens_red', (0.55, 0.02, 0.02, 1), 0.08, alpha=0.85, emission=(1.0, 0.05, 0.02, 1), strength=0.0)
    MAT['lens_amber'] = principled('coupe.lens_amber', (0.9, 0.45, 0.05, 1), 0.08, alpha=0.85, emission=(1.0, 0.5, 0.05, 1), strength=0.0)
    MAT['reflector'] = principled('coupe.reflector', (0.9, 0.9, 0.9, 1), 0.12, metal=1.0)
    MAT['seat'] = principled('coupe.seat', (0.62, 0.52, 0.38, 1), 0.55)
    MAT['interior'] = principled('coupe.interior', (0.16, 0.24, 0.20, 1), 0.65)
    MAT['carpet'] = principled('coupe.carpet', (0.05, 0.06, 0.055, 1), 0.95)


# -- the lower body ------------------------------------------------------------------------------------------------

# Heights along the car, (px, py) of the left-side picture.  FENDER is the crown of each fender, CROWN the centre line of hood and deck, and
# SHOULDER the crease along the side.  At the front the fenders are pods standing up either side of a hood with one central rise; at the
# back the fender crowns run on to the fin tips over the tail lamps while the deck lid falls away between them.
# Heights along the car, (px, py) of the left-side picture.  CROWN is the centre line of hood and deck, FENDER the crown of each fender.
# The hood is a rounded wedge: it starts at the foot of the windshield's middle, widest there, and slopes down and narrows to the grille.
# The fender crowns start a little below the windshield's outer foot and fall less steeply to the headlamps.  Behind the cabin the fender crowns run on to the fin tips over the tail lamps, above a deck lid that falls away between them.
CROWN = [(46, 484), (54, 468), (66, 462), (85, 458), (100, 449), (115, 435), (135, 425), (160, 420), (220, 416), (300, 410), (345, 406), (378, 405), (790, 428), (830, 428),
         (880, 433), (930, 439), (965, 447), (985, 456), (998, 470)]
# the crest of the body side: one line from the headlamp bumps along the belt to the fin tips.  The trunk lid starts a little above it
# behind the backlight and slopes down between the tail lamps, so the fins stand clear of it at the tail.
FENDER = [(46, 457), (150, 446), (300, 435), (378, 430), (560, 431), (800, 434), (930, 441), (998, 456)]
FENDER_X = [(46, 0.86), (200, 0.84), (300, 0.89), (340, 0.92), (378, 0.92), (800, 0.91), (900, 0.94), (998, 0.95)]
# the hood's (and the trunk lid's) half-width as a fraction of the body's; how far the shelf between the hood (or lid) and the fender
# crest lies below the crest, in metres: a little at the front, where the fenders are rounded, more behind, where they are fins
HOOD = [(46, 0.44), (90, 0.48), (200, 0.59), (280, 0.72), (340, 0.84), (378, 0.88), (800, 0.66), (900, 0.70), (998, 0.72)]
SHELF_DROP = [(46, 0.012), (378, 0.012), (800, 0.02), (880, 0.028), (998, 0.03)]
PANEL_LINE = (0.012, 0.02)            # the shut line round the hood and the trunk lid: width and depth, metres
SHOULDER = [(46, 486), (62, 470), (110, 462), (330, 452), (420, 446), (700, 446), (790, 444), (880, 442), (975, 443), (998, 451)]
# the body's lower edge rakes up from behind the front wheel to the foot of the trunk, so the tail stands much shallower than the grille
BOTTOM = [(46, 600), (62, 612), (140, 628), (300, 642), (450, 641), (600, 638), (700, 633), (800, 623), (880, 611), (950, 597), (998, 585)]
# the side of the door, before the fenders are added to it
HALFW = [(46, 0.70), (62, 0.745), (110, 0.765), (180, 0.765), (300, 0.758), (380, 0.775), (450, 0.787), (560, 0.785), (680, 0.765), (760, 0.74),
         (880, 0.73), (940, 0.71), (975, 0.67), (998, 0.62)]
FRONT_FENDER = 0.035
REAR_FENDER = 0.05


def _smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


# The sweep: one line along the side, (px, py), from low behind the front wheel rising slowly along the door, turning up behind it and
# arcing back over the rear wheel to the rear bumper.  Below it the body stands out, a little at the front and fully over the rear wheel.
SWEEP = [(318, 620), (420, 610), (520, 597), (610, 580), (670, 560), (705, 530), (730, 505), (770, 486), (830, 478), (900, 482), (960, 494),
         (1000, 506)]


# The wheel openings on the side picture, (px, py).  The front one is half a teardrop: a long low slope up from behind the bumper to its
# crown and a steep fall behind the tyre.  The rear one has a straight front edge behind a chrome stone guard, a flat top just over the
# tyre and a back edge that falls across the tyre's rear quarter.
FRONT_ARCH = [(118, 680), (119, 618), (126, 598), (140, 572), (160, 550), (185, 537), (215, 531), (245, 534), (268, 543), (286, 558),
              (299, 580), (306, 605), (309, 630), (310, 680)]
REAR_ARCH = [(737, 680), (737, 562), (744, 552), (770, 548), (800, 547), (830, 549), (848, 555), (862, 567), (874, 584), (884, 600),
             (892, 615), (895, 680)]
STONE_GUARD = (694, 735, 562, 626)       # px from, px to, py top, py foot
TAIL_LAMP = (0.60, 514, 0.058)           # half-width, height on the side picture and the cone's base radius in metres


def fender_offset(px, py):
    """How far the body stands out from the door line at (px, py) of the side picture, in metres: the front fender, and the sweep."""
    front = FRONT_FENDER * _smooth((376 - px) / 10.0) * _smooth((px - 46) / 20.0) * _smooth((at(SHOULDER, px) + 6 - py) / 8.0)
    if px < SWEEP[0][0]:
        return front
    below = py - at(SWEEP, px)
    depth = REAR_FENDER * (0.12 + 0.88 * _smooth((px - 560) / 170.0))
    rear = depth * _smooth(below / 14.0) * _smooth((640 - py) / 12.0) * _smooth((px - SWEEP[0][0]) / 30.0)
    return max(front, rear)


def _tumble(s):
    """The body side's width at height fraction ``s`` from sill to shoulder, as a fraction of the door line: fullest a little below the
    middle, rolling in towards the shoulder and tucking under towards the sill."""
    if s > 0.42:
        return 1.0 - 0.07 * ((s - 0.42) / 0.58) ** 2
    return 1.0 - 0.10 * ((0.42 - s) / 0.42) ** 2


def _stations():
    """Positions along the car, evenly spaced: a change of spacing shows as a ripple once the body is subdivided."""
    return np.linspace(46, 998, 191)


def tub():
    """The lower body as one lofted shell: rings across the car at each station, their side pushed out by the fenders."""
    bm = bmesh.new()
    rings = []
    stations = _stations()
    for px in stations:
        w = at(HALFW, px)
        bpy_ = at(BOTTOM, px)
        zb, zs, zc, zf = Z(bpy_), Z(at(SHOULDER, px)), Z(at(CROWN, px)), Z(at(FENDER, px))
        e = at(HOOD, px) * w
        cx = at(FENDER_X, px) * w
        gap_w, gap_d = PANEL_LINE
        shelf = min(zf, zc) - at(SHELF_DROP, px)
        ze = shelf + 0.004
        side = [(w * _tumble((z - zb) / (zs - zb)), z) for z in np.linspace(zb + 0.11, zs - 0.06, 26)]
        lower = [(0.0, zb), (0.4 * w, zb), (0.75 * w, zb), (0.9 * w, zb + 0.012), (0.95 * w, zb + 0.045)] + side
        top = w * _tumble(1.0)
        d = max(cx - e - gap_w, 0.004)       # the shelf between the crest and the shut line narrows to nothing at the cowl
        upper = [(w * _tumble((zs - 0.03 - zb) / (zs - zb)), zs - 0.03), (top - 0.008, zs), (0.5 * (top + cx), 0.35 * zs + 0.65 * zf),
                 (cx, zf), (cx - min(0.03, 0.3 * d), zf - 0.022), (cx - min(0.5 * (cx - e) - 0.01, 0.75 * d), shelf), (e + gap_w, shelf), (e + 0.5 * gap_w, shelf - gap_d),
                 (e, ze)] + [(f * e, ze + (1 - f * f) * (zc - ze)) for f in (0.9, 0.75, 0.55, 0.3)] + [(0.0, zc)]
        half = lower + upper
        mark = {'crest': len(lower) + 3, 'groove': len(lower) + 7, 'lip_out': len(lower) + 6, 'lip_in': len(lower) + 8}
        half = [(x + fender_offset(px, (GROUND_PY - z / MPP)) * _smooth((x / w - 0.80) / 0.12), z) for x, z in half]
        full = half + [(-x, z) for x, z in reversed(half[1:-1])]
        rings.append(full)
    n = len(rings[0])
    resampled = rings
    verts = [[bm.verts.new((x, Y(px), z)) for x, z in ring] for px, ring in zip(stations, resampled)]
    for a, b in zip(verts[:-1], verts[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])).smooth = True
    # close the nose and the tail: each end ring is flat, so a triangulation of its outline lies in its plane however concave the
    # outline is (the tail dips between the fins); the caps are flat shaded
    caps = []
    for ring in (verts[0], verts[-1]):
        # a grid of quads, which subdivides evenly; a fan of long thin triangles subdivides into a dented panel
        loop = [bm.edges.get((ring[k], ring[(k + 1) % n])) for k in range(n)]
        filled = bmesh.ops.grid_fill(bm, edges=loop, use_interp_simple=True)['faces']
        if not filled:
            face = bm.faces.new(ring)
            filled = bmesh.ops.triangulate(bm, faces=[face], quad_method='BEAUTY', ngon_method='EAR_CLIP')['faces']
        caps += filled
    for f in caps:
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    crease = bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    # the nose and tail panels keep a tight edge to the body
    for ring in (verts[0], verts[-1]):
        for k in range(n):
            e = bm.edges.get((ring[k], ring[(k + 1) % n]))
            if e is not None:
                e[crease] = 0.85
    # the fender crowns are round at the front and sharpen into the fins behind the cabin; the hood and the trunk lid have a crisp shut line round them
    on_hood = lambda px: _smooth((374 - px) / 6.0) * _smooth((px - 50) / 6.0)
    on_trunk = lambda px: _smooth((px - 806) / 6.0)
    edges = [('crest', lambda px: 0.3 * _smooth((px - 700) / 150.0)),
             ('groove', lambda px: max(on_hood(px), on_trunk(px))),
             ('lip_out', lambda px: 0.8 * max(on_hood(px), on_trunk(px))),
             ('lip_in', lambda px: 0.8 * max(on_hood(px), on_trunk(px)))]
    for key, weight in edges:
        k = mark[key]
        for px, a, b in zip(stations[:-1], verts[:-1], verts[1:]):
            for j in (k, n - k):
                e = bm.edges.get((a[j], b[j]))
                if e is not None:
                    e[crease] = weight(px)
    me = bpy.data.meshes.new('coupe.tub')
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new('coupe.tub', me))
    me.materials.append(MAT['paint'])
    s = ob.modifiers.new('subsurf', 'SUBSURF')
    s.levels, s.render_levels = 1, 1
    return ob


def box(name, centre, size, material, bevel=0.03, subdivide=0, parent_collection=True):
    bpy.ops.mesh.primitive_cube_add(size=1, location=centre)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for col in list(ob.users_collection):
        col.objects.unlink(ob)
    link(ob)
    if bevel:
        b = ob.modifiers.new('bevel', 'BEVEL')
        b.width, b.segments = bevel, 3
    if subdivide:
        s = ob.modifiers.new('subsurf', 'SUBSURF')
        s.levels = s.render_levels = subdivide
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.data.materials.append(material)
    return ob


CABIN_CUT_TOP = 1.06                   # the height the cabin is hollowed out of the body to, under the belt, metres
CABIN_INNER = 0.69                     # the half-width of the space inside the body sides, metres


def interior(body):
    """The cabin cut out of the body down to the floor, and its seats, dash, door cards and steering wheel."""
    # up to just under the belt: above it the greenhouse has already opened the body, and a cut any higher would take the shoulder of
    # the rear quarters, which is no wider than the cabin
    floor, top = 0.32, CABIN_CUT_TOP
    c = box('cut.cabin', (0.0, (Y(388) + Y(790)) / 2, 0.5 * (floor + top)), (2 * CABIN_INNER, Y(388) - Y(790), top - floor), MAT['interior'],
            bevel=0.06)
    for col in list(c.users_collection):
        col.objects.unlink(c)
    link(c, hidden=True)
    c.data.materials.clear()
    c.data.materials.append(MAT['interior'])
    cut(body, c)
    box('coupe.floor', (0.0, (Y(388) + Y(790)) / 2, 0.33), (2 * CABIN_INNER, Y(388) - Y(790), 0.02), MAT['carpet'], bevel=0.0)
    for name, px, back in (('front', 520, 0.62), ('rear', 700, 0.55)):
        y = Y(px)
        box('coupe.seat.%s.cushion' % name, (0.0, y, 0.52), (2 * CABIN_INNER - 0.1, 0.5, 0.16), MAT['seat'], bevel=0.05, subdivide=1)
        bk = box('coupe.seat.%s.back' % name, (0.0, y - 0.24, 0.52 + back / 2), (2 * CABIN_INNER - 0.1, 0.13, back), MAT['seat'], bevel=0.05, subdivide=1)
        bk.rotation_euler = (math.radians(-12), 0, 0)
    box('coupe.dash', (0.0, Y(398), Z(440)), (2 * CABIN_INNER - 0.02, 0.22, 0.16), MAT['interior'], bevel=0.04)
    wheel_centre = (-0.38, Y(420), Z(452))
    ring = lathe('coupe.steering', [(0.19, -0.012), (0.2, 0.0), (0.19, 0.012), (0.18, 0.0), (0.19, -0.012)], MAT['dark'], 40, location=wheel_centre,
                 rotation=(math.radians(-60), 0, 0))
    return ring


def cutter(name, mesh_op, **kw):
    mesh_op(**kw)
    c = bpy.context.active_object
    c.name = name
    for col in list(c.users_collection):
        col.objects.unlink(c)
    link(c, hidden=True)
    return c


def cut(target, *cutters, apply=False):
    for c in cutters:
        b = target.modifiers.new(c.name, 'BOOLEAN')
        b.operation, b.object, b.solver = 'DIFFERENCE', c, 'MANIFOLD'
        if not c.data.materials:
            c.data.materials.append(MAT['well'])


# -- the cabin -----------------------------------------------------------------------------------------------------

# The greenhouse, read from the side picture as (px, py).  The windshield's middle runs from the cowl up to the header; it wraps back at
# each corner to a chrome A pillar raked along A_PILLAR, behind which an upright vent-window post stands at VENT_PX.  The side glass runs
# from there to its curved rear edge, and the wrap-round backlight's middle runs down from the roof to the deck.
BELT_PY = 432
GREENHOUSE = 1.0                      # the greenhouse's height over the belt, against the side picture's


def gh(py):
    """Height ``py`` of the side picture's greenhouse, brought down toward the belt by GREENHOUSE."""
    return BELT_PY - (BELT_PY - py) * GREENHOUSE


def catmull(points, per=12):
    """A smooth curve through ``points``, (px, py), as a denser list of points (centripetal-free Catmull-Rom, ends repeated)."""
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for k in range(1, len(pts) - 2):
        p0, p1, p2, p3 = (np.asarray(pts[k + j], 'd') for j in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, per, endpoint=False):
            out.append(tuple(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)))
    out.append(tuple(points[-1]))
    return out


def _scaled(points):
    return [(px, gh(py)) for px, py in points]


# The roof's centre line on the side picture: one sweep from the foot of the windshield up over the crown and down the backlight to the
# deck.  The top of the side glass is a second sweep, from the top of the A pillar over to the curved rear edge of the glass.
ROOF_LINE = catmull(_scaled([(336, 408), (360, 384), (384, 359), (404, 339), (425, 331), (470, 330), (540, 330), (610, 333), (650, 338),
                             (690, 349), (720, 361), (750, 372), (780, 388), (805, 418), (816, 436)]))
SIDE_GLASS_TOP = catmull(_scaled([(470, 343), (520, 338), (580, 337), (630, 341), (662, 352), (684, 370), (696, 394), (702, 420),
                                  (704, 438)]))
_apex = int(np.argmin([py for _, py in ROOF_LINE]))
CROWN_PY = ROOF_LINE[_apex][1]
WINDSHIELD = ((336, gh(408)), (402, gh(338)))       # the windshield's middle, cowl to header
A_PILLAR = ((388, gh(424)), (450, gh(340)))
VENT_PX = 485
DRIP_PY = gh(343)                      # the height of the A pillar's top
BACKLIGHT_EDGE = ((733, gh(352)), (795, gh(436)))
BACKLIGHT_HEADER = 10                  # how far behind the top of its side edge the backlight's header stands, side-picture px
BACKLIGHT_HALF_W = (0.55, 0.45)        # the backlight's half-width seen from behind, at its foot and at its top, metres


def _backlight_outline(z_foot, z_top, n=40):
    """(x, z) of the backlight seen from behind: straight below its foot, a squared arch above it narrowing to the top."""
    w0, w1 = BACKLIGHT_HALF_W
    arch = []
    for t in np.linspace(0, math.pi, n):
        u, v = math.cos(t), math.sin(t)
        q = abs(v) ** 0.5
        arch.append((math.copysign(abs(u) ** 0.5, u) * (w0 + (w1 - w0) * q), z_foot + q * (z_top - z_foot)))
    return [(-w0, z_foot - 0.5), (w0, z_foot - 0.5)] + arch


def _roof_ends(py):
    """Where the roof's centre line crosses height ``py``: (front px, back px)."""
    front = ROOF_LINE[:_apex + 1]
    back = ROOF_LINE[_apex:]
    fx = float(np.interp(py, [p for _, p in reversed(front)], [x for x, _ in reversed(front)]))
    bx = float(np.interp(py, [p for _, p in back], [x for x, _ in back]))
    return fx, bx


CABIN_FOOT_PY = 440
CABIN_TAPER = 0.08                     # how much narrower the greenhouse is at the backlight than at the doors, as a fraction
CABIN_TAPER_FROM = 600                 # where it starts to draw in, side-picture px
CABIN_SKIRT = 30                       # how far the greenhouse's sides carry on down below its foot, side-picture px
CABIN_W = 0.68                        # half-width at the belt
CABIN_TUMBLEHOME = 0.10                # how far the greenhouse's sides lean in from the belt to the crown, as a fraction
CABIN_ROUND = 5.5                     # the superellipse exponent of the greenhouse's section: lower is rounder


def _line(line, py):
    """``line``, two (px, py) points, read as px at height ``py``."""
    (x0, y0), (x1, y1) = line
    return x0 + (x1 - x0) * (py - y0) / (y1 - y0)


def _mesh_object(name, verts, faces, material=None, hidden=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if material is not None:
        me.materials.append(material)
    return link(bpy.data.objects.new(name, me), hidden=hidden)


def side_prism(name, outline, x0, x1, material=None):
    """A solid made by pushing ``outline``, (px, py) of the side picture, across the car from x0 to x1.  Faces it leaves on a boolean's
    result carry ``material``, by default the scaffold that is deleted afterwards."""
    n = len(outline)
    verts = [(x, Y(px), Z(py)) for x in (x0, x1) for px, py in outline]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)]
    ob = _mesh_object(name, verts, faces, material or SCAFFOLD(), hidden=True)
    _outward(ob)
    return ob


def plan_prism(name, outline, z0, z1):
    """A solid made by pushing ``outline``, (x, px) in plan, up from z0 to z1."""
    n = len(outline)
    verts = [(x, Y(px), z) for z in (z0, z1) for x, px in outline]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)]
    ob = _mesh_object(name, verts, faces, SCAFFOLD(), hidden=True)
    _outward(ob)
    return ob


def SCAFFOLD():
    """The material of faces that only close a solid for a boolean, deleted once it is applied."""
    return bpy.data.materials.get('coupe.scaffold') or bpy.data.materials.new('coupe.scaffold')


def drop_scaffold(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    slots = {i for i, m in enumerate(ob.data.materials) if m is not None and m.name == 'coupe.scaffold'}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in slots], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    for i in sorted(slots, reverse=True):
        ob.data.materials.pop(index=i)


def _outward(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


BOOLEAN_LOG = []                       # (target, other, operation, solver) of each applied boolean, for checking which fell back


def _open_edges(ob):
    """How many of ``ob``'s edges are not shared by exactly two faces."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    n = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return n


def apply_boolean(target, other, operation):
    """Apply ``operation`` with ``other`` to ``target``: the manifold solver, or the exact one where the manifold solver leaves nothing
    (it needs both meshes closed)."""
    before = target.data.copy()
    if BOOLEAN_LOG is not None:
        BOOLEAN_LOG.append(('open edges', target.name, _open_edges(target), other.name, _open_edges(other)))
    for solver in ('MANIFOLD', 'EXACT'):
        m = target.modifiers.new('bool', 'BOOLEAN')
        m.operation, m.object, m.solver = operation, other, solver
        if solver == 'EXACT':
            m.material_mode = 'TRANSFER'
        with bpy.context.temp_override(object=target, active_object=target):
            bpy.ops.object.modifier_apply(modifier=m.name)
        if len(target.data.polygons):
            if BOOLEAN_LOG is not None:
                BOOLEAN_LOG.append((target.name, other.name, operation, solver))
            break
        old = target.data
        target.data = before.copy()
        bpy.data.meshes.remove(old)
    bpy.data.meshes.remove(before)


def apply_modifiers(ob):
    for m in list(ob.modifiers):
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier=m.name)


def copy_object(ob, name):
    c = ob.copy()
    c.data = ob.data.copy()
    c.name = c.data.name = name
    collection().objects.link(c)
    return c


GASKET = {'windshield': 0.018, 'backlight': 0.016}     # the black rubber seal's width inside the chrome, metres


def gasket(frame_ob, pane, width, chrome):
    """The black rubber seal inside a pane's chrome: a bead on the glass beside the chrome bead ``frame_ob`` of radius ``chrome``,
    ``width`` across."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(pane, bpy.context.evaluated_depsgraph_get())
    centre = sum((v.co for v in pane.data.vertices), Vector()) / max(len(pane.data.vertices), 1)
    for k, sp in enumerate(frame_ob.data.splines):
        pts = [Vector(p.co[:3]) for p in sp.points] if len(sp.points) else [b.co.copy() for b in sp.bezier_points]
        if len(pts) < 8:
            continue
        loop = []
        for i, p in enumerate(pts):
            tangent = (pts[(i + 1) % len(pts)] - pts[i - 1]).normalized()
            normal = tree.find_nearest(p)[1]
            inward = normal.cross(tangent).normalized()
            if inward.dot(centre - p) < 0:
                inward = -inward
            loop.append(tuple(p + inward * (chrome + 0.5 * width)))
        tube('%s.gasket%d' % (frame_ob.name, k), loop, 0.5 * width, MAT['rubber'], profile=True, closed=True)


def a_pillar(shell, side, radius=0.016):
    """The chrome A pillar: a heavy round post on the greenhouse from the cowl to the top of the windshield, between the windshield
    and the vent window."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(shell, bpy.context.evaluated_depsgraph_get())
    pts = []
    for py in np.linspace(CABIN_FOOT_PY - 4, DRIP_PY - 2, 12):
        origin = Vector((side * 1.5, Y(_line(A_PILLAR, py) + 2.5), Z(py)))
        hit = tree.ray_cast(origin, Vector((-side, 0, 0)))[0]
        if hit is not None:
            pts.append((hit.x, hit.y, hit.z))
    if len(pts) >= 2:
        tube('coupe.apillar.%s' % ('left' if side < 0 else 'right'), pts, radius, MAT['chrome'])


FRAME_SMOOTHING = 10                   # passes of smoothing along a pane's edge before it is made a chrome bead


def frame(name, piece, radius=0.007):
    """A chrome bead around the edge of a pane: the pane's boundary loops turned into a round tube."""
    bm = bmesh.new()
    bm.from_mesh(piece.data)
    edges = [e for e in bm.edges if e.is_boundary]
    keep = set(edges)
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if e not in keep], context='EDGES_FACES')
    # a boolean's edge zig-zags across the faces it cut; smoothed along the loop, the bead runs true and its reflections with it
    for _ in range(FRAME_SMOOTHING):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    ob.matrix_world = piece.matrix_world
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        bpy.ops.object.convert(target='CURVE')
    ob.data.bevel_mode = 'ROUND'
    ob.data.bevel_depth = radius
    ob.data.bevel_resolution = 3
    ob.data.materials.clear()
    ob.data.materials.append(MAT['chrome'])
    return ob


def _cabin_taper(px):
    """How much narrower the greenhouse is at ``px`` than at the doors: it draws in behind the door glass, so the C pillars stand
    inboard of the rear fenders' crest on a shelf of the body."""
    t = min(max((px - CABIN_TAPER_FROM) / 180.0, 0.0), 1.0)
    return 1.0 - CABIN_TAPER * t * t * (3 - 2 * t)


def _cabin_slice(py, counts=(16, 12, 14), n=2.6):
    """The cabin's plan outline at height ``py``, from the middle of the windshield round the right side to the middle of the backlight,
    as (x, px) points: a superellipse quarter at each end, the side straight between them."""
    nf, ns, nr = counts
    q = min((CABIN_FOOT_PY - py) / (CABIN_FOOT_PY - CROWN_PY), 1.0)
    w = CABIN_W * (1 - CABIN_TUMBLEHOME * q) * max(1 - q ** CABIN_ROUND, 0.0) ** (1 / CABIN_ROUND)
    front, back = _roof_ends(py)
    corner = _line(A_PILLAR, max(py, DRIP_PY)) + 6
    rear_corner = back - 30
    corner = min(corner, 0.5 * (front + rear_corner) - 1)
    rear_corner = max(rear_corner, corner + 2)
    e = 2.0 / n
    pts = []
    for th in np.linspace(0, math.pi / 2, nf + 1):
        pts.append((w * math.sin(th) ** e, front + (corner - front) * (1 - math.cos(th) ** e)))
    for px in np.linspace(corner, rear_corner, ns + 1)[1:-1]:
        pts.append((w * _cabin_taper(px), px))
    wr = w * _cabin_taper(rear_corner)
    for th in np.linspace(math.pi / 2, 0, nr + 1):
        pts.append((wr * math.sin(th) ** e, back + (rear_corner - back) * (1 - math.cos(th) ** e)))
    return pts


def cabin(body):
    """The greenhouse as a stack of plan slices from below the belt to the crown of the roof: windshield, roof edge and backlight all curve
    in plan, and the roof is elliptical across the car.  The glass is cut out of it as panes, each framed in chrome."""
    levels = CABIN_FOOT_PY - (CABIN_FOOT_PY - CROWN_PY) * (1 - (1 - np.linspace(0, 1, 30)) ** 1.5)
    bm = bmesh.new()
    rows = []
    # a skirt below the foot, the foot's own outline carried straight down, so the greenhouse reaches into the body wherever the body
    # top falls below the foot (behind the doors) and the two trim each other closed
    skirt = [CABIN_FOOT_PY + CABIN_SKIRT, CABIN_FOOT_PY + CABIN_SKIRT / 2]
    for py in skirt + list(levels):
        half = _cabin_slice(min(py, CABIN_FOOT_PY))
        full = half + [(-x, px) for x, px in reversed(half[1:-1])]
        rows.append([bm.verts.new((x, Y(px), Z(py))) for x, px in full])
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
    me = bpy.data.meshes.new('coupe.cabin')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MAT['cream'])
    shell = link(bpy.data.objects.new('coupe.cabin', me))
    s = shell.modifiers.new('subsurf', 'SUBSURF')
    s.levels, s.render_levels = 2, 2
    apply_modifiers(shell)
    # close the shell along its foot so the booleans have an inside; the closing faces are scaffold
    me.materials.append(SCAFFOLD())
    bm = bmesh.new()
    bm.from_mesh(me)
    rim = [e for e in bm.edges if e.is_boundary]
    new = bmesh.ops.holes_fill(bm, edges=rim, sides=0)['faces']
    for f in bmesh.ops.triangulate(bm, faces=new)['faces']:
        f.material_index = 1
    bm.to_mesh(me)
    bm.free()
    # the greenhouse and the body trim each other: the foot of the glass follows the hood and the deck, and nothing of the body stands
    # inside the glass; what the greenhouse cuts from the body is left as the cowl top and the parcel shelf
    inside = copy_object(shell, 'cut.greenhouse')
    inside.data.materials.clear()
    inside.data.materials.append(MAT['interior'])
    for poly in inside.data.polygons:
        poly.material_index = 0
    inside.hide_set(True)
    trim = copy_object(body, 'cut.body')
    apply_modifiers(trim)
    trim.data.materials.clear()
    trim.data.materials.append(SCAFFOLD())
    for poly in trim.data.polygons:
        poly.material_index = 0
    trim.hide_set(True)
    apply_boolean(shell, trim, 'DIFFERENCE')
    bpy.data.objects.remove(trim)
    apply_boolean(body, inside, 'DIFFERENCE')
    bpy.data.objects.remove(inside)
    for side in (-1, 1):
        vent_post(shell, side)
        a_pillar(shell, side)
    for cutter_ob in openings():
        which = cutter_ob.name.split('.')[1]
        if which == 'windshield':
            parallel_header(shell, cutter_ob)
        pane = copy_object(shell, 'coupe.glass.' + which)
        apply_boolean(pane, cutter_ob, 'INTERSECT')
        apply_boolean(shell, cutter_ob, 'DIFFERENCE')
        drop_scaffold(pane)
        for k in range(len(pane.data.materials)):
            pane.data.materials[k] = MAT['glass']
        chrome = 0.010 if which in GASKET else 0.007
        bead = frame(pane.name.replace('glass', 'frame'), pane, chrome)
        if which in GASKET:
            gasket(bead, pane, GASKET[which], chrome)
    drop_scaffold(shell)
    return shell


def parallel_header(shell, shield):
    """Lower the windshield cutter's top so the header runs parallel to the glass's foot: the foot follows the hood's crown down to the
    corners, and the header stands the same height above it all the way across, its height at the centre line kept."""
    probe = copy_object(shell, 'cut.probe')
    apply_boolean(probe, shield, 'INTERSECT')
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
    height = Z(WINDSHIELD[1][1] - 1) - feet[0]
    xq = np.linspace(-1.4, 1.4, 57)
    under = [(x, float(np.interp(abs(x), centres, feet)) + height) for x in xq]
    above = front_prism('cut.header', under + [(1.4, 3.0), (-1.4, 3.0)], Y(250), Y(520))
    apply_boolean(shield, above, 'DIFFERENCE')
    bpy.data.objects.remove(above)


def openings():
    """The solids that cut the glass out of the greenhouse: the windshield back to the A pillars, each side's vent and door glass, and the
    backlight."""
    wide = 1.3
    gap = 5                                   # the A pillar's width on the side picture, px
    lo, hi = CABIN_FOOT_PY + 8, CROWN_PY - 10
    a_lo, a_hi = _line(A_PILLAR, lo), _line(A_PILLAR, DRIP_PY - 3)
    # the header runs nearly straight across, just under the roof's front edge
    header = [(_line(A_PILLAR, DRIP_PY - 3), DRIP_PY - 3), (WINDSHIELD[1][0] + 8, WINDSHIELD[1][1] - 1)]
    shield = side_prism('cut.windshield', [(250, lo), (a_lo, lo), (a_hi, DRIP_PY - 3)] + header[1:] + [(250, WINDSHIELD[1][1] - 1)],
                        -wide, wide)
    side_outline = ([(_line(A_PILLAR, lo) + gap, lo), (_line(A_PILLAR, DRIP_PY) + gap, DRIP_PY)] + SIDE_GLASS_TOP[:-1] +
                    [(SIDE_GLASS_TOP[-1][0], lo)])
    sides = [side_prism('cut.side%+d' % s, side_outline, s * 0.5, s * wide) for s in (-1, 1)]
    b_lo, b_hi = _line(BACKLIGHT_EDGE, lo), _line(BACKLIGHT_EDGE, DRIP_PY - 4)
    # behind the backlight's side edge and its header, which stands just behind the top of the side edge; the roof above the glass is
    # left by the rear view's arch
    back = side_prism('cut.backlight', [(1050, lo), (b_lo, lo), (b_hi, DRIP_PY - 4), (b_hi + BACKLIGHT_HEADER, 250), (1050, 250)],
                      -wide, wide)
    # seen from behind, the backlight is a wide arch with rounded upper corners; outboard of it the greenhouse stays as the C pillars
    rear = front_prism('cut.backlight.rear', _backlight_outline(Z(lo), Z(DRIP_PY - 4) + 0.06), Y(680), Y(1050))
    apply_boolean(back, rear, 'INTERSECT')
    bpy.data.objects.remove(rear)
    return [shield, back] + sides


def vent_post(shell, side):
    """The upright chrome post between the vent window and the door glass, standing on the cabin's side."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(shell, bpy.context.evaluated_depsgraph_get())
    pts = []
    for py in np.linspace(CABIN_FOOT_PY - 6, DRIP_PY + 1, 8):
        origin = Vector((side * 1.5, Y(VENT_PX), Z(py)))
        hit = tree.ray_cast(origin, Vector((-side, 0, 0)))[0]
        if hit is not None:
            pts.append((hit.x + side * 0.004, hit.y, hit.z))
    if len(pts) >= 2:
        tube('coupe.vent.%s' % ('left' if side < 0 else 'right'), pts, 0.006, MAT['chrome'])


# -- turned parts --------------------------------------------------------------------------------------------------

def lathe(name, profile, material, segments=48, axis='Y', location=(0, 0, 0), rotation=(0, 0, 0), smooth=True):
    """A solid of revolution of ``profile``, (radius, depth) points, about the local Z axis, then turned to face its axis."""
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
    if isinstance(material, (list, tuple)):
        for m in material:
            me.materials.append(m)
    else:
        me.materials.append(material)
    ob = link(bpy.data.objects.new(name, me))
    ob.location, ob.rotation_euler = location, rotation
    return ob


TYRE_RADIUS = 0.34
TRACK = 0.66                           # the wheel centres' half-track, metres
WHEEL_PY = 627                         # the axle height on the side picture


def wheel(name, px, side):
    """A whitewall balloon tyre, a steel wheel and a bowl-shaped chrome hubcap at the axle at ``px`` of the picture, on ``side`` (+1 right,
    -1 left).  The whitewall is the band of the outer sidewall from 0.58 r to 0.84 r."""
    r = TYRE_RADIUS
    x = side * TRACK
    rot = (0, math.pi / 2 * side, 0)
    loc = (x, Y(px), Z(WHEEL_PY))
    half = 0.105
    wall = [0.56, 0.58, 0.66, 0.74, 0.84, 0.9, 0.94]
    outer = [(f * r, half * (0.9 + 0.1 * f)) for f in wall]
    tread = [(0.965 * r, half * 0.92), (r, half * 0.55), (r, -half * 0.55), (0.965 * r, -half * 0.92)]
    profile = [(f * r, -half * (0.9 + 0.1 * f)) for f in wall] + tread[::-1] + outer[::-1]
    t = lathe(name + '.tyre', profile, [MAT['rubber'], MAT['whitewall']], 72, location=loc, rotation=rot)
    for poly in t.data.polygons:
        rr = math.hypot(*poly.center[:2])
        if poly.center[2] > 0.05 and 0.58 * r < rr < 0.84 * r:
            poly.material_index = 1
    rim = [(0.0, 0.07), (0.5 * r, 0.07), (0.56 * r, 0.06), (0.56 * r, -0.06)]
    lathe(name + '.rim', rim, MAT['dark'], 48, location=loc, rotation=rot)
    # a bowl: a shallow cone with rounded flanks, rising from the rim to a small rounded point
    k = 0.5 * r / 0.177
    cap = [(rr * k, z) for rr, z in [(0.0, 0.178), (0.008, 0.1775), (0.02, 0.175), (0.045, 0.165), (0.075, 0.151), (0.105, 0.135),
                                     (0.135, 0.116), (0.157, 0.098), (0.17, 0.084), (0.176, 0.074), (0.177, 0.068)]]
    lathe(name + '.cap', cap, MAT['chrome'], 48, location=loc, rotation=rot)


def lamp(name, centre, radius, lens, depth=0.06, facing=(0, 1, 0)):
    """A lamp set into the body: a recess cut by the caller, a chrome reflector bowl, a lens a little behind the bezel, and the bezel ring.
    ``facing`` is the direction it looks; the parts are built about +Z and turned to it."""
    direction = np.asarray(facing, 'd') / np.linalg.norm(facing)
    rot = _rotation_to(direction)
    reflector = [(0.0, -depth), (radius * 0.35, -depth * 0.85), (radius * 0.7, -depth * 0.5), (radius * 0.95, -0.005)]
    lathe(name + '.reflector', reflector, MAT['reflector'], 32, location=centre, rotation=rot)
    lens_profile = [(0.0, 0.012), (radius * 0.5, 0.008), (radius * 0.92, -0.002)]
    lathe(name + '.lens', lens_profile, MAT[lens], 32, location=centre, rotation=rot)
    bezel = [(radius * 0.9, -0.004), (radius * 1.0, 0.012), (radius * 1.12, 0.014), (radius * 1.2, 0.004), (radius * 1.22, -0.01)]
    lathe(name + '.bezel', bezel, MAT['chrome'], 40, location=centre, rotation=rot)


def _rotation_to(direction):
    from mathutils import Vector
    return Vector((0, 0, 1)).rotation_difference(Vector(direction)).to_euler()


# -- chrome on curves ----------------------------------------------------------------------------------------------

def tube(name, points, radius, material, profile=None, closed=False):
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
    cu.resolution_u = 12
    ob = link(bpy.data.objects.new(name, cu))
    cu.materials.append(material)
    return ob


def _profile(name, points):
    """A closed 2D curve, (x, y) points, for a sweep's cross-section."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(points) - 1)
    for bp, (x, y) in zip(sp.bezier_points, points):
        bp.co = (x, y, 0)
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    sp.use_cyclic_u = True
    return link(bpy.data.objects.new(name, cu), hidden=True)


BUMPER_BOW = 0.035                      # how far the middle of a bumper bar stands ahead of its corners, metres
BUMPER_SWELL = 0.35                    # how much deeper the bar's section is at the middle than at the corners, as a fraction
BUMPER_STANDOFF = 0.05                 # the gap between the back of a bumper bar and the body, metres


def _body_half_width(px):
    """The body's half-width at ``px`` of the side picture, fenders included, at bumper height."""
    return at(HALFW, px) + max(fender_offset(px, 560), 0.0)


def bumper(name, front):
    """A chrome bar of a rounded C section standing BUMPER_STANDOFF clear of the nose or tail on brackets, turning a tight corner and
    running back a little way along each side, with two overriders."""
    z0 = Z(585) if front else Z(572)
    sign = 1 if front else -1
    end_px, wrap_px = (46, 112) if front else (998, 936)
    y0 = Y(end_px) + sign * (BUMPER_STANDOFF + 0.012 - BUMPER_BOW)
    x_side = _body_half_width(wrap_px) + BUMPER_STANDOFF + 0.012
    y_end = Y(wrap_px)
    r = 0.07                                   # the corner radius in plan
    corner = [(x_side - r + r * math.sin(a), y0 - sign * (r - r * math.cos(a))) for a in np.linspace(0, math.pi / 2, 6)]
    # the bar bows forward at the middle and sweeps back to the corners
    bow = [(f * (x_side - r), y0 + sign * BUMPER_BOW * (1 - f * f)) for f in np.linspace(0, 1, 7)[:-1]]
    right = bow + corner + [(x_side, y_end)]
    plan = [(-x, y) for x, y in reversed(right[1:])] + right
    section = _profile(name + '.section', [(0.0, -0.07), (0.045, -0.062), (0.07, -0.03), (0.078, 0.01), (0.065, 0.05), (0.03, 0.075),
                                           (0.0, 0.08), (-0.015, 0.04), (-0.015, -0.04)])
    ob = tube(name, [(x, y, z0) for x, y in plan], 0.0, MAT['chrome'], profile=True)
    # the bar is deepest at the middle and slims towards the corners
    for p, (x, _) in zip(ob.data.splines[0].points, plan):
        p.radius = 1.0 + BUMPER_SWELL * (1 - min(abs(x) / (x_side - r), 1.0) ** 2)
    ob.data.bevel_mode = 'OBJECT'
    ob.data.bevel_object = section
    ob.data.use_fill_caps = True
    ob.data.resolution_u = 2
    yb = lambda x: y0 + sign * BUMPER_BOW * (1 - min(abs(x) / (x_side - r), 1.0) ** 2)     # the bar's back at x
    # the overriders: tall chrome bullets standing on the bar, rising into the foot of the grille
    for x in (-0.44, 0.44):
        tube(name + '.over%+.0f' % (x * 10), [(x, yb(x) + sign * 0.03, z0 - 0.10), (x, yb(x) + sign * 0.085, z0 + 0.0),
                                              (x, yb(x) + sign * 0.07, z0 + 0.08), (x, yb(x) + sign * 0.02, z0 + 0.15)], 0.058, MAT['chrome'])
    for x in (-0.55, -0.2, 0.2, 0.55):
        tube(name + '.bracket%+.0f' % (x * 10), [(x, Y(end_px) - sign * 0.06, z0), (x, yb(x) - sign * 0.01, z0)], 0.018, MAT['dark'])


def onto_body(body, points, side, lift):
    """``points``, (px, py) of the side picture, carried across onto ``side`` of the body's surface and ``lift`` metres off it."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    out = []
    for px, py in points:
        hit, normal = tree.ray_cast(Vector((side * 2.0, Y(px), Z(py))), Vector((-side, 0, 0)))[:2]
        if hit is not None:
            out.append(tuple(hit + normal * lift))
    return out


def _along(points, n):
    """``n`` points evenly along the polyline ``points``."""
    pts = np.asarray(points, 'd')
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    t = np.linspace(0.0, run[-1], n)
    return list(zip(np.interp(t, run, pts[:, 0]), np.interp(t, run, pts[:, 1])))


def spear(body, name, side, points):
    """A thin chrome strip along the side, ``points`` (px, py) of the picture, standing a little proud of the paint."""
    return tube(name, onto_body(body, _along(points, 24), side, 0.006), 0.008, MAT['chrome'])


def stone_guard(body, side):
    """The chrome plate on the rear fender's lower front edge, ahead of the rear wheel opening."""
    rows = []
    for py in np.linspace(STONE_GUARD[2], STONE_GUARD[3], 7):
        rows.append(onto_body(body, [(px, py) for px in np.linspace(STONE_GUARD[0], STONE_GUARD[1], 6)], side, 0.004))
    if any(len(r) != 6 for r in rows):
        return None
    verts = [v for r in rows for v in r]
    faces = [[k * 6 + j, k * 6 + j + 1, (k + 1) * 6 + j + 1, (k + 1) * 6 + j] for k in range(6) for j in range(5)]
    ob = _mesh_object('coupe.stoneguard.' + ('left' if side < 0 else 'right'), verts, faces, MAT['chrome'])
    sol = ob.modifiers.new('thick', 'SOLIDIFY')
    sol.thickness, sol.offset = 0.004, 1.0
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def tail_lamp(side):
    """A tail lamp: a red truncated cone standing back from the fin end on a chrome base ring, its top on the line of the rear fender."""
    label = 'left' if side < 0 else 'right'
    facing = np.array((side * 0.06, -1.0, 0.0))
    rot = _rotation_to(facing)
    base = (side * TAIL_LAMP[0], Y(997), Z(TAIL_LAMP[1]))
    r = TAIL_LAMP[2]
    lathe('coupe.tail.%s.base' % label, [(0.0, 0.0), (r * 1.1, 0.0), (r * 1.13, 0.008), (r * 1.04, 0.015)], MAT['chrome'], 40,
          location=base, rotation=rot)
    lathe('coupe.tail.' + label, [(r, 0.008), (r * 0.82, 0.07), (r * 0.74, 0.078), (r * 0.4, 0.083), (0.0, 0.084)], MAT['lens_red'], 40,
          location=base, rotation=rot)


# -- the grille ----------------------------------------------------------------------------------------------------

GRILLE_HALF_W = 0.50
GRILLE_PY = (550, 494, 502)            # the opening's foot, and its top at the middle and at the ends, on the side picture
GRILLE_ROUND = 5.0                     # the superellipse exponent of its corners


def _grille_point(u, v):
    """(x, z) of the grille opening at normalised (u, v), each -1 to 1: the foot is straight, the top an arch."""
    foot, mid, end = (Z(py) for py in GRILLE_PY)
    x = GRILLE_HALF_W * u
    top = end + (mid - end) * (1 - u * u)
    return x, foot + 0.5 * (v + 1) * (top - foot)


def _grille_outline(n=64, scale=1.0):
    e = 2.0 / GRILLE_ROUND
    pts = []
    for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
        c, s_ = math.cos(t), math.sin(t)
        u, v = math.copysign(abs(c) ** e, c) * scale, math.copysign(abs(s_) ** e, s_) * scale
        pts.append(_grille_point(u, v))
    return pts


def front_prism(name, outline, y0, y1, material=None):
    """A solid made by pushing ``outline``, (x, z) seen from the front, along the car from y0 to y1."""
    n = len(outline)
    verts = [(x, y, z) for y in (y0, y1) for x, z in outline]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)]
    ob = _mesh_object(name, verts, faces, material or SCAFFOLD(), hidden=True)
    _outward(ob)
    return ob


GRILLE_PROUD = 0.06                    # how far the grille stands ahead of the nose panel, metres


def grille(tub_ob):
    """The grille: a wide opening with an arched top between the headlamps, standing GRILLE_PROUD ahead of the nose under the hood's
    front edge in a chrome collar, with an egg-crate of chrome uprights and bars in front of a dark mouth and a heavier bar across the
    middle that bows forward."""
    face = Y(46)
    front = face + GRILLE_PROUD
    back_ring = [(x, face - 0.01, z) for x, z in _grille_outline(48, 1.06)]
    front_ring = [(x, front, z) for x, z in _grille_outline(48, 1.03)]
    collar = _mesh_object('coupe.grille.collar', back_ring + front_ring, [[k, (k + 1) % 48, 48 + (k + 1) % 48, 48 + k] for k in range(48)],
                          MAT['chrome'])
    for poly in collar.data.polygons:
        poly.use_smooth = True
    _mesh_object('coupe.grille.back', [(x, face + 0.004, z) for x, z in _grille_outline()], [list(range(64))], MAT['dark'])
    tube('coupe.grille.surround', [(x, front, z) for x, z in _grille_outline(48, 1.03)], 0.02, MAT['chrome'], closed=True)
    inset = front - 0.02
    reach = lambda w: (1 - abs(w) ** GRILLE_ROUND) ** (1 / GRILLE_ROUND)
    for k, u in enumerate(np.linspace(-0.92, 0.92, 15)):
        vmax = 0.97 * reach(u)
        pts = [(x, inset, z) for x, z in (_grille_point(u, v) for v in np.linspace(-vmax, vmax, 5))]
        tube('coupe.grille.upright%d' % k, pts, 0.0065, MAT['chrome'])
    for k, (v, r) in enumerate(((-0.5, 0.008), (0.0, 0.015), (0.5, 0.008))):
        umax = 0.97 * reach(v)
        pts = [(x, inset + 0.008 + (0.025 * (1 - u * u) if r > 0.01 else 0.0), z)
               for x, z in (_grille_point(u, v) for u in np.linspace(-umax, umax, 9))]
        tube('coupe.grille.bar%d' % k, pts, r, MAT['chrome'])


def ornaments():
    """The hood ornament, a chrome jet on the crown of the hood near its front, and the winged badge on the nose."""
    surf = lambda px: Z(at(CROWN, px))
    tube('coupe.ornament', [(0.0, Y(170), surf(170) + 0.004), (0.0, Y(140), surf(140) + 0.03), (0.0, Y(118), surf(118) + 0.045),
                            (0.0, Y(104), surf(104) + 0.04)], 0.011, MAT['chrome'])
    tube('coupe.ornament.fin', [(0.0, Y(150), surf(150) + 0.01), (0.0, Y(140), surf(140) + 0.07), (0.0, Y(128), surf(128) + 0.05)],
         0.005, MAT['chrome'])
    tube('coupe.badge', [(-0.09, Y(70), Z(474)), (-0.03, Y(64), Z(477)), (0.0, Y(62), Z(480)), (0.03, Y(64), Z(477)),
                         (0.09, Y(70), Z(474))], 0.009, MAT['chrome'])


# -- the doors -----------------------------------------------------------------------------------------------------

DOOR = dict(front=382, front_foot=370, rear=632, bottom=622, top=380, corner=18)
DOOR_GAP_PX = 1.0                     # each side of the shut line, about 4 mm in all
HINGE_PX = 374


def _door_outline(inset):
    d = DOOR
    f, ff, r, b, t, c = d['front'] + inset, d['front_foot'] + inset, d['rear'] - inset, d['bottom'] - inset, d['top'], d['corner']
    arc = lambda cx, cy, a0: [(cx + c * math.cos(a), cy + c * math.sin(a)) for a in np.linspace(a0, a0 + math.pi / 2, 7)]
    # the front edge leans forward from the A pillar's foot at the belt to the sill
    top_front = f + (f - ff) * (432 - t) / (b - 432)
    return [(top_front, t)] + arc(ff + c, b - c, math.pi) + arc(r - c, b - c, math.pi * 1.5)[1:] + [(r, t)]


def side_mirror(label, side):
    """A round chrome mirror on a swept stalk at the front of the door top, its glass facing back along the car."""
    edge = at(HALFW, 424) * _tumble(1.0) - 0.02          # the door top's outer edge
    base = (side * edge, Y(424), Z(BELT_PY) + 0.004)
    head = Vector((side * (edge + 0.085), Y(436), Z(BELT_PY) + 0.12))
    stalk = tube('coupe.mirror.%s.stalk' % label, [base, (side * (edge + 0.04), Y(428), Z(BELT_PY) + 0.07), tuple(head + Vector((0, 0.02, -0.03)))],
                 0.008, MAT['chrome'])
    back = [(0.0, 0.03), (0.026, 0.028), (0.045, 0.016), (0.053, 0.002), (0.054, -0.004)]
    shell = lathe('coupe.mirror.%s.head' % label, back, MAT['chrome'], 32, location=tuple(head), rotation=_rotation_to((side * 0.15, 1, 0)))
    glass = lathe('coupe.mirror.%s.glass' % label, [(0.0, -0.002), (0.05, -0.002)], MAT['reflector'], 32, location=tuple(head),
                  rotation=_rotation_to((side * 0.15, 1, 0)))
    return [stalk, shell, glass]


def rear_view_mirror():
    """The inside mirror, hanging from the middle of the windshield header."""
    top = (0.0, Y(WINDSHIELD[1][0] + 16), Z(WINDSHIELD[1][1]) - 0.012)
    stem = (0.0, Y(WINDSHIELD[1][0] + 20), Z(WINDSHIELD[1][1]) - 0.06)
    tube('coupe.mirror.inside.stem', [top, stem], 0.006, MAT['chrome'])
    box('coupe.mirror.inside', (0.0, stem[1] - 0.005, stem[2] - 0.03), (0.2, 0.018, 0.055), MAT['dark'], bevel=0.008)


def doors(body):
    """The two doors, cut from the body with a shut-line gap, each its own object with its origin on the hinge line so it swings open
    about its local Z axis.  The handle goes with the door."""
    apply_modifiers(body)
    made = []
    for side, label in ((-1, 'left'), (1, 'right')):
        x0, x1 = side * 0.70, side * 1.3
        opening = side_prism('cut.door.' + label, _door_outline(0.0), x0, x1, MAT['paint'])
        panel = side_prism('cut.doorpanel.' + label, _door_outline(DOOR_GAP_PX), x0 - side * 0.01, x1, MAT['paint'])
        grip = onto_body(body, [(585, 457), (600, 456), (618, 457)], side, 0.012)
        door = copy_object(body, 'coupe.door.' + label)
        apply_boolean(door, panel, 'INTERSECT')
        apply_boolean(body, opening, 'DIFFERENCE')
        hinge = Vector((side * at(HALFW, HINGE_PX), Y(HINGE_PX), Z(500)))
        door.data.transform(Matrix.Translation(-hinge))
        door.location = hinge
        handle = tube('coupe.door.%s.handle' % label, grip, 0.009, MAT['chrome'])
        for part in [handle] + side_mirror(label, side):
            part.parent = door
            part.matrix_parent_inverse = Matrix.Translation(-hinge)
        made.append(door)
    return made


# -- the build -----------------------------------------------------------------------------------------------------

def world():
    w = bpy.context.scene.world or bpy.data.worlds.new('coupe.world')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    coord = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(coord.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    # a studio: a pale floor, a dark band at the horizon, a bright band above it, a dark ring overhead and a bright soft box at the
    # top, so chrome shows the light and dark it reflects
    # (the ramp reads the direction's height, 0 at the horizon to 1 overhead; everything below the horizon is the floor)
    stops = [(0.0, (0.80, 0.80, 0.80)), (0.012, (0.03, 0.03, 0.035)), (0.07, (0.05, 0.05, 0.06)), (0.12, (1.6, 1.6, 1.65)),
             (0.30, (1.4, 1.4, 1.45)), (0.38, (0.10, 0.10, 0.11)), (0.62, (0.10, 0.10, 0.11)), (0.72, (1.3, 1.3, 1.35)),
             (1.0, (0.9, 0.92, 0.98))]
    elements = ramp.color_ramp.elements
    elements[0].position, elements[0].color = 0.0, (*stops[0][1], 1)
    elements[1].position, elements[1].color = 1.0, (*stops[-1][1], 1)
    for pos, rgb in stops[1:-1]:
        elements.new(pos).color = (*rgb, 1)
    bg.inputs[1].default_value = 0.8
    scene = bpy.context.scene
    for name in ('Khronos PBR Neutral', 'Standard'):    # the list of transforms is the configuration's, read by trying
        try:
            scene.view_settings.view_transform = name
            break
        except TypeError:
            continue
    scene.eevee.taa_render_samples = 64
    scene.eevee.use_raytracing = True


def build():
    clear()
    world()
    materials()
    body = tub()
    arches = [side_prism('cut.arch.front', catmull(FRONT_ARCH, 6), -1.3, 1.3, MAT['well']),
              side_prism('cut.arch.rear', catmull(REAR_ARCH, 6), -1.3, 1.3, MAT['well'])]
    cut(body, *arches)
    # the wheelhouses: a dark wall inboard of each tyre, so the openings do not show through the car
    for name, outline in (('front', FRONT_ARCH), ('rear', REAR_ARCH)):
        for side in (-1, 1):
            foot = max(at(BOTTOM, outline[0][0]), at(BOTTOM, outline[-1][0])) - 4
            wall = [(px, min(py, foot)) for px, py in catmull(outline, 6)]
            well = side_prism('coupe.wheelhouse.%s.%s' % (name, 'left' if side < 0 else 'right'), wall,
                              side * (TRACK - 0.22), side * (TRACK - 0.19), MAT['well'])
            well.hide_viewport = False
            well.hide_render = False
    cabin(body)
    interior(body)
    for name, px in (('front', 218), ('rear', 798)):
        for side, label in ((-1, 'left'), (1, 'right')):
            wheel('coupe.wheel.%s.%s' % (name, label), px, side)
    # headlamps in the fender fronts, parking lamps under them, tail lamps in the fin ends
    lamp_cuts = []
    for side in (-1, 1):
        label = 'left' if side < 0 else 'right'
        head = (side * 0.60, Y(50), Z(491))
        facing = np.array((side * 0.08, 1, 0.02))
        rot = _rotation_to(facing)
        # the fender face carries the lamp flush, in a shallow painted ring under the fender's brow
        lathe('coupe.pod.' + label, [(0.0, -0.10), (0.13, -0.10), (0.13, -0.02), (0.127, 0.01), (0.12, 0.022)], MAT['paint'], 48,
              location=head, rotation=rot)
        lamp_at = tuple(np.asarray(head) + 0.022 * facing / np.linalg.norm(facing))
        lamp('coupe.headlamp.' + label, lamp_at, 0.104, 'lens_clear', facing=tuple(facing))
        lamp_cuts.append(cutter('cut.head%+d' % side, bpy.ops.mesh.primitive_cylinder_add, vertices=48, radius=0.10, depth=0.12,
                                location=head, rotation=rot))
        # parking lamps at the grille's outer ends
        lamp('coupe.park.' + label, (side * 0.545, Y(47), Z(538)), 0.036, 'lens_amber', depth=0.03, facing=(side * 0.25, 1, 0))
        tail_lamp(side)
    cut(body, *lamp_cuts)
    grille(body)
    ornaments()
    bumper('coupe.bumper.front', True)
    bumper('coupe.bumper.rear', False)
    for side, label in ((-1, 'left'), (1, 'right')):
        spear(body, 'coupe.spear.low.' + label, side, [(80, 500), (200, 499), (370, 498)])
        spear(body, 'coupe.spear.high.' + label, side, [(135, 464), (370, 457), (560, 457), (720, 458)])
        stone_guard(body, side)
    doors(body)
    rear_view_mirror()
    return body


if __name__ == '__main__' or True:
    build()


def export(path):
    """Write the visible parts of the build to ``path`` as one .glb, modifiers applied, +Y up."""
    bpy.ops.object.select_all(action='DESELECT')
    for ob in collection().objects:
        if not ob.hide_render and ob.visible_get():
            ob.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects['coupe.tub']
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_materials='EXPORT')
