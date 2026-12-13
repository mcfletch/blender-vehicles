"""Whether a driver can use the cabin, and whether it stays inside the car.

:func:`measure` runs in Blender and gives plain data; :func:`faults` judges it
and needs neither Blender nor the mesh. :mod:`vehicles.checks` runs both.
"""
from __future__ import annotations

import math

from vehicles.driver import LEG_SPREAD, THIGH_RADIUS, figure, segment_distance
from vehicles.profile import at

__all__ = ['faults', 'measure']

#: How far a part may stand outside the glass before it shows, metres.
THROUGH = 0.004
#: How far below the belt the look for parts standing through the glass reaches: the dash's cap lies about there.
UNDER_BELT = 0.02
#: How far the column's end may be from the wheel it turns, metres.
COLUMN_GAP = 0.005
#: How far a pedal's pad may be from the driver's foot, seen from the side, and to the side of the driver, metres.
PEDAL_REACH, PEDAL_SPREAD = 0.11, 0.2
#: The look ahead the driver has to the road: degrees either side and above and below the level.
LOOK_ACROSS, LOOK_UP = 12.0, (-1.0, 2.0)


def faults(found: dict) -> list[tuple[str, bool, str, str]]:
    """``(check, holds, measured, fix)`` for each thing :func:`measure` found."""
    blocked, solid = found['blocked'], found['solid_glass']
    through, trim = found['through_glass'], found['through_door']
    gap, legs = found['column_gap'], found['wheel_legs']
    holes = found.get('cowl_holes', {})
    astray = found['pedals_astray']
    return [
        ('the driver sees the road', not blocked and not solid,
         'in the way %s; glass that mirrors %s' % (blocked[:5], solid),
         'vehicles.scene: a pane is thin walled; otherwise move what is in the way of the eye (Interior.eye)'),
        ('nothing of the body crosses a wheel opening', not found.get('across_wheels'), 'at %s' % found.get('across_wheels'),
         'vehicles.profile.arch_opening'),
        ('the body is closed ahead of the windshield', not holes, 'seen down through it: %s' % holes,
         'vehicles.interior.hollow, and Body.crown up to the windshield\'s foot'),
        ('nothing inside stands through the glass', not through, '%d points of %s' % (sum(through.values()), sorted(through)),
         'vehicles.interior: keep the part inside the greenhouse'),
        ('nothing inside stands through a door', not trim, '%d points of %s' % (sum(trim.values()), sorted(trim)),
         'vehicles.interior._door_card'),
        ('the wheel is clear of the driver\'s legs', legs >= 0.0, 'the rim is %.3f m clear of a thigh' % legs,
         'vehicles.interior.steering_axis, or Interior.wheel_z higher or wheel_radius smaller'),
        ('the column reaches the wheel', gap <= COLUMN_GAP, '%.3f m short' % gap, 'vehicles.interior._steering'),
        ('the pedals are at the driver\'s feet', not astray, str(astray), 'vehicles.interior._pedals'),
    ]


