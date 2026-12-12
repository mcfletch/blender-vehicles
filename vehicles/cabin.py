"""The greenhouse built from its surfaces (:mod:`vehicles.greenhouse`): the roof and pillars as one shell, the glass as panes
between them, the chrome and seals round each pane, and the cut that opens the body underneath."""
from __future__ import annotations

from collections.abc import Callable

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from vehicles.convertible import windshield_frame
from vehicles.doors import Door, leaves
from vehicles.greenhouse import FRONT, MIDDLE, PILLAR_DEPTH, Greenhouse
from vehicles.openings import barn_outline, tailgate_outline, tailgate_window
from vehicles.panels import Project, split, thicken
from vehicles.parts import tube
from vehicles.profile import Point, inset_polygon
from vehicles.scene import Build
from vehicles.solids import apply_boolean, apply_modifiers, loft, mesh_object

__all__ = ['cabin', 'solid']

#: The patches of the greenhouse's closed surface, as material indices while it is one mesh.
ROOF, PILLAR, SKIRT, WINDSHIELD, BACKLIGHT, SIDE_LEFT, SIDE_RIGHT, FLOOR = range(8)


def solid(car: Build, g: Greenhouse, name: str, floor: float, material: bpy.types.Material) -> bpy.types.Object:
    """The greenhouse closed into a solid, its foot carried straight down to the height ``floor``, each face's material index
    saying which patch it is. Hidden."""
    verts: list = []
    faces: list = []
    patches: list = []

    def add(points: list) -> list[int]:
        start = len(verts)
        verts.extend((x, car.y(s), z) for x, s, z in points)
        return list(range(start, len(verts)))

    def grid(points: np.ndarray, patch: int, mirror: bool = False) -> None:
        rows, columns = points.shape[:2]
        index = np.array([add([(-x if mirror else x, s, z) for x, s, z in row]) for row in points])
        for r in range(rows - 1):
            for c in range(columns - 1):
                corners = [index[r, c], index[r, c + 1], index[r + 1, c + 1], index[r + 1, c]]
                faces.append(corners[::-1] if mirror else corners)
                patches.append(patch)

    glass, paint = g.wall()
    for mirror, side_patch in ((False, SIDE_RIGHT), (True, SIDE_LEFT)):
        grid(glass, side_patch, mirror)
        grid(paint, PILLAR, mirror)
    grid(g.windshield(), WINDSHIELD)
    grid(g.backlight(), BACKLIGHT)
    grid(g.roof(), ROOF)
    half = g.foot()
    loop = half + [(-x, s, z) for x, s, z in half[1:-1]][::-1]
    top, bottom = add(loop), add([(x, s, floor) for x, s, _z in loop])
    for k in range(len(loop)):
        faces.append([top[k], top[(k + 1) % len(loop)], bottom[(k + 1) % len(loop)], bottom[k]])
        patches.append(SKIRT)
    faces.append(bottom)
    patches.append(FLOOR)
    ob = mesh_object(car, name, verts, faces, hidden=True)
    for _ in range(FLOOR + 1):
        ob.data.materials.append(material)
    for poly, patch in zip(ob.data.polygons, patches):
        poly.material_index = patch
        poly.use_smooth = patch != FLOOR
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def _patch(car: Build, whole: bpy.types.Object, name: str, keep: Callable[[bmesh.types.BMFace], bool],
           materials: dict[int, bpy.types.Material]) -> bpy.types.Object:
    """The faces of ``whole`` that ``keep`` takes, as an object of their own, their patch indices made ``materials``."""
    bm = bmesh.new()
    bm.from_mesh(whole.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f)], context='FACES')
    slots = list(dict.fromkeys(materials.values()))
    for f in bm.faces:
        f.material_index = slots.index(materials[f.material_index])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for material in slots:
        me.materials.append(material)
    return car.link(bpy.data.objects.new(name, me))


