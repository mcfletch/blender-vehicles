"""saloon68: a 1968 British grand touring saloon with four doors, traced from a generated side view.

The hallmarks of the type, which the build holds to:

- a long bonnet, the front wheel well forward and a short overhang ahead of it;
- four side doors under an upright, formal glasshouse with a near-flat roof and a thick rear pillar;
- three boxes: a long boot falling gently to the tail;
- chrome window frames, a waist strip, slim bumpers with overriders and chrome door handles;
- a tall upright chrome radiator grille with a round headlamp either side;
- tall wheels with domed chrome hubcaps and narrow black tyres;
- small vertical tail lamps at the corners.

Every position here was read off ``references/saloon68/saloon68.view1.png`` in
its pixels, converted to metres by :data:`PICTURE`. The picture stands taller
for its wheelbase than the type does, so its scale is taken between the two:
2.87 m of wheelbase under 1.56 m of height. The lamps, the hubcaps' trim rings
and the bright work the library has no part for are built by
:mod:`cars.saloon68.fittings`.
"""
from __future__ import annotations

import math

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
    RearDoor,
    RearFender,
    Spec,
    Trim,
    Wheels,
)

__all__ = ['PICTURE', 'SPEC']

PICTURE = P = Picture(mpp=0.00502, nose_px=62, ground_py=682)

LENGTH = P.s(988)
AXLE_Z = 0.335

BODY = Body(
    length=LENGTH,
    # the bonnet rises gently from the grille to the scuttle; the boot lid falls from the back window to the tail
    crown=P.line([(62, 499), (80, 495), (130, 485), (180, 476), (240, 468), (300, 463), (350, 465.5), (420, 469), (700, 469),
                  (860, 464), (885, 462), (910, 469), (935, 477), (960, 486), (975, 494), (988, 505)]),
    fender=P.line([(62, 511), (100, 506), (150, 497), (200, 491), (280, 485), (340, 481), (420, 477), (700, 477), (780, 478), (850, 480),
                   (900, 484), (950, 494), (988, 508)]),
    fender_x=P.table([(62, 0.88), (500, 0.9), (988, 0.88)]),
    hood=P.table([(62, 0.66), (345, 0.74), (750, 0.76), (988, 0.76)]),
    shelf_drop=P.table([(62, 0.008), (988, 0.008)]),
    shoulder=P.line([(62, 522), (200, 507), (345, 500), (700, 497), (900, 499), (988, 515)]),
    bottom=P.line([(62, 615), (80, 621), (130, 629), (330, 634), (600, 632), (710, 628), (800, 620), (880, 611), (925, 608),
                   (957, 605), (988, 596)]),
    half_width=P.table([(62, 0.82), (120, 0.87), (300, 0.89), (750, 0.89), (900, 0.87), (988, 0.82)]),
    sweep=P.line([(700, 640), (750, 590), (850, 560), (988, 550)]),
    hood_form=HoodForm(flat=0.35, crease=0.72, crease_nose=0.55, fender_edge=0.0),     # the lines pressed into its curve
    hood_shut=(P.s(78), P.s(420)),
    trunk_shut=P.s(888),
    panel_line=(0.008, 0.01),
    fin_crest=(0.0, 0.5, 0.0),
    cowl=(P.s(285), P.s(520), P.m(100)),     # a long run-in, so the shut lines die away into the cowl
    tumble=(0.45, 0.065, 0.11),
    shoulder_radius=0.045,
    end_round=(0.07, 0.08),
    plan_round=(0.15, 0.15),
    end_bow=(0.043, 0.035),
    front_fender=FrontFender(depth=0.0, end=P.s(340)),
    rear_fender=RearFender(depth=0.0),
)


def _opening(middle_px: float, half_px: float, top_px: float) -> list[tuple[float, float]]:
    """A wheel opening, ``(s, z)``: half an ellipse about the axle, from column ``middle_px - half_px`` to
    ``middle_px + half_px`` with its crown on row ``top_px``, its two ends dropping straight below the sill."""
    half, rise = P.m(half_px), P.z(top_px) - AXLE_Z
    crown = [(P.s(middle_px) - half * math.cos(a), AXLE_Z + rise * math.sin(a))
             for a in (math.pi * k / 24 for k in range(25))]
    return [(crown[0][0], 0.2), *crown, (crown[-1][0], 0.2)]


WHEELS = Wheels(
    front_s=P.s(222.5), rear_s=P.s(794.5), axle_z=AXLE_Z, radius=0.338, track=0.755, width=0.205,
    front_arch=_opening(225.5, 83.5, 540), rear_arch=_opening(794.5, 83, 547),
    whitewall=None, hubcap='bowl',
)