def measure(car, graph) -> dict:
    """The built car's cabin, as JSON-ready data."""
    import bpy
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    from vehicles.cabin import solid
    from vehicles.greenhouse import Greenhouse
    from vehicles.interior import driver_eye

    spec, inside = car.spec, car.spec.interior

    def soup(ob) -> tuple[list, list]:
        evaluated = ob.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        points = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        made = [tuple(f.vertices) for f in mesh.polygons]
        evaluated.to_mesh_clear()
        return points, made

    def tail(ob) -> str:
        return ob.name.split('.', 1)[1]

    parts = {tail(ob): ob for ob in car.visible() if ob.type in {'MESH', 'CURVE'}}
    meshes = {name: soup(ob) for name, ob in parts.items()}
    trees = {name: BVHTree.FromPolygons(*mesh) for name, mesh in meshes.items() if mesh[1]}

    # -- the look ahead -----------------------------------------------------------------
    eye = driver_eye(car)
    glazing = {name for name in parts if name.startswith(('glass', 'wiper'))}       # a parked wiper is looked past
    blocked: dict[str, int] = {}
    for across in np.linspace(-LOOK_ACROSS, LOOK_ACROSS, 13):
        for up in np.linspace(*LOOK_UP, 5):
            a, u = math.radians(across), math.radians(up)
            look = Vector((math.sin(a) * math.cos(u), math.cos(a) * math.cos(u), math.sin(u)))
            for name, tree in trees.items():
                if name not in glazing and tree.ray_cast(eye, look)[0] is not None:
                    blocked[name] = blocked.get(name, 0) + 1
    solid_glass = []
    for material in bpy.data.materials:
        shader = next((n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if material.node_tree else None
        if (shader is not None and material.users and shader.inputs['Transmission Weight'].default_value > 0
                and not shader.inputs['Thin Wall'].default_value):
            solid_glass.append(material.name)

    # -- the body ahead of the windshield, looked down into -------------------------------
    holes: dict[str, int] = {}
    foot = spec.cabin.windshield[0][0]
    across = 0.5 * min(v for _s, v in spec.cabin.belt_half_width)
    for s in np.linspace(foot - 0.2, foot - 0.05, 4):
        for x in np.linspace(-across, across, 9):
            hits = [(tree.ray_cast(Vector((x, car.y(s), 3.0)), Vector((0.0, 0.0, -1.0))), name) for name, tree in trees.items()]
            top = max(((hit[0].z, name) for hit, name in hits if hit[0] is not None), default=None)
            seen = 'nothing' if top is None else top[1] if parts[top[1]].get('group') == 'interior' else None
            if seen is not None:
                holes[seen] = holes.get(seen, 0) + 1

    # -- the wheel openings, looked into from each side ----------------------------------
    crossed: list[tuple[str, float]] = []
    body_tree = trees['tub']
    for end, s, arch_line in (('front', spec.wheels.front_s, spec.wheels.front_arch),
                              ('rear', spec.wheels.rear_s, spec.wheels.rear_arch)):
        crown = max(z for _s, z in arch_line)
        for z in np.arange(at(spec.body.bottom, s) - 0.02, crown - 0.06, 0.02):
            for side in (-1.0, 1.0):
                hit = None if body_tree is None else body_tree.ray_cast(Vector((3.0 * side, car.y(s), float(z))),
                                                                        Vector((-side, 0.0, 0.0)))[0]
                if hit is not None and abs(hit.x) > spec.wheels.track - 0.05:
                    crossed.append((end, round(float(z), 2)))

    # -- through the glass --------------------------------------------------------------
    whole = solid(car, Greenhouse(spec.cabin), 'fit.greenhouse', inside.floor_z, car.mat['glass'])
    house = BVHTree.FromPolygons([v.co.copy() for v in whole.data.vertices], [tuple(f.vertices) for f in whole.data.polygons])
    bpy.data.objects.remove(whole, do_unlink=True)
    # a point in the middle of the cabin, from which anything inside is reached without crossing a face of the greenhouse
    middle = Vector((0.0, car.y(0.5 * (inside.dash_s + inside.seats[0])), eye.z - 0.05))
    through: dict[str, int] = {}
    for name, ob in parts.items():
        if ob.get('group') not in ('interior', 'steering') or name == 'coaming':     # an open car's padded edge lies on its body
            continue
        out = 0
        for point in meshes[name][0]:
            # behind the back window's foot the greenhouse has ended, and a van's cabin carries on inside its body
            if point.z > spec.cabin.foot_z - UNDER_BELT and spec.nose_y - point.y < spec.cabin.back_corner:
                way = point - middle
                out += house.ray_cast(middle, way.normalized(), max(way.length - THROUGH, 0.0))[0] is not None
        if out:
            through[name] = out

    # -- through a door's skin ----------------------------------------------------------
    trim: dict[str, int] = {}
    for name, (points, _faces) in meshes.items():
        if not name.startswith('doorcard.'):
            continue
        key = name.split('.')[1]
        skins = [trees[skin] for skin in ('door.' + key, 'door.%s.panel' % key) if skin in trees]
        side = -1.0 if key.endswith('left') else 1.0
        out = 0
        for point in points:
            hits = [t.ray_cast(Vector((2.0 * side, point.y, point.z)), Vector((-side, 0.0, 0.0)))[0] for t in skins]
            reach = max((side * h.x for h in hits if h is not None), default=None)
            out += reach is not None and side * point.x > reach - 0.001
        if out:
            trim[name] = out

    # -- the driver ---------------------------------------------------------------------
    body = figure(inside)

    legs = 1.0
    for x in (inside.driver_x - LEG_SPREAD, inside.driver_x + LEG_SPREAD):
        hip, knee = ((x, car.y(joint[1]), joint[2]) for joint in (body.hip, body.knee))
        for point in meshes['steering.rim'][0]:
            legs = min(legs, segment_distance(point, hip, knee) - THIGH_RADIUS)
    wheel = [name for name in trees if name.startswith('steering.') and name != 'steering.rim']
    column = [name for name in trees if name.split('.')[0] == 'column' and 'quadrant' not in name]
    gap = 1.0
    for fixed in column:
        for turning in wheel:
            if trees[fixed].overlap(trees[turning]):
                gap = 0.0
            for points, tree in ((meshes[fixed][0], trees[turning]), (meshes[turning][0], trees[fixed])):
                gap = min([gap, *(tree.find_nearest(p)[3] for p in points)])
    astray = []
    for name, (points, _faces) in meshes.items():
        if not name.startswith('pedal.') or name.endswith('.arm'):
            continue
        middle = sum(points, Vector()) / len(points)
        reach = segment_distance((spec.nose_y - middle.y, middle.z), body.heel[1:], body.toe[1:])
        across = abs(middle.x - inside.driver_x)
        if reach > PEDAL_REACH or across > PEDAL_SPREAD:
            astray.append((name, round(reach, 2), round(float(across), 2)))
    return {'across_wheels': crossed[:6], 'cowl_holes': holes, 'blocked': sorted(blocked.items()), 'solid_glass': sorted(solid_glass),
            'through_glass': through,
            'through_door': trim,
            'column_gap': float(gap), 'wheel_legs': float(legs), 'pedals_astray': astray}
