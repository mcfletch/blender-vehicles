"""The cabin's inside: hollowed out of the body and fitted out.

Every part carries the custom property ``group``, which says which articulated
node it is exported under (:mod:`vehicles.lod`): ``'interior'`` for what is
fixed to the body, ``'steering'`` for the wheel that turns, ``'door.left'`` and
``'door.right'`` for what swings with each door. The gauges' faces glow at the
finest level; :data:`vehicles.lod.REMAP` gives them a plain face below it.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

from vehicles.bay import roof_at
from vehicles.cabin import solid
from vehicles.dials import KINDS, atlas
from vehicles.doors import Door, leaves
from vehicles.driver import figure, wheel_hub
from vehicles.greenhouse import Greenhouse
from vehicles.headroom import HEADREST_UP, SEAT_BACK, headrest_shift
from vehicles.openings import cabin_plan, floor_height, wheel_box
from vehicles.panels import lined
from vehicles.parts import lathe, rotation_to, tube
from vehicles.profile import along, at, inset_polygon, smooth
from vehicles.scene import Build
from vehicles.solids import apply_boolean, box, cut, loft, mesh_object, plan_prism, side_prism
from vehicles.upholstery import padding
from vehicles.visors import DEPTH, THICK, stowed

__all__ = ['driver_eye', 'furnish', 'hollow', 'steering_axis']

INTERIOR = 'interior'
#: How far under the cabin's top the footwell of a cabin starting at the windshield's foot is cut, in metres.
UNDER_CORNERS = 0.03


def _tag(objects: Sequence[bpy.types.Object] | bpy.types.Object, group: str = INTERIOR):
    for ob in (objects if isinstance(objects, (list, tuple)) else [objects]):
        ob['group'] = group
    return objects


def hollow(car: Build, body: bpy.types.Object) -> bpy.types.Object:
    """Cut the cabin out of the body down to the floor and up to just under the belt: above it the greenhouse has already opened
    the body, and a cut any higher would take the shoulder of the rear quarters, which is no wider than the cabin."""
    inside = car.spec.interior
    s0, s1 = inside.span
    floor, top = inside.floor_z, inside.cut_top
    foot = car.spec.cabin.windshield[0][0]
    plan = cabin_plan(car.spec)
    corner = max(s for _x, s in plan[:-2])
    # The footwell stays under the body's top: the hood ahead of the windshield, or, in a cabin that starts behind the glass's
    # foot, what stands ahead of the glass's corners.
    beside = s0 >= foot
    under = [min(at(car.spec.body.crown, s), at(car.spec.body.fender, s))
             for s in np.linspace(s0, max(corner, s0) if beside else foot, 8)]
    low = min([top - UNDER_CORNERS if beside else top, *(z - 0.04 for z in under)])
    if low < top:
        # two rooms: the footwell under the hood, reaching back into the cabin, whose room, as high as cut_top, begins at the
        # foot of the glass right across the car
        back = corner + 0.1
        footwell = box(car, 'cut.footwell', (0.0, (car.y(s0) + car.y(back)) / 2, 0.5 * (floor + low)),
                       (2 * inside.half_width, back - s0, low - floor), car.mat['interior'], bevel=0.06, hidden=True)
        cut(car, body, footwell)
        room = plan_prism(car, 'cut.cabin', plan, floor, top, car.mat['interior'], bevel=0.06)
    else:
        room = box(car, 'cut.cabin', (0.0, (car.y(s0) + car.y(s1)) / 2, 0.5 * (floor + top)),
                   (2 * inside.half_width, s1 - s0, top - floor), car.mat['interior'], bevel=0.06, hidden=True)
    cut(car, body, room)
    return room


def steering_axis(car: Build) -> tuple[Vector, Vector]:
    """The steering wheel's hub (:func:`vehicles.driver.wheel_hub`) and the column's direction, from the hub forward and down
    into the dash."""
    a = math.radians(90.0 - car.spec.interior.wheel_tilt)
    x, s, z = wheel_hub(car.spec.interior)
    return Vector((x, car.y(s), z)), Vector((0.0, math.cos(a), -math.sin(a)))


def driver_eye(car: Build) -> Vector:
    """Where the driver's eyes are, in Blender's axes (:meth:`vehicles.spec.Interior.eye`)."""
    x, s, z = car.spec.interior.eye()
    return Vector((x, car.y(s), z))


def furnish(car: Build) -> None:
    """The whole interior: floor, firewall, seats, dash and instruments, the steering wheel and its column and stalks, the pedals,
    the shifter, the door cards, the headliner, visors, dome lamp and parcel shelf."""
    _floor(car)
    _seats(car)
    _dash(car)
    _steering(car)
    _pedals(car)
    if car.spec.interior.shifter == 'floor':
        _console(car)
    _door_cards(car)
    _roof_lining(car)


def _floor(car: Build) -> None:
    """The floor pan, carpeted: flat each side of a transmission tunnel that is tallest at the firewall, and rising at the front
    as the toe board to meet the firewall under the dash, and over the wheels where the interior asks for wheel boxes. A car
    with a load bay has this floor as far back as its bulkhead."""
    spec, inside = car.spec, car.spec.interior
    s0, s1 = inside.span
    if spec.bay is not None:
        s1 = spec.bay.bulkhead_s
    w, f = inside.half_width - 0.005, inside.floor_z + 0.012
    along_car = np.linspace(s0, s1, 48 if inside.wheel_boxes else 24)
    boxes = sorted({box[1] for box in (wheel_box(spec, float(s)) for s in along_car) if box is not None}) if inside.wheel_boxes else []
    rows = []
    for s in along_car:
        toe = _toe_rise(s0, s)
        h = 0.06 + 0.10 * smooth((s0 + 1.2 - s) / 1.2)
        tw = 0.13 + 0.05 * smooth((s0 + 1.2 - s) / 1.2)
        section = [(-w, f + toe), (-tw - 0.06, f + toe), (-tw, f + max(toe, h * 0.9)), (-tw * 0.6, f + max(toe, h)),
                   (tw * 0.6, f + max(toe, h)), (tw, f + max(toe, h * 0.9)), (tw + 0.06, f + toe), (w, f + toe)]
        for edge in boxes:          # a wall a hand's width in from the box's top
            for x, z in ((edge - 0.04, f + toe), (edge + 0.005, f + toe)):
                section = sorted([*section, (x, z), (-x, z)])
        section = [(x, max(z, floor_height(spec, x, float(s), f))) for x, z in section]
        rows.append([(x, car.y(s), z) for x, z in section])
    n = len(rows[0])
    verts = [v for row in rows for v in row]
    faces = [[k * n + j, (k + 1) * n + j, (k + 1) * n + j + 1, k * n + j + 1] for k in range(len(rows) - 1) for j in range(n - 1)]
    pan = mesh_object(car, car.name('floor'), verts, faces, car.mat['carpet'])
    for p in pan.data.polygons:
        p.use_smooth = True
    sol = pan.modifiers.new('thick', 'SOLIDIFY')
    sol.thickness = 0.02
    _tag(pan)
    # the firewall under the dash, and the kick panels each side
    _tag(box(car, car.name('firewall'), (0.0, car.y(s0 + 0.02), f + 0.32), (2 * w, 0.03, 0.40), car.mat['dark'], bevel=0.0))


def _toe_rise(s0: float, s: float) -> float:
    """How far above the floor the toe board stands at ``s``, in a cabin that starts at ``s0``."""
    return 0.26 * smooth((s0 + 0.30 - s) / 0.30)


def _pad(car: Build, name: str, centre: Sequence[float], size: Sequence[float], upright: bool = False, tilt: float = 0.0,
         bolster: float = 0.0, channels: int = 0, taper: float = 0.0) -> bpy.types.Object:
    """A leather pad of ``size``, (width, length, thickness), one surface shaped by :func:`~vehicles.upholstery.padding`: lying
    flat, or ``upright`` with its face forward and leaning rearward by ``tilt`` degrees."""
    rings = padding(*size, bolster=bolster, channels=channels, taper=taper)
    local = [[(x, z, v) if upright else (x, v, z) for x, v, z in ring] for ring in rings.tolist()]
    pad = loft(car, name, local, car.mat['seat'])
    for face in pad.data.polygons:
        face.use_smooth = True
    pad.location = centre
    pad.rotation_euler = (math.radians(tilt), 0, 0)
    return pad


def _seat_base(car: Build, label: str, at_: tuple[float, float], width: float, depth: float, top: float) -> bpy.types.Object:
    """The frame a seat cushion sits on: up to 10 cm tall under ``top``, standing on the floor where that is less."""
    height = min(0.10, max(top - car.spec.interior.floor_z - 0.01, 0.02))
    return box(car, car.name('seat', label, 'base'), (*at_, top - 0.5 * height), (width, depth, height), car.mat['dark'], bevel=0.01)


def _on_back(car: Build, x: float, s: float, foot: float, up: float) -> tuple[float, float, float]:
    """The point ``up`` metres along a seat back standing on its foot at ``(x, s, foot)`` and leaning by ``Interior.recline``."""
    lean = math.radians(car.spec.interior.recline)
    return x, car.y(s) - up * math.sin(lean), foot + up * math.cos(lean)


def _headrest(car: Build, label: str, x: float, s: float, foot: float, back: float) -> list[bpy.types.Object]:
    """A headrest on two posts above a back ``back`` metres tall, on the back's own line."""
    recline = car.spec.interior.recline
    shift = headrest_shift(car.spec.interior)

    def ahead(dx: float, up: float) -> tuple[float, float, float]:
        px, py, pz = _on_back(car, x + dx, s, foot, up)
        return px, py + shift, pz

    pad = _pad(car, car.name('seat', label, 'headrest'), ahead(0.0, back + HEADREST_UP), (0.28, 0.17, 0.09),
               upright=True, tilt=recline, bolster=0.012)
    posts = [tube(car, car.name('seat', label, 'headrest', 'post%+d' % side),
                  [_on_back(car, x + side * 0.07, s, foot, back - 0.04), ahead(side * 0.07, back + 0.06)],
                  0.008, car.mat['steel'], profile=True) for side in (-1, 1)]
    return [pad, *posts]


