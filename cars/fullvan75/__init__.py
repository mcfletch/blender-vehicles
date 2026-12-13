"""fullvan75: a mid-1970s American full-size cargo van with a blind load bay, traced from a generated side view.

Every position here was read off ``references/fullvan75/fullvan75.view1.png``
in its pixels, converted to metres by :data:`PICTURE`. The picture is the
generator's side view (seed 6) with 40 columns and 10 rows of the plain side
panel repeated, which gives the long wheelbase and high roof of the type. The
van is 4.76 m long between its ends and 5.0 m over the bumpers, on a 3.14 m
wheelbase, 2.0 m wide and 2.15 m tall. It has a cab door each side, a sliding
door on the right and two tall barn doors in the tail. The lamps, the cover
over the engine, the wheel arches' lips and the tail's pressed lines are built
by :mod:`cars.fullvan75.fittings`.

Hallmarks of the type, which a reference picture has to show:

1. a short, steeply sloped nose of under a metre ahead of the windshield's
   foot, the front wheels just ahead of the cab door;
2. a wheelbase over 3 m on a body near 5 m, with a long load bay between the
   cab door and the rear wheels;
3. a tall roof, 2.1 m and more, running in one line from the windshield to the
   tail, with a drip gutter;
4. a blind load bay: no glass behind the cab doors, slab sides with pressed
   lines;
5. a round headlamp in a square chrome bezel each side of a wide chrome
   grille;
6. tall narrow tail lamps at the corners beside two rear doors;
7. chrome bumpers, small chrome hubcaps and blackwall tyres.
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

PICTURE = P = Picture(mpp=0.005, nose_px=38, ground_py=755)

LENGTH = P.s(989)

BODY = Body(
    length=LENGTH,
    # the sloped hood up to the windshield's foot, then level under the glass
    crown=P.line([(38, 537), (48, 526), (65, 512), (100, 489), (143, 471), (180, 461), (230, 459), (989, 459)]),
    fender=P.line([(38, 560), (70, 527), (110, 501), (150, 483), (188, 470), (230, 460), (989, 459)]),
    fender_x=P.table([(38, 0.985), (989, 0.985)]),
    hood=P.table([(38, 0.6), (200, 0.7), (989, 0.7)]),
    shelf_drop=P.table([(38, 0.0), (989, 0.0)]),
    shoulder=P.line([(38, 575), (70, 541), (180, 489), (260, 480), (989, 480)]),
    bottom=P.line([(38, 640), (60, 662), (130, 672), (300, 675), (730, 669), (900, 662), (989, 650)]),
    half_width=P.table([(38, 0.96), (80, 0.99), (170, 1.0), (900, 1.0), (989, 0.975)]),
    sweep=P.line([(730, 700), (989, 700)]),
    hood_form=HoodForm(flat=0.35, crease=0.72, crease_nose=0.55, fender_edge=0.0, end=P.s(225)),     # the lines pressed into its curve
    hood_shut=None,
    trunk_shut=None,
    panel_line=(0.004, 0.0),
    cowl=(0.0, P.s(225), P.m(30)),
    tumble=(0.45, 0.02, 0.10),
    shoulder_radius=0.03,
    end_round=(0.08, 0.11),
    plan_round=(0.17, 0.18),
    end_bow=(0.045, 0.032),
    nose_rake=((P.z(655), 0.075), (P.z(615), 0.0)),
    tail_rake=((P.z(533), 0.0), (P.z(500), 0.025), (P.z(460), 0.07)),
    rake_length=0.3,
    front_fender=FrontFender(depth=0.0, end=P.s(330)),
    rear_fender=RearFender(depth=0.0),
)

WHEELS = Wheels(
    front_s=P.s(189), rear_s=P.s(817), axle_z=0.36, radius=0.36, track=0.86, width=0.23,
    front_arch=P.line([(103, 674), (110, 650), (133, 612), (160, 598), (188, 594), (233, 604), (260, 632), (274, 660), (279, 676)]),
    rear_arch=P.line([(736, 670), (745, 645), (765, 613), (790, 603), (817, 600), (855, 603), (874, 611), (892, 640), (899, 664)]),
    whitewall=None, hubcap='bowl',
)

CABIN = Cabin(
    roof_line=P.line([(257, 348), (277, 337), (302, 330), (360, 325), (500, 324), (750, 325), (880, 327), (918, 334), (936, 345)]),
    windshield=(P.point(212, 457), P.point(266, 357)),
    a_pillar=(P.point(230, 461), P.point(280, 359)),
    eave=P.line([(280, 359), (310, 351), (420, 349), (600, 349), (800, 350), (860, 351), (905, 353)]),
    side_window=P.line([(245, 461), (251, 448), (292, 376), (302, 369), (388, 368), (398, 376), (400, 392), (400, 461)]),
    backlight=(P.point(976, 459), P.point(937, 352)),
    back_corner=P.s(940),
    back_plan=(3.0, 3.5),
    foot_z=P.z(460),
    belt_half_width=[(P.s(230), 0.89), (P.s(290), 0.938), (P.s(420), 0.942), (P.s(940), 0.942), (P.s(975), 0.925)],
    eave_half_width=[(P.s(280), 0.84), (P.s(420), 0.885), (P.s(860), 0.885), (P.s(905), 0.875)],
    bulge=0.028,
    crown=3.5,
    shoulder=0.6,
    header_plan=5.0,
    brow=0.17,
    skirt=0.12,
    vent_s=P.s(312),
    gasket={'windshield': 0.024},
    a_pillar_radius=None,
    roof='paint',
    blind_back=True,
    snap_window=True,
    drip='paint',
    surround='rubber',
)

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=5.10, wheelbase=3.14, height=2.15)

SPEC = Spec(
    name='fullvan75',
    prefix='fullvan',
    body=BODY,
    wheels=WHEELS,
    cabin=CABIN,
    doors=Doors(
        front=P.s(230), front_foot=P.s(218), rear=P.s(418), bottom_z=P.z(660), top_z=P.z(358), hinge_s=P.s(222), hinge_z=1.0,
        handle=P.line([(378, 497), (394, 497), (410, 497)]), mirror_s=P.s(280),
        # down the A pillar and the nose's shut line, round the front wheel's lip and back along the sill
        outline=P.line([(283, 358), (408, 358), (417, 366), (417, 652), (409, 660), (293, 660), (288, 640), (276, 616), (260, 598),
                        (240, 586), (223, 576), (219, 560), (219, 472), (232, 450)]),
        framed=True,
        slide=SlidingDoor(
            outline=[P.point(px, py) for px, py in ((432, 358), (674, 358), (682, 366), (682, 654), (674, 662), (432, 662))],
            handle_s=P.s(452), travel=1.1, out=0.09, track_z=P.z(512),
        ),
        barn=BarnDoors(half_width=0.76, bottom_z=0.68, top_z=1.98, corner=0.09, open_degrees=100.0, handle_z=1.16),
    ),
    interior=Interior(span=(0.62, LENGTH - 0.14), cut_top=1.38, half_width=0.91, seats=(1.55,), dash_s=1.0, dash_z=1.46,
                      wheel_s=1.3, wheel_z=1.40, floor_z=0.62, seat_height=0.30, eye_height=0.72, driver_x=-0.54,
                      seat_style='bucket', shifter='column', pedals=2, wheel_radius=0.22, wheel_tilt=42.0, recline=12.0,
                      wheel_boxes=True, wheel_style='padded', upholstery='vinyl', headrests=False,
                      gauges=((0.0, 0.07, 'speed'), (-0.13, 0.045, 'fuel'), (0.13, 0.045, 'temperature'))),
    bay=LoadBay(bulkhead_s=P.s(428), floor_z=0.62, end_s=LENGTH - 0.14, ribs=5, bows=5),
    bumper=Bumper(front_z=P.z(645), rear_z=P.z(640), wrap=(0.3, LENGTH - 0.16), bow=0.015, reach=0.12, swell=0.1,
                  corner_radius=0.05,
                  section=((0.0, -0.085), (0.05, -0.085), (0.062, -0.07), (0.062, 0.05), (0.048, 0.068), (0.0, 0.07),
                           (-0.015, 0.04), (-0.015, -0.05)),
                  overriders=(-0.48, 0.48), brackets=(-0.6, -0.2, 0.2, 0.6)),
    grille=Grille(half_width=0.62, foot_z=P.z(618), top_z=P.z(540), end_z=P.z(540), round=14.0, proud=0.015, uprights=15,
                  bars=tuple((v, 0.005) for v in (-0.6, -0.2, 0.2, 0.6)), recess=0.04, finish='chrome'),
    trim=Trim(plate_z=0.98, plate_x=-0.38, rear_badge_x=0.34, rear_badge_z=1.30, front_plate_z=P.z(645), badge_z=P.z(515),
              exhaust_x=(0.65,), exhaust_z=0.40),
    swages=(P.line([(75, 522), (240, 522), (412, 522)]),
            P.line([(428, 474), (600, 474), (850, 474), (970, 474)]),
            P.line([(428, 509), (700, 509), (850, 509), (978, 509)])),
    belt_z=P.z(460),
    colours={'paint': (0.012, 0.035, 0.11, 1), 'seat': (0.04, 0.06, 0.1, 1), 'piping': (0.02, 0.03, 0.05, 1),
             'interior': (0.03, 0.045, 0.07, 1), 'headliner': (0.45, 0.44, 0.40, 1), 'ivory': (0.05, 0.05, 0.05, 1),
             'carpet': (0.03, 0.03, 0.032, 1)},
)
