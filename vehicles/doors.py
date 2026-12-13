"""The doors: cut from the body with a shut-line gap, each its own object, hinged or sliding. A tailgate is made by
:mod:`vehicles.hatch`.

A hinged side door's origin is on its hinge line at its front edge, a barn
door's on its outer edge, and a sliding door's on its own front edge. What a
door takes of the greenhouse (:mod:`vehicles.cabin`) is parented to it.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from vehicles.greenhouse import PILLAR_DEPTH, Greenhouse
from vehicles.hatch import tailgate
from vehicles.modern import flush_handle, pod_mirror
from vehicles.openings import barn_outline, door_outline, level_handle, side_openings
from vehicles.parts import onto_body, side_mirror, tube
from vehicles.profile import Point, along, at, inset_polygon
from vehicles.scene import Build
from vehicles.solids import apply_boolean, apply_modifiers, box, copy_object, front_prism, loft, side_prism
from vehicles.surface import face

__all__ = ['Door', 'doors', 'hinged', 'leaves']


@dataclass(frozen=True)
class Door:
    """A side door: its name's end, how it moves ('hinge' or 'slide'), its opening's outline and the same brought in by the
    shut line's gap, the ``s`` of its origin and the line of its handle. A door with a ``frame`` takes the greenhouse's wall."""

    key: str                          # the group is 'door.<key>'
    kind: str
    outline: list[Point]
    panel: list[Point]
    hinge_s: float
    handle: Sequence[Point]
    frame: bool = False


def leaves(car: Build, label: str) -> list[Door]:
    """The doors of the ``label`` side, front to back."""
    d = car.spec.doors
    out = []
    for key, outline in side_openings(car.spec, label):
        if key.startswith('slide_'):
            handle = level_handle(d, d.slide.handle_s)
            out.append(Door(key, 'slide', outline, inset_polygon(outline, d.gap), min(s for s, _z in outline), handle, True))
        elif key.startswith('rear_'):
            out.append(Door(key, 'hinge', outline, inset_polygon(outline, d.gap), d.second.hinge_s, d.second.handle))
        else:
            out.append(Door(key, 'hinge', outline, door_outline(d, car.spec.belt_z, d.gap), d.hinge_s, d.handle, d.framed))
    return out


def hinged(car: Build, label: str) -> list[Door]:
    """The hinged doors of the ``label`` side, front first: neighbours among them close against a post."""
    return [leaf for leaf in leaves(car, label) if leaf.kind == 'hinge']


def _crossings(outline: Sequence[tuple[float, float]], z: float) -> list[float]:
    """The s at which the side-view ``outline`` crosses the height ``z``."""
    return [s0 + (s1 - s0) * (z - z0) / (z1 - z0)
            for (s0, z0), (s1, z1) in zip(outline, [*outline[1:], outline[0]]) if (z0 <= z) != (z1 <= z)]


def _posts(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """Behind each shut line between two doors, the post of the body they close against, one solid from the floor to the
    roof. Below the belt its outer face is just inside the doors' skin and its inner face outboard of their trim; its head
    sweeps inboard to the foot of the side window, and above that it is the window pillar."""
    spec, inside, c = car.spec, car.spec.interior, car.spec.cabin
    window = Greenhouse(c)
    sill = c.foot_z - 0.16              # where the sweep to the window starts
    made = []
    for side, label in ((-1, 'left'), (1, 'right')):
        for k, ahead in enumerate(hinged(car, label)[:-1]):
            pillar = c.pillars[k] if k < len(c.pillars) else None
            rings = []
            for z in [*np.linspace(inside.floor_z - 0.02, sill, 12, endpoint=False), *np.linspace(sill, c.foot_z, 7)]:
                shut = max(_crossings(ahead.outline, min(max(z, spec.doors.bottom_z + 0.05), spec.doors.top_z - 0.05)))
                sweep = min(max((z - sill) / (c.foot_z - sill), 0.0), 1.0)
                sweep = sweep * sweep * (3.0 - 2.0 * sweep)
                corners = []
                for back, ds in enumerate((-0.045, 0.045)):
                    hit = onto_body(car, body, [(shut + ds, z)], side, 0.0)
                    skin = abs(hit[0][0]) if hit else at(spec.body.half_width, shut)
                    s = shut + ds
                    if pillar is not None:
                        s += sweep * (window.pillar_edge(pillar, bool(back), c.foot_z) - s)
                    head = float(window.x(s, c.foot_z)) + 0.004
                    outer = skin - 0.018
                    inner = min(inside.half_width + 0.015, skin - 0.05)
                    outer += sweep * (head - outer)
                    inner += sweep * (head - PILLAR_DEPTH - inner)
                    corners.append([(side * x, car.y(s), z) for x in (outer, inner)])
                (front_out, front_in), (back_out, back_in) = corners
                rings.append([front_out, back_out, back_in, front_in])
            if pillar is not None:             # its first section is the head already made
                rings += [[(side * x, car.y(s), z) for x, s, z in ring] for ring in window.pillar_rings(pillar, PILLAR_DEPTH)[1:]]
            post = loft(car, car.name('post', '%d' % k, label), rings, car.mat['paint'])
            if c.roof != 'paint':
                post.data.materials.append(car.mat[c.roof])
                for face in post.data.polygons:
                    face.material_index = int(face.center.z > c.foot_z)
            made.append(post)
    return made


def _rail(car: Build, body: bpy.types.Object, leaf: Door, side: int, key: str) -> bpy.types.Object:
    """The top of a door: a solid from its skin in to the foot of its window, from the door's front edge to its rear, which the
    glass and its frame stand on. Past an end of the window it stays under the foot of the pillar there."""
    c = car.spec.cabin
    window = Greenhouse(c)
    start, end = window.window_span()
    spans = _crossings(leaf.outline, c.foot_z - 0.03)
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    rings = []
    for s in np.linspace(min(spans) + 0.006, max(spans) - 0.006, 16):
        glass = float(window.x(min(max(s, start), end), c.foot_z))
        hit = tree.ray_cast(Vector((side * (glass + 0.06), car.y(s), c.foot_z + 0.3)), Vector((0, 0, -1)))[0]
        skin = min((hit.z if hit is not None else c.foot_z - 0.03) - 0.012, c.foot_z - 0.012)
        section = ((glass - 0.012, c.foot_z + 0.004), (glass + 0.012, c.foot_z + 0.004), (glass + 0.06, skin),
                   (glass + 0.045, skin - 0.035), (glass - 0.012, c.foot_z - 0.03))
        rings.append([(side * x, car.y(s), z) for x, z in section])
    return loft(car, car.name('door', key, 'rail'), rings, car.mat['paint'])


def _shut_gap(car: Build, body: bpy.types.Object, ahead: Door, behind: Door, x0: float, x1: float) -> None:
    """Take from ``body`` the blade of skin left between the openings of two neighbouring doors, so the shut line between
    them shows the post."""
    spec = car.spec
    heights = [float(z) for z in np.linspace(spec.doors.bottom_z + 0.005, spec.doors.top_z - 0.005, 9)]
    front = [(max(_crossings(ahead.outline, z)) - 0.003, z) for z in heights]
    back = [(min(_crossings(behind.outline, z)) + 0.003, z) for z in heights]
    opening = side_prism(car, 'cut.shut.%s' % behind.key, front + back[::-1], x0, x1, car.mat['paint'])
    apply_boolean(car, body, opening, 'DIFFERENCE')


def _hang(part: bpy.types.Object, door: bpy.types.Object, hinge: Vector) -> None:
    part.parent = door
    part.matrix_parent_inverse = Matrix.Translation(-hinge)


def _placed(car: Build, door: bpy.types.Object, hinge: Vector) -> bpy.types.Object:
    """``door`` with its origin moved to ``hinge``."""
    door.data.transform(Matrix.Translation(-hinge))
    door.location = hinge
    return door


#: How far above the sill's edge or below the head of a sliding door's opening its roller arm runs.
ARM_INSET = 0.03


def _track(car: Build, body: bpy.types.Object, leaf: Door, side: int) -> list[bpy.types.Object]:
    """What a sliding door hangs from, and returns its parts that travel with it: a track along the head of the opening and one
    along its sill, each with a roller arm to the door's front corner, and, where the spec gives it a height, a track on the
    body behind the door with an arm from its rear edge. A track is ``track.<key>.<top|sill|middle>``; an arm and its roller
    are ``door.<key>.arm.<the same>`` and ``door.<key>.roller.<the same>``."""
    slide = car.spec.doors.slide
    if leaf.kind != 'slide' or slide is None:
        return []
    window = Greenhouse(car.spec.cabin)

    def skin(s: float, z: float) -> float:
        if z >= car.spec.cabin.foot_z:
            return float(window.x(s, z))
        hit = onto_body(car, body, [(s, z)], side, 0.0)
        return abs(hit[0][0]) if hit else at(car.spec.body.half_width, s)

    low, high = min(z for _s, z in leaf.outline), max(z for _s, z in leaf.outline)
    carried: list[bpy.types.Object] = []

    def arm(level: str, anchor: tuple[float, float, float], roller: tuple[float, float, float]) -> None:
        """An arm from ``anchor`` in the door to the ``roller``, each ``(out, s, z)``."""
        elbow = (roller[0], 0.5 * (anchor[1] + roller[1]), roller[2])
        points = [(side * x, car.y(s), z) for x, s, z in (anchor, elbow, roller)]
        carried.append(tube(car, car.name('door', leaf.key, 'arm', level), points, 0.016, car.mat['steel']))
        x, s, z = roller
        carried.append(box(car, car.name('door', leaf.key, 'roller', level), (side * x, car.y(s), z), (0.034, 0.07, 0.028),
                           car.mat['dark'], bevel=0.007))

    for level, z, rise in (('top', high - 0.012, -ARM_INSET + 0.012), ('sill', low + 0.012, ARM_INSET - 0.012)):
        span = _crossings(leaf.outline, z)
        front, end = min(span), max(span)
        corner = front + 0.045
        # where the opening is cut short behind, the arm reaches forward of the door so that its roller stays on the track
        roller = min(corner, end - 0.05 - slide.travel)
        run = np.linspace(min(front, roller) - 0.02, roller + slide.travel + 0.03, 16)
        inboard = [skin(max(float(s), front + 0.02), z) - 0.05 for s in run]      # ahead of the door the body is cut away
        tube(car, car.name('track', leaf.key, level), [(side * x, car.y(float(s)), z) for x, s in zip(inboard, run)], 0.012,
             car.mat['dark'], profile=True)
        x = skin(corner, z + rise)
        # shut, the roller is as far inboard of its track as the door has yet to step out
        arm(level, (x - 0.02, corner + 0.04, z + rise), (skin(max(roller, front + 0.02), z) - 0.05 - slide.out, roller, z + rise))
    if slide.track_z is None:
        return carried
    z = slide.track_z
    end = max(_crossings(leaf.outline, z), default=max(s for s, _z in leaf.outline))
    run = along([(end + 0.02, z), (min(end + slide.travel + 0.03, car.spec.body.length - 0.14), z)], 24)
    for name, lift, radius, rise in (('middle', 0.004, 0.016, 0.0), ('middle.lip', 0.014, 0.006, 0.016)):
        points = [(x, y, height + rise) for x, y, height in onto_body(car, body, run, side, lift)]
        tube(car, car.name('track', leaf.key, name), points, radius, car.mat['dark'], profile=True)
    roller = end - 0.03
    arm('middle', (skin(end - 0.09, z) - 0.02, end - 0.09, z), (skin(end + 0.03, z) + 0.004 - slide.out, roller, z))
    return carried


#: How deep a hinged door is where the body it is cut from is solid: under a cab's floor, and in the cowl.
SOLID_DOOR = 0.06
#: How far the hollowed cabin's rounded corners reach from its floor and from its top.
HOLLOW_CORNER = 0.07


def _keep_shallow(car: Build, body: bpy.types.Object, leaf: Door, side: int, opening: bpy.types.Object,
                  panel: bpy.types.Object) -> None:
    """Keep ``leaf``'s ``opening`` and ``panel`` to a door's depth of the skin where the body is solid behind them: below the
    floor of a cab the door reaches under, and in the cowl ahead of the A pillar above the hollowed cabin. The rest stays on
    the body. The door stops short of the hollow's rounded corners, which would otherwise hang on it as sheets."""
    inside = car.spec.interior
    first, last = min(s for s, _z in leaf.outline), max(s for s, _z in leaf.outline)
    low, high = min(z for _s, z in leaf.outline), max(z for _s, z in leaf.outline)
    pillar = car.spec.cabin.a_pillar[0][0]
    # each band's name, its stretch of s, and the heights kept from the opening and from the door
    bands = []
    if low < inside.floor_z - 0.01:
        bands.append(('sill', (first - 0.1, last + 0.1), (low - 0.1, inside.floor_z - 0.002), (low - 0.1, inside.floor_z + HOLLOW_CORNER)))
    if any(s < pillar and z > inside.cut_top - HOLLOW_CORNER for s, z in leaf.outline):
        bands.append(('cowl', (first - 0.1, pillar), (inside.cut_top + 0.002, high + 0.1),
                      (inside.cut_top - HOLLOW_CORNER, high + 0.1)))
    for name, (start, end), from_opening, from_door in bands:
        heights = (max(from_door[0], low) + 0.03, min(from_door[1], high) - 0.03)
        skins = [abs(hit[0][0]) for z in heights for s in np.linspace(max(start, first) + 0.02, min(end, last) - 0.02, 9)
                 for hit in [onto_body(car, body, [(float(s), z)], side, 0.0)] if hit]
        inboard = min(min(skins) - SOLID_DOOR, inside.half_width - 0.01)
        for cutter, label, (bottom, top) in ((opening, 'opening', from_opening), (panel, 'door', from_door)):
            keep = box(car, 'cut.%s.%s.%s' % (name, label, leaf.key), (side * 0.5 * inboard, car.y(0.5 * (start + end)),
                       0.5 * (bottom + top)), (inboard, end - start, top - bottom), car.mat['paint'], bevel=0.0, hidden=True)
            apply_boolean(car, cutter, keep, 'DIFFERENCE')