def _seats(car: Build) -> None:
    """The front seat, a bench or two buckets, and the rear bench, each a cushion and a reclined back on a dark base, with a
    headrest for the driver and the front passenger."""
    inside = car.spec.interior
    width = 2 * inside.half_width - 0.1
    for row, s in enumerate(inside.seats):
        y = car.y(s)
        back_h = inside.back_height if row == 0 else 0.55
        z = inside.floor_z + inside.seat_height - (inside.rear_drop if row else 0.0)
        if row == 0 and inside.seat_style == 'bucket':
            for x in (inside.driver_x, -inside.driver_x):
                label = 'front.%s' % ('left' if x < 0 else 'right')
                wide = inside.bucket_width
                _tag(_pad(car, car.name('seat', label, 'cushion'), (x, y, z), (wide + 0.04, 0.50, 0.14), bolster=0.05, channels=5))
                _tag(_pad(car, car.name('seat', label, 'back'), _on_back(car, x, s + SEAT_BACK, z + 0.06, 0.5 * back_h),
                          (wide + 0.02, back_h, 0.12), upright=True, tilt=inside.recline, bolster=0.05, channels=5, taper=0.18))
                _tag(_seat_base(car, label, (x, y + 0.02), wide - 0.08, 0.42, z - 0.07))
                if inside.headrests:
                    _tag(_headrest(car, label, x, s + SEAT_BACK, z + 0.06, back_h))
            continue
        label = 'front' if row == 0 else 'rear'
        _tag(_pad(car, car.name('seat', label, 'cushion'), (0.0, y, z), (width, 0.5, 0.16), bolster=0.02, channels=11))
        _tag(_pad(car, car.name('seat', label, 'back'), _on_back(car, 0.0, s + 0.24, z, 0.5 * back_h), (width, back_h, 0.13),
                  upright=True, tilt=inside.recline, bolster=0.02, channels=11, taper=0.04))
        _tag(_seat_base(car, label, (0.0, y + 0.02), width - 0.06, 0.44, z - 0.08))
        if row == 0 and inside.headrests:
            for x in (inside.driver_x, -inside.driver_x):
                _tag(_headrest(car, 'front.%s' % ('left' if x < 0 else 'right'), x, s + 0.24, z, back_h))
        if row > 0:
            for side in (-1, 1):
                _tag(box(car, car.name('armrest', 'rear%+d' % side), (side * (inside.half_width - 0.05), y - 0.05, z + 0.17),
                         (0.08, 0.40, 0.08), car.mat['seat'], bevel=0.03, subdivide=1))


