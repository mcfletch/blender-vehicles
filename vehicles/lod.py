"""The export: the built parts joined into one mesh per moving group, each at every level of detail, under a node hierarchy a game
can drive.

The groups are the body; the interior; each door, its origin on the hinge;
each wheel, its origin on the axle, the front ones under a steering pivot; and
the steering wheel, its origin on the hub with its local Z along the column;
each instrument's needle, its origin on the dial's hub; and a convertible's soft
top, whose morph targets raise it.
A part's group is its ``group`` custom property, or its parent's; a part with
neither is the body's.

Level 0 is the build as made. Each coarser level is made from the same parts:
a curve is drawn with fewer segments, a mesh is decimated to the level's
ratio, and a part smaller than the level's ``drop`` is left out. The gauges
glow at level 0 only. The levels are written as ``<node>.L<n>`` siblings and
:func:`vehicles.glb.link_levels` makes them the node's ``MSFT_lod`` chain.
"""
from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass, field

import bpy
from mathutils import Matrix, Vector

from vehicles import glb
from vehicles.convertible import soft_top
from vehicles.interior import driver_eye, steering_axis
from vehicles.parts import rotation_to
from vehicles.scene import Build
from vehicles.softtop import POSES
from vehicles.spec import LevelOfDetail

__all__ = ['GROUP_LEVELS', 'GROUP_RATIO', 'REMAP', 'Group', 'export', 'groups', 'manifest', 'show_level', 'triangles']

#: Materials replaced below level 0: the gauges' glowing faces become plain dark faces.
REMAP = {'gauge': 'dial', 'needle': 'dial', 'instruments': 'dial'}

#: How much more of its triangles each kind of group keeps than a level's ratio says: a wheel's outline is round at every distance.
GROUP_RATIO = {'wheel': 4.0, 'steering': 2.0}

#: How many levels each kind of group has, and the coverage below which it is not drawn (None: always drawn).
GROUP_LEVELS = {'body': (None, None), 'door': (None, None), 'wheel': (None, None), 'interior': (3, 0.012), 'steering': (2, 0.025),
                'needle': (1, None)}


@dataclass
class Group:
    """One exported node: its name, the parts in it and where its origin is."""

    key: str
    pivot: Matrix
    parts: list[bpy.types.Object] = field(default_factory=list)
    parent: str | None = None           # the pivot node it hangs from, if any

    @property
    def kind(self) -> str:
        return self.key.split('.')[0]


def _group_key(ob: bpy.types.Object) -> str:
    while ob is not None:
        if 'group' in ob.keys():
            return ob['group']
        ob = ob.parent
    return 'body'


def groups(car: Build) -> dict[str, Group]:
    """The visible parts of the build, sorted into their groups, each with its pivot."""
    spec = car.spec
    found: dict[str, Group] = {}
    for ob in car.visible():
        if ob.type not in {'MESH', 'CURVE'}:
            continue
        key = _group_key(ob)
        if key not in found:
            found[key] = Group(key, Matrix.Identity(4))
        found[key].parts.append(ob)
    for key, g in found.items():
        if g.kind == 'door':
            g.pivot = bpy.data.objects[car.name(key)].matrix_world.copy()
        elif g.kind == 'wheel':
            _, axle, side = key.split('.')
            s = spec.wheels.front_s if axle == 'front' else spec.wheels.rear_s
            g.pivot = Matrix.Translation((spec.wheels.track * (1 if side == 'right' else -1), car.y(s), spec.wheels.axle_z))
            if axle == 'front':
                g.parent = key + '.steer'
        elif g.kind == 'needle':
            g.pivot = car.pivots[key]
        elif g.kind == 'steering':
            hub, d = steering_axis(car)
            g.pivot = Matrix.Translation(hub) @ rotation_to(-d).to_matrix().to_4x4()
    return found


def _size(ob: bpy.types.Object) -> float:
    return max(ob.dimensions) if ob.type == 'MESH' else max((Vector(c) for c in ob.bound_box), key=lambda v: v.length).length * 2