def cabin(car: Build, tub_ob: bpy.types.Object) -> dict[str, list[bpy.types.Object]]:
    """The greenhouse on ``tub_ob``, which is opened under it: the shell of roof and pillars, the panes with their chrome and
    seals, the A pillars and the drip rails. An open car (``Cabin.open_top``) gets its windshield, in a frame of its own, and
    the door glass alone. Returns the parts that belong to each door, by the door's name, so the doors can carry their own
    glass, and the wall round it where a door reaches above the belt."""
    g = Greenhouse(car.spec.cabin)
    c = g.c
    d = car.spec.doors
    # where the walls go with the doors, the channel left under them is seen from outside and is painted as the body is
    painted = d.framed or d.slide is not None or d.barn is not None or d.tailgate is not None
    whole = solid(car, g, 'cut.greenhouse', c.foot_z - c.skirt, car.mat['paint' if painted else 'interior'])
    apply_modifiers(tub_ob)             # the smoothing first: a cut made under it is smoothed into spikes
    apply_boolean(car, tub_ob, whole, 'DIFFERENCE')
    roof, paint, glass = car.mat[c.roof], car.mat['paint'], car.mat['glass']
    across = _part_skirt(car, whole, c.foot_z - 0.02)
    opened = c.open_top is not None             # no roof, pillars or back window: the body keeps only the cut's lining
    # a blind back is a painted panel of the shell; a tailgate's is cut from the shell with its window in it
    whole_back = c.blind_back or d.tailgate is not None
    kept = () if opened else (ROOF, PILLAR, *([BACKLIGHT] if whole_back else []))
    shell = _patch(car, whole, car.name('cabin'), lambda f: f.material_index in kept or
                   (f.material_index == SKIRT and not across(f)), {ROOF: roof, PILLAR: roof, SKIRT: paint, BACKLIGHT: roof})
    panes = [('windshield', WINDSHIELD, g.windshield())]
    if not opened and not whole_back:
        panes.append(('backlight', BACKLIGHT, g.backlight()))
    for which, patch, grid in panes:
        _patch(car, whole, car.name('glass', which), lambda f, patch=patch: f.material_index == patch, {patch: glass})
        outline = [*grid[0], *grid[1:, -1], *grid[-1, -2::-1], *grid[-2:0:-1, 0]]
        _framed(car, car.name('frame', which), outline, 0.009, c.gasket.get(which), car.mat[c.surround], beaded=not opened)
    if opened:
        windshield_frame(car, g)
    door_parts: dict[str, list[bpy.types.Object]] = {'left': [], 'right': []}
    surround = car.mat[c.surround]
    side_glass, _paint = g.wall()
    stations = g.stations()
    rear = car.spec.doors.rear
    if c.pillars:
        for side, label in ((-1, 'left'), (1, 'right')):
            _glazed(car, g, whole, side, label, door_parts)
            _trim(car, g, side)
    for side, label, patch in () if c.pillars else ((-1, 'left', SIDE_LEFT), (1, 'right', SIDE_RIGHT)):
        for part, ahead in (('side', True),) if opened else (('side', True), ('quarter', False)):
            columns = [k for k, s in enumerate(stations) if (s <= rear if ahead else s >= rear - 0.03)
                       and side_glass[-1, k][2] - c.foot_z > 0.004]
            if len(columns) < 2:
                continue
            # out to the next column with no glass, so that the sliver sloping down to it belongs to the pane
            low, high = columns[0], columns[-1]
            low -= bool(low > 0 and side_glass[-1, low - 1][2] - c.foot_z <= 0.004)
            high += bool(high + 1 < len(stations) and side_glass[-1, high + 1][2] - c.foot_z <= 0.004)
            first, last = stations[low], stations[high]
            pane = _patch(car, whole, car.name('glass', part + label),
                          lambda f, patch=patch, first=first, last=last: (f.material_index == patch and
                                                                          first - 1e-3 < car.spec.nose_y - f.calc_center_median().y < last),
                          {patch: glass})
            outline = [(side * p[0], p[1], p[2]) for p in [*side_glass[0, columns], *side_glass[-1, columns][::-1]]]
            frame = _framed(car, car.name('frame', part + label), outline, 0.007, None, surround)
            if ahead:
                door_parts[label] += [pane, *frame]
        if not opened:
            _trim(car, g, side)
    if c.vent_s is not None:
        for side, label in ((-1, 'left'), (1, 'right')):
            points = [(side * (g.x(c.vent_s, z) + 0.004), car.y(c.vent_s), z)
                      for z in np.linspace(c.foot_z, g.window_top(c.vent_s), 8)]
            door_parts[label].append(tube(car, car.name('vent', label), points, 0.006, car.mat['chrome'], profile=True))
    bpy.data.objects.remove(whole)
    _door_panels(car, shell, door_parts)
    return door_parts