def _dash(car: Build) -> None:
    """The dash: a painted panel across the car under a padded top, the instruments in a hooded cluster before the driver, and the
    glovebox, radio, clock and knobs across its face."""
    spec, inside = car.spec, car.spec.interior
    w = inside.half_width - 0.01
    ds, dz = inside.dash_s, inside.dash_z
    cowl_s, cowl_z = spec.cabin.windshield[0]
    # the panel's side profile, (s, z): from under the windshield's foot back over the lip and down its face to the knee roll
    low = max(dz - 0.22, inside.floor_z + 0.385)       # a low car's dash is shallower, to leave the feet their room
    profile = [(cowl_s + 0.02, cowl_z - 0.015), (ds + 0.03, dz + 0.07), (ds + 0.06, dz + 0.05), (ds + 0.06, dz + 0.0),
               (ds + 0.04, max(dz - 0.16, low + 0.03)), (ds - 0.02, low), (cowl_s - 0.25, low)]
    screens = inside.dash_style == 'screens'
    panel = side_prism(car, car.name('dash'), profile, -w, w, car.mat[inside.dash])
    panel.hide_viewport = panel.hide_render = False
    # the profile's front is the windshield's foot on the centre line; a wrapped windshield's foot runs back at its sides, so the
    # panel is kept inside the greenhouse, or it stands out through the cowl ahead of the glass
    within = solid(car, Greenhouse(spec.cabin), 'cut.dash', profile[-1][1] - 0.1, car.mat[inside.dash])
    apply_boolean(car, panel, within, 'INTERSECT')
    bpy.data.objects.remove(within, do_unlink=True)
    b = panel.modifiers.new('bevel', 'BEVEL')
    b.width, b.segments = 0.012, 3
    _tag(panel)
    _dash_cap(car, w)
    face_s = ds + 0.062                       # the dash's face, which the fittings stand on
    facing = (0.0, -1.0, 0.18)
    rot = rotation_to(facing)
    out = Vector(facing).normalized()
    if screens:
        _screens(car, face_s, rot)
        return
    # the cluster: a hood over the dials before the driver
    x0 = inside.driver_x
    span = max(abs(dx) + r for dx, r, _kind in inside.gauges) + 0.03
    hood = [(x0 + span * math.cos(a), car.y(face_s + 0.03), dz + 0.035 + 0.035 * math.sin(a)) for a in np.linspace(0, math.pi, 13)]
    _tag(tube(car, car.name('cluster', 'hood'), hood, 0.012, car.mat['interior']))
    _tag(box(car, car.name('cluster', 'panel'), (x0, car.y(face_s + 0.005), dz - 0.04), (2 * span, 0.012, 0.16), car.mat['dial'],
             bevel=0.008))
    rects = _instruments(car, [kind for _dx, _r, kind in inside.gauges])
    for k, ((dx, r, kind), rect) in enumerate(zip(inside.gauges, rects)):
        # the face leans up to the driver's eye, so its centre stands far enough out for its top to clear the panel
        centre = Vector((x0 + dx, car.y(face_s + 0.014 + 0.2 * r), dz - 0.035))
        _dial(car, car.name('gauge%d' % k), centre, r, rot, kind, rect)
    # the passenger side: the glovebox door and the clock, the radio in the middle, knobs along the lower edge
    far = -math.copysign(1.0, x0)
    glove_x = far * max(abs(x0) + 0.04, 0.42)
    _tag(box(car, car.name('glovebox'), (glove_x, car.y(face_s + 0.004), dz - 0.06), (0.28, 0.012, 0.13), car.mat[inside.dash],
             bevel=0.006))
    _tag(lathe(car, car.name('glovebox', 'button'), [(0.0, 0.012), (0.01, 0.011), (0.012, 0.0)], car.mat['chrome'], 16,
               location=(glove_x, car.y(face_s + 0.01), dz + 0.0), rotation=rot))
    _gauge(car, car.name('clock'), Vector((far * 0.205, car.y(face_s + 0.012), dz - 0.055)), 0.042, rot, out, ticks=12)
    _tag(box(car, car.name('radio'), (0.0, car.y(face_s + 0.01), dz - 0.07), (0.26, 0.02, 0.07), car.mat[spec.bright], bevel=0.006))
    _tag(box(car, car.name('radio', 'dial'), (0.0, car.y(face_s + 0.021), dz - 0.07), (0.14, 0.004, 0.03), car.mat['gauge'], bevel=0.0))
    for k, x in enumerate((-0.1, 0.1)):
        _tag(_knob(car, car.name('radio', 'knob%d' % k), (x, car.y(face_s + 0.02), dz - 0.07), rot, 0.016))
    for k, x in enumerate(np.linspace(x0 - 0.18, x0 + 0.24, 5)):
        if abs(x) > 0.15:
            _tag(_knob(car, car.name('knob%d' % k), (float(x), car.y(face_s + 0.01), dz - 0.15), rot, 0.013))
    # the heater controls: a chrome plate with three levers, under the radio
    _tag(box(car, car.name('heater'), (0.0, car.y(face_s), dz - 0.16), (0.2, 0.01, 0.04), car.mat[spec.bright], bevel=0.004))
    for k, x in enumerate((-0.06, 0.0, 0.06)):
        _tag(tube(car, car.name('heater', 'lever%d' % k), [(x, car.y(face_s + 0.005), dz - 0.16), (x, car.y(face_s + 0.035), dz - 0.15)],
                  0.004, car.mat['ivory']))


