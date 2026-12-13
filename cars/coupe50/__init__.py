"""coupe50: a 1950s two-tone hardtop coupe, traced from its reference views (``references/coupe50``).

Every position here was read off the left-side view, ``coupe50.view1.png``,
in its pixels, and is converted to metres by :data:`PICTURE`: 4.15 mm a pixel,
the nose at column 46 and the ground at row 709. The lamps, badges and chrome
trim are built in Blender by :mod:`cars.coupe50.fittings`.
"""
from __future__ import annotations

from vehicles.profile import Picture
from vehicles.spec import Body, Bumper, Cabin, Doors, FrontFender, Grille, HoodForm, Interior, RearFender, Spec, Trim, Wheels

__all__ = ['PICTURE', 'SPEC', 'STONE_GUARD', 'TAIL_LAMP']

PICTURE = P = Picture(mpp=0.00415, nose_px=46, ground_py=709)

BODY = Body(
    length=P.m(998 - 46),
    nose_y=P.m(522.5 - 46),
    # the centre line of hood and deck: the hood a rounded wedge sloping down to the grille from the foot of the windshield, the
    # deck lid falling away between the fins behind the backlight
    crown=P.line([(46, 484), (54, 468), (66, 462), (85, 458), (100, 449), (115, 435), (135, 425), (160, 420), (220, 416), (300, 410),
                  (345, 406), (378, 405), (790, 421), (806, 419), (830, 423), (880, 432), (930, 439), (965, 447), (985, 456), (998, 470)]),
    # the fender crowns: level behind the headlamps, then rising steadily through the cowl to the belt (the side view and the
    # reference mesh's sections together); behind the cabin they
    # run on to the fin tips over the tail lamps
    fender=P.line([(46, 457), (106, 454.5), (166, 450), (230, 446.5), (300, 439), (378, 431), (420, 430.5),
                  (560, 431), (800, 434), (930, 441), (998, 456)]),
    fender_x=P.table([(46, 0.86), (200, 0.84), (300, 0.89), (340, 0.92), (378, 0.92), (800, 0.91), (900, 0.94), (998, 0.95)]),
    hood=P.table([(46, 0.44), (90, 0.48), (200, 0.59), (280, 0.72), (340, 0.84), (378, 0.88), (800, 0.66), (900, 0.70), (998, 0.72)]),
    shelf_drop=P.table([(46, 0.012), (378, 0.012), (800, 0.02), (880, 0.028), (998, 0.03)]),
    shoulder=P.line([(46, 486), (62, 470), (110, 462), (330, 452), (420, 446), (700, 446), (790, 444), (880, 442), (975, 443), (998, 451)]),
    # the lower edge rakes up from behind the front wheel to the foot of the trunk, so the tail stands much shallower than the grille
    bottom=P.line([(46, 600), (62, 612), (140, 628), (300, 642), (450, 641), (600, 638), (700, 633), (800, 623), (880, 611), (950, 597),
                   (998, 585)]),
    half_width=P.table([(46, 0.70), (62, 0.745), (110, 0.765), (180, 0.765), (300, 0.758), (380, 0.775), (450, 0.787), (560, 0.785),
                        (680, 0.765), (760, 0.74), (880, 0.73), (940, 0.71), (975, 0.67), (998, 0.62)]),
    # one line along the side from low behind the front wheel, rising along the door, turning up behind it and arcing back over
    # the rear wheel to the rear bumper; below it the body stands out, a little at the front and fully over the rear wheel
    sweep=P.line([(318, 620), (420, 610), (520, 597), (610, 580), (670, 560), (705, 530), (730, 505), (770, 486), (830, 478), (900, 482),
                  (960, 494), (1000, 506)]),
    hood_form=HoodForm(flat=0.35, crease=0.72, crease_nose=0.55, fender_edge=0.0),     # the lines pressed into its curve
    hood_shut=(P.s(50), P.s(374)),
    trunk_shut=P.s(806),
    fin_crest=(P.s(700), P.m(150), 0.3),
    # from a little ahead of the windshield's foot on the centre line to well inside the cabin
    cowl=(P.s(290), P.s(640), P.m(40)),
    shut_blend=P.m(6),
    # the top rolls over at each end and the corners are rounded, more at the tail than at the nose
    end_round=(0.08, 0.09), plan_round=(0.14, 0.14), end_bow=(0.042, 0.035), shoulder_radius=0.06,
    # below the grille and the tail lamps the body stands back under the bumpers
    nose_rake=((P.z(575), 0.10), (P.z(546), 0.0)), tail_rake=((P.z(580), 0.07), (P.z(550), 0.0)), rake_length=0.28,
    front_fender=FrontFender(depth=0.035, end=P.s(440), end_blend=P.m(210), start_blend=P.m(20), shoulder_drop=P.m(6),
                             shoulder_blend=P.m(8)),
    rear_fender=RearFender(depth=0.05, ramp_start=P.s(560), ramp_length=P.m(170), base=0.12, sweep_blend=P.m(14), floor_z=P.z(640),
                           floor_blend=P.m(12), start_blend=P.m(30)),
)