def _door_panels(car: Build, shell: bpy.types.Object, door_parts: dict[str, list[bpy.types.Object]]) -> None:
    """Take out of the greenhouse's ``shell`` the wall inside each framed, sliding and barn door's outline and a tailgate's,
    and give it thickness: it swings or slides with the door, named ``door.<key>.panel``."""
    spec = car.spec
    nose = spec.nose_y

    def take(key: str, piece: bpy.types.Object | None, depth: float, inner: str, level: bool = False) -> None:
        if piece is not None:
            thicken(piece, depth, car.mat[inner], level)
            door_parts.setdefault(key, []).append(piece)

    def opened(key: str, outline, panel, project, lift, across) -> bpy.types.Object | None:
        """The door's share of the wall, the ``panel`` outline, out of the whole ``outline`` cut from the shell: what lies
        between the two is the shut line."""
        hole = split(car, shell, car.name('cut.opening', key), outline, project, lift, across)
        if hole is None:
            return None
        piece = split(car, hole, car.name('door', key, 'panel'), panel, project, lift, across)
        bpy.data.objects.remove(hole)
        return piece

    def side_of(sign: int):
        return lambda p: (nose - p.y, p.z) if sign * p.x > 0.4 else None

    for side, label in ((-1, 'left'), (1, 'right')):
        for leaf in leaves(car, label):
            if not leaf.frame:
                continue
            panel = opened(leaf.key, leaf.outline, leaf.panel, side_of(side),
                           lambda q, side=side: Vector((side * 0.9, nose - q[0], q[1])), Vector((1.0, 0.0, 0.0)))
            take(leaf.key, panel, *_lining_of(leaf))
    behind = lambda q: Vector((q[0], nose - spec.body.length, q[1]))
    if spec.doors.tailgate is not None and spec.cabin.open_top is None:
        header = float(Greenhouse(spec.cabin).backlight()[-1, :, 1].min())
        outline = tailgate_outline(spec)
        project = lambda p: (p.x, p.z) if nose - p.y > header - 0.02 else None
        panel = opened('tailgate', outline, inset_polygon(outline, spec.doors.gap), project, behind, Vector((0.0, 1.0, 0.0)))
        if panel is not None and not spec.cabin.blind_back:
            door_parts.setdefault('tailgate', []).extend(_tail_window(car, panel, project, behind))
        take('tailgate', panel, spec.doors.tailgate.depth, 'paint', level=True)
    barn = spec.doors.barn
    if barn is None:
        return
    for side, label in ((-1, 'left'), (1, 'right')):
        key = 'barn_' + label
        outline = barn_outline(barn, side, 0.0)
        panel = opened(key, outline, inset_polygon(outline, spec.doors.gap),
                       lambda p: (p.x, p.z) if nose - p.y > spec.body.length - 0.6 else None,
                       behind, Vector((0.0, 1.0, 0.0)))
        take(key, panel, 0.03, 'paint')


def _tail_window(car: Build, panel: bpy.types.Object, project: Project,
                 lift: Callable[[Point], Vector]) -> list[bpy.types.Object]:
    """Cut the tailgate's window out of ``panel``, its share of the greenhouse, and return the pane of glass in it with the bead
    and seal round it."""
    c = car.spec.cabin
    window = tailgate_window(car.spec)
    pane = split(car, panel, car.name('glass', 'backlight'), window, project, lift, Vector((0.0, 1.0, 0.0)))
    if pane is None:
        return []
    pane.data.materials.clear()
    pane.data.materials.append(car.mat['glass'])
    for poly in pane.data.polygons:
        poly.material_index = 0
    tree = BVHTree.FromPolygons([v.co for v in pane.data.vertices], [tuple(p.vertices) for p in pane.data.polygons])
    outline = []
    for x, z in inset_polygon(window, 0.002):
        hit = tree.ray_cast(Vector((x, car.y(car.spec.body.length + 1.0), z)), Vector((0.0, 1.0, 0.0)))[0]
        if hit is not None:
            outline.append((x, car.spec.nose_y - hit.y, z))
    return [pane, *_framed(car, car.name('frame', 'backlight'), outline, 0.009, c.gasket.get('backlight'), car.mat[c.surround])]


def _lining_of(leaf: Door) -> tuple[float, str]:
    """How thick the wall of ``leaf`` is above the belt and what its inner face is made of."""
    return (0.03, 'paint') if leaf.kind == 'slide' else (0.035, 'interior')