def _screens(car: Build, face_s: float, rot) -> None:
    """A flat screen behind the wheel showing the dials a game drives, a second one standing in the middle of the dash, and a
    vent slot across the passenger's side."""
    inside = car.spec.interior
    x0, dz, w = inside.driver_x, inside.dash_z, inside.half_width - 0.01
    span = max(abs(dx) + r for dx, r, _kind in inside.gauges) + 0.02
    _tag(box(car, car.name('cluster', 'panel'), (x0, car.y(face_s + 0.005), dz - 0.035), (2 * span, 0.012, 0.15), car.mat['dial'],
             bevel=0.005))
    rects = _instruments(car, [kind for _dx, _r, kind in inside.gauges])
    for k, ((dx, r, kind), rect) in enumerate(zip(inside.gauges, rects)):
        _dial(car, car.name('gauge%d' % k), Vector((x0 + dx, car.y(face_s + 0.014 + 0.2 * r), dz - 0.035)), r, rot, kind, rect,
              bezel=False)
    middle = car.y(face_s + 0.035)
    _tag(box(car, car.name('screen'), (0.0, middle, dz - 0.04), (0.32, 0.018, 0.18), car.mat['dial'], bevel=0.006))
    _tag(box(car, car.name('screen', 'map'), (0.015, middle - 0.01, dz - 0.04), (0.26, 0.003, 0.155), car.mat['screen'], bevel=0.0))
    for k in range(4):
        _tag(box(car, car.name('screen', 'key%d' % k), (-0.14, middle - 0.01, dz + 0.015 - 0.037 * k), (0.022, 0.003, 0.022),
                 car.mat['screen'], bevel=0.0))
    far = -math.copysign(1.0, x0)
    start, end = 0.19, w - 0.06
    _tag(box(car, car.name('vent', 'slot'), (far * 0.5 * (start + end), car.y(face_s + 0.003), dz - 0.035),
             (end - start, 0.01, 0.026), car.mat['dark'], bevel=0.004))
    _tag(box(car, car.name('vent', 'blade'), (far * 0.5 * (start + end), car.y(face_s + 0.01), dz - 0.035),
             (end - start, 0.006, 0.006), car.mat['steel'], bevel=0.0))


def _dash_cap(car: Build, w: float) -> None:
    """The padded roll along the dash's top edge, its ends following a wrapped windshield's foot back and stopping inside the
    walls."""
    inside = car.spec.interior
    glass = Greenhouse(car.spec.cabin)
    s, z, radius, clear = inside.dash_s + 0.045, inside.dash_z + 0.06, 0.035, 0.015

    def behind(x: float) -> float:
        """Where the roll lies at ``x``: its own place, or as far back as the glass pushes it."""
        return max(s, glass.glass_s(x, z) + radius + clear, glass.glass_s(x, z + radius) + clear)

    edge = w - 0.02
    for _ in range(3):              # the walls are read where the end comes to lie
        edge = min(edge, glass.x(behind(edge), max(z, car.spec.cabin.foot_z)) - radius - clear)
    _tag(tube(car, car.name('dash', 'pad'), [(x, car.y(behind(x)), z) for x in np.linspace(-edge, edge, 17)], radius,
              car.mat['interior']))


def _instruments(car: Build, kinds: Sequence[str]) -> list[tuple[int, int, int, int]]:
    """The atlas of the dials' faces, packed as the image ``instruments``, and the one material that shows it. Returns each dial's
    rectangle in the atlas."""
    pixels, rects = atlas(kinds, car.spec.interior.gauge_colour[:3])
    height, width = pixels.shape[:2]
    old = bpy.data.images.get('instruments')
    if old is not None:
        bpy.data.images.remove(old)
    image = bpy.data.images.new('instruments', width, height, alpha=True)
    image.pixels.foreach_set(pixels[::-1].ravel())
    image.pack()
    material = bpy.data.materials.new(car.name('instruments'))
    material.use_nodes = True
    nodes = material.node_tree.nodes
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    picture = nodes.new('ShaderNodeTexImage')
    picture.image = image
    for socket in ('Base Color', 'Emission Color'):
        material.node_tree.links.new(picture.outputs['Color'], shader.inputs[socket])
    shader.inputs['Roughness'].default_value = 0.3
    shader.inputs['Emission Strength'].default_value = 1.5
    car.mat['instruments'] = material
    car.instruments = {'material': material.name, 'texture': image.name, 'size': [width, height], 'dials': []}
    return rects


