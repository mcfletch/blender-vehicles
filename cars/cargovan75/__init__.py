"""cargovan75: a mid-1970s European cab-forward cargo van with a blind load bay, traced from a generated side view.

Every position here was read off ``references/cargovan75/cargovan75.view1.png``
in its pixels, converted to metres by :data:`PICTURE`. The van is 3.94 m long
on a 2.42 m wheelbase and 2.15 m tall. It has a cab door each side, a sliding
door on the right and two barn doors in the tail. The lamps, the doghouse over
the engine, the wheel arches' lips and the tail's pressed lines are built by
:mod:`cars.cargovan75.fittings`.

Hallmarks of the type, which a reference picture has to show:

1. cab forward: the windshield's foot within half a metre of the nose on a
   short sloping snout, the front wheels under the cab door;
2. one roof from above the windshield to the tail, about 2.1 m high on a 4 m
   body;
3. a blind load bay: no glass behind the cab doors, slab sides with pressed
   lines;
4. a round sealed-beam headlamp each side of a low wide grille, small amber
   turn lamps;
5. tall narrow tail lamps at the corners beside two rear doors;
6. steel wheels with small chrome caps and blackwall tyres, black bumpers.
"""
from __future__ import annotations

from vehicles.profile import Picture
from vehicles.spec import (
    BarnDoors,
    Body,
    Bumper,
    Cabin,
    Doors,
    FrontFender,
    Grille,
    HoodForm,
    Interior,
    LoadBay,
    RearFender,
    SlidingDoor,
    Spec,
    Trim,
    Wheels,
)

__all__ = ['PICTURE', 'SPEC']

PICTURE = P = Picture(mpp=0.0044, nose_px=74, ground_py=777)

LENGTH = P.s(970)

BODY = Body(
    length=LENGTH,
    # the snout up to the windshield's foot, then level under the glass
    crown=P.line([(74, 530), (84, 507), (105, 489), (140, 457), (170, 432), (250, 430), (970, 430)]),
    fender=P.line([(74, 560), (105, 519), (138, 478), (165, 447.6), (176, 441.3), (188, 437), (200, 434.5), (232, 430), (970, 430)]),
    fender_x=P.table([(74, 0.985), (970, 0.985)]),
    hood=P.table([(74, 0.6), (200, 0.7), (970, 0.7)]),
    shelf_drop=P.table([(74, 0.0), (970, 0.0)]),
    shoulder=P.line([(74, 575), (105, 530), (178, 458), (250, 449), (970, 449)]),
    bottom=P.line([(74, 650), (100, 668), (170, 674), (345, 680), (700, 678), (880, 668), (970, 658)]),
    half_width=P.table([(74, 0.92), (120, 0.94), (200, 0.95), (900, 0.95), (970, 0.93)]),
    sweep=P.line([(700, 700), (970, 700)]),
    hood_form=HoodForm(flat=0.35, crease=0.72, crease_nose=0.55, fender_edge=0.0, end=P.s(190)),     # the lines pressed into its curve
    hood_shut=None,
    trunk_shut=None,
    panel_line=(0.004, 0.0),
    cowl=(0.0, P.s(190), P.m(30)),
    tumble=(0.45, 0.02, 0.10),
    shoulder_radius=0.03,
    end_round=(0.08, 0.11),
    plan_round=(0.17, 0.18),
    end_bow=(0.045, 0.032),
    nose_rake=((P.z(655), 0.05), (P.z(615), 0.0)),
    tail_rake=((P.z(580), 0.0), (P.z(500), 0.012), (P.z(440), 0.045)),
    rake_length=0.25,
    front_fender=FrontFender(depth=0.0, end=P.s(330)),
    rear_fender=RearFender(depth=0.0),
)

WHEELS = Wheels(
    front_s=P.s(241), rear_s=P.s(790), axle_z=0.352, radius=0.352, track=0.82, width=0.21,
    front_arch=P.line([(159, 672), (167, 630), (184, 611), (212, 598), (248, 597), (276, 604), (301, 618), (318, 636), (329, 655),
                       (335, 676)]),
    rear_arch=P.line([(712, 676), (718, 651), (728, 631), (751, 611), (800, 606), (840, 608), (861, 618), (877, 636), (884, 656),
                      (888, 672)]),
    whitewall=None, hubcap='bowl',
)