def _part_skirt(car: Build, whole: bpy.types.Object, z: float) -> Callable[[bmesh.types.BMFace], bool]:
    """Divide the skirt of ``whole`` at each door's edges, read at height ``z``, and return whether a face of it crosses a door
    opening. A door takes the body's side with it, and a skirt left there would bar the way in."""
    spans = []
    for side, label in ((-1, 'left'), (1, 'right')):
        for leaf in leaves(car, label):
            crossings = [s0 + (s1 - s0) * (z - z0) / (z1 - z0)
                         for (s0, z0), (s1, z1) in zip(leaf.outline, leaf.outline[1:] + leaf.outline[:1]) if (z0 <= z) != (z1 <= z)]
            if crossings:
                spans.append((side, min(crossings), max(crossings)))
    bm = bmesh.new()
    bm.from_mesh(whole.data)
    for s in sorted({s for _side, *span in spans for s in span}):
        skirt = [f for f in bm.faces if f.material_index == SKIRT]
        geom = list({v for f in skirt for v in f.verts}) + list({e for f in skirt for e in f.edges}) + skirt
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0.0, car.y(s), 0.0), plane_no=(0.0, 1.0, 0.0), dist=1e-5)
    bm.to_mesh(whole.data)
    bm.free()

    def across(f: bmesh.types.BMFace) -> bool:
        centre = f.calc_center_median()
        s = car.spec.nose_y - centre.y
        return abs(centre.x) > 0.4 and any(side * centre.x > 0 and start < s < end for side, start, end in spans)

    return across


def _glazed(car: Build, g: Greenhouse, whole: bpy.types.Object, side: int, label: str,
            door_parts: dict[str, list[bpy.types.Object]]) -> None:
    """A car with pillars: the pane and the chrome frame of each bay of one side window, and the posts between them. The first
    bay goes with the front door, the second with the rear door where there is one, and the rest stay with the body."""
    c = g.c
    patch = SIDE_LEFT if side < 0 else SIDE_RIGHT
    bays = g.bays()
    start, end = g.window_span()
    middles = [sum(g.pillar_edge(p, back, c.foot_z + 0.2) for back in (False, True)) / 2 for p in c.pillars]
    edges = [start - 1.0, *middles, end + 1.0]
    owners = [label, 'rear_' + label] if car.spec.doors.second is not None else [label]
    for k, (bay, first, last) in enumerate(zip(bays, edges, edges[1:])):
        pane = _patch(car, whole, car.name('glass', 'bay%d' % k, label),
                      lambda f, first=first, last=last: (f.material_index == patch and
                                                         first < car.spec.nose_y - f.calc_center_median().y <= last),
                      {patch: car.mat['glass']})
        outline = [(side * (g.x(s, z) + 0.002), s, z) for s, z in bay]
        frame = _framed(car, car.name('frame', 'bay%d' % k, label), outline, 0.008, None, car.mat[c.surround])
        if k < len(owners):
            door_parts.setdefault(owners[k], []).extend([pane, *frame])
    for k, pillar in enumerate(c.pillars):
        if k < len(owners) - 1:
            continue                        # between two doors: one piece with the post below it (vehicles.doors)
        rings = [[(side * x, car.y(s), z) for x, s, z in ring] for ring in g.pillar_rings(pillar, PILLAR_DEPTH)]
        for poly in loft(car, car.name('pillar', '%d' % k, label), rings, car.mat[c.roof]).data.polygons:
            poly.use_smooth = False


def _framed(car: Build, name: str, outline: list, chrome: float, seal: float | None,
            bead: bpy.types.Material | None = None, beaded: bool = True) -> list[bpy.types.Object]:
    """A bead round a pane's ``outline``, ``(x, s, z)`` points, of ``bead`` (chrome when None) and left off unless ``beaded``,
    and inside it a rubber seal ``seal`` across."""
    points = [np.array((x, car.y(s), z)) for x, s, z in outline]
    made = ([tube(car, name, [tuple(p) for p in points], chrome, bead or car.mat['chrome'], profile=True, closed=True)]
            if beaded else [])
    if seal is not None:
        middle = sum(points) / len(points)
        inner = [p + (middle - p) / np.linalg.norm(middle - p) * (chrome + 0.4 * seal) for p in points]
        made.append(tube(car, name + '.gasket', [tuple(p) for p in inner], 0.4 * seal, car.mat['rubber'], profile=True, closed=True))
    return made


def _trim(car: Build, g: Greenhouse, side: int) -> None:
    """The chrome A pillar up the windshield's side edge, and the drip rail along the roof's edge."""
    _glass, paint = g.wall()
    tops = [(side * x, car.y(s), z) for x, s, z in paint[-1]]
    label = 'left' if side < 0 else 'right'
    if g.c.a_pillar_radius is not None:
        tube(car, car.name('apillar', label), tops[:FRONT], g.c.a_pillar_radius, car.mat['chrome'], profile=True)
    tube(car, car.name('drip', label), tops[FRONT - 1:FRONT + MIDDLE - 1], 0.007, car.mat[g.c.drip], profile=True)