def _dial(car: Build, name: str, centre: Vector, r: float, rot, kind: str, rect: tuple[int, int, int, int],
          bezel: bool = True) -> None:
    """An instrument a game drives: a chrome bezel where it has one, a face showing its square of the atlas, and a needle on a
    node of its own, resting at the low end of the dial's range."""
    dial = KINDS[kind]
    if bezel:
        _tag(lathe(car, name + '.bezel', [(r * 0.95, 0.002), (r * 1.05, 0.008), (r * 1.15, 0.006), (r * 1.18, -0.004)],
               car.mat['chrome'], 40,
               location=tuple(centre), rotation=rot))
    round_ = [(math.cos(a), math.sin(a)) for a in np.linspace(0.0, 2 * math.pi, 40, endpoint=False)]
    face = mesh_object(car, name + '.face', [(r * c, r * s, 0.0) for c, s in round_], [list(range(len(round_)))], car.mat['instruments'])
    face.location, face.rotation_euler = centre, rot
    x, y, w, h = rect
    width, height = car.instruments['size']
    uv = face.data.uv_layers.new(name='UVMap')
    for loop in face.data.loops:
        c, s = round_[loop.vertex_index]
        uv.data[loop.index].uv = ((x + w * (0.5 + 0.49 * c)) / width, 1.0 - (y + h * (0.5 - 0.49 * s)) / height)
    _tag(face)
    pivot = Matrix.Translation(centre) @ rot.to_matrix().to_4x4()
    a = math.radians(dial.start)
    tip = pivot @ Vector((0.8 * r * math.cos(a), 0.8 * r * math.sin(a), 0.004))
    hub = pivot @ Vector((0.0, 0.0, 0.004))
    key = 'needle.' + kind
    car.pivots[key] = pivot
    _tag(tube(car, name + '.needle', [tuple(hub), tuple(tip)], 0.0025, car.mat['needle']), key)
    car.instruments['dials'].append({'kind': kind, 'rect': list(rect), 'needle': car.name(key), 'axis': [0.0, 1.0, 0.0],
                                     'sweep_degrees': -dial.sweep, 'range': [dial.low, dial.high], 'unit': dial.unit})


def _knob(car: Build, name: str, at: Sequence[float], rot, radius: float) -> bpy.types.Object:
    return lathe(car, name, [(0.0, 0.03), (radius * 0.9, 0.03), (radius, 0.022), (radius, 0.005), (radius * 0.5, 0.0)], car.mat['ivory'],
                 16, location=at, rotation=rot)


def _gauge(car: Build, name: str, centre: Vector, r: float, rot, out: Vector, ticks: int = 9) -> None:
    """A round instrument: a chrome bezel, a glowing face, dark tick marks and a glowing needle."""
    _tag(lathe(car, name + '.bezel', [(r * 0.95, 0.002), (r * 1.05, 0.008), (r * 1.15, 0.006), (r * 1.18, -0.004)], car.mat['chrome'], 40,
               location=tuple(centre), rotation=rot))
    _tag(lathe(car, name + '.face', [(0.0, 0.0), (r, 0.0)], car.mat['gauge'], 40, location=tuple(centre), rotation=rot))
    m = Matrix.Translation(centre) @ rot.to_matrix().to_4x4()
    tick_faces = []
    verts = []
    for k in range(ticks):
        a = math.radians(225 - 270 * k / max(ticks - 1, 1)) if ticks < 12 else 2 * math.pi * k / ticks
        c, s = math.cos(a), math.sin(a)
        nx, ny = -s, c
        for rr, ww in ((0.72 * r, 0.004), (0.92 * r, 0.004)):
            verts += [m @ Vector((rr * c + ww * nx, rr * s + ww * ny, 0.001)), m @ Vector((rr * c - ww * nx, rr * s - ww * ny, 0.001))]
        b0 = 4 * k
        tick_faces.append([b0, b0 + 1, b0 + 3, b0 + 2])
    _tag(mesh_object(car, name + '.ticks', verts, tick_faces, car.mat['dial']))
    a = math.radians(150)
    tip = m @ Vector((0.8 * r * math.cos(a), 0.8 * r * math.sin(a), 0.003))
    hub = m @ Vector((0, 0, 0.003))
    _tag(tube(car, name + '.needle', [tuple(hub), tuple(tip)], 0.0025, car.mat['needle']))


def _rim(car: Build, hub: Vector, rot: Euler, R: float, section: float, material: bpy.types.Material) -> None:
    ring = [(R + section * math.cos(a), section * math.sin(a)) for a in np.linspace(-math.pi / 2, 3 * math.pi / 2, 13)]
    _tag(lathe(car, car.name('steering', 'rim'), ring, material, 64, location=tuple(hub), rotation=rot), 'steering')


def _blade(car: Build, name: str, m: Matrix, angle: float, R: float, widths: tuple[float, float], thick: float,
           material: bpy.types.Material) -> None:
    """A flat spoke from the hub to the rim at ``angle`` on the wheel's face, ``widths`` across at its root and its tip, dished
    from the hub's height down to the rim."""
    along, across = Vector((math.cos(angle), math.sin(angle), 0.0)), Vector((-math.sin(angle), math.cos(angle), 0.0))
    rings = []
    for f, width in zip((0.1, 0.55, 0.98), (widths[0], 0.5 * sum(widths), widths[1])):
        middle = along * (f * R) + Vector((0.0, 0.0, 0.035 * (1.0 - f)))
        rings.append([m @ (middle + across * (0.5 * width * side) + Vector((0.0, 0.0, up)))
                      for side, up in ((-1, 0.0), (1, 0.0), (1, thick), (-1, thick))])
    _tag(loft(car, name, rings, material), 'steering')


def _wheel_classic(car: Build, hub: Vector, rot: Euler, m: Matrix, R: float) -> None:
    """A thin ivory rim, three wire spokes, a chrome horn ring and a domed chrome hub: to 1966."""
    _rim(car, hub, rot, R, 0.012, car.mat['ivory'])
    ring = [(0.62 * R + 0.005 * math.cos(a), 0.03 + 0.005 * math.sin(a)) for a in np.linspace(-math.pi / 2, 3 * math.pi / 2, 9)]
    _tag(lathe(car, car.name('steering', 'horn'), ring, car.mat['chrome'], 48, location=tuple(hub), rotation=rot), 'steering')
    for k, a in enumerate((math.radians(-90), math.radians(30), math.radians(150))):
        spoke = [tuple(m @ Vector((f * R * math.cos(a), f * R * math.sin(a), 0.04 * (1 - f)))) for f in (0.12, 0.5, 0.97)]
        _tag(tube(car, car.name('steering', 'spoke%d' % k), spoke, 0.007, car.mat['chrome']), 'steering')
    _tag(lathe(car, car.name('steering', 'hub'), [(0.0, 0.055), (0.03, 0.052), (0.045, 0.04), (0.05, 0.01), (0.04, -0.02)],
               car.mat['chrome'], 32, location=tuple(hub), rotation=rot), 'steering')