WHEELS = Wheels(
    front_s=P.s(218), rear_s=P.s(798), axle_z=P.z(627), radius=0.34, track=0.66, wheelhouse_lift=P.m(4),
    # the front opening is half a teardrop: a long low slope up from behind the bumper to its crown and a steep fall behind the tyre
    front_arch=P.line([(118, 680), (119, 618), (126, 598), (140, 572), (160, 550), (185, 537), (215, 531), (245, 534), (268, 543),
                       (286, 558), (299, 580), (306, 605), (309, 630), (310, 680)]),
    # the rear one's front edge leans back up from behind the stone guard to a flat top just over the tyre, and its back edge falls
    # across the tyre's rear quarter
    rear_arch=P.line([(711, 680), (711, 626), (721, 592), (736, 564), (746, 551), (770, 547), (800, 546), (830, 548), (848, 555),
                      (862, 567), (874, 584), (884, 600), (892, 615), (895, 680)]),
)

CABIN = Cabin(
    # the roof's middle: from the windshield's header over a level crown to the back window's
    roof_line=P.line([(402, 338), (428, 331.5), (470, 329.5), (540, 329.5), (610, 331), (650, 333.5), (690, 338), (722, 346), (745, 358)]),
    windshield=(P.point(336, 406), P.point(398.5, 341.5)),
    a_pillar=(P.point(388, 429.5), P.point(446, 346)),
    eave=P.line([(446, 346), (500, 343), (560, 342), (630, 346), (690, 354), (735, 366)]),
    side_window=P.line([(466, 349), (520, 344), (580, 343), (630, 347), (662, 357), (684, 373), (696, 396), (702, 432)]),
    backlight=(P.point(812, 419), P.point(747, 361)),
    back_corner=P.s(790),
    foot_z=P.z(429.5),
    belt_half_width=P.table([(388, 0.64), (520, 0.66), (700, 0.632), (790, 0.568)]),
    eave_half_width=P.table([(446, 0.56), (560, 0.575), (735, 0.50)]),
    vent_s=P.s(485),
    skirt=P.m(30),
    pillar_gap=P.m(5), rail=P.m(5),
)

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=4.12, wheelbase=2.41, height=1.58)

SPEC = Spec(
    name='coupe50',
    prefix='coupe',
    body=BODY,
    wheels=WHEELS,
    cabin=CABIN,
    doors=Doors(front=P.s(382), front_foot=P.s(370), rear=P.s(632), bottom_z=P.z(622), top_z=P.z(380), corner=P.m(18), gap=P.m(1),
                hinge_s=P.s(374), hinge_z=P.z(500), handle=P.line([(585, 457), (600, 456), (618, 457)]), mirror_s=P.s(424)),
    interior=Interior(seat_style='bench', wheel_style='classic', shifter='column', pedals=2,
                      headrests=False, upholstery='leather', span=(P.s(398) - 0.38, P.s(790)), cut_top=1.06,
        half_width=0.69, seats=(P.s(520), P.s(700)), dash_s=P.s(398),
                      dash_z=P.z(440), wheel_s=P.s(520) - 0.21, wheel_z=P.z(452),
                      gauges=((0.0, 0.085, 'speed'), (-0.16, 0.042, 'fuel'), (0.16, 0.042, 'temperature'))),
    bumper=Bumper(front_z=P.z(585), rear_z=P.z(572), wrap=(P.s(112), P.s(936)), measure_z=P.z(560), reach=0.028,
                  overrider_radius=0.045),
    grille=Grille(half_width=0.50, foot_z=P.z(550), top_z=P.z(494), end_z=P.z(502)),
    belt_z=P.z(432),
    trim=Trim(plate_z=P.z(520), rear_badge_z=P.z(490), exhaust_x=(-0.45,)),
)

#: What the checks hold this car to beyond every car's.
SINGLE_CREST = True
BUMPER_REACH = (0.02, 0.07)

#: The tail lamp's half-width, its height and the cone's base radius.
TAIL_LAMP = (0.565, P.z(514), 0.058)
#: The chrome plate on the front of the rear wheel opening: its front edge and its back edge, ``(s, z)`` from the top down.
STONE_GUARD = (P.line([(689, 563), (691, 598), (696, 626)]), P.line([(732, 564), (717, 593), (707, 625)]))