def _side_door(car: Build, body: bpy.types.Object, leaf: Door, side: int, carried: list[bpy.types.Object]) -> bpy.types.Object:
    spec = car.spec
    # from just inside the hollowed cabin's wall: any further out leaves a sheet of the body across the doorway
    x0, x1 = side * min(0.70, spec.interior.half_width - 0.08), side * 1.6
    opening = side_prism(car, 'cut.door.' + leaf.key, leaf.outline, x0, x1, car.mat['paint'])
    near = x0 - side * 0.01
    if leaf.kind == 'slide':          # a panel no deeper than it steps out, so it runs past the body behind it
        near = side * (max(at(spec.body.half_width, s) for s, _z in leaf.outline) - max(spec.doors.slide.out - 0.01, 0.03))
    panel = side_prism(car, 'cut.doorpanel.' + leaf.key, leaf.panel, near, x1, car.mat['paint'])
    flush = spec.doors.handle_style == 'flush'
    if flush:                   # laid on the skin while it is whole
        bpy.context.view_layer.update()
        skin = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
        handle = flush_handle(car, skin, car.name('door', leaf.key, 'handle'), leaf.handle, side)
    else:
        grip = onto_body(car, body, leaf.handle, side, 0.012)
    if leaf.kind == 'hinge':
        _keep_shallow(car, body, leaf, side, opening, panel)
    door = copy_object(car, body, car.name('door', leaf.key))
    apply_boolean(car, door, panel, 'INTERSECT')
    parts = [] if leaf.frame else [_rail(car, body, leaf, side, leaf.key)]
    parts += _track(car, body, leaf, side)
    apply_boolean(car, body, opening, 'DIFFERENCE')
    s = leaf.hinge_s
    hinge = Vector((side * at(spec.body.half_width, s), car.y(s), spec.doors.hinge_z))
    _placed(car, door, hinge)
    parts += handle if flush else [tube(car, car.name('door', leaf.key, 'handle'), grip,
                                        0.009 if spec.bright == 'chrome' else 0.016, car.mat[spec.bright])]
    if leaf.key in ('left', 'right'):
        mirror = pod_mirror if spec.mirror == 'pod' else side_mirror
        parts += mirror(car, leaf.key, side)
    for part in [*parts, *carried]:
        _hang(part, door, hinge)
    return door