def _level_mesh(car: Build, ob: bpy.types.Object, into: Matrix, level: LevelOfDetail | None, scale: float = 1.0) -> bpy.types.Object | None:
    """``ob`` as a mesh in the space of ``into``, at ``level`` (None for the finest), as a new temporary object."""
    if level is not None and _size(ob) < level.drop:
        return None
    saved = None
    if ob.type == 'CURVE' and level is not None:
        saved = (ob.data.bevel_resolution, ob.data.resolution_u)
        ob.data.bevel_resolution = min(ob.data.bevel_resolution, level.bevel)
        ob.data.resolution_u = min(ob.data.resolution_u, level.along)
        bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    if saved is not None:
        ob.data.bevel_resolution, ob.data.resolution_u = saved
    if not len(me.polygons):
        bpy.data.meshes.remove(me)
        return None
    me.transform(into.inverted() @ ob.matrix_world)
    temp = bpy.data.objects.new('lod.part', me)
    car.collection.objects.link(temp)
    if level is not None:
        for i, m in enumerate(me.materials):
            key = m.name.split('.', 1)[-1] if m is not None else ''
            if key in REMAP:
                me.materials[i] = car.mat[REMAP[key]]
        ratio = min(1.0, level.ratio * scale)
        if ratio < 1.0 and len(me.polygons) > 64:
            dec = temp.modifiers.new('decimate', 'DECIMATE')
            dec.decimate_type, dec.ratio = 'COLLAPSE', ratio
            with bpy.context.temp_override(object=temp, active_object=temp):
                bpy.ops.object.modifier_apply(modifier=dec.name)
    return temp


def _join(name: str, parts: list[bpy.types.Object]) -> bpy.types.Object:
    """``parts`` joined into one object named ``name``. A built object already holding the name, such as a door, is renamed
    ``<name>.built``, so the exported node has the name the manifest gives it."""
    first = parts[0]
    if len(parts) > 1:
        with bpy.context.temp_override(active_object=first, object=first, selected_objects=parts, selected_editable_objects=parts):
            bpy.ops.object.join()
    for clash in (bpy.data.objects.get(name), bpy.data.meshes.get(name)):
        if clash is not None and clash not in (first, first.data):
            clash.name = name + '.built'
    first.name = first.data.name = name
    return first


def triangles(ob: bpy.types.Object) -> int:
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def export(car: Build, path: str) -> dict[str, list[int]]:
    """Write the build to ``path`` as one glB: every group at every level, linked as ``MSFT_lod`` chains, with the vehicle's
    :func:`manifest` in the root node's ``extras``. Returns each node's triangle count, level by level."""
    spec = car.spec
    found = groups(car)
    root = bpy.data.objects.new(spec.prefix, None)
    car.collection.objects.link(root)
    empties = {}
    for g in found.values():
        if g.parent is not None and g.parent not in empties:
            pivot = bpy.data.objects.new(car.name(g.parent), None)
            car.collection.objects.link(pivot)
            pivot.parent = root
            pivot.matrix_world = g.pivot
            empties[g.parent] = pivot
    counts: dict[str, list[int]] = {}
    made = []
    for key, g in sorted(found.items()):
        kind_levels, _ = GROUP_LEVELS.get(g.kind, (None, None))
        levels: list[LevelOfDetail | None] = [None, *spec.levels]
        if kind_levels is not None:
            levels = levels[:kind_levels]
        counts[key] = []
        for k, level in enumerate(levels):
            if g.kind == 'top':             # made afresh at each level, its morph targets with it
                parts = [soft_top(car, k, 'lod.top')]
            else:
                made_parts = (_level_mesh(car, ob, g.pivot, level, GROUP_RATIO.get(g.kind, 1.0)) for ob in g.parts)
                parts = [t for t in made_parts if t is not None]
            if not parts:
                break
            node = _join(car.name(key) + ('' if k == 0 else '.L%d' % k), parts)
            node.parent = empties.get(g.parent, root)
            node.matrix_world = g.pivot
            counts[key].append(triangles(node))
            made.append(node)
    for ob in car.collection.objects:
        if ob not in made and ob is not root and ob not in empties.values():
            ob.hide_render = ob.hide_viewport = True
            ob.hide_set(True)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in [root, *empties.values(), *made]:
        ob.hide_set(False)
        ob.select_set(True)
    bpy.context.view_layer.objects.active = root
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_yup=True,
                              export_materials='EXPORT', export_extras=False)

    def coverage(name: str, levels: int) -> Sequence[float]:
        kind = name[len(spec.prefix) + 1:].split('.')[0]
        _, cutoff = GROUP_LEVELS.get(kind, (None, None))
        figures = list(spec.coverage[:levels])
        if cutoff is not None:
            figures.append(cutoff)
        elif len(figures) == levels:
            figures[-1] = 0.0
        return figures

    def change(document: dict) -> None:
        glb.link_levels(document, coverage)
        for node in document.get('nodes', []):
            if node.get('name') == spec.prefix:
                node.setdefault('extras', {})['vehicle'] = manifest(car, found)

    glb.rewrite(path, change)
    return counts


