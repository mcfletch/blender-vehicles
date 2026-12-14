"""Meshes from outlines, and the booleans that carve them.

A cutter is a closed solid pushed out from an outline on one of the three
views. Faces a boolean leaves on its result that only close a solid carry the
scaffold material and are deleted once it is applied.
"""
from __future__ import annotations

from collections.abc import Sequence

import bmesh
import bpy

from vehicles.checks import HARD_EDGE
from vehicles.profile import Point
from vehicles.scene import Build

__all__ = ['apply_boolean', 'apply_modifiers', 'box', 'copy_object', 'cut', 'cylinder', 'drop_scaffold', 'elements', 'front_prism', 'loft',
           'mesh_object', 'open_edges', 'plan_prism', 'scaffold', 'sharpen', 'side_prism']

SCAFFOLD = 'scaffold'


def scaffold() -> bpy.types.Material:
    """The material of faces that only close a solid for a boolean."""
    return bpy.data.materials.get(SCAFFOLD) or bpy.data.materials.new(SCAFFOLD)


def mesh_object(car: Build, name: str, verts: Sequence, faces: Sequence, material: bpy.types.Material | None = None,
                hidden: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if material is not None:
        me.materials.append(material)
    return car.link(bpy.data.objects.new(name, me), hidden=hidden)


def _prism(car: Build, name: str, verts: list, n: int, material: bpy.types.Material | None) -> bpy.types.Object:
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)]
    ob = mesh_object(car, name, verts, faces, material or scaffold(), hidden=True)
    outward(ob)
    return ob


def side_prism(car: Build, name: str, outline: Sequence[Point], x0: float, x1: float,
               material: bpy.types.Material | None = None) -> bpy.types.Object:
    """A solid made by pushing ``outline``, ``(s, z)`` on the side view, across the car from ``x0`` to ``x1``."""
    verts = [(x, car.y(s), z) for x in (x0, x1) for s, z in outline]
    return _prism(car, name, verts, len(outline), material)


def plan_prism(car: Build, name: str, outline: Sequence[Point], z0: float, z1: float,
               material: bpy.types.Material | None = None, bevel: float = 0.0) -> bpy.types.Object:
    """A solid made by pushing ``outline``, ``(x, s)`` seen from above, up from ``z0`` to ``z1``, its edges rounded by
    ``bevel``."""
    verts = [(x, car.y(s), z) for z in (z0, z1) for x, s in outline]
    ob = _prism(car, name, verts, len(outline), material)
    if bevel:
        b = ob.modifiers.new('bevel', 'BEVEL')
        b.width, b.segments = bevel, 3
    return ob


def front_prism(car: Build, name: str, outline: Sequence[Point], s0: float, s1: float,
                material: bpy.types.Material | None = None) -> bpy.types.Object:
    """A solid made by pushing ``outline``, ``(x, z)`` seen from the front, along the car from ``s0`` to ``s1``."""
    verts = [(x, car.y(s), z) for s in (s0, s1) for x, z in outline]
    return _prism(car, name, verts, len(outline), material)


def outward(ob: bpy.types.Object) -> None:
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def drop_scaffold(ob: bpy.types.Object) -> None:
    """Delete ``ob``'s scaffold faces and the material slot they were in."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    slots = {i for i, m in enumerate(ob.data.materials) if m is not None and m.name == SCAFFOLD}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in slots], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    for i in sorted(slots, reverse=True):
        ob.data.materials.pop(index=i)


def open_edges(ob: bpy.types.Object) -> int:
    """How many of ``ob``'s edges are not shared by exactly two faces."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    n = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return n


def apply_boolean(car: Build, target: bpy.types.Object, other: bpy.types.Object, operation: str) -> None:
    """Apply ``operation`` with ``other`` to ``target``: the manifold solver, or the exact one where the manifold solver leaves
    nothing, which it does when either mesh is open. Which solver was used goes in ``car.log``."""
    before = target.data.copy()
    for solver in ('MANIFOLD', 'EXACT'):
        m = target.modifiers.new('bool', 'BOOLEAN')
        m.operation, m.object, m.solver = operation, other, solver
        if solver == 'EXACT':
            m.material_mode = 'TRANSFER'
        with bpy.context.temp_override(object=target, active_object=target):
            bpy.ops.object.modifier_apply(modifier=m.name)
        if len(target.data.polygons):
            car.log.append(('boolean', target.name, other.name, operation, solver))
            sharpen(target, HARD_EDGE)
            break
        old = target.data
        target.data = before.copy()
        bpy.data.meshes.remove(old)
    bpy.data.meshes.remove(before)