def _wheel_sport(car: Build, hub: Vector, rot: Euler, m: Matrix, R: float) -> None:
    """A thick black rim on three flat metal spokes and a small round boss: sporting cars from the later 1960s."""
    _rim(car, hub, rot, R, 0.018, car.mat['plastic'])
    for k, a in enumerate((math.radians(180), math.radians(0), math.radians(-90))):
        _blade(car, car.name('steering', 'spoke%d' % k), m, a, R, (0.055, 0.032), 0.007, car.mat['steel'])
    _tag(lathe(car, car.name('steering', 'hub'), [(0.0, 0.058), (0.048, 0.056), (0.058, 0.044), (0.062, 0.015), (0.05, -0.02)],
               car.mat['plastic'], 32, location=tuple(hub), rotation=rot), 'steering')
    ring = [(0.04 + 0.003 * math.cos(a), 0.059 + 0.003 * math.sin(a)) for a in np.linspace(-math.pi / 2, 3 * math.pi / 2, 9)]
    _tag(lathe(car, car.name('steering', 'horn'), ring, car.mat['chrome'], 32, location=tuple(hub), rotation=rot), 'steering')


def _wheel_padded(car: Build, hub: Vector, rot: Euler, m: Matrix, R: float) -> None:
    """A black rim on two broad spokes and a wide padded centre: ordinary cars and vans from 1967."""
    _rim(car, hub, rot, R, 0.016, car.mat['plastic'])
    for k, a in enumerate((math.radians(192), math.radians(-12))):
        _blade(car, car.name('steering', 'spoke%d' % k), m, a, R, (0.085, 0.05), 0.012, car.mat['plastic'])
    pad = box(car, car.name('steering', 'hub'), tuple(m @ Vector((0.0, -0.01, 0.038))), (1.05 * R, 0.55 * R, 0.035),
              car.mat['plastic'], bevel=0.016, subdivide=1)
    pad.rotation_euler = rot
    _tag(pad, 'steering')


#: How each ``Interior.wheel_style`` builds the turning wheel.
_WHEELS = {'classic': _wheel_classic, 'sport': _wheel_sport, 'padded': _wheel_padded}


def _steering(car: Build) -> None:
    """The steering wheel in ``Interior.wheel_style``, which turns (group ``steering``); and fixed to the body, the column into
    the dash, the turn-signal stalk and, for a column shift, the shift lever and its gear quadrant."""
    inside = car.spec.interior
    hub, d = steering_axis(car)
    rot = rotation_to(-d)                    # the wheel's own +Z faces the driver
    m = Matrix.Translation(hub) @ rot.to_matrix().to_4x4()
    _WHEELS[inside.wheel_style](car, hub, rot, m, inside.wheel_radius)
    # the boss behind the hub, which turns on the column's end
    boss = [(0.0, 0.025), (0.033, 0.025), (0.038, 0.0), (0.036, -0.02), (0.0, -0.02)]
    _tag(lathe(car, car.name('steering', 'boss'), boss, car.mat['plastic'], 24, location=tuple(hub), rotation=rot), 'steering')
    # fixed: the column from behind the hub forward and down into the dash, a shroud where it meets the wheel
    base = hub + d * 0.06           # what the stalks are set out from
    head = hub + d * 0.022          # the shroud's top, just behind the wheel's boss
    firewall = car.y(inside.span[0] + 0.02)
    _tag(tube(car, car.name('column'), [tuple(hub + d * 0.012), tuple(hub + d * ((firewall - hub.y) / d.y))], 0.028,
              car.mat['interior']))
    _tag(lathe(car, car.name('column', 'shroud'), [(0.0, 0.0), (0.04, 0.0), (0.045, -0.085), (0.03, -0.125)], car.mat['interior'], 24,
               location=tuple(head), rotation=rot))
    side = Vector((1, 0, 0))
    stalk_root = base + d * 0.03
    # the turn-signal stalk, out to the driver's left, a little down, with a round end
    sig = [tuple(stalk_root - side * 0.03), tuple(stalk_root - side * 0.12 + Vector((0, -0.02, -0.01))),
           tuple(stalk_root - side * 0.17 + Vector((0, -0.03, -0.02)))]
    _tag(tube(car, car.name('stalk', 'signal'), sig, 0.005, car.mat['chrome']))
    _tag(lathe(car, car.name('stalk', 'signal', 'end'), [(0.0, 0.012), (0.009, 0.008), (0.009, -0.006), (0.0, -0.01)], car.mat['ivory'], 16,
               location=sig[-1], rotation=rotation_to(-side)))
    if inside.shifter == 'column':
        lever = [tuple(stalk_root + side * 0.03), tuple(stalk_root + side * 0.14 + Vector((0, -0.04, 0.02))),
                 tuple(stalk_root + side * 0.24 + Vector((0, -0.06, 0.0)))]
        _tag(tube(car, car.name('stalk', 'shift'), lever, 0.006, car.mat['chrome']))
        _tag(lathe(car, car.name('stalk', 'shift', 'knob'), [(0.0, 0.018), (0.014, 0.012), (0.016, 0.0), (0.012, -0.012), (0.0, -0.016)],
                   car.mat['ivory'], 20, location=lever[-1], rotation=rotation_to(side)))
        # the gear quadrant on top of the column, its window glowing with the dials
        q = base + d * 0.12 + Vector((0, 0, 0.035))
        _tag(box(car, car.name('column', 'quadrant'), tuple(q), (0.07, 0.04, 0.02), car.mat['chrome'], bevel=0.006))
        _tag(box(car, car.name('column', 'quadrant', 'window'), tuple(q + Vector((0, -0.005, 0.011))), (0.05, 0.02, 0.002),
                 car.mat['gauge'],
                 bevel=0.0))
    else:
        # the wiper stalk, out to the right
        wipe = [tuple(stalk_root + side * 0.03), tuple(stalk_root + side * 0.15 + Vector((0, -0.03, -0.01)))]
        _tag(tube(car, car.name('stalk', 'wiper'), wipe, 0.005, car.mat['plastic']))


