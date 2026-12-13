"""wagon79: a late-1970s full-size four-door estate wagon with woodgrain sides, traced from a generated side view.

Every position here was read off ``references/wagon79/wagon79.view1.png`` in
its pixels, converted to metres by :data:`PICTURE`. The car is 4.86 m long on a
2.95 m wheelbase. The lamps and the trim the library
has no part for are built by :mod:`cars.wagon79.fittings`.
"""
from __future__ import annotations

from vehicles.profile import Picture
from vehicles.spec import (
    Body,
    Bumper,
    Cabin,
    Doors,
    FrontFender,
    Grille,
    HoodForm,
    Interior,
    Rack,
    RearDoor,
    RearFender,
    Spec,
    Tailgate,
    Trim,
    Wheels,
    Woodgrain,
)

__all__ = ['PICTURE', 'SPEC']

PICTURE = P = Picture(mpp=0.00514, nose_px=40, ground_py=680)

LENGTH = P.s(985)

BODY = Body(
    length=LENGTH,
    # a long flat hood, then the floor of the load area under the glass
    crown=P.line([(40, 497), (50, 491), (100, 486), (180, 479), (260, 477), (330, 481), (420, 483), (700, 484), (900, 483),
                  (970, 484), (985, 488)]),
    fender=P.line([(40, 505), (80, 499), (200, 492), (345, 485), (500, 481), (750, 479), (900, 480), (960, 483), (985, 490)]),
    fender_x=P.table([(40, 0.9), (500, 0.91), (985, 0.9)]),
    hood=P.table([(40, 0.74), (335, 0.82), (750, 0.84), (985, 0.84)]),
    shelf_drop=P.table([(40, 0.004), (985, 0.004)]),
    shoulder=P.line([(40, 512), (200, 503), (345, 498), (700, 496), (985, 500)]),
    bottom=P.line([(40, 615), (130, 630), (320, 632), (700, 630), (870, 618), (985, 598)]),
    half_width=P.table([(40, 0.91), (100, 0.95), (330, 0.965), (700, 0.965), (900, 0.955), (985, 0.93)]),
    sweep=P.line([(700, 640), (750, 590), (850, 560), (985, 550)]),
    hood_shut=(P.s(52), P.s(330)),
    trunk_shut=None,
    panel_line=(0.008, 0.01),
    fin_crest=(0.0, 0.5, 0.0),
    cowl=(P.s(270), P.s(520), P.m(30)),
    tumble=(0.45, 0.07, 0.14),
    shoulder_radius=0.045,
    end_round=(0.033, 0.07),
    nose_edge=0.9,
    plan_round=(0.13, 0.16),
    end_bow=(0.042, 0.033),
    nose_rake=((P.z(590), 0.06), (P.z(565), 0.0)), tail_rake=((P.z(590), 0.07), (P.z(562), 0.0)), rake_length=0.25,
    hood_form=HoodForm(ridge=0.46, step=0.022),
    front_fender=FrontFender(depth=0.0, end=P.s(330)),
    rear_fender=RearFender(depth=0.0),
)

WHEELS = Wheels(
    front_s=P.s(212), rear_s=P.s(786), axle_z=0.33, radius=0.335, track=0.80, width=0.22,
    front_arch=P.line([(138, 622), (147, 588), (170, 562), (212, 549), (258, 558), (284, 588), (303, 627)]),
    rear_arch=P.line([(718, 627), (726, 592), (748, 567), (788, 558), (830, 567), (851, 592), (866, 622)]),
    whitewall=(0.66, 0.79), hubcap='wire',
)

CABIN = Cabin(
    roof_line=P.line([(440, 401), (452, 394), (475, 390), (540, 386), (650, 384), (760, 385), (850, 389), (902, 398)]),
    windshield=(P.point(336, 478), P.point(440, 401)),
    a_pillar=(P.point(360, 479), P.point(456, 405)),
    eave=P.line([(456, 405), (480, 402), (545, 399), (700, 398), (840, 400), (895, 406)]),
    side_window=P.line([(375, 476), (404, 448), (448, 410), (480, 408), (600, 408), (760, 408), (855, 409), (875, 418), (938, 476)]),
    backlight=(P.point(972, 479), P.point(903, 402)),
    back_corner=P.s(964),
    foot_z=P.z(479),
    belt_half_width=P.table([(360, 0.80), (500, 0.815), (750, 0.815), (900, 0.805), (964, 0.79)]),
    eave_half_width=P.table([(456, 0.69), (600, 0.71), (840, 0.70), (895, 0.67)]),
    # the post between the doors, and the one behind the rear door, which leans with the door's edge
    pillars=(
        ((P.s(537), P.s(556)), (P.s(537), P.s(556))),
        ((P.s(736), P.s(764)), (P.s(701), P.s(729)))),
    brow=0.12,
    skirt=0.12,
    vent_s=None,
    roof='paint',
)

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=5.18, wheelbase=2.95, height=1.60)