def _barn_doors(car: Build, body: bpy.types.Object, carried: dict[str, list[bpy.types.Object]]) -> list[bpy.types.Object]:
    """The pair of doors in the tail, each hinged on an upright line at its outer edge, at the rearmost the tail stands there."""
    spec, barn = car.spec, car.spec.doors.barn
    if barn is None:
        return []
    length = spec.body.length
    s0, s1 = length - 0.4, length + 0.3
    made = []
    whole = []
    for side, label in ((-1, 'left'), (1, 'right')):
        key = 'barn_' + label
        outline = inset_polygon(barn_outline(barn, side, 0.0), spec.doors.gap)
        panel = front_prism(car, 'cut.doorpanel.' + key, outline, s0, s1, car.mat['paint'])
        door = copy_object(car, body, car.name('door', key))
        apply_boolean(car, door, panel, 'INTERSECT')
        whole.append((key, side, door))
    opening = barn_outline(barn, 1, 0.0)[1:-1]
    opening = [*opening, *[(-x, z) for x, z in reversed(opening)]]
    apply_boolean(car, body, front_prism(car, 'cut.door.barn', opening, s0, s1, car.mat['paint']), 'DIFFERENCE')
    backs = [face(spec.body, barn.half_width, float(z), tail=True) for z in np.linspace(barn.bottom_z, spec.cabin.foot_z - 0.02, 8)]
    hinge_s = max(s for s in backs if s is not None)
    for key, side, door in whole:
        hinge = Vector((side * barn.half_width, car.y(hinge_s), spec.doors.hinge_z))
        _placed(car, door, hinge)
        parts = list(carried.get(key, []))
        x = side * 0.09
        at_s = face(spec.body, x, barn.handle_z, tail=True)
        if key == 'barn_right' and at_s is not None:
            y = car.y(at_s) - 0.02
            parts.append(tube(car, car.name('door', key, 'handle'), [(x - 0.04, y, barn.handle_z), (x + 0.04, y, barn.handle_z)],
                              0.011, car.mat[car.spec.bright], profile=True))
        for k, z in enumerate((barn.bottom_z + 0.14, spec.cabin.foot_z - 0.1)):        # the hinges' knuckles
            knuckle_s = face(spec.body, side * (barn.half_width + 0.012), z, tail=True)
            if knuckle_s is not None:
                parts.append(box(car, car.name('hinge', key, '%d' % k), (side * (barn.half_width + 0.012), car.y(knuckle_s) - 0.008, z),
                                 (0.04, 0.022, 0.09), car.mat['paint'], bevel=0.007))
        for part in parts:
            if part.name.startswith(car.name('hinge')):     # the knuckle's leaf stays on the body
                continue
            _hang(part, door, hinge)
        made.append(door)
    return made


def doors(car: Build, body: bpy.types.Object, carried: dict[str, list[bpy.types.Object]]) -> list[bpy.types.Object]:
    """The doors, cut from ``body``, each with its origin on its hinge line, so it swings about its local Z axis, or at its
    front edge for one that slides. The handle, the front door's mirror and the parts in ``carried`` (by the door's name, such
    as ``rear_left``: what a door takes of the greenhouse) are parented to it."""
    spec = car.spec
    apply_modifiers(body)
    made = []
    _posts(car, body)                   # while the body's sides are whole, to stand the posts just inside them
    for side, label in ((-1, 'left'), (1, 'right')):
        for leaf in leaves(car, label):
            made.append(_side_door(car, body, leaf, side, carried.get(leaf.key, [])))
        x0, x1 = side * min(0.70, spec.interior.half_width - 0.08), side * 1.6
        for ahead, behind in zip(hinged(car, label), hinged(car, label)[1:]):
            _shut_gap(car, body, ahead, behind, x0, x1)
    made += _barn_doors(car, body, carried)
    if spec.doors.tailgate is not None:
        made.append(tailgate(car, body, carried.get('tailgate', [])))
    return made