CABIN = Cabin(
    roof_line=P.line([(442, 384), (460, 377.5), (480, 374.5), (520, 372), (580, 371), (650, 372), (700, 374.5), (740, 379),
                      (781, 389)]),
    header_plan=2.4, foot_plan=2.2,        # the windshield wraps across its whole width
    windshield=(P.point(348, 464), P.point(442, 384)),
    a_pillar=(P.point(424, 476), P.point(486, 394)),
    eave=P.line([(486, 394), (505, 390), (540, 387), (620, 387), (700, 390), (776, 397)]),
    side_window=P.line([(447, 473), (481, 426), (503, 401), (525, 398), (600, 397), (695, 398), (716, 408), (742, 440),
                        (766, 476)]),
    backlight=(P.point(866, 464), P.point(782, 397)),
    back_corner=P.s(858),
    foot_z=P.z(475),
    belt_half_width=P.table([(424, 0.725), (500, 0.74), (750, 0.74), (866, 0.70)]),
    eave_half_width=P.table([(486, 0.61), (600, 0.63), (700, 0.625), (776, 0.59)]),
    # the post between the front and rear windows
    pillars=(((P.s(573), P.s(592)), (P.s(573), P.s(592))),),
    brow=0.09,
    skirt=0.12,
    vent_s=None,
    roof='paint',
)

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=4.95, wheelbase=3.00, height=1.50)

SPEC = Spec(
    name='saloon68',
    prefix='saloon',
    body=BODY,
    wheels=WHEELS,
    cabin=CABIN,
    doors=Doors(
        front=P.s(425), front_foot=P.s(378), rear=P.s(580), bottom_z=P.z(614), top_z=P.z(393), hinge_s=P.s(378), hinge_z=0.7,
        handle=P.line([(535, 498), (553, 497), (572, 496)]), mirror_s=P.s(450), corner=0.04,
        second=RearDoor(
            outline=[P.point(px, py) for px, py in
                     ((581, 393), (712, 393), (770, 474), (769, 512), (758, 528), (739, 543), (723, 561), (713, 585), (708, 614),
                      (581, 614))],
            hinge_s=P.s(586), handle=P.line([(712, 497), (732, 496), (752, 495)]),
        ),
    ),
    interior=Interior(seat_style='bucket', upholstery='leather', headrests=True, wheel_style='padded', shifter='floor', pedals=2,
                      span=(P.s(410) - 0.38, P.s(862)), cut_top=0.99, half_width=0.755, seats=(P.s(525), P.s(700)),
                      dash_s=P.s(410), dash_z=P.z(487), wheel_s=P.s(525) - 0.21, wheel_z=P.z(496), floor_z=0.33,
                      seat_height=0.15, eye_height=0.73, wheel_radius=0.20,
                      gauges=((0.055, 0.052, 'speed'), (-0.055, 0.052, 'tach'), (-0.15, 0.034, 'fuel'),
                              (0.15, 0.034, 'temperature'))),
    bumper=Bumper(front_z=P.z(578), rear_z=P.z(570), wrap=(P.s(122), P.s(960)), bow=0.03, reach=0.09, swell=0.0,
                  corner_radius=0.07,
                  section=((0.0, -0.062), (0.042, -0.06), (0.055, -0.04), (0.055, 0.045), (0.042, 0.066), (0.0, 0.07),
                           (-0.015, 0.035), (-0.015, -0.03)),
                  overriders=(-0.42, 0.42), overrider_radius=0.032, brackets=(-0.6, -0.2, 0.2, 0.6)),
    grille=Grille(half_width=0.34, foot_z=P.z(562), top_z=P.z(500), end_z=P.z(503), round=12.0, proud=0.035, uprights=21,
                  bars=((0.0, 0.012),), recess=0.05),
    trim=Trim(plate_z=P.z(540), exhaust_x=(0.52,), exhaust_z=P.z(603), rear_badge_z=P.z(503)),
    # the sill strip; the waist strip on the front wing alone is the fittings'
    mouldings=([P.point(px, py) for px, py in ((320, 617), (450, 615), (580, 612), (706, 608))],),
    belt_z=P.z(475),
    colours={'paint': (0.085, 0.006, 0.012, 1), 'seat': (0.36, 0.19, 0.085, 1), 'interior': (0.23, 0.115, 0.048, 1),
             'headliner': (0.55, 0.46, 0.33, 1), 'ivory': (0.11, 0.038, 0.012, 1)},
    finishes={'ivory': {'rough': 0.22, 'coat': 1.0}},
)