SPEC = Spec(
    name='wagon79',
    prefix='estate',
    body=BODY,
    wheels=WHEELS,
    cabin=CABIN,
    doors=Doors(
        front=P.s(359), front_foot=P.s(350), rear=P.s(545), bottom_z=P.z(609), top_z=P.z(400), hinge_s=P.s(350), hinge_z=0.7,
        handle=P.line([(500, 500), (520, 500), (536, 500)]), mirror_s=P.s(394), corner=0.04,
        tailgate=Tailgate(sill_z=P.z(575), half_width=0.69, handle_z=P.z(536)),
        second=RearDoor(
            outline=[P.point(s, z) for s, z in ((546, 400), (718, 400), (745, 481), (753, 505), (752, 530), (738, 549), (718, 568),
                                                (707, 588), (702, 609), (546, 609))],
            hinge_s=P.s(551), handle=P.line([(700, 498), (718, 498), (735, 498)]),
        ),
    ),
    interior=Interior(upholstery='vinyl', headrests=True, wheel_style='padded',
                      span=(P.s(388) - 0.38, P.s(955)), cut_top=1.02, half_width=0.84, seats=(P.s(505), P.s(665)), dash_s=P.s(388),
                      dash_z=P.z(490), wheel_s=P.s(505) - 0.21, wheel_z=P.z(499), floor_z=0.34, seat_height=0.16,
                      eye_height=0.74, seat_style='bench', shifter='column', pedals=2, wheel_radius=0.20,
                      gauges=((0.0, 0.07, 'speed'), (-0.13, 0.042, 'fuel'), (0.13, 0.042, 'temperature'))),
    bumper=Bumper(front_z=P.z(590), rear_z=P.z(589), wrap=(0.22, LENGTH - 0.2), bow=0.02, standoff=0.05, swell=0.0,
                  corner_radius=0.05,
                  section=((0.0, -0.075), (0.05, -0.072), (0.062, -0.05), (0.062, 0.05), (0.05, 0.072), (0.0, 0.075), (-0.015, 0.04),
                           (-0.015, -0.04)),
                  overriders=(-0.5, 0.5), overrider_radius=0.04, brackets=(-0.6, -0.2, 0.2, 0.6)),
    grille=Grille(peak=0.31, peak_rise=0.035, half_width=0.50, foot_z=P.z(567), top_z=P.z(512), end_z=P.z(512), round=14.0,
                  proud=0.03, uprights=25,
                  bars=tuple((v, 0.006) for v in (-0.66, -0.33, 0.0, 0.33, 0.66)), recess=0.05),
    trim=Trim(plate_z=P.z(563), exhaust_x=(0.55,), rear_badge_z=P.z(500)),
    woodgrain=Woodgrain(top=P.line([(96, 524), (345, 520), (545, 516), (750, 513), (968, 512)]),
                        bottom=P.line([(96, 558), (345, 556), (545, 555), (750, 555), (968, 555)])),
    mouldings=([P.point(s, z) for s, z in ((330, 573), (545, 570), (712, 569))],
               [P.point(s, z) for s, z in ((868, 558), (920, 557), (965, 556))],
               [P.point(s, z) for s, z in ((318, 620), (500, 617), (700, 614))]),
    rack=Rack(front=P.s(540), back=P.s(845), half_width=0.56, bars=(P.s(600), P.s(790))),
    belt_z=P.z(479),
    colours={'paint': (0.085, 0.006, 0.014, 1), 'seat': (0.30, 0.17, 0.09, 1), 'interior': (0.11, 0.045, 0.028, 1),
        'headliner': (0.55, 0.46, 0.34, 1), 'ivory': (0.25, 0.16, 0.09, 1)},
)
