"""A van's blind load bay: the bulkhead behind the seats, the load floor with its wheel boxes, and the bare painted sides with
their stiffeners and roof bows. All of it is fixed to the body, in the ``interior`` group."""
from __future__ import annotations

from collections.abc import Sequence

import bpy
import numpy as np

from vehicles.bay import LINING, bulkhead_outline, roof_at, stiffener_stations
from vehicles.greenhouse import Greenhouse
from vehicles.openings import floor_height, side_openings, wheel_box
from vehicles.parts import tube
from vehicles.scene import Build
from vehicles.solids import box, front_prism, mesh_object
from vehicles.spec import Spec

__all__ = ['load_bay', 'load_floor', 'paint_bay']

#: The distance between the pressed ribs of the load floor, and their height.
FLOOR_RIB, RIB_HEIGHT = 0.19, 0.01


def paint_bay(car: Build, body: bpy.types.Object) -> None:
    """Paint the inside of ``body`` behind the bulkhead, where hollowing it left trim. Call once it is hollowed."""
    bay = car.spec.bay
    if bay is None:
        return
    mesh = body.data
    trim = {i for i, m in enumerate(mesh.materials) if m == car.mat['interior']}
    paint = list(mesh.materials).index(car.mat['paint'])
    for face in mesh.polygons:
        if face.material_index in trim and car.spec.nose_y - face.center.y > bay.bulkhead_s - 0.01:
            face.material_index = paint


def load_floor(car: Build, name: str, spec: Spec, floor_z: float, start: float, end: float, ribs: Sequence[float],
               material: bpy.types.Material) -> bpy.types.Object:
    """A load floor at ``floor_z`` from ``start`` to ``end`` (s), the width of ``spec``'s cabin, with a pressed rib along it at
    each x of ``ribs``, and boxed over the wheels where ``spec``'s interior asks for wheel boxes."""
    inside = spec.interior
    half = inside.half_width - 0.004
    xs = {-half, half}
    for x in ribs:
        xs |= {x - 0.03, x - 0.018, x + 0.018, x + 0.03}
    stations = set(np.linspace(start, end, 40))
    for s in list(stations):
        over = wheel_box(spec, float(s)) if inside.wheel_boxes else None
        if over is not None:
            xs |= {over[1] - 0.04, over[1] + 0.002, -over[1] + 0.04, -over[1] - 0.002}
    across = sorted(x for x in xs if abs(x) <= half + 1e-6)

    def height(x: float, s: float) -> float:
        boxed = floor_height(spec, x, s, floor_z)
        ribbed = boxed == floor_z and any(abs(x - r) <= 0.02 for r in ribs)
        return boxed + (RIB_HEIGHT if ribbed else 0.0)

    rows = [[(x, car.y(float(s)), height(x, float(s))) for x in across] for s in sorted(stations)]
    n = len(across)
    faces = [[r * n + c, r * n + c + 1, (r + 1) * n + c + 1, (r + 1) * n + c] for r in range(len(rows) - 1) for c in range(n - 1)]
    floor = mesh_object(car, name, [v for row in rows for v in row], faces, material)
    thick = floor.modifiers.new('thick', 'SOLIDIFY')
    thick.thickness, thick.offset = 0.015, 0.0
    return floor


def _open_spans(car: Build, label: str) -> list[tuple[float, float]]:
    """The s each door opening of the ``label`` side spans, a little wide."""
    return [(min(s for s, _z in outline) - 0.04, max(s for s, _z in outline) + 0.04) for _key, outline in
            side_openings(car.spec, label)]


def _sides(car: Build) -> list[bpy.types.Object]:
    """The stiffeners: upright channels up each side and on over the roof as bows, and a rail along the belt, each left out
    where a door opens."""
    spec, bay, inside = car.spec, car.spec.bay, car.spec.interior
    house = Greenhouse(spec.cabin)
    belt, paint = spec.cabin.foot_z, car.mat['paint']
    made = []
    spans = {side: _open_spans(car, label) for side, label in ((-1, 'left'), (1, 'right'))}
    clear = lambda side, s: not any(a <= s <= b for a, b in spans[side])
    for k, s in enumerate(stiffener_stations(spec, bay.ribs)):
        for side, label in ((-1, 'left'), (1, 'right')):
            if not clear(side, s):
                continue
            x = side * (inside.half_width - 0.012)
            low = floor_height(spec, x, s, bay.floor_z)
            made.append(box(car, car.name('bay', 'rib%d' % k, label), (x, car.y(s), 0.5 * (low + belt - 0.04)),
                            (0.022, 0.06, belt - 0.04 - low), paint, bevel=0.008))
            edge = house.eave_z(s)
            wall = [(side * (house.x(s, z) - LINING - 0.005), car.y(s), float(z)) for z in np.linspace(belt, edge - 0.01, 8)]
            made.append(tube(car, car.name('bay', 'upright%d' % k, label), wall, 0.012, paint, profile=True))
    for k, s in enumerate(stiffener_stations(spec, bay.bows)):
        wide = house.x(s, house.eave_z(s)) - LINING - 0.01
        bow = [(float(x), car.y(s), roof_at(house, float(x), s) - LINING - 0.01) for x in np.linspace(-wide, wide, 24)]
        made.append(tube(car, car.name('bay', 'bow%d' % k), bow, 0.013, paint, profile=True))
    for side, label in ((-1, 'left'), (1, 'right')):
        runs, start = [], None
        for s in np.linspace(bay.bulkhead_s + 0.03, bay.end_s - 0.02, 80):
            if clear(side, float(s)):
                start = float(s) if start is None else start
                end = float(s)
            elif start is not None:
                runs.append((start, end))
                start = None
        if start is not None:
            runs.append((start, end))
        for k, (a, b) in enumerate(runs):
            x = side * (inside.half_width - 0.014)
            made.append(tube(car, car.name('bay', 'rail%d' % k, label), [(x, car.y(a), belt - 0.05), (x, car.y(b), belt - 0.05)],
                             0.016, paint, profile=True))
    return made


def _bulkhead(car: Build) -> list[bpy.types.Object]:
    """The bulkhead: a painted partition from the floor to the roof, with ribs pressed across its back."""
    spec, bay = car.spec, car.spec.bay
    s = bay.bulkhead_s
    outline = bulkhead_outline(spec)
    wall = front_prism(car, car.name('bulkhead'), outline, s - 0.012, s + 0.012, car.mat['paint'])
    wall.hide_viewport = wall.hide_render = False
    half = max(x for x, _z in outline)
    made = [wall]
    for k, share in enumerate((0.25, 0.5, 0.75)):
        z = bay.floor_z + share * (spec.cabin.foot_z + 0.2 - bay.floor_z)
        made.append(box(car, car.name('bulkhead', 'rib%d' % k), (0.0, car.y(s + 0.016), z), (1.7 * half, 0.012, 0.07),
                        car.mat['paint'], bevel=0.006))
    return made


def load_bay(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """Fit ``car``'s load bay, where its spec has one."""
    if car.spec.bay is None:
        return []
    bay = car.spec.bay
    ribs = [k * FLOOR_RIB for k in range(-3, 4)]
    floor = load_floor(car, car.name('bay', 'floor'), car.spec, bay.floor_z, bay.bulkhead_s + 0.01, bay.end_s, ribs, car.mat['deck'])
    parts = [floor, *_sides(car), *_bulkhead(car)]
    for part in parts:
        part['group'] = 'interior'
    return parts
