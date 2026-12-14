"""A part's mesh at a coarser level of detail: the fewest triangles that stay within a distance of the part as built.

Each part is decimated (Blender's edge collapse) to the smallest share of its
triangles that keeps both surfaces within the level's tolerance of each other,
folds no face back, so a flat panel goes to a few triangles and a swept
frame or a lamp's bezel keeps what its curve needs. The reduced mesh is then
shaded by the normals of the full one, so a large triangle catches the light as
the surface it stands for does.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Iterator
from contextlib import contextmanager

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from vehicles.levels import folded_over, rings

__all__ = ['STEPS', 'Surface', 'reduced', 'shade_like', 'thinned', 'within']

#: The most steps of the search for the smallest share of triangles that holds, each after the first halving the range on a
#: logarithmic scale, and the range at which it stops.
STEPS = 7
CLOSE_ENOUGH = 1.25
#: A part of this many faces or fewer is left as it is.
SMALL = 12
#: The share of a surface's points that may stand a little past the tolerance.
STRAYS = 0.0005
#: The most a face may turn from every face of the full part near it, in degrees, before it counts as folded.
FOLD = 75.0


class Surface:
    """A mesh's triangles, ready to be measured against; with ``shading``, its corner normals too, to shade a reduction by."""

    def __init__(self, mesh: bpy.types.Mesh, shading: bool = False) -> None:
        mesh.calc_loop_triangles()
        self.points = [v.co.copy() for v in mesh.vertices]
        self.triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
        self.normals = [t.normal.copy() for t in mesh.loop_triangles]
        self.shading = [[Vector(mesh.corner_normals[i].vector) for i in t.loops] for t in mesh.loop_triangles] if shading else []
        self.materials = [t.material_index for t in mesh.loop_triangles]
        self.tree = BVHTree.FromPolygons(self.points, self.triangles)

    def inside(self):
        """Points over each triangle: its middle and the middle of each side."""
        for a, b, c in self.triangles:
            a, b, c = self.points[a], self.points[b], self.points[c]
            yield (a + b + c) / 3
            yield (a + b) / 2
            yield (b + c) / 2
            yield (c + a) / 2


def _close(tree: BVHTree, points: list[Vector], tolerance: float) -> bool:
    """Whether ``points`` lie within ``tolerance`` of ``tree``'s surface, all but :data:`STRAYS` of them, and those within half
    as far again."""
    near = tree.find_nearest
    strays = int(STRAYS * len(points))
    for point in points:
        distance = near(point)[3]
        if distance > tolerance:
            strays -= 1
            if strays < 0 or distance > 1.5 * tolerance:
                return False
    return True


def _under(full: Surface, points: list[Vector], proud: float) -> bool:
    """Whether ``points`` stand no more than ``proud`` outside ``full``, all but :data:`STRAYS` of them."""
    strays = int(STRAYS * len(points))
    for point in points:
        on, _normal, index, distance = full.tree.find_nearest(point)
        if distance > proud and (point - on).dot(full.normals[index]) > proud:
            strays -= 1
            if strays < 0:
                return False
    return True


def within(full: Surface, coarse: Surface, tolerance: float, proud: float | None = None) -> bool:
    """Whether ``coarse`` and ``full`` are each within ``tolerance`` of the other, with no more of ``coarse`` folded back
    than the slivers a cut leaves (:func:`vehicles.levels.folded_over`). With ``proud``, ``coarse`` also stands no more
    than that outside ``full``, so that a panel does not rise through what lies on it."""
    if not coarse.triangles:
        return False
    over = list(coarse.inside())
    if not (_close(full.tree, coarse.points, tolerance) and _close(full.tree, over, tolerance)
            and _close(coarse.tree, full.points, tolerance)):
        return False
    if proud is not None and not _under(full, over, proud):
        return False
    least = math.cos(math.radians(FOLD))
    folded = []
    for (a, b, c), normal in zip(coarse.triangles, coarse.normals):
        a, b, c = coarse.points[a], coarse.points[b], coarse.points[c]
        if normal.length_squared and not any(full.normals[i].dot(normal) >= least
                                             for _p, _n, i, _d in full.tree.find_nearest_range((a + b + c) / 3, tolerance)):
            folded.append((b - a).cross(c - a).length / 2)
    return not folded_over(folded, tolerance)