def _gl(v: Sequence[float]) -> list[float]:
    """A Blender position or direction in glTF's axes: +Y up, the nose toward +Z turned to -Z by the exporter's convention."""
    x, y, z = v
    return [round(x, 5), round(z, 5), round(-y, 5)]


def manifest(car: Build, found: dict[str, Group]) -> dict:
    """What a game needs to drive the car, in glTF's axes and in metres: the nodes that turn and the axes they turn about, the
    wheels' radius, the doors' opening angles, the driver's eye and the car's size."""
    spec = car.spec
    w = spec.wheels
    wheels = []
    for key, g in sorted(found.items()):
        if g.kind != 'wheel':
            continue
        wheels.append({'node': car.name(key), 'steer': car.name(g.parent) if g.parent else None,
                       'position': _gl(g.pivot.translation), 'radius': w.radius,
                       # rolling forward turns the wheel the negative way about its axle
                       'spin_axis': [1.0, 0.0, 0.0], 'forward_sign': -1, 'steer_axis': [0.0, 1.0, 0.0], 'steer_degrees': w.steer_degrees})
    doors = [{'node': car.name(key), 'hinge_axis': [0.0, 1.0, 0.0],
              'open_degrees': spec.doors.open_degrees * (-1 if key.endswith('left') else 1)}
             for key, g in sorted(found.items()) if g.kind == 'door']
    extra = {'top': _top(car)} if 'top' in found else {}
    return {
        **extra,
        'name': spec.name,
        'length': round(spec.body.length, 4),
        'wheelbase': round(w.rear_s - w.front_s, 4),
        'track': round(2 * w.track, 4),
        'wheels': wheels,
        'doors': doors,
        'steering': {'node': car.name('steering'), 'axis': [0.0, 1.0, 0.0], 'turns_lock_to_lock': 3.5},
        'driver_eye': _gl(driver_eye(car)),
        'lights': car.lights,
        'instruments': car.instruments,
        'paint': _paint(car),
        'levels': {'coverage': list(spec.coverage)},
    }



def _top(car: Build) -> dict:
    """How a game drives a soft top: its node, its fabric and the names of its morph targets in order. With the top ``t`` of
    the way up (0 stowed, 1 raised) the weights are ``1 - |2t - 1|`` and ``max(2t - 1, 0)``."""
    return {'node': car.name('top'), 'material': car.mat[car.spec.cabin.open_top.soft_top.material].name,
            'targets': list(POSES[1:]), 'rest': POSES[0]}


def _paint(car: Build) -> dict[str, str]:
    """The materials a game changes to recolour the car: ``body``, and ``roof`` where the roof is a colour of its own."""
    named = {'body': car.mat['paint'].name}
    if car.spec.cabin.open_top is None and car.spec.cabin.roof != 'paint':
        named['roof'] = car.mat[car.spec.cabin.roof].name
    return named


def show_level(car: Build, level: int) -> None:
    """Show each exported node at ``level``, or at its coarsest where its chain is shorter, and hide the rest, for a render of what
    that level looks like."""
    nodes = [ob for ob in car.collection.objects if ob.type == 'MESH' and not ob.name.startswith('lod.') and ob.parent is not None
             and ob.parent.type == 'EMPTY']
    chains: dict[str, list[bpy.types.Object]] = {}
    for ob in nodes:
        base, _, tail = ob.name.rpartition('.L')
        key = base if tail.isdigit() else ob.name
        chains.setdefault(key, []).append(ob)
    for chain in chains.values():
        chain.sort(key=lambda ob: int(ob.name.rpartition('.L')[2]) if ob.name.rpartition('.L')[2].isdigit() else 0)
        shown = chain[min(level, len(chain) - 1)]
        for ob in chain:
            ob.hide_render = ob is not shown