CABIN = Cabin(
    roof_line=P.line([(289, 313), (312, 297), (345, 291), (420, 289), (530, 290), (700, 294), (850, 300), (900, 308), (915, 318)]),
    windshield=(P.point(170, 427), P.point(288, 314)),
    a_pillar=(P.point(190, 432), P.point(302, 318)),
    eave=P.line([(302, 318), (330, 314), (420, 312), (600, 313), (780, 317), (850, 317.5), (882, 318.5)]),
    side_window=P.line([(218, 432), (236, 414), (308, 332), (326, 327), (488, 327), (502, 335), (506, 352), (507, 432)]),
    backlight=(P.point(958, 428.5), P.point(916, 317)),
    back_corner=P.s(920),
    back_plan=(3.0, 3.5),
    foot_z=P.z(431),
    belt_half_width=[(P.s(190), 0.86), (P.s(240), 0.892), (P.s(505), 0.894), (P.s(560), 0.900), (P.s(880), 0.900), (P.s(960), 0.885)],
    eave_half_width=[(P.s(302), 0.79), (P.s(420), 0.838), (P.s(820), 0.838), (P.s(900), 0.825)],
    bulge=0.028,
    crown=3.5,
    shoulder=0.6,
    header_plan=5.0,
    brow=0.13,
    skirt=0.12,
    vent_s=P.s(343),
    gasket={'windshield': 0.024},
    a_pillar_radius=None,
    roof='paint',
    blind_back=True,
    snap_window=True,
    drip='paint',
    surround='rubber',
)

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=4.14, wheelbase=2.42, height=2.15)

SPEC = Spec(
    name='cargovan75',
    prefix='van',
    body=BODY,
    wheels=WHEELS,
    cabin=CABIN,
    doors=Doors(
        front=P.s(186), front_foot=P.s(172), rear=P.s(528), bottom_z=P.z(662), top_z=P.z(322), hinge_s=P.s(182), hinge_z=0.95,
        handle=P.line([(470, 481), (495, 481), (516, 481)]), mirror_s=P.s(250),
        # round the front wheel, up the nose's shut line and the A pillar, and over the window
        outline=P.line([(307, 322), (518, 322), (528, 332), (528, 654), (520, 662), (348, 662), (340, 634), (324, 605), (298, 588),
                        (255, 580), (180, 578), (173, 560), (175, 505), (184, 455), (200, 426)]),
        framed=True,
        slide=SlidingDoor(
            outline=[P.point(px, py) for px, py in ((548, 322), (768, 322), (768, 574), (745, 586), (718, 610), (706, 640),
                                                    (698, 662), (548, 662))],
            handle_s=P.s(575), travel=0.76, out=0.09, track_z=P.z(509),
        ),
        barn=BarnDoors(half_width=0.70, bottom_z=0.70, top_z=1.96, corner=0.09, open_degrees=100.0, handle_z=1.16),
    ),
    interior=Interior(span=(0.42, LENGTH - 0.14), cut_top=1.45, half_width=0.86, seats=(1.45,), dash_s=0.86, dash_z=1.42,
                      wheel_s=1.18, wheel_z=1.37, floor_z=0.62, seat_height=0.28, eye_height=0.72, driver_x=-0.50,
                      seat_style='bucket', shifter='floor', pedals=3, wheel_radius=0.215, wheel_tilt=40.0, recline=12.0,
                      wheel_boxes=True, wheel_style='padded', upholstery='vinyl', headrests=False,
                      gauges=((0.0, 0.07, 'speed'), (-0.13, 0.045, 'fuel'), (0.13, 0.045, 'temperature'))),
    bay=LoadBay(bulkhead_s=2.035, floor_z=0.62, end_s=LENGTH - 0.14),
    bumper=Bumper(front_z=P.z(636), rear_z=P.z(640), wrap=(0.28, LENGTH - 0.14), bow=0.01, reach=0.11, swell=0.0,
                  corner_radius=0.04, material='dark',
                  section=((0.0, -0.085), (0.05, -0.085), (0.062, -0.07), (0.062, 0.05), (0.048, 0.068), (0.0, 0.07),
                           (-0.015, 0.04), (-0.015, -0.05)),
                  overriders=(), brackets=(-0.6, -0.2, 0.2, 0.6)),
    grille=Grille(half_width=0.52, foot_z=P.z(574), top_z=P.z(520), end_z=P.z(520), round=14.0, proud=0.015, uprights=23,
                  bars=tuple((v, 0.005) for v in (-0.66, -0.33, 0.0, 0.33, 0.66)), recess=0.04, finish='steel'),
    trim=Trim(plate_z=0.98, plate_x=-0.34, rear_badge_x=0.30, rear_badge_z=1.30, front_plate_z=P.z(636), badge_z=P.z(498),
              exhaust_x=(0.62,), exhaust_z=0.42),
    swages=(P.line([(184, 482), (300, 482), (526, 482)]),
            P.line([(536, 441), (700, 441), (850, 441), (950, 441)]),
            P.line([(536, 471), (700, 471), (850, 471), (955, 471)])),
    belt_z=P.z(431),
    colours={'paint': (0.36, 0.11, 0.022, 1), 'seat': (0.11, 0.055, 0.03, 1), 'piping': (0.05, 0.028, 0.016, 1),
             'interior': (0.07, 0.04, 0.025, 1), 'headliner': (0.45, 0.42, 0.36, 1), 'ivory': (0.05, 0.05, 0.05, 1),
             'carpet': (0.03, 0.03, 0.032, 1)},
)