def thinned(mesh: bpy.types.Mesh, built: int, keep: int, tolerance: float) -> bpy.types.Mesh:
    """``mesh``, a solid of revolution of ``built`` segments as :func:`vehicles.parts.lathe` lays it out, drawn with ``keep`` of
    them, a divisor of ``built``, and the points of its profile that hold it within ``tolerance``: every ring between two
    materials stays where it is."""
    across, around = len(mesh.vertices) // built, len(mesh.polygons) // built
    stride = built // keep
    at = rings([mesh.vertices[j].co for j in range(across)], [mesh.polygons[j].material_index for j in range(around)], tolerance)
    n = len(at)
    verts = [mesh.vertices[k * stride * across + j].co.copy() for k in range(keep) for j in at]
    faces, made_of = [], []
    for k in range(keep):
        for band, low in enumerate(at[:-1]):
            face = mesh.polygons[k * stride * around + low]
            corners = [divmod(v, across) for v in face.vertices]           # which ring round, and which point of the profile
            faces.append([(k if i == k * stride else (k + 1) % keep) * n + (band if j == low else band + 1) for i, j in corners])
            made_of.append(face.material_index)
    out = bpy.data.meshes.new(mesh.name)
    out.from_pydata(verts, [], faces)
    for material in mesh.materials:
        out.materials.append(material)
    for polygon, material_index in zip(out.polygons, made_of):
        polygon.material_index = material_index
        polygon.use_smooth = True
    return out


def _blend(point: Vector, corners: list[Vector], normals: list[Vector]) -> Vector:
    a, b, c = corners
    u, v, w = b - a, c - a, point - a
    uu, uv, vv, wu, wv = u.dot(u), u.dot(v), v.dot(v), w.dot(u), w.dot(v)
    over = uu * vv - uv * uv
    if over <= 1e-18:
        return normals[0]
    s, t = (vv * wu - uv * wv) / over, (uu * wv - uv * wu) / over
    return (normals[0] * (1 - s - t) + normals[1] * s + normals[2] * t).normalized()


def shade_like(mesh: bpy.types.Mesh, full: Surface, tolerance: float) -> None:
    """Give each corner of ``mesh`` the shading normal ``full`` has where the corner is, on the side of a hard edge that the
    corner's face is on."""
    normals = []
    for polygon in mesh.polygons:
        face = polygon.normal.copy()
        middle = polygon.center.copy()
        for index in polygon.loop_indices:
            corner = mesh.vertices[mesh.loops[index].vertex_index].co
            point = corner.lerp(middle, 0.1)            # just inside the face, so a hard edge is not between it and its own side
            nearest = full.tree.find_nearest(point)[3]
            hits = full.tree.find_nearest_range(point, nearest + 0.25 * tolerance)
            found = face
            if hits:
                on, _n, i, _d = max(hits, key=lambda hit: (round(full.normals[hit[2]].dot(face), 2), -hit[3]))
                found = _blend(on, [full.points[k] for k in full.triangles[i]], full.shading[i])
            normals.append(found if found.dot(face) > 0.2 else face)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mesh.normals_split_custom_set(normals)


@contextmanager
def _alone(ob: bpy.types.Object) -> Iterator[Callable[[], bpy.types.Mesh]]:
    """A function giving the mesh of ``ob`` as its modifiers now make it, evaluated in a scene of its own, so that a step of the
    search costs one part and not the whole car."""
    scene = bpy.data.scenes.new('lod.alone')
    scene.collection.objects.link(ob)
    layer = scene.view_layers[0]

    def mesh() -> bpy.types.Mesh:
        layer.update()
        return bpy.data.meshes.new_from_object(ob.evaluated_get(layer.depsgraph))

    try:
        yield mesh
    finally:
        bpy.data.scenes.remove(scene)


def reduced(ob: bpy.types.Object, full: Surface, tolerance: float, most: float = 1.0, proud: float | None = None) -> float:
    """Replace the mesh of ``ob``, a temporary copy of a part, with its reduction to within ``tolerance`` of ``full``, keeping no
    more than the share ``most`` of its triangles where that holds. Returns the share kept, which bounds the search at the next
    coarser level. A mesh that no reduction holds that close is left as it is. With ``proud``, the reduction also comes no
    further than that outside ``full``."""
    faces = len(ob.data.polygons)
    share = 1.0
    if faces > SMALL:
        decimate = ob.modifiers.new('decimate', 'DECIMATE')
        decimate.decimate_type = 'COLLAPSE'
        least = 4.0 / faces
        low, high, best = least, 1.0, None
        tries = [least]                                                     # many a part holds at the fewest
        if least < most < 1.0:
            tries.append(most)                                              # and most at what the finer level kept
        with _alone(ob) as evaluated:
            for _step in range(STEPS):
                ratio = tries.pop(0) if tries else math.sqrt(low * high)
                decimate.ratio = ratio
                mesh = evaluated()
                if within(full, Surface(mesh), tolerance, proud):
                    if best is not None:
                        bpy.data.meshes.remove(best)
                    best, high, share = mesh, ratio, ratio
                    tries.clear()
                else:
                    bpy.data.meshes.remove(mesh)
                    low = max(low, ratio)
                if high <= low * CLOSE_ENOUGH:
                    break
        ob.modifiers.remove(decimate)
        if best is not None:
            old, ob.data = ob.data, best
            bpy.data.meshes.remove(old)
            shade_like(ob.data, full, tolerance)           # an unreduced mesh keeps the normals it was built with
    return share