def elements(faces: Sequence[bmesh.types.BMFace]) -> list:
    """``faces`` with their edges and vertices, each once and in an order that the faces alone decide, as ``bmesh.ops`` takes
    them. A set of mesh elements is ordered by their addresses, which differ from one run to the next."""
    return [*dict.fromkeys(v for f in faces for v in f.verts), *dict.fromkeys(e for f in faces for e in f.edges), *faces]


def sharpen(ob: bpy.types.Object, angle: float) -> None:
    """Mark sharp every edge of ``ob`` whose faces meet at more than ``angle`` radians. A boolean leaves thin faces along its
    cut, and smooth shading across the cut's own edge draws them as saw teeth."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > angle:
            e.smooth = False
    bm.to_mesh(ob.data)
    bm.free()


def apply_modifiers(ob: bpy.types.Object) -> None:
    for m in list(ob.modifiers):
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier=m.name)


def copy_object(car: Build, ob: bpy.types.Object, name: str) -> bpy.types.Object:
    c = ob.copy()
    c.data = ob.data.copy()
    c.name = c.data.name = name
    car.collection.objects.link(c)
    return c


def cut(car: Build, target: bpy.types.Object, *cutters: bpy.types.Object) -> None:
    """Boolean modifiers subtracting ``cutters`` from ``target``, left unapplied; the cut faces are the wheel-well black.
    A cutter with the custom property ``own_walls`` leaves them in its own material."""
    for c in cutters:
        b = target.modifiers.new(c.name, 'BOOLEAN')
        b.operation, b.object, b.solver = 'DIFFERENCE', c, 'MANIFOLD'
        if c.get('own_walls'):
            b.material_mode = 'TRANSFER'
        if not c.data.materials:
            c.data.materials.append(car.mat['well'])


def box(car: Build, name: str, centre: Sequence[float], size: Sequence[float], material: bpy.types.Material, bevel: float = 0.03,
        subdivide: int = 0, hidden: bool = False) -> bpy.types.Object:
    """A box of ``size`` at ``centre``, its edges bevelled and its faces smooth."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x, v.co.y, v.co.z = v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(material)
    ob = car.link(bpy.data.objects.new(name, me), hidden=hidden)
    ob.location = centre
    if bevel:
        b = ob.modifiers.new('bevel', 'BEVEL')
        b.width, b.segments = bevel, 3
    if subdivide:
        s = ob.modifiers.new('subsurf', 'SUBSURF')
        s.levels = s.render_levels = subdivide
    return ob


def cylinder(car: Build, name: str, radius: float, depth: float, location: Sequence[float], rotation: Sequence[float],
             material: bpy.types.Material | None = None, segments: int = 48, hidden: bool = False) -> bpy.types.Object:
    """A closed cylinder of ``radius`` and ``depth`` about its local Z axis, placed at ``location`` and turned by ``rotation``."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius, radius2=radius, depth=depth)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if material is not None:
        me.materials.append(material)
    ob = car.link(bpy.data.objects.new(name, me), hidden=hidden)
    ob.location, ob.rotation_euler = location, rotation
    return ob


def loft(car: Build, name: str, rings: Sequence[Sequence[Sequence[float]]], material: bpy.types.Material) -> bpy.types.Object:
    """A closed solid through ``rings``, each the corners of one cross-section in order round it, with its two ends capped."""
    n = len(rings[0])
    verts = [tuple(v) for ring in rings for v in ring]
    faces = [[r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i]
             for r in range(len(rings) - 1) for i in range(n)]
    faces += [list(range(n)), list(range(len(verts) - n, len(verts)))]
    ob = mesh_object(car, name, verts, faces, material)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob
