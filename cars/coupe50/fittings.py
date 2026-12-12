"""The coupe's own fittings, built in Blender: headlamps and parking lamps, the cone tail lamps, the hood ornament and nose badge,
the side spears and the stone guards."""
from __future__ import annotations

import bpy
import numpy as np

from cars.coupe50 import PICTURE as P
from cars.coupe50 import STONE_GUARD, TAIL_LAMP
from vehicles.parts import lamp, lathe, onto_body, rotation_to, spear, tube
from vehicles.profile import along, at
from vehicles.scene import Build
from vehicles.solids import cylinder, mesh_object

__all__ = ['fittings']

#: The stone guard's grid: fine enough to follow the fender's curve without its chords passing under the paint.
ROWS, COLUMNS = 24, 10


def fittings(car: Build, body: bpy.types.Object) -> list[bpy.types.Object]:
    """The coupe's own fittings: headlamps in the fender fronts with parking lamps under them, cone tail lamps on the fin ends,
    the hood ornament and nose badge, the side spears and the stone guards. Returns the cutters the lamps need in the body."""
    cuts = []
    for side in (-1, 1):
        label = 'left' if side < 0 else 'right'
        head = (side * 0.60, car.y(P.s(50)), P.z(491))
        facing = np.array((side * 0.08, 1, 0.02))
        rot = rotation_to(facing)
        # the fender face carries the lamp flush, in a shallow painted ring under the fender's brow
        lathe(car, car.name('pod', label), [(0.0, -0.10), (0.13, -0.10), (0.13, -0.02), (0.127, 0.01), (0.12, 0.022)], car.mat['paint'], 48,
              location=head, rotation=rot)
        lamp(car, car.name('headlamp', label), tuple(np.asarray(head) + 0.022 * facing / np.linalg.norm(facing)), 0.104,
             car.light('headlamp.' + label, 'lens_clear'),
             facing=tuple(facing))
        cuts.append(cylinder(car, 'cut.head%+d' % side, 0.10, 0.12, head, rot, hidden=True))
        lamp(car, car.name('park', label), (side * 0.545, car.y(P.s(47)), P.z(538)), 0.036,
             car.light('turn.front.' + label, 'lens_amber'), depth=0.03,
             facing=(side * 0.25, 1, 0))
        _tail_lamp(car, side)
    _ornaments(car)
    for side, label in ((-1, 'left'), (1, 'right')):
        spear(car, body, car.name('spear', 'low', label), side, P.line([(80, 500), (200, 499), (370, 498)]))
        spear(car, body, car.name('spear', 'high', label), side, P.line([(135, 464), (370, 457), (560, 457), (720, 458)]))
        _stone_guard(car, body, side)
    return cuts


def _tail_lamp(car: Build, side: int) -> None:
    """A red truncated cone standing back from the fin end on a chrome base ring, its top on the line of the rear fender."""
    label = 'left' if side < 0 else 'right'
    rot = rotation_to(np.array((side * 0.06, -1.0, 0.0)))
    half_width, z, r = TAIL_LAMP
    base = (side * half_width, car.y(P.s(997)), z)
    lathe(car, car.name('tail', label, 'base'), [(0.0, 0.0), (r * 1.1, 0.0), (r * 1.13, 0.008), (r * 1.04, 0.015)], car.mat['chrome'], 40,
          location=base, rotation=rot)
    lathe(car, car.name('tail', label), [(r, 0.008), (r * 0.82, 0.07), (r * 0.74, 0.078), (r * 0.45, 0.083)],
          car.mat[car.light('tail.' + label, 'lens_red')], 40, location=base, rotation=rot)
    # the cone's end is the turn signal, red as the tail lamp round it
    lathe(car, car.name('tail', label, 'turn'), [(r * 0.45, 0.083), (r * 0.4, 0.09), (0.0, 0.094)],
          car.mat[car.light('turn.rear.' + label, 'lens_red')], 40, location=base, rotation=rot)


def _ornaments(car: Build) -> None:
    """The hood ornament, a chrome jet on the crown of the hood near its front, and the winged badge on the nose."""
    crown = car.spec.body.crown
    on = lambda px, lift: (0.0, car.y(P.s(px)), at(crown, P.s(px)) + lift)
    tube(car, car.name('ornament'), [on(170, 0.004), on(140, 0.03), on(118, 0.045), on(104, 0.04)], 0.011, car.mat['chrome'])
    tube(car, car.name('ornament', 'fin'), [on(150, 0.01), on(140, 0.07), on(128, 0.05)], 0.005, car.mat['chrome'])
    tube(car, car.name('badge', 'front'), [(x, car.y(P.s(px)), P.z(py)) for x, px, py in
                                  ((-0.09, 70, 474), (-0.03, 64, 477), (0.0, 62, 480), (0.03, 64, 477), (0.09, 70, 474))],
         0.009, car.mat['chrome'])


def _stone_guard(car: Build, body: bpy.types.Object, side: int) -> None:
    """The chrome plate on the rear fender's lower front edge, curving round the front of the rear wheel opening."""
    front, back = (np.array(along(edge, ROWS)) for edge in STONE_GUARD)
    rows = [onto_body(car, body, [tuple(a + t * (b - a)) for t in np.linspace(0.0, 1.0, COLUMNS)], side, 0.006)
            for a, b in zip(front, back)]
    if any(len(r) != COLUMNS for r in rows):
        raise ValueError('the stone guard reaches off the body: move STONE_GUARD inside the wheel opening')
    n = COLUMNS
    faces = [[k * n + j, k * n + j + 1, (k + 1) * n + j + 1, (k + 1) * n + j] for k in range(len(rows) - 1) for j in range(n - 1)]
    if side > 0:        # wound to face out of the car on either side, so the thickness goes outward
        faces = [f[::-1] for f in faces]
    ob = mesh_object(car, car.name('stoneguard', 'left' if side < 0 else 'right'), [v for r in rows for v in r], faces, car.mat['chrome'])
    sol = ob.modifiers.new('thick', 'SOLIDIFY')
    sol.thickness, sol.offset = 0.004, 1.0
    for poly in ob.data.polygons:
        poly.use_smooth = True

