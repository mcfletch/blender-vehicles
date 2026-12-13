"""What runs along a car's sides and roof: a band of woodgrain, chrome mouldings, plastic cladding and a roof rack.

What runs along a side is made in the pieces between the doors' shut lines, and
a door's piece swings with it.
"""
from __future__ import annotations

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from vehicles.cladding import band, flare
from vehicles.doors import leaves
from vehicles.greenhouse import Greenhouse
from vehicles.openings import tailgate_half
from vehicles.panels import split, thicken
from vehicles.parts import onto_body, tube
from vehicles.profile import Point, along, at, parted
from vehicles.scene import Build
from vehicles.solids import box, mesh_object, sharpen
from vehicles.surface import face
from vehicles.wood import grain

__all__ = ['dressing']

#: The angle, radians, past which an edge of the cladding is drawn sharp.
HARD_EDGE_AT = 0.5
#: The length of side and the height of band one repeat of the grain picture covers, m.
GRAIN = (1.6, 0.25)


def dressing(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """Put on ``car``'s woodgrain, mouldings, swages, cladding and roof rack. Call once the body's openings are cut and before the
    doors are."""
    spec = car.spec
    parts: list[bpy.types.Object] = []
    if spec.woodgrain is not None:
        parts += _woodgrain(car, body)
    for k, line in enumerate(spec.mouldings):
        parts += _moulding(car, body, 'moulding.%d' % k, line, 0.008)
    for k, line in enumerate(spec.swages):          # painted ribs, standing half out of the panel
        parts += _moulding(car, body, 'swage.%d' % k, line, 0.011, material='paint', lift=0.0)
    if spec.cladding is not None:
        parts += _cladding(car, body)
    if spec.rack is not None:
        parts += _rack(car)
    return parts


def _spans(car: Build, z: float, label: str) -> list[tuple[str | None, float]]:
    """Each shut line's ``s`` at height ``z`` on the ``label`` side, with the door that starts there (None where one ends):
    the doors' edges, front to back."""
    out: list[tuple[str | None, float]] = []
    for leaf in leaves(car, label):
        crossings = []
        for (s0, z0), (s1, z1) in zip(leaf.outline, [*leaf.outline[1:], leaf.outline[0]]):
            if min(z0, z1) <= z <= max(z0, z1) and z0 != z1:
                crossings.append(s0 + (s1 - s0) * (z - z0) / (z1 - z0))
        if crossings:
            out.append((leaf.key, min(crossings)))
            out.append((None, max(crossings)))
    return out


def _pieces(car: Build, line: list[Point], label: str) -> list[tuple[str | None, list[Point]]]:
    """``line`` on the ``label`` side parted at the shut lines, each piece with its door's name, None for the body's."""
    z = sum(z for _s, z in line) / len(line)
    spans = _spans(car, z, label)
    cuts: list[float] = []
    owners: list[str | None] = [None]
    for owner, s in spans:
        if cuts and s - cuts[-1] < 0.05:            # one door's rear edge is the next one's front edge
            owners[-1] = owner
            continue
        cuts.append(s)
        owners.append(owner)
    pieces = parted(line, cuts, 2 * car.spec.doors.gap + 0.004)
    middles = [0.5 * (p[0][0] + p[-1][0]) for p in pieces]
    return [(owners[sum(c < m for c in cuts)], piece) for m, piece in zip(middles, pieces)]


def _keep(part: bpy.types.Object, owner: str | None) -> bpy.types.Object:
    if owner is not None:
        part['group'] = 'door.' + owner
    return part


def _moulding(car: Build, body: bpy.types.Object, name: str, line, radius: float, material: str = 'chrome',
              lift: float = 0.6) -> list[bpy.types.Object]:
    """A strip of ``radius`` along ``line`` on each side, its axis ``lift`` radii off the panel."""
    made = []
    for side, label in ((-1, 'left'), (1, 'right')):
        for k, (owner, piece) in enumerate(_pieces(car, along(line, 96), label)):
            points = onto_body(car, body, along(piece, max(3, int((piece[-1][0] - piece[0][0]) / 0.04))), side, radius * lift)
            if len(points) < 2:
                continue
            strip = tube(car, car.name(name, label, str(k)), points, radius, car.mat[material], profile=True)
            made.append(_keep(strip, owner))
    return made


def _over_arches(car: Build, line: list[Point]) -> list[Point]:
    """``line`` lifted over the wheel openings where one rises into it."""
    wheels = car.spec.wheels
    out = list(line)
    for arch in (wheels.front_arch, wheels.rear_arch):
        ordered = sorted(arch)
        ss, zs = [s for s, _z in ordered], [z for _s, z in ordered]
        out = [(s, max(z, float(np.interp(s, ss, zs)) + 0.035) if ss[0] <= s <= ss[-1] else z) for s, z in out]
    return out


def _wood(car: Build) -> bpy.types.Material:
    """The woodgrain's material, showing a picture of grain."""
    pixels = grain(1024, 160)
    height, width = pixels.shape[:2]
    image = bpy.data.images.new(car.name('woodgrain'), width, height, alpha=True)
    image.pixels.foreach_set(pixels[::-1].ravel())
    image.pack()
    material = bpy.data.materials.new(car.name('wood'))
    material.use_nodes = True
    nodes = material.node_tree
    shader = next(n for n in nodes.nodes if n.type == 'BSDF_PRINCIPLED')
    picture = nodes.nodes.new('ShaderNodeTexImage')
    picture.image = image
    nodes.links.new(picture.outputs['Color'], shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value = 0.35
    shader.inputs['Coat Weight'].default_value = 0.8
    car.mat['wood'] = material
    return material


def _sheet(car: Build, name: str, rows: list[list[Vector]], uvs: list[list[tuple[float, float]]], flip: bool) -> bpy.types.Object:
    """A surface through ``rows`` of points, each row the same length, textured with ``uvs``."""
    n = len(rows[0])
    faces = []
    for r in range(len(rows) - 1):
        for c in range(n - 1):
            corners = [r * n + c, r * n + c + 1, (r + 1) * n + c + 1, (r + 1) * n + c]
            faces.append(corners[::-1] if flip else corners)
    ob = mesh_object(car, name, [p for row in rows for p in row], faces, car.mat['wood'])
    flat = [uv for row in uvs for uv in row]
    layer = ob.data.uv_layers.new(name='UVMap')
    for loop in ob.data.loops:
        layer.data[loop.index].uv = flat[loop.vertex_index]
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def _woodgrain(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """The band of wood on each side and, where the spec says, across the tail, framed by a chrome strip above and below."""
    wood = car.spec.woodgrain
    _wood(car)
    top = along(wood.top, 96)
    bottom = _over_arches(car, along(wood.bottom, 96))
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    made = []
    for side, label in ((-1, 'left'), (1, 'right')):
        for k, (owner, piece) in enumerate(_pieces(car, top, label)):
            start, end = piece[0][0], piece[-1][0]
            columns = np.linspace(start, end, max(3, int((end - start) / 0.02)))
            rows, uvs = [], []
            for t in np.linspace(0.0, 1.0, 10):
                row, uv = [], []
                for s in columns:
                    high = float(np.interp(s, [p for p, _ in top], [z for _, z in top]))
                    low = float(np.interp(s, [p for p, _ in bottom], [z for _, z in bottom]))
                    z = low + (high - low) * t
                    hit, normal = tree.ray_cast(Vector((side * 2.0, car.y(s), z)), Vector((-side, 0, 0)))[:2]
                    if hit is None:
                        break
                    row.append(hit + normal * 0.003)
                    uv.append((float(s) / GRAIN[0], (z - bottom[0][1]) / GRAIN[1]))
                if len(row) < len(columns):
                    break
                rows.append(row)
                uvs.append(uv)
            if len(rows) > 1:
                made.append(_keep(_sheet(car, car.name('wood', label, str(k)), rows, uvs, side < 0), owner))
    made += _moulding(car, body, 'wood.top', wood.top, 0.009) + _moulding(car, body, 'wood.bottom', bottom, 0.009)
    if wood.tail:
        made += _tail_band(car, wood.top[-1][1], wood.bottom[-1][1])
    return made


def _tail_pieces(car: Build, half: float, low: float, high: float) -> list[tuple[str | None, float, float, float, float]]:
    """A band across the tail from ``low`` to ``high`` and ``-half`` to ``half`` parted at a tailgate's shut lines: each piece its
    door's name (None for the body's), the x it runs between and the heights it runs between."""
    spec = car.spec
    gate, gap = spec.doors.tailgate, spec.doors.gap
    if gate is None or high <= gate.sill_z + gap:
        return [(None, -half, half, low, high)]
    pieces: list[tuple[str | None, float, float, float, float]] = []
    if low < gate.sill_z:
        pieces.append((None, -half, half, low, gate.sill_z - gap))
        low = gate.sill_z + gap
    wide = tailgate_half(spec, high)
    if wide >= half:
        return [*pieces, ('tailgate', -half, half, low, high)]
    return [*pieces, (None, -half, -wide - gap, low, high), ('tailgate', -wide + gap, wide - gap, low, high),
            (None, wide + gap, half, low, high)]


def _tail_band(car: Build, high: float, low: float) -> list[bpy.types.Object]:
    body = car.spec.body
    half = at(body.half_width, body.length) - 0.17

    def point(x: float, z: float) -> Vector:
        return Vector((x, car.y(face(body, x, z, tail=True)) - 0.004, z))

    made = []
    for k, (owner, start, end, foot, head) in enumerate(_tail_pieces(car, half, low, high)):
        xs = np.linspace(start, end, max(3, int((end - start) / 0.035)))
        levels = np.linspace(foot, head, 6)
        rows = [[point(x, z) for x in xs] for z in levels]
        uvs = [[((x + half) / GRAIN[0], (z - low) / GRAIN[1]) for x in xs] for z in levels]
        made.append(_keep(_sheet(car, car.name('wood', 'tail', str(k)), rows, uvs, False), owner))
        for name, z, edge in (('top', head, high), ('bottom', foot, low)):
            if z != edge:               # no chrome along a shut line
                continue
            strip = tube(car, car.name('wood', 'tail', name, str(k)), [point(x, z) + Vector((0, -0.004, 0)) for x in xs], 0.009,
                         car.mat['chrome'], profile=True)
            made.append(_keep(strip, owner))
    return made


def _side_sheet(car: Build, tree: BVHTree, name: str, rows: list[list[tuple[float, float, float]]], side: int,
                material: str) -> bpy.types.Object:
    """A surface over ``side`` of the body through ``rows`` of ``(s, z, lift)``, all of one length: each point ``lift`` metres
    out from the panel at ``(s, z)``. A point past the panel's edge takes the width of the one before it."""
    out = []
    for row in rows:
        points, x = [], None
        for s, z, lift in row:
            hit = tree.ray_cast(Vector((side * 2.0, car.y(s), z)), Vector((-side, 0, 0)))[0]
            if hit is not None and abs(hit.x) > 0.5 * at(car.spec.body.half_width, s):
                x = hit.x
            elif x is None:
                x = side * (at(car.spec.body.half_width, s) - 0.04)
            points.append(Vector((x + side * lift, car.y(s), z)))
        out.append(points)
    n = len(out[0])
    faces = []
    for r in range(len(out) - 1):
        for c in range(n - 1):
            corners = [r * n + c, r * n + c + 1, (r + 1) * n + c + 1, (r + 1) * n + c]
            faces.append(corners if side > 0 else corners[::-1])
    sheet = mesh_object(car, name, [p for row in out for p in row], faces, car.mat[material])
    sheet.data.update()
    if sum(p.normal.x * p.area for p in sheet.data.polygons) * side < 0:
        sheet.data.flip_normals()
    return sheet


def _at_shut_lines(car: Build, sheet: bpy.types.Object, side: int, label: str) -> list[bpy.types.Object]:
    """``sheet`` on the ``label`` side parted at the doors' shut lines, each solid piece with its door."""
    nose = car.spec.nose_y

    def project(p: Vector) -> tuple[float, float] | None:
        return (nose - p.y, p.z) if side * p.x > 0.4 else None

    def lift(q: tuple[float, float]) -> Vector:
        return Vector((side * 0.9, nose - q[0], q[1]))

    across = Vector((1.0, 0.0, 0.0))
    pieces = []
    for leaf in leaves(car, label):
        hole = split(car, sheet, sheet.name + '.gap', leaf.outline, project, lift, across)
        if hole is None:
            continue
        piece = split(car, hole, sheet.name + '.' + leaf.key, leaf.panel, project, lift, across)
        bpy.data.objects.remove(hole, do_unlink=True)
        if piece is not None:
            pieces.append(_keep(piece, leaf.key))
    pieces.append(sheet)
    made = []
    for piece in pieces:
        if not piece.data.polygons:
            bpy.data.objects.remove(piece, do_unlink=True)
            continue
        thicken(piece, 0.02, piece.data.materials[0])
        for poly in piece.data.polygons:
            poly.use_smooth = True
        sharpen(piece, HARD_EDGE_AT)
        made.append(piece)
    return made


def _cladding(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """The flare round each wheel opening and the band between them, each side."""
    spec, clad, wheels = car.spec, car.spec.cladding, car.spec.wheels
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    foot = min(at(spec.body.bottom, s) for s in (wheels.front_s, wheels.rear_s)) + 0.015
    made = []
    for side, label in ((-1, 'left'), (1, 'right')):
        for end, arch in (('front', wheels.front_arch), ('rear', wheels.rear_arch)):
            inner, outer = flare(arch, clad.width, foot)
            # from just inside the opening out to the panel: proud at the opening, and laid back onto the paint at its edge
            rows = [[(float(s), float(z), lift) for s, z in inner + (outer - inner) * share]
                    for share, lift in ((0.04, 0.034), (0.3, 0.038), (0.62, 0.036), (0.86, 0.028), (1.0, 0.008))]
            sheet = _side_sheet(car, tree, car.name('cladding', 'flare', end, label), rows, side, clad.material)
            made += _at_shut_lines(car, sheet, side, label)
        start, stop = band(wheels.front_arch, wheels.rear_arch, clad.width, foot)
        columns = np.linspace(start, stop, max(3, int((stop - start) / 0.04)))
        heights = [(foot, 0.008), (foot + 0.02, 0.022), *((float(z), 0.022) for z in np.linspace(foot, clad.top_z, 6)[1:-1]),
                   (clad.top_z - 0.02, 0.022), (clad.top_z, 0.006)]
        rows = [[(float(s), z, lift) for s in columns] for z, lift in heights]
        sheet = _side_sheet(car, tree, car.name('cladding', 'side', label), rows, side, clad.material)
        made += _at_shut_lines(car, sheet, side, label)
    return made


def _rack(car: Build) -> list[bpy.types.Object]:
    """Two rails along the roof on feet, with a crossbar at each of the rack's ``bars``."""
    rack = car.spec.rack
    house = Greenhouse(car.spec.cabin)

    def roof(s: float, x: float) -> float:
        """The roof's height at ``(x, s)``, near enough to stand a foot on."""
        c = car.spec.cabin
        edge, middle = house.eave_z(s), house.spine_z(s)
        share = min(abs(x) / house.x(s, edge), 1.0)
        return edge + (middle - edge) * max(1 - share ** c.crown, 0.0) ** c.shoulder

    made = []
    stations = np.linspace(rack.front, rack.back, 24)
    for side, label in ((-1, 'left'), (1, 'right')):
        x = side * rack.half_width
        rail = [(x, car.y(s), roof(s, x) + rack.height) for s in stations]
        ends = [(x, car.y(s), roof(s, x)) for s in (rack.front - 0.05, rack.back + 0.05)]
        made.append(tube(car, car.name('rack', label), [ends[0], *rail, ends[1]], 0.016, car.mat[rack.material], profile=True))
        for k, s in enumerate(np.linspace(rack.front + 0.1, rack.back - 0.1, 3)):
            high = roof(s, x) + rack.height
            made.append(box(car, car.name('rack', label, 'foot%d' % k), (x, car.y(s), high - 0.5 * rack.height),
                            (0.035, 0.07, rack.height), car.mat[rack.material], bevel=0.01))
    for k, s in enumerate(rack.bars):
        bar = [(x, car.y(s), roof(s, x) + rack.height) for x in np.linspace(-rack.half_width, rack.half_width, 16)]
        made.append(tube(car, car.name('rack', 'bar%d' % k), bar, 0.012, car.mat[rack.material], profile=True))
    return made