def _pedals(car: Build) -> None:
    """The pedals, at the feet of :func:`vehicles.driver.figure`: each hung one a dark arm from under the dash with a ribbed rubber
    pad, and the accelerator a long pad hinged at the floor. A third pedal for a clutch where the car has one."""
    inside = car.spec.interior
    s0 = inside.span[0]
    feet = figure(inside)
    x = inside.driver_x
    (_x, toe_s, toe_z), heel_s = feet.toe, feet.heel[1]
    pad_s, pad_z = toe_s + 0.04, toe_z + 0.06
    hung = [(x - 0.02, 0.09, 'brake')] if inside.pedals == 2 else [(x - 0.12, 0.06, 'clutch'), (x, 0.06, 'brake')]
    for px, w, label in hung:
        arm = [(px, car.y(inside.dash_s - 0.1), inside.dash_z - 0.21), (px, car.y(pad_s - 0.04), pad_z + 0.1),
               (px, car.y(pad_s - 0.012), pad_z)]
        _tag(tube(car, car.name('pedal', label, 'arm'), arm, 0.009, car.mat['dark']))
        pad = box(car, car.name('pedal', label), (px, car.y(pad_s), pad_z), (w, 0.022, 0.06), car.mat['rubber'], bevel=0.008)
        pad.rotation_euler = (math.radians(-25), 0, 0)
        _tag(pad)
    hinge_z = inside.floor_z + 0.024 + _toe_rise(s0, heel_s)
    tip_s, tip_z = toe_s + 0.02, toe_z + 0.08
    pad = box(car, car.name('pedal', 'accelerator'), (x + 0.13, car.y(0.5 * (heel_s + tip_s)), 0.5 * (hinge_z + tip_z)),
              (0.06, 0.025, math.hypot(heel_s - tip_s, tip_z - hinge_z)), car.mat['rubber'], bevel=0.008)
    pad.rotation_euler = (-math.atan2(heel_s - tip_s, tip_z - hinge_z), 0, 0)
    _tag(pad)


def _console(car: Build) -> None:
    """A floor console between the front seats, a chrome shift gate in its top and a lever with a round knob."""
    inside = car.spec.interior
    s0 = inside.dash_s + 0.35
    s1 = inside.seats[0] + 0.15
    z = inside.floor_z + inside.seat_height + 0.05
    _tag(box(car, car.name('console'), (0.0, car.y(0.5 * (s0 + s1)), z - 0.04), (0.24, s1 - s0, 0.16), car.mat['interior'], bevel=0.03,
             subdivide=1))
    bright = car.mat['plastic' if inside.dash_style == 'screens' else 'chrome']
    _tag(box(car, car.name('console', 'gate'), (0.0, car.y(s0 + 0.15), z + 0.042), (0.09, 0.22, 0.008), bright, bevel=0.004))
    lever = [(0.0, car.y(s0 + 0.15), z + 0.04), (0.0, car.y(s0 + 0.12), z + 0.2)]
    _tag(tube(car, car.name('console', 'lever'), lever, 0.008, bright))
    _tag(lathe(car, car.name('console', 'knob'), [(0.0, -0.025), (0.02, -0.018), (0.025, 0.0), (0.02, 0.018), (0.0, 0.025)],
               car.mat['plastic'],
               24, location=lever[-1]))


def _door_cards(car: Build) -> None:
    """The inside of each hinged door, which swings with it: a trimmed panel inside the door's outline with a chrome strip along
    its top, an armrest, the window crank and the inside handle."""
    spec = car.spec
    inner = spec.interior.half_width
    # the card runs from the floor to under the door's top rail, inside the door's skin where that rolls over to the window
    top = spec.belt_z - 0.075
    for side, label in ((-1, 'left'), (1, 'right')):
        for leaf in leaves(car, label):
            if leaf.kind == 'hinge':
                _door_card(car, leaf, side, leaf.key, inner, top)


def _door_card(car: Build, leaf: Door, side: int, label: str, inner: float, top: float) -> None:
    spec = car.spec
    floor = spec.interior.floor_z + 0.02
    edge = inset_polygon(leaf.outline, 0.03)
    if spec.interior.wheel_boxes:         # the card stops at the top of the box over a wheel
        edge = along([*edge, edge[0]], 160)[:-1]
    outline = [(s, min(max(z, floor_height(spec, side * inner, s, floor - 0.02) + 0.02), top)) for s, z in edge]
    ahead, behind = min(s for s, _z in outline), max(s for s, _z in outline)
    s_mid = 0.5 * (ahead + behind)
    group = 'door.' + label
    x = side * (inner - 0.005)
    card = side_prism(car, car.name('doorcard', label), outline, x, side * (inner + 0.03), car.mat['interior'])
    card.hide_viewport = card.hide_render = False
    _within_skin(car, card, side)
    _tag(card, group)
    trim = [(x - side * 0.004, car.y(s), top - 0.02) for s in np.linspace(ahead + 0.04, behind - 0.06, 6)]
    _tag(tube(car, car.name('doorcard', label, 'trim'), trim, 0.006, car.mat['chrome']), group)
    armrest_at = (x - side * 0.04, car.y(s_mid + 0.12), spec.belt_z - 0.22)
    _tag(box(car, car.name('doorcard', label, 'armrest'), armrest_at, (0.07, 0.34, 0.06), car.mat['seat'], bevel=0.025, subdivide=1),
         group)
    if spec.interior.window_cranks:
        _crank(car, side, label, Vector((x - side * 0.01, car.y(s_mid - 0.05), spec.belt_z - 0.16)), group)
    handle_at = Vector((x - side * 0.01, car.y(ahead + 0.09), spec.belt_z - 0.12))
    _tag(tube(car, car.name('doorcard', label, 'handle'), [tuple(handle_at), tuple(handle_at + Vector((-side * 0.02, -0.06, 0.0)))],
              0.007,
              car.mat['chrome']), group)


