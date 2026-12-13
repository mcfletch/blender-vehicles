"""Door panels cut out of the greenhouse's skin: split along a door's outline, and given thickness with closed edges."""
from __future__ import annotations

from collections.abc import Callable, Sequence

import bmesh
import bpy
from mathutils import Vector

from vehicles.openings import inside
from vehicles.profile import Point
from vehicles.scene import Build

__all__ = ['Project', 'lined', 'split', 'thicken']

#: A face's centre in the plane a door's outline is drawn in, or None for a face no door of this kind reaches.
Project = Callable[[Vector], 'Point | None']


def _cut_along(bm: bmesh.types.BMesh, outline: Sequence[Point], project: Project, lift: Callable[[Point], Vector],
               across: Vector) -> None:
    """Split the faces that ``project`` takes by the plane through each edge of ``outline``, so no face straddles it."""
    for a, b in zip(outline, [*outline[1:], outline[0]]):
        start, end = lift(a), lift(b)
        normal = (end - start).cross(across)
        if normal.length < 1e-6:
            continue
        faces = [f for f in bm.faces if project(f.calc_center_median()) is not None]
        geom = [*{v for f in faces for v in f.verts}, *{e for f in faces for e in f.edges}, *faces]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=start, plane_no=normal.normalized(), dist=1e-5)


def split(car: Build, skin: bpy.types.Object, name: str, outline: Sequence[Point], project: Project,
          lift: Callable[[Point], Vector], across: Vector) -> bpy.types.Object | None:
    """Move the part of ``skin`` inside ``outline`` into an object of its own, ``name``, or None where no face is inside.

    ``outline`` is drawn in the plane ``project`` carries a face's centre into;
    ``lift`` puts a point of it back into space, and ``across`` is the
    direction the plane is seen along.
    """
    bm = bmesh.new()
    bm.from_mesh(skin.data)
    _cut_along(bm, outline, project, lift, across)
    bm.faces.ensure_lookup_table()

    def within(f: bmesh.types.BMFace) -> bool:
        point = project(f.calc_center_median())
        return point is not None and inside(outline, *point)

    bm.faces.index_update()             # the cuts leave new faces without an index
    taken = {f.index for f in bm.faces if within(f)}
    if not taken:
        bm.free()
        return None
    piece = bm.copy()
    for mesh, drop in ((piece, lambda f: f.index not in taken), (bm, lambda f: f.index in taken)):
        mesh.faces.index_update()
        bmesh.ops.delete(mesh, geom=[f for f in mesh.faces if drop(f)], context='FACES')
    me = bpy.data.meshes.new(name)
    piece.to_mesh(me)
    piece.free()
    bm.to_mesh(skin.data)
    bm.free()
    for material in skin.data.materials:
        me.materials.append(material)
    return car.link(bpy.data.objects.new(name, me))


def thicken(ob: bpy.types.Object, depth: float, inner: bpy.types.Material, level: bool = False) -> None:
    """Make the open surface ``ob`` a solid ``depth`` thick: a copy moved inward along each vertex's normal, of the material
    ``inner``, and a face across every open edge. ``level`` keeps the copy's x, so that a panel seen from behind grows no wider
    than its outline."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    ob.data.materials.append(inner)
    _double(bm, depth, len(ob.data.materials) - 1, edges=None, level=level)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def _double(bm: bmesh.types.BMesh, depth: float, material: int, edges: int | None, level: bool = False) -> None:
    """Add to ``bm`` its own surface moved ``depth`` inward, in the material slot ``material``, joined to it across its open
    edges by faces in the slot ``edges`` (the outer face's own when None)."""
    bm.normal_update()
    outer = list(bm.faces)
    open_edges = [(e, e.link_faces[0]) for e in bm.edges if len(e.link_faces) == 1]
    def inward(normal: Vector) -> Vector:
        return Vector((0.0, normal.y, normal.z)).normalized() if level else normal

    moved = {v: bm.verts.new(v.co - inward(v.normal) * depth) for v in list(bm.verts)}
    for f in outer:
        made = bm.faces.new([moved[v] for v in reversed(f.verts)])
        made.material_index, made.smooth = material, f.smooth
    for edge, face in open_edges:
        a, b = edge.verts
        rim = bm.faces.new((a, b, moved[b], moved[a]))
        rim.material_index = face.material_index if edges is None else edges


def lined(bm: bmesh.types.BMesh, depth: float, rim: int, inset: float = 0.0) -> None:
    """Replace the faces of ``bm`` with their own surface ``depth`` inward, facing inward, and a face across every open edge in
    the material slot ``rim``: the lining inside a skin, closed to it round each opening, its rim ``inset`` within the skin."""
    outer = list(bm.faces)
    bm.normal_update()
    skin = [(v, v.normal.copy()) for v in bm.verts]
    _double(bm, depth, 0, rim)
    bmesh.ops.delete(bm, geom=outer, context='FACES_ONLY')
    for v, normal in skin:
        if v.is_valid:
            v.co -= normal * inset