def _crank(car: Build, side: int, label: str, crank_at: Vector, group: str) -> None:
    """A window crank on the door card, its knob hanging below ``crank_at``."""
    arm_end = crank_at + Vector((-side * 0.02, 0.0, -0.08))
    _tag(tube(car, car.name('doorcard', label, 'crank'), [tuple(crank_at), tuple(crank_at + Vector((-side * 0.015, 0, -0.01))),
                                                         tuple(arm_end)], 0.005, car.mat['chrome']), group)
    _tag(lathe(car, car.name('doorcard', label, 'crank', 'knob'), [(0.0, 0.03), (0.01, 0.028), (0.011, 0.0), (0.0, -0.002)],
               car.mat['ivory'],
               12, location=tuple(arm_end), rotation=rotation_to((-side, 0, 0))), group)


def _within_skin(car: Build, card: bpy.types.Object, side: int) -> None:
    """Bring each corner of a door's ``card`` inside the body's skin, which rolls in over the card's top. The doors are cut
    from the body after the cabin is fitted out, so the skin there is still the body's."""
    skin = BVHTree.FromObject(bpy.data.objects[car.name('tub')], bpy.context.evaluated_depsgraph_get())
    for v in card.data.vertices:
        hit = skin.ray_cast(Vector((2.0 * side, v.co.y, v.co.z)), Vector((-side, 0.0, 0.0)))[0]
        if hit is not None:
            v.co.x = side * min(side * v.co.x, side * hit.x - 0.008)


def _lining(car: Build, shell: bpy.types.Object, depth: float) -> bpy.types.Object:
    """The headliner: a copy of the greenhouse shell moved ``depth`` inward along each vertex's normal and turned to face inward.

    Each vertex moves by ``depth`` at most, so the lining stays inside the shell
    even along the crown, where the shell's slices close to a ridge of thin faces
    whose normals a mitred offset (a solidify) would turn into spikes. Above the
    belt it wears the headliner's cloth, below it the trim of the door cards.
    """
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    d = car.spec.doors
    closed = d.framed or d.slide is not None or d.barn is not None or d.tailgate is not None
    if closed:           # where a door takes the wall with it, the lining meets the skin round the opening
        for f in bm.faces:
            f.material_index = 0
        lined(bm, depth, 1, inset=0.008)         # inside the glass, and behind the paint's cut edge
    else:
        bm.normal_update()
        for v in bm.verts:
            v.co -= v.normal * depth
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(car.name('headliner'))
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    for material in ('headliner', 'interior', 'paint'):
        me.materials.append(car.mat[material])
    bay = car.spec.bay
    for p in me.polygons:        # below the belt the wall is trimmed; a load bay's walls and roof are bare paint
        if closed and bay is not None and car.spec.nose_y - p.center.y > bay.bulkhead_s:
            p.material_index = 2
        else:
            p.material_index = int(p.center.z < car.spec.cabin.foot_z - 0.005)
    if bay is None:
        me.materials.pop(index=2)
    ob = car.link(bpy.data.objects.new(car.name('headliner'), me))
    ob.matrix_world = shell.matrix_world
    return ob


def _visors(car: Build, g: Greenhouse) -> None:
    """The two sun visors, stowed flat against the lining behind the header (:mod:`vehicles.visors`)."""
    width = 0.30
    reach = g.x(g.a_top, g.eave_z(g.a_top)) - 0.5 * width - 0.07     # a visor stays inside the header's corners
    middle = min(-car.spec.interior.driver_x, reach)
    pose = stowed(g, middle - 0.5 * width, middle + 0.5 * width)
    s = 0.5 * (pose.front[0] + pose.back[0])
    z = 0.5 * (pose.front[1] + pose.back[1])
    for side, label in ((-1, 'left'), (1, 'right')):
        visor = box(car, car.name('visor', label), (side * middle, car.y(s), z), (width, THICK, DEPTH), car.mat['headliner'],
                    bevel=0.006)
        visor.rotation_euler = (pose.tilt - 0.5 * math.pi, 0.0, 0.0)
        _tag(visor)


def _roof_lining(car: Build) -> None:
    """The headliner inside the greenhouse, the two sun visors stowed behind the header, the dome lamp in the middle of the roof and
    a speaker grille on the parcel shelf."""
    spec, inside = car.spec, car.spec.interior
    opened = spec.cabin.open_top is not None        # an open car has only its visors, under the windshield's header
    shell = None if opened else bpy.data.objects.get(car.name('cabin'))
    if shell is not None:
        _tag(_lining(car, shell, 0.012))
    g = Greenhouse(spec.cabin)
    _visors(car, g)
    if opened:
        return
    where_s, where_z = g.crown_s, g.crown_z
    if spec.bay is not None:            # the cab's lamp, ahead of the bulkhead
        where_s = min(where_s, spec.bay.bulkhead_s - 0.25)
        where_z = roof_at(g, 0.0, where_s)
    _tag(lathe(car, car.name('dome'), [(0.0, -0.022), (0.04, -0.018), (0.06, -0.006), (0.065, 0.0)], car.mat['lens_clear'], 24,
               location=(0.0, car.y(where_s), where_z - 0.022)))
    if spec.bay is not None or spec.doors.tailgate is not None:     # no parcel shelf to carry a speaker
        return
    back = inside.span[1]
    _tag(box(car, car.name('shelf', 'speaker'), (0.0, car.y(back - 0.05), spec.belt_z - 0.01), (0.3, 0.12, 0.01), car.mat['chrome'],
             bevel=0.004))

